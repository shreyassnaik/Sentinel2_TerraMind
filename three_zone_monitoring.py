"""Three-zone monitoring analysis for Bellandur Lake.

Separates analysis into:
1. Lake interior - water spread, wetland, aquatic vegetation, exposed surfaces
2. Surrounding land - general land cover outside lake
3. Lake buffer - candidate changes in configurable buffer zone

Usage:
    python three_zone_monitoring.py --buffer-distance 100

"""
import argparse
import json
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize, shapes
from rasterio.warp import calculate_default_transform, reproject, Resampling
import geopandas as gpd
from shapely.geometry import shape, mapping
from shapely.ops import unary_union
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import warnings
warnings.filterwarnings('ignore')

print("="*80)
print("THREE-ZONE LAKE MONITORING ANALYSIS")
print("="*80)

# Parse arguments
parser = argparse.ArgumentParser(description='Three-zone lake monitoring')
parser.add_argument('--buffer-distance', type=float, default=100.0,
                   help='Buffer distance in meters (default: 100)')
parser.add_argument('--min-change-area', type=float, default=0.01,
                   help='Minimum change area in hectares to report (default: 0.01)')
args = parser.parse_args()

BUFFER_DISTANCE_M = args.buffer_distance
MIN_CHANGE_AREA_HA = args.min_change_area

print(f"\nParameters:")
print(f"  Buffer distance: {BUFFER_DISTANCE_M} m")
print(f"  Minimum change area: {MIN_CHANGE_AREA_HA} ha")

# Class definitions
CLASS_NAMES = {
    0: 'Water',
    1: 'Wetland',
    2: 'Built-up',
    3: 'Forest',
    4: 'Cropland',
    5: 'Barren'
}

CLASS_COLORS = {
    0: '#0000FF',  # Blue
    1: '#00FFFF',  # Cyan
    2: '#FF0000',  # Red
    3: '#228B22',  # Green
    4: '#FFFF00',  # Yellow
    5: '#D2691E'   # Brown
}

# Lake-interior analytical categories (independent spectral classification)
LAKE_CATEGORIES = {
    0: 'Open Water Candidate',
    1: 'Wetland/Marsh Candidate',
    2: 'Vegetation-Associated Water Candidate',
    3: 'Exposed Surface Candidate',
    4: 'Mixed/Uncertain'
}

LAKE_CAT_COLORS = {
    0: '#0000AA',  # Dark Blue
    1: '#00AAAA',  # Teal
    2: '#00FF7F',  # Spring Green
    3: '#8B4513',  # Saddle Brown
    4: '#808080'   # Gray
}

# Create output directory
output_dir = Path('outputs/bellandur_monitoring')
output_dir.mkdir(parents=True, exist_ok=True)

# ============================================================================
# PHASE B: LOAD DATA AND DEFINE ZONES
# ============================================================================

print("\n" + "="*80)
print("PHASE B: LOAD DATA AND DEFINE ZONES")
print("="*80)

# Load OSM boundary
print("\n1. Loading OSM boundary...")
boundary_path = Path("data/boundaries/bellandur_lake_osm_candidate.geojson")
gdf = gpd.read_file(boundary_path)

boundary_name = gdf.iloc[0]['name']
boundary_osm_id = gdf.iloc[0]['osm_id']
boundary_geom_type = gdf.geometry.iloc[0].geom_type

print(f"   Source: OpenStreetMap relation {boundary_osm_id}")
print(f"   Name: {boundary_name}")
print(f"   Geometry: {boundary_geom_type}")
print(f"   Original CRS: {gdf.crs}")

# Calculate area in UTM
gdf_utm = gdf.to_crs('EPSG:32643')
boundary_area_m2 = gdf_utm.geometry.iloc[0].area
boundary_area_ha = boundary_area_m2 / 10000

print(f"   Area: {boundary_area_ha:.2f} ha ({boundary_area_m2:.1f} m²)")
print(f"   Note: Preliminary reference boundary, not legal cadastral")

# Save boundary copy with metadata
boundary_backup = output_dir / f'bellandur_boundary_osm_{boundary_osm_id}.geojson'
gdf.to_file(boundary_backup, driver='GeoJSON')
print(f"   Saved backup: {boundary_backup}")

# Load classifications
print("\n2. Loading classifications...")
class_2020_path = Path('outputs/land_cover_2020_improved.tif')
class_2026_path = Path('outputs/land_cover_2026_improved.tif')

