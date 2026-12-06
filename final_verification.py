"""Final verification of TerraMind Bellandur Lake monitoring MVP."""
import sys
from pathlib import Path
import json
import numpy as np
import rasterio
from shapely.geometry import shape
import geopandas as gpd

# Force UTF-8 output
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

print("="*80)
print("TERRAMIND BELLANDUR LAKE MONITORING - FINAL VERIFICATION")
print("="*80)

results = {}

# CHECK 2: Verify three-zone outputs exist and can be opened
print("\n[CHECK 2] Three-zone outputs verification...")
print("-"*80)

required_outputs = {
    'zone_masks': [
        'outputs/bellandur_monitoring/zone1_lake_interior_mask.tif',
        'outputs/bellandur_monitoring/zone2_surrounding_mask.tif',
        'outputs/bellandur_monitoring/zone3_buffer_outside_mask.tif'
    ],
    'lake_analysis': [
        'outputs/bellandur_monitoring/lake_interior_analysis_2020.tif',
        'outputs/bellandur_monitoring/lake_interior_analysis_2026.tif'
    ],
    'statistics': [
        'outputs/bellandur_monitoring/three_zone_analysis.json',
        'outputs/bellandur_monitoring/zone1_lake_interior_stats.csv',
        'outputs/bellandur_monitoring/zone3_buffer_changes.csv'
    ],
    'geometries': [
        'outputs/bellandur_monitoring/buffer_change_polygons.geojson',
        'outputs/bellandur_monitoring/bellandur_boundary_osm_19751547.geojson'
    ],
    'visualizations': [
        'outputs/bellandur_monitoring/three_zone_overview.png',
        'outputs/bellandur_monitoring/buffer_zone_changes.png',
        'outputs/bellandur_monitoring/lake_interior_diagnostic.png'
    ]
}

check2_pass = True
for category, files in required_outputs.items():
    print(f"\n  {category}:")
    for filepath in files:
        p = Path(filepath)
        exists = p.exists()
        if exists:
            size_kb = p.stat().st_size / 1024
            print(f"    [OK] {p.name} ({size_kb:.1f} KB)")
            
            # Try to open raster/vector files
            try:
                if filepath.endswith('.tif'):
                    with rasterio.open(filepath) as src:
                        _ = src.read(1)
                elif filepath.endswith('.geojson'):
                    gdf = gpd.read_file(filepath)
                    print(f"      Features: {len(gdf)}, CRS: {gdf.crs}")
                elif filepath.endswith('.json'):
                    with open(filepath) as f:
                        _ = json.load(f)
            except Exception as e:
                print(f"      [ERROR] opening: {e}")
                check2_pass = False
        else:
            print(f"    [MISSING] {p.name}")
            check2_pass = False

results['check2_outputs_exist'] = 'PASS' if check2_pass else 'FAIL'

# CHECK 3: CRS, dimensions, transform compatibility
print("\n[CHECK 3] Spatial compatibility verification...")
print("-"*80)

check3_pass = True
spatial_info = {}

# Load baseline classifications
with rasterio.open('outputs/land_cover_2020_improved.tif') as src:
    spatial_info['baseline_2020'] = {
        'shape': src.shape,
        'crs': src.crs,
        'transform': src.transform,
        'bounds': src.bounds
    }

with rasterio.open('outputs/land_cover_2026_improved.tif') as src:
    spatial_info['baseline_2026'] = {
        'shape': src.shape,
        'crs': src.crs,
        'transform': src.transform,
        'bounds': src.bounds
    }

# Load zone masks
with rasterio.open('outputs/bellandur_monitoring/zone1_lake_interior_mask.tif') as src:
    spatial_info['zone_masks'] = {
        'shape': src.shape,
        'crs': src.crs,
        'transform': src.transform,
        'bounds': src.bounds
    }

# Load lake analysis
with rasterio.open('outputs/bellandur_monitoring/lake_interior_analysis_2020.tif') as src:
    spatial_info['lake_analysis'] = {
        'shape': src.shape,
        'crs': src.crs,
        'transform': src.transform,
        'bounds': src.bounds
    }

