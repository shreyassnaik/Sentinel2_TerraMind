"""Experimental water detection correction for eutrophic lakes like Bellandur."""
import sys
from pathlib import Path
import numpy as np
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.features import rasterize
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

print("="*80)
print("EXPERIMENTAL WATER DETECTION CORRECTION")
print("="*80)

def load_band(band_dir, band_name):
    """Load a single band."""
    files = list(band_dir.glob(f"*{band_name}*.tiff"))
    if not files:
        raise FileNotFoundError(f"Band {band_name} not found in {band_dir}")
    
    with rasterio.open(files[0]) as src:
        data = src.read(1)
        profile = src.profile.copy()
        print(f"      {band_name}: shape={data.shape}, CRS={src.crs}, transform={src.transform}")
        return data, profile
    
def run_experimental_classification(input_dir, output_tif, year_label):
    """Run experimental classification optimized for eutrophic water detection."""
    
    print(f"\n{year_label}: Loading bands from {input_dir}...")
    input_path = Path(input_dir)
    
    # Load bands
    blue, profile = load_band(input_path, 'B02')
    green, _ = load_band(input_path, 'B03')
    red, _ = load_band(input_path, 'B04')
    nir, _ = load_band(input_path, 'B8A')
    swir1, _ = load_band(input_path, 'B11')
    swir2, _ = load_band(input_path, 'B12')
    
    print(f"  Loaded bands: shape={blue.shape}, dtype={blue.dtype}")
    
    # Calculate indices
    print(f"  Calculating spectral indices...")
    eps = 1e-10
    
    ndvi = (nir - red) / (nir + red + eps)
    mndwi = (green - swir1) / (green + swir1 + eps)
    ndwi = (green - nir) / (green + nir + eps)
    ndbi = (swir1 - nir) / (swir1 + nir + eps)
    
    # NEW: Alternative water indices for turbid/eutrophic water
    # NIR/SWIR ratio: water has low NIR and SWIR, but ratio can help
    nir_swir_ratio = nir / (swir1 + eps)
    
    # Blue-NIR contrast: water typically has higher blue than NIR
    blue_nir_contrast = (blue - nir) / (blue + nir + eps)
    
    # EXPERIMENTAL APPROACH:
    # For eutrophic lakes with high algae/turbidity:
    # - Traditional MNDWI fails (negative values due to high SWIR)
    # - NDVI is high due to algal blooms (mimics vegetation)
    # - Use combination of:
    #   1. NIR/SWIR ratio < threshold (water has low both but different ratio)
    #   2. Low absolute reflectance in SWIR (not bare soil/built-up)
    #   3. NDVI range that includes aquatic vegetation
    
    prediction = np.zeros(blue.shape, dtype=np.uint8)
    
    print(f"  Applying experimental classification rules...")
    
    # Method 1: Traditional clear water (keep original logic)
    clear_water_mask = (mndwi > 0.3) & (ndvi < 0.2)
    
    # Method 2: Turbid/eutrophic water detection
    # - NIR/SWIR ratio in specific range (not bare soil, not dense veg)
    # - SWIR not too high (excludes built-up/soil)
    # - Blue reflectance present (water signature)
    turbid_water_mask = (
        (nir_swir_ratio < 1.0) &  # NIR lower or similar to SWIR
        (swir1 < 0.4) &            # Not bare soil or built-up
        (blue > 0.02) &            # Some blue reflectance
        (blue > red * 0.7) &       # Blue comparable to or higher than red
        ~clear_water_mask
    )
    
    # Method 3: Aquatic vegetation (algae blooms, floating vegetation)
    # - Moderate to high NDVI but with water spectral signature
    # - Low SWIR relative to NIR (not terrestrial)
    aquatic_veg_mask = (
        (ndvi > 0.2) & (ndvi < 0.7) &  # Vegetated but not dense forest
        (nir_swir_ratio < 0.9) &        # Different from land vegetation
        (swir1 < 0.35) &                # Not terrestrial
        (blue > 0.02) &                 # Water body signature
        ~clear_water_mask & ~turbid_water_mask
    )
    
    # Combine all water types
    water_mask = clear_water_mask | turbid_water_mask | aquatic_veg_mask
    prediction[water_mask] = 0  # Water class
    
    # Wetlands: transitional water signature
    wetland_mask = (
        (mndwi > 0.1) & (mndwi <= 0.3) & 
        (ndvi > 0.1) & (ndvi < 0.4) & 
        ~water_mask
    )
    prediction[wetland_mask] = 1  # Wetland class
    
    # Built-up
    built_mask = (
        (ndbi > 0.0) & (ndvi < 0.2) & 
        (swir1 > 0.1) & 
        ~water_mask & ~wetland_mask
    )
    prediction[built_mask] = 2  # Built-up class
    
    # Forest: high NDVI, typical terrestrial vegetation signature
    forest_mask = (
        (ndvi > 0.4) & 
        (nir_swir_ratio > 1.0) &  # Terrestrial vegetation signature
        ~water_mask & ~wetland_mask
    )
    prediction[forest_mask] = 3  # Forest class
    
    # Cropland
    crop_mask = (
        (ndvi > 0.2) & (ndvi <= 0.4) & 
        ~water_mask & ~wetland_mask & ~built_mask & ~forest_mask
    )
    prediction[crop_mask] = 4  # Cropland class
    
    # Barren (remaining)
    # Class 5 is default (already 0, will be set to 5 for unclassified)
    unclassified = (prediction == 0) & ~water_mask
    prediction[unclassified] = 5  # Barren class
    
    # Print statistics
    unique, counts = np.unique(prediction, return_counts=True)
    total_pixels = prediction.size
    class_names = {0: 'Water', 1: 'Wetland', 2: 'Built-up', 3: 'Forest', 4: 'Cropland', 5: 'Barren'}
    
    print(f"\n  Classification statistics:")
    for class_id, count in zip(unique, counts):
        pct = (count / total_pixels) * 100
        print(f"    {class_names.get(class_id, 'Unknown')}: {count} pixels ({pct:.1f}%)")
    
    # Save classification IN ORIGINAL CRS - no reprojection
    print(f"  Saving classification to {output_tif}...")
    output_path = Path(output_tif)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    out_profile = profile.copy()
    out_profile.update({
        'dtype': 'uint8',
        'count': 1,
        'compress': 'lzw'
    })
    
    with rasterio.open(output_path, 'w', **out_profile) as dst:
        dst.write(prediction, 1)
    
    print(f"  Saved: {output_path}")
    
    return output_path, prediction, out_profile