# Load 2020
with rasterio.open(class_2020_path) as src:
    class_2020 = src.read(1)
    profile = src.profile
    transform = src.transform
    crs = src.crs
    bounds = src.bounds
    
    print(f"   2020: {class_2020.shape}, CRS: {crs}")
    print(f"   Transform: {transform}")
    
    # Pixel dimensions
    pixel_width = abs(transform.a)
    pixel_height = abs(transform.e)
    pixel_area_m2 = pixel_width * pixel_height
    pixel_area_ha = pixel_area_m2 / 10000
    
    print(f"   Pixel: {pixel_width}m × {pixel_height}m = {pixel_area_m2} m² = {pixel_area_ha:.4f} ha")

# Load 2026
with rasterio.open(class_2026_path) as src:
    class_2026 = src.read(1)
    
    # Verify compatibility
    assert src.crs == crs, "CRS mismatch"
    assert src.transform == transform, "Transform mismatch"
    assert src.shape == class_2020.shape, "Shape mismatch"
    
    print(f"   2026: {class_2026.shape}")
    print(f"   ✓ Rasters are spatially compatible")

# Load source imagery for lake-specific analysis
print("\n3. Loading source bands for lake analysis...")
bands_2020_dir = Path('data/raw/sentinel2/2020')
bands_2026_dir = Path('data/raw/sentinel2/2026')

def load_band(band_dir, band_name):
    """Load a single Sentinel-2 band."""
    files = list(band_dir.glob(f"*{band_name}*.tif*"))
    if not files:
        raise FileNotFoundError(f"Band {band_name} not found in {band_dir}")
    
    with rasterio.open(files[0]) as src:
        data = src.read(1)
        band_transform = src.transform
        band_crs = src.crs
    
    return data, band_transform, band_crs

def resample_band_to_classification(band_data, band_transform, band_crs, 
                                     target_shape, target_transform, target_crs):
    """Resample band to match classification raster."""
    resampled = np.zeros(target_shape, dtype=band_data.dtype)
    
    reproject(
        source=band_data,
        destination=resampled,
        src_transform=band_transform,
        src_crs=band_crs,
        dst_transform=target_transform,
        dst_crs=target_crs,
        resampling=Resampling.bilinear
    )
    
    return resampled

# Load and resample bands for both years
bands_data = {}

for year, band_dir in [('2020', bands_2020_dir), ('2026', bands_2026_dir)]:
    print(f"   Loading {year} bands...")
    
    # Load bands
    green, green_tf, green_crs = load_band(band_dir, 'B03')
    red, _, _ = load_band(band_dir, 'B04')
    nir, _, _ = load_band(band_dir, 'B8A')
    swir1, _, _ = load_band(band_dir, 'B11')
    
    # Resample to classification grid
    green_r = resample_band_to_classification(green, green_tf, green_crs, 
                                               class_2020.shape, transform, crs)
    red_r = resample_band_to_classification(red, green_tf, green_crs,
                                             class_2020.shape, transform, crs)
    nir_r = resample_band_to_classification(nir, green_tf, green_crs,
                                             class_2020.shape, transform, crs)
    swir1_r = resample_band_to_classification(swir1, green_tf, green_crs,
                                               class_2020.shape, transform, crs)
    
    bands_data[year] = {
        'green': green_r,
        'red': red_r,
        'nir': nir_r,
        'swir1': swir1_r
    }
    
    print(f"     Bands resampled to {class_2020.shape}")

# Define Zone 1: Lake interior mask
print("\n4. Defining Zone 1: Lake interior...")
gdf_reproj = gdf.to_crs(crs)

lake_mask = rasterize(
    [(geom, 1) for geom in gdf_reproj.geometry],
    out_shape=class_2020.shape,
    transform=transform,
    fill=0,
    dtype='uint8'
)

lake_pixels = np.sum(lake_mask == 1)
lake_area_classified_ha = lake_pixels * pixel_area_ha

print(f"   Lake mask created using pixel-center inclusion")
print(f"   Pixels: {lake_pixels:,}")
print(f"   Area: {lake_area_classified_ha:.2f} ha")
print(f"   Coverage: {100 * lake_area_classified_ha / boundary_area_ha:.1f}% of boundary")

# Define Zone 3: Buffer zone (outside only)
print(f"\n5. Defining Zone 3: {BUFFER_DISTANCE_M}m buffer (outside lake)...")