# Load boundary
boundary_gdf = gpd.read_file('outputs/bellandur_monitoring/bellandur_boundary_osm_19751547.geojson')
spatial_info['boundary'] = {
    'crs': boundary_gdf.crs,
    'bounds': boundary_gdf.total_bounds
}

print(f"  Baseline classifications:")
print(f"    2020: {spatial_info['baseline_2020']['shape']}, {spatial_info['baseline_2020']['crs']}")
print(f"    2026: {spatial_info['baseline_2026']['shape']}, {spatial_info['baseline_2026']['crs']}")

print(f"  Zone masks: {spatial_info['zone_masks']['shape']}, {spatial_info['zone_masks']['crs']}")
print(f"  Lake analysis: {spatial_info['lake_analysis']['shape']}, {spatial_info['lake_analysis']['crs']}")
print(f"  Boundary: {spatial_info['boundary']['crs']}")

# Check compatibility
if (spatial_info['baseline_2020']['shape'] == spatial_info['baseline_2026']['shape'] and
    spatial_info['baseline_2020']['crs'] == spatial_info['baseline_2026']['crs'] and
    spatial_info['baseline_2020']['transform'] == spatial_info['baseline_2026']['transform']):
    print(f"\n  [OK] Baseline classifications are spatially compatible")
else:
    print(f"\n  [FAIL] Baseline classifications have different grids")
    check3_pass = False

if (spatial_info['zone_masks']['shape'] == spatial_info['baseline_2020']['shape'] and
    spatial_info['zone_masks']['crs'] == spatial_info['baseline_2020']['crs'] and
    spatial_info['zone_masks']['transform'] == spatial_info['baseline_2020']['transform']):
    print(f"  [OK] Zone masks match baseline classification grid")
else:
    print(f"  [FAIL] Zone masks have different grid from baseline")
    check3_pass = False

if spatial_info['lake_analysis']['shape'] == spatial_info['zone_masks']['shape']:
    print(f"  [OK] Lake analysis matches zone mask grid")
else:
    print(f"  [FAIL] Lake analysis has different grid")
    check3_pass = False

# Check boundary CRS compatibility (should be WGS84 or convertible)
if spatial_info['boundary']['crs'] is not None:
    print(f"  [OK] Boundary has valid CRS: {spatial_info['boundary']['crs']}")
else:
    print(f"  [FAIL] Boundary missing CRS")
    check3_pass = False

results['check3_spatial_compatibility'] = 'PASS' if check3_pass else 'FAIL'

# CHECK 4: Recalculate 3.06 ha buffer transitions
print("\n[CHECK 4] Buffer transition recalculation...")
print("-"*80)

# Load classifications and buffer mask
with rasterio.open('outputs/land_cover_2020_improved.tif') as src:
    class_2020 = src.read(1)
    transform = src.transform

with rasterio.open('outputs/land_cover_2026_improved.tif') as src:
    class_2026 = src.read(1)

with rasterio.open('outputs/bellandur_monitoring/zone3_buffer_outside_mask.tif') as src:
    buffer_mask = src.read(1)

# Calculate pixel area
pixel_area_ha = abs(transform.a * transform.e) / 10000

# Get buffer pixels
in_buffer = buffer_mask == 1
buffer_2020 = class_2020[in_buffer]
buffer_2026 = class_2026[in_buffer]

# Count transitions to built-up (class 2)
transitions_to_builtup = np.sum((buffer_2020 != 2) & (buffer_2026 == 2))
area_to_builtup_ha = transitions_to_builtup * pixel_area_ha

print(f"  Buffer zone pixels: {np.sum(in_buffer):,}")
print(f"  Transitions to Built-up: {transitions_to_builtup} pixels")
print(f"  Calculated area: {area_to_builtup_ha:.2f} ha")

# Load reported result from JSON
with open('outputs/bellandur_monitoring/three_zone_analysis.json') as f:
    stats = json.load(f)

reported_area = stats['zone3_buffer']['changes_to_buildup']['total_area_ha']
print(f"  Reported area (JSON): {reported_area:.2f} ha")

area_match = abs(area_to_builtup_ha - reported_area) < 0.01
if area_match:
    print(f"  [OK] Recalculated area matches reported: {area_to_builtup_ha:.2f} ha")