# Run for both years
print("\n" + "="*80)
print("RUNNING EXPERIMENTAL CLASSIFICATION")
print("="*80)

exp_2020_tif, pred_2020, profile_2020 = run_experimental_classification(
    'data/raw/sentinel2/2020',
    'outputs/experimental/water_corrected_2020.tif',
    '2020'
)

exp_2026_tif, pred_2026, profile_2026 = run_experimental_classification(
    'data/raw/sentinel2/2026',
    'outputs/experimental/water_corrected_2026.tif',
    '2026'
)

# Calculate area within Bellandur boundary
print("\n" + "="*80)
print("CALCULATING AREAS WITHIN BELLANDUR BOUNDARY")
print("="*80)

boundary_path = Path("data/boundaries/bellandur_lake.geojson")
gdf = gpd.read_file(boundary_path)
gdf_utm = gdf.to_crs('EPSG:32643')

# Load original classifications (UTM)
orig_2020_path = Path('outputs/land_cover_2020_improved.tif')
orig_2026_path = Path('outputs/land_cover_2026_improved.tif')

with rasterio.open(orig_2020_path) as src:
    orig_2020 = src.read(1)
    orig_2020_profile = src.profile
    orig_transform = src.transform
    orig_crs = src.crs

with rasterio.open(orig_2026_path) as src:
    orig_2026 = src.read(1)
    orig_2026_profile = src.profile

# Reproject experimental to match original UTM
print("\n  Reprojecting experimental classifications to UTM...")
exp_2020_reproj = np.zeros_like(orig_2020, dtype=np.uint8)
exp_2026_reproj = np.zeros_like(orig_2026, dtype=np.uint8)

reproject(
    source=pred_2020,
    destination=exp_2020_reproj,
    src_transform=profile_2020['transform'],
    src_crs=profile_2020['crs'],
    dst_transform=orig_transform,
    dst_crs=orig_crs,
    resampling=Resampling.nearest
)

reproject(
    source=pred_2026,
    destination=exp_2026_reproj,
    src_transform=profile_2026['transform'],
    src_crs=profile_2026['crs'],
    dst_transform=orig_transform,
    dst_crs=orig_crs,
    resampling=Resampling.nearest
)

pixel_area_m2 = 30 * 30  # 30m resolution
pixel_area_ha = pixel_area_m2 / 10000