# Create buffer in UTM (meters)
gdf_buffered = gdf_utm.copy()
gdf_buffered.geometry = gdf_buffered.geometry.buffer(BUFFER_DISTANCE_M)

# Convert back to classification CRS
gdf_buffered_reproj = gdf_buffered.to_crs(crs)

# Rasterize full buffer
buffer_full_mask = rasterize(
    [(geom, 1) for geom in gdf_buffered_reproj.geometry],
    out_shape=class_2020.shape,
    transform=transform,
    fill=0,
    dtype='uint8'
)

# Outside-only buffer = full buffer - lake interior
buffer_outside_mask = (buffer_full_mask == 1) & (lake_mask == 0)

buffer_pixels = np.sum(buffer_outside_mask)
buffer_area_ha = buffer_pixels * pixel_area_ha

print(f"   Buffer mask created")
print(f"   Pixels: {buffer_pixels:,}")
print(f"   Area: {buffer_area_ha:.2f} ha")

# Zone 2: Surrounding land (everything outside lake and buffer)
surrounding_mask = (lake_mask == 0) & (buffer_outside_mask == 0)
surrounding_pixels = np.sum(surrounding_mask)
surrounding_area_ha = surrounding_pixels * pixel_area_ha

print(f"\n6. Zone 2: Surrounding land...")
print(f"   Pixels: {surrounding_pixels:,}")
print(f"   Area: {surrounding_area_ha:.2f} ha")

# Save zone masks
print("\n7. Saving zone masks...")

for mask, name in [(lake_mask, 'zone1_lake_interior'),
                    (surrounding_mask.astype('uint8'), 'zone2_surrounding'),
                    (buffer_outside_mask.astype('uint8'), 'zone3_buffer_outside')]:
    
    mask_path = output_dir / f'{name}_mask.tif'
    
    with rasterio.open(mask_path, 'w',
                      driver='GTiff',
                      height=mask.shape[0],
                      width=mask.shape[1],
                      count=1,
                      dtype=mask.dtype,
                      crs=crs,
                      transform=transform,
                      compress='lzw') as dst:
        dst.write(mask, 1)
    
    print(f"   Saved: {mask_path.name}")

# ============================================================================
# PHASE C: LAKE-SPECIFIC SPECTRAL ANALYSIS
# ============================================================================

print("\n" + "="*80)
print("PHASE C: LAKE-SPECIFIC SPECTRAL ANALYSIS")
print("="*80)

def calculate_indices_safe(green, red, nir, swir1):
    """Calculate spectral indices with safe division."""
    eps = 1e-8
    
    # NDVI
    ndvi = np.divide(nir - red, nir + red + eps, 
                     out=np.zeros_like(nir, dtype=float),
                     where=(nir + red) != 0)
    
    # MNDWI
    mndwi = np.divide(green - swir1, green + swir1 + eps,
                      out=np.zeros_like(green, dtype=float),
                      where=(green + swir1) != 0)
    
    # NDWI
    ndwi = np.divide(green - nir, green + nir + eps,
                     out=np.zeros_like(green, dtype=float),
                     where=(green + nir) != 0)
    
    return ndvi, mndwi, ndwi