else:
    print(f"  [FAIL] Area mismatch: calculated {area_to_builtup_ha:.2f} vs reported {reported_area:.2f}")

# Check GeoJSON polygon areas
gdf = gpd.read_file('outputs/bellandur_monitoring/buffer_change_polygons.geojson')
gdf_utm = gdf.to_crs('EPSG:32643')
polygon_area_ha = gdf_utm.geometry.area.sum() / 10000
print(f"  GeoJSON polygon area: {polygon_area_ha:.2f} ha")
print(f"  Polygon count: {len(gdf)}")

# Allow for rasterization effects (polygons typically slightly larger)
polygon_match = abs(polygon_area_ha - area_to_builtup_ha) / area_to_builtup_ha < 0.15
if polygon_match:
    print(f"  [OK] Polygon area agrees with pixel area (within 15%)")
else:
    print(f"  [WARN] Polygon area difference: {100*abs(polygon_area_ha - area_to_builtup_ha)/area_to_builtup_ha:.1f}%")

check4_pass = area_match and polygon_match
results['check4_buffer_calculation'] = 'PASS' if check4_pass else 'FAIL'

# CHECK 5: Inspect classify_lake_interior for baseline dependency
print("\n[CHECK 5] Lake classification independence check...")
print("-"*80)

# Load the function source
with open('three_zone_monitoring.py', 'r') as f:
    source = f.read()

# Check if baseline_class is used in classification logic
if 'baseline_class == 0' in source and 'is_veg_water' in source:
    print(f"  [DEFECT] classify_lake_interior() uses 'baseline_class == 0' condition")
    print(f"     This makes lake vegetation category dependent on baseline water class")
    print(f"     The classification is NOT independent spectral detection")
    print(f"\n  RECOMMENDATION:")
    print(f"     - Use label: 'Water with Elevated NDVI (candidate vegetation-associated)'")
    print(f"     - OR: Implement separate spectral-only diagnostic with MNDWI + NDVI thresholds")
    print(f"     - Do NOT claim independent algae or aquatic vegetation detection")
    check5_pass = False
elif 'baseline_class' in source and 'classify_lake_interior' in source:
    print(f"  [WARN] baseline_class parameter present in classify_lake_interior()")
    print(f"     Review if it's actually used in classification logic")
    
    # Check actual usage in lake analysis
    with rasterio.open('outputs/bellandur_monitoring/lake_interior_analysis_2020.tif') as src:
        lake_2020 = src.read(1)
    
    with rasterio.open('outputs/bellandur_monitoring/zone1_lake_interior_mask.tif') as src:
        lake_mask = src.read(1)
    
    with rasterio.open('outputs/land_cover_2020_improved.tif') as src:
        baseline_2020 = src.read(1)
    
    # Check for 100% overlap between category 2 and baseline water
    lake_pixels = lake_2020[lake_mask == 1]
    baseline_pixels = baseline_2020[lake_mask == 1]
    
    cat2_mask = lake_pixels == 2
    cat2_count = np.sum(cat2_mask)
    
    if cat2_count > 0:
        cat2_baseline = baseline_pixels[cat2_mask]
        water_overlap = np.sum(cat2_baseline == 0)
        overlap_pct = 100 * water_overlap / cat2_count
        
        print(f"     Category 2 pixels: {cat2_count}")
        print(f"     Overlap with baseline Water: {water_overlap} ({overlap_pct:.1f}%)")
        
        if overlap_pct > 95:
            print(f"  [CONFIRMED] {overlap_pct:.1f}% overlap - classification depends on baseline")
            check5_pass = False
        else:
            print(f"  [OK] Independence confirmed: overlap < 95%")
            check5_pass = True
    else:
        print(f"  [OK] No category 2 pixels to check")
        check5_pass = True
else:
    print(f"  [OK] No baseline_class dependency detected in classify_lake_interior()")
    check5_pass = True

results['check5_classification_independence'] = 'FAIL' if not check5_pass else 'PASS'

# SUMMARY
print("\n" + "="*80)
print("VERIFICATION SUMMARY")
print("="*80)

for check, result in results.items():
    print(f"  {check}: {result}")

print("\n" + "="*80)