class_names = {0: 'Water', 1: 'Wetland', 2: 'Built-up', 3: 'Forest', 4: 'Cropland', 5: 'Barren'}

results = []

for year, orig_data, exp_data, profile in [
    ('2020', orig_2020, exp_2020_reproj, orig_2020_profile),
    ('2026', orig_2026, exp_2026_reproj, orig_2026_profile)
]:
    print(f"\n{year}:")
    
    # Create mask for lake boundary
    geom = [gdf_utm.geometry.iloc[0]]
    mask = rasterize(
        [(g, 1) for g in geom],
        out_shape=orig_data.shape,
        transform=profile['transform'],
        fill=0,
        dtype='uint8'
    )
    
    for class_id, class_name in class_names.items():
        # Original method
        orig_pixels = np.sum((orig_data == class_id) & (mask == 1))
        orig_area = orig_pixels * pixel_area_ha
        
        # Experimental method
        exp_pixels = np.sum((exp_data == class_id) & (mask == 1))
        exp_area = exp_pixels * pixel_area_ha
        
        results.append({
            'Year': year,
            'Class': class_name,
            'Original_Pixels': orig_pixels,
            'Original_Area_ha': orig_area,
            'Experimental_Pixels': exp_pixels,
            'Experimental_Area_ha': exp_area,
            'Difference_ha': exp_area - orig_area
        })
        
        print(f"  {class_name}:")
        print(f"    Original: {orig_area:.2f} ha")
        print(f"    Experimental: {exp_area:.2f} ha")
        print(f"    Difference: {exp_area - orig_area:+.2f} ha")

# Save comparison CSV
df = pd.DataFrame(results)
csv_path = Path('outputs/experimental/area_comparison.csv')
df.to_csv(csv_path, index=False, float_format='%.2f')
print(f"\nSaved: {csv_path}")

# Generate comparison visualization
print("\n" + "="*80)
print("GENERATING COMPARISON VISUALIZATION")
print("="*80)

# Load RGB for 2026
rgb_path = Path("data/raw/sentinel2/2026/2026-11-23-00_00_2026-11-23-23_59_Sentinel-2_L2A_True_color.tiff")
with rasterio.open(rgb_path) as src:
    rgb = src.read([1, 2, 3])
    rgb = np.transpose(rgb, (1, 2, 0))
    rgb_enhanced = np.clip(rgb * 3, 0, 1)
    rgb_extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]

# Color maps
colors = ['#0000FF', '#00FFFF', '#FF0000', '#228B22', '#FFFF00', '#D2691E']
cmap = plt.matplotlib.colors.ListedColormap(colors)

fig, axes = plt.subplots(2, 2, figsize=(16, 14))

# Original imagery
ax = axes[0, 0]
ax.imshow(rgb_enhanced, extent=rgb_extent)
gdf.boundary.plot(ax=ax, color='red', linewidth=2)
ax.set_title('2026 Satellite Image + Boundary', fontsize=12, fontweight='bold')
ax.set_xlabel('Longitude')
ax.set_ylabel('Latitude')

# Original classification
ax = axes[0, 1]
extent = [orig_2020_profile['transform'].c, 
          orig_2020_profile['transform'].c + orig_2020_profile['width'] * orig_2020_profile['transform'].a,
          orig_2020_profile['transform'].f + orig_2020_profile['height'] * orig_2020_profile['transform'].e,
          orig_2020_profile['transform'].f]