def classify_lake_interior(ndvi, mndwi, ndwi, baseline_class, lake_mask):
    """Classify lake interior pixels into analytical categories using independent spectral criteria.
    
    IMPORTANT: This classification uses ONLY spectral indices, not baseline class labels.
    Categories represent candidate interpretations requiring field validation.
    
    Categories:
    0: Open Water Candidate - strong water signal, minimal vegetation
    1: Wetland/Marsh Candidate - moderate water + moderate vegetation  
    2: Vegetation-Associated Water Candidate - water signal with elevated vegetation
    3: Exposed Surface Candidate - low water signal, low vegetation
    4: Mixed/Uncertain - does not meet clear criteria
    
    Spectral Thresholds (applied in order, non-overlapping):
    - Open Water: MNDWI > 0.3 AND NDVI < 0.2
    - Wetland: 0.1 < MNDWI ≤ 0.3 AND 0.1 < NDVI < 0.5
    - Vegetation-Associated Water: MNDWI > 0.0 AND NDVI > 0.3
    - Exposed Surface: MNDWI < 0.0 AND NDVI < 0.2
    - Mixed/Uncertain: Everything else
    """
    # Initialize with uncertain
    lake_category = np.full(ndvi.shape, 4, dtype=np.uint8)
    
    # Only classify pixels within lake mask
    in_lake = lake_mask == 1
    
    # Category 0: Open Water Candidate
    # Strong water signal (MNDWI > 0.3), minimal vegetation (NDVI < 0.2)
    is_open_water = in_lake & (mndwi > 0.3) & (ndvi < 0.2)
    lake_category[is_open_water] = 0
    
    # Category 1: Wetland/Marsh Candidate
    # Moderate water signal + moderate vegetation
    # 0.1 < MNDWI ≤ 0.3 AND 0.1 < NDVI < 0.5
    is_wetland = in_lake & (mndwi > 0.1) & (mndwi <= 0.3) & (ndvi > 0.1) & (ndvi < 0.5) & ~is_open_water
    lake_category[is_wetland] = 1
    
    # Category 2: Vegetation-Associated Water Candidate
    # Water-like signal (MNDWI > 0.0) with elevated vegetation (NDVI > 0.3)
    # This suggests aquatic vegetation, algae, or emergent plants
    # NOTE: Does NOT require baseline water classification
    is_veg_water = in_lake & (mndwi > 0.0) & (ndvi > 0.3) & ~is_open_water & ~is_wetland
    lake_category[is_veg_water] = 2
    
    # Category 3: Exposed Surface Candidate  
    # Low water signal (MNDWI < 0.0), low vegetation (NDVI < 0.2)
    # Suggests mudflat, exposed sediment, or barren shoreline
    is_exposed = in_lake & (mndwi < 0.0) & (ndvi < 0.2) & ~is_open_water & ~is_wetland & ~is_veg_water
    lake_category[is_exposed] = 3
    
    # Category 4: Mixed/Uncertain - everything else in lake
    # Pixels that don't meet clear spectral criteria
    
    return lake_category

# Analyze both years
lake_analysis = {}

for year in ['2020', '2026']:
    print(f"\n{year} Lake Analysis:")
    
    baseline = class_2020 if year == '2020' else class_2026
    bands = bands_data[year]
    
    # Calculate indices
    ndvi, mndwi, ndwi = calculate_indices_safe(
        bands['green'], bands['red'], bands['nir'], bands['swir1']
    )
    
    print(f"  Spectral indices calculated")
    print(f"    NDVI range: {ndvi[lake_mask==1].min():.3f} to {ndvi[lake_mask==1].max():.3f}")
    print(f"    MNDWI range: {mndwi[lake_mask==1].min():.3f} to {mndwi[lake_mask==1].max():.3f}")
    print(f"    NDWI range: {ndwi[lake_mask==1].min():.3f} to {ndwi[lake_mask==1].max():.3f}")
    
    # Classify lake interior
    lake_category = classify_lake_interior(ndvi, mndwi, ndwi, baseline, lake_mask)
    
    # Statistics
    lake_pixels_data = lake_category[lake_mask == 1]
    unique, counts = np.unique(lake_pixels_data, return_counts=True)
    
    print(f"  Lake interior categories:")
    cat_stats = {}
    for cat_id, cnt in zip(unique, counts):
        area = cnt * pixel_area_ha
        pct = 100 * cnt / lake_pixels
        cat_stats[int(cat_id)] = {
            'name': LAKE_CATEGORIES[cat_id],
            'pixels': int(cnt),
            'area_ha': float(area),
            'percentage': float(pct)
        }
        print(f"    {cat_id}: {LAKE_CATEGORIES[cat_id]:20s} - {cnt:5,} px, {area:7.2f} ha ({pct:5.2f}%)")
    
    # Save lake analysis raster
    lake_path = output_dir / f'lake_interior_analysis_{year}.tif'
    with rasterio.open(lake_path, 'w',
                      driver='GTiff',
                      height=lake_category.shape[0],
                      width=lake_category.shape[1],
                      count=1,
                      dtype=lake_category.dtype,
                      crs=crs,
                      transform=transform,
                      compress='lzw') as dst:
        dst.write(lake_category, 1)
    
    print(f"  Saved: {lake_path.name}")
    
    lake_analysis[year] = {
        'category_raster': lake_category,
        'statistics': cat_stats,
        'indices': {'ndvi': ndvi, 'mndwi': mndwi, 'ndwi': ndwi}
    }

# ============================================================================
# PHASE D: ZONE STATISTICS AND CHANGE ANALYSIS
# ============================================================================

print("\n" + "="*80)
print("PHASE D: ZONE STATISTICS AND CHANGE ANALYSIS")
print("="*80)

# Zone 1: Lake interior statistics (from lake analysis above)
print("\n1. Zone 1 statistics saved above")

# Zone 2: Surrounding land statistics
print("\n2. Zone 2: Surrounding land statistics...")

zone2_stats = {}

for year, classification in [('2020', class_2020), ('2026', class_2026)]:
    print(f"  {year}:")
    
    masked = classification[surrounding_mask]
    unique, counts = np.unique(masked, return_counts=True)
    
    year_stats = {}
    for cls_id, cnt in zip(unique, counts):
        area = cnt * pixel_area_ha
        pct = 100 * cnt / surrounding_pixels if surrounding_pixels > 0 else 0
        year_stats[int(cls_id)] = {
            'name': CLASS_NAMES.get(cls_id, 'Unknown'),
            'pixels': int(cnt),
            'area_ha': float(area),
            'percentage': float(pct)
        }
        print(f"    {cls_id}: {CLASS_NAMES.get(cls_id, 'Unknown'):10s} - {cnt:7,} px, {area:7.2f} ha ({pct:5.2f}%)")
    
    zone2_stats[year] = year_stats

# Zone 3: Buffer change analysis
print(f"\n3. Zone 3: Buffer change analysis ({BUFFER_DISTANCE_M}m outside lake)...")

buffer_2020 = class_2020[buffer_outside_mask]
buffer_2026 = class_2026[buffer_outside_mask]

# Identify transitions to built-up
transitions = {}

for from_cls in range(6):
    to_buildup = (buffer_2020 == from_cls) & (buffer_2026 == 2)
    count = np.sum(to_buildup)
    area_ha = count * pixel_area_ha
    
    if count > 0:
        trans_name = f"{CLASS_NAMES[from_cls]}_to_BuiltUp"
        transitions[trans_name] = {
            'from_class': CLASS_NAMES[from_cls],
            'to_class': 'Built-up',
            'pixels': int(count),
            'area_ha': float(area_ha)
        }
        print(f"    {trans_name:25s}: {count:5,} px ({area_ha:6.2f} ha)")

total_to_buildup = np.sum((buffer_2020 != 2) & (buffer_2026 == 2))
total_area_to_buildup_ha = total_to_buildup * pixel_area_ha

print(f"  Total change to Built-up: {total_to_buildup} px ({total_area_to_buildup_ha:.2f} ha)")
print(f"  Note: Candidates requiring field verification, NOT confirmed encroachment")

# Create change polygons
print(f"\n4. Creating change polygons (min area: {MIN_CHANGE_AREA_HA} ha)...")

# Create 2D change mask
change_mask_2d = np.zeros(class_2020.shape, dtype=np.uint8)

# Map 1D buffer positions back to 2D
buffer_indices = np.where(buffer_outside_mask)
to_buildup_1d = (buffer_2020 != 2) & (buffer_2026 == 2)

change_positions = (buffer_indices[0][to_buildup_1d], buffer_indices[1][to_buildup_1d])
change_mask_2d[change_positions] = 1

# Vectorize
change_geoms = []
change_attrs = []

for geom, value in shapes(change_mask_2d.astype('uint8'), mask=change_mask_2d==1, transform=transform):
    if value == 1:
        shp = shape(geom)
        area_m2 = shp.area
        area_ha = area_m2 / 10000
        
        # Filter by minimum area
        if area_ha >= MIN_CHANGE_AREA_HA:
            # Get original class by sampling
            change_geoms.append(shp)
            change_attrs.append({
                'change_type': 'To_Built-up',
                'area_m2': area_m2,
                'area_ha': area_ha,
                'buffer_m': BUFFER_DISTANCE_M
            })

print(f"  Found {len(change_geoms)} change polygons >= {MIN_CHANGE_AREA_HA} ha")

if change_geoms:
    gdf_changes = gpd.GeoDataFrame(change_attrs, geometry=change_geoms, crs=crs)
    
    changes_path = output_dir / 'buffer_change_polygons.geojson'
    gdf_changes.to_file(changes_path, driver='GeoJSON')
    print(f"  Saved: {changes_path}")
else:
    print(f"  No change polygons meet minimum area threshold")
    gdf_changes = gpd.GeoDataFrame(geometry=[], crs=crs)
    changes_path = output_dir / 'buffer_change_polygons.geojson'
    gdf_changes.to_file(changes_path, driver='GeoJSON')