im = ax.imshow(orig_2026, cmap=cmap, vmin=0, vmax=5, extent=extent)
gdf_utm.boundary.plot(ax=ax, color='red', linewidth=2)
ax.set_title('Original Classification (2026)', fontsize=12, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')

# Experimental classification
ax = axes[1, 0]
im = ax.imshow(exp_2026_reproj, cmap=cmap, vmin=0, vmax=5, extent=extent)
gdf_utm.boundary.plot(ax=ax, color='red', linewidth=2)
ax.set_title('Experimental Classification (2026)', fontsize=12, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')

# Area comparison chart
ax = axes[1, 1]
df_2026 = df[df['Year'] == '2026']
x = np.arange(len(df_2026))
width = 0.35

ax.bar(x - width/2, df_2026['Original_Area_ha'], width, label='Original', alpha=0.8)
ax.bar(x + width/2, df_2026['Experimental_Area_ha'], width, label='Experimental', alpha=0.8)
ax.set_xlabel('Land Cover Class')
ax.set_ylabel('Area (hectares)')
ax.set_title('Area Comparison Within Lake Boundary (2026)', fontsize=12, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(df_2026['Class'], rotation=45, ha='right')
ax.legend()
ax.grid(True, alpha=0.3, axis='y')

# Add colorbar
cbar = plt.colorbar(im, ax=axes.ravel().tolist(), orientation='horizontal', 
                    pad=0.05, aspect=40, fraction=0.05)
cbar.set_ticks([0, 1, 2, 3, 4, 5])
cbar.set_ticklabels(['Water', 'Wetland', 'Built-up', 'Forest', 'Cropland', 'Barren'])

plt.tight_layout()
fig_path = Path('outputs/experimental/comparison.png')
plt.savefig(fig_path, dpi=150, bbox_inches='tight')
print(f"Saved: {fig_path}")

# Write method notes
print("\n" + "="*80)
print("WRITING METHOD NOTES")
print("="*80)

notes = """EXPERIMENTAL WATER DETECTION METHOD FOR BELLANDUR LAKE

## Problem Identified

Pixel sampling revealed that the lake area has NEGATIVE MNDWI values (-0.52 to -0.20), 
indicating SWIR1 reflectance is higher than Green reflectance. This is characteristic of:
- Eutrophic water with high algae/phytoplankton concentration
- High turbidity from suspended sediments
- Floating aquatic vegetation

Traditional water indices (MNDWI > 0.3) fail completely for such water bodies.

## Experimental Approach

Three water detection methods applied:

1. **Clear Water** (original method preserved):
   - MNDWI > 0.3 AND NDVI < 0.2
   - For any remaining clear water areas

2. **Turbid/Eutrophic Water** (new):
   - NIR/SWIR1 ratio < 1.0 (water has low both, different from soil)
   - SWIR1 < 0.4 (excludes bare soil and built-up)
   - Blue reflectance > 0.02 AND Blue > 0.7 * Red (water signature)
   - Excludes areas already classified as clear water

3. **Aquatic Vegetation** (new):
   - NDVI between 0.2 and 0.7 (vegetated but not dense terrestrial forest)
   - NIR/SWIR1 ratio < 0.9 (different spectral signature from land vegetation)
   - SWIR1 < 0.35 (not terrestrial)
   - Blue reflectance > 0.02 (water body signature)
   - Excludes clear water and turbid water

## Limitations

1. **No independent validation data**: This classification is based on spectral analysis
   and visual inspection, not ground truth or high-resolution reference imagery.

2. **Approximate boundary**: The lake boundary used is an approximate ellipse, not an
   official cadastral or survey boundary.

3. **Mixed pixels**: At 30m resolution, shoreline pixels contain mixtures of water,
   vegetation, and land, complicating pure class assignment.

4. **Seasonal variation**: 2020 image from April, 2026 from November. Algae blooms,
   water levels, and aquatic vegetation vary seasonally.

5. **Threshold sensitivity**: Experimental thresholds were derived from limited pixel
   sampling and may require adjustment with more comprehensive validation.

## Recommendations

1. Obtain authoritative lake boundary from Karnataka Lake Conservation Authority or
   Survey of India cadastral records.

2. Acquire ground truth data or high-resolution imagery (Worldview, Pleiades) for
   validation.

3. Test classification on additional dates to assess seasonal robustness.

4. Consider supervised classification or machine learning trained on Karnataka lakes
   rather than rule-based methods.

5. For operational monitoring, combine satellite classification with field observations
   and water quality sampling.

## Technical Notes

- Input: Sentinel-2 L2A surface reflectance, bands B02, B03, B04, B8A, B11, B12
- Output resolution: 30m, EPSG:32643 (WGS 84 / UTM Zone 43N)
- Classes: 0=Water, 1=Wetland, 2=Built-up, 3=Forest, 4=Cropland, 5=Barren
- Processing date: 2026-12-03

Generated by experimental_water_correction.py
"""

notes_path = Path('outputs/experimental/method_notes.txt')
with open(notes_path, 'w') as f:
    f.write(notes)

print(f"Saved: {notes_path}")

print("\n" + "="*80)
print("EXPERIMENTAL CORRECTION COMPLETE")
print("="*80)
print("\nOutputs:")
print(f"  - {exp_2020_tif}")
print(f"  - {exp_2026_tif}")
print(f"  - {csv_path}")
print(f"  - {fig_path}")
print(f"  - {notes_path}")
print("\nReview outputs/experimental/comparison.png to assess plausibility.")