# Save statistics
print("\n5. Saving statistics...")

# Combined statistics JSON
stats_json = {
    'metadata': {
        'analysis_date': '2026-12-06',
        'boundary_source': f'OpenStreetMap relation {boundary_osm_id}',
        'boundary_area_ha': float(boundary_area_ha),
        'buffer_distance_m': float(BUFFER_DISTANCE_M),
        'min_change_area_ha': float(MIN_CHANGE_AREA_HA),
        'pixel_resolution_m': float(pixel_width),
        'pixel_area_ha': float(pixel_area_ha),
        'crs': str(crs),
        'dates': {
            '2020': '2020-04-13',
            '2026': '2026-11-23'
        },
        'limitations': [
            'Seasonal difference: April (dry) vs November (wet)',
            'OSM boundary is reference only, not legal cadastral',
            'Rule-based classification without ground truth validation',
            '30m resolution limits detail',
            'Aquatic vegetation detection is provisional'
        ]
    },
    'zone1_lake_interior': {
        '2020': {
            'total_pixels': int(lake_pixels),
            'total_area_ha': float(lake_area_classified_ha),
            'categories': lake_analysis['2020']['statistics']
        },
        '2026': {
            'total_pixels': int(lake_pixels),
            'total_area_ha': float(lake_area_classified_ha),
            'categories': lake_analysis['2026']['statistics']
        }
    },
    'zone2_surrounding_land': {
        '2020': {
            'total_pixels': int(surrounding_pixels),
            'total_area_ha': float(surrounding_area_ha),
            'classes': zone2_stats['2020']
        },
        '2026': {
            'total_pixels': int(surrounding_pixels),
            'total_area_ha': float(surrounding_area_ha),
            'classes': zone2_stats['2026']
        }
    },
    'zone3_buffer': {
        'distance_m': float(BUFFER_DISTANCE_M),
        'total_pixels': int(buffer_pixels),
        'total_area_ha': float(buffer_area_ha),
        'changes_to_buildup': {
            'total_pixels': int(total_to_buildup),
            'total_area_ha': float(total_area_to_buildup_ha),
            'transitions': transitions,
            'polygon_count': len(change_geoms),
            'note': 'Candidates requiring field verification'
        }
    }
}

stats_path = output_dir / 'three_zone_analysis.json'
with open(stats_path, 'w') as f:
    json.dump(stats_json, f, indent=2)

print(f"  Saved: {stats_path}")

# CSV outputs
# Lake interior CSV
lake_rows = []
for year in ['2020', '2026']:
    for cat_id, cat_data in lake_analysis[year]['statistics'].items():
        lake_rows.append({
            'Year': year,
            'Category_ID': cat_id,
            'Category': cat_data['name'],
            'Pixels': cat_data['pixels'],
            'Area_ha': cat_data['area_ha'],
            'Percentage': cat_data['percentage']
        })

df_lake = pd.DataFrame(lake_rows)
lake_csv_path = output_dir / 'zone1_lake_interior_stats.csv'
df_lake.to_csv(lake_csv_path, index=False, float_format='%.2f')
print(f"  Saved: {lake_csv_path}")

# Buffer changes CSV
if transitions:
    buffer_rows = []
    for trans_name, trans_data in transitions.items():
        buffer_rows.append({
            'Transition': trans_name,
            'From_Class': trans_data['from_class'],
            'To_Class': trans_data['to_class'],
            'Pixels': trans_data['pixels'],
            'Area_ha': trans_data['area_ha']
        })
    
    df_buffer = pd.DataFrame(buffer_rows)
    buffer_csv_path = output_dir / 'zone3_buffer_changes.csv'
    df_buffer.to_csv(buffer_csv_path, index=False, float_format='%.2f')
    print(f"  Saved: {buffer_csv_path}")

print("\n" + "="*80)
print("THREE-ZONE ANALYSIS COMPLETE")
print("="*80)
print(f"\nOutputs saved to: {output_dir}")
print(f"\nKey Results:")
print(f"  Zone 1 (Lake): {lake_area_classified_ha:.2f} ha")
print(f"  Zone 2 (Surrounding): {surrounding_area_ha:.2f} ha")
print(f"  Zone 3 (Buffer): {buffer_area_ha:.2f} ha at {BUFFER_DISTANCE_M}m")
print(f"  Buffer changes to Built-up: {total_area_to_buildup_ha:.2f} ha ({len(change_geoms)} polygons)")
print("="*80)
