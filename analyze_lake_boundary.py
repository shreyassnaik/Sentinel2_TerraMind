"""Analyze classification results within Bellandur Lake boundary."""
import sys
from pathlib import Path
import json
import numpy as np
import matplotlib.pyplot as plt
import rasterio
from rasterio.mask import mask
from rasterio.features import rasterize
import geopandas as gpd

print("="*80)
print("BELLANDUR LAKE BOUNDARY ANALYSIS")
print("="*80)

# Class definitions
CLASS_NAMES = ['forest', 'cropland', 'built_up', 'water', 'wetland', 'other']
CLASS_COLORS = {
    0: '#228B22',  # forest
    1: '#FFD700',  # cropland
    2: '#DC143C',  # built_up
    3: '#1E90FF',  # water
    4: '#00CED1',  # wetland
    5: '#808080'   # other
}

# Load boundary
print("\n1. Loading Bellandur Lake boundary...")
boundary_path = Path("data/boundaries/bellandur_lake.geojson")
gdf_boundary = gpd.read_file(boundary_path)

props = gdf_boundary.iloc[0]
print(f"   Name: {props['name']}")
print(f"   Area: {props['area_hectares']:.2f} hectares")
print(f"   Source: {props['source']}")

# Load classifications
print("\n2. Loading classifications...")
class_2020_path = Path("outputs/land_cover_2020_improved.tif")
class_2026_path = Path("outputs/land_cover_2026_improved.tif")

# Calculate stats within boundary for 2020
print("\n3. Analyzing 2020 classification within lake boundary...")
with rasterio.open(class_2020_path) as src:
    # Reproject boundary to match raster CRS
    gdf_boundary_proj = gdf_boundary.to_crs(src.crs)
    
    # Mask raster to boundary
    out_image, out_transform = mask(src, gdf_boundary_proj.geometry, crop=True)
    data_2020_masked = out_image[0]
    
    # Calculate stats
    valid_mask = data_2020_masked != src.nodata if src.nodata else np.ones_like(data_2020_masked, dtype=bool)
    
    pixel_area_m2 = 30 * 30
    pixel_area_ha = pixel_area_m2 / 10000
    
    print(f"   Pixels within boundary: {valid_mask.sum():,}")
    
    stats_2020 = {}
    for i, name in enumerate(CLASS_NAMES):
        class_mask = (data_2020_masked == i) & valid_mask
        pixel_count = class_mask.sum()
        area_ha = pixel_count * pixel_area_ha
        percentage = 100 * pixel_count / valid_mask.sum() if valid_mask.sum() > 0 else 0
        
        stats_2020[name] = {
            'pixels': int(pixel_count),
            'area_ha': area_ha,
            'percentage': percentage
        }
        
        if pixel_count > 0:
            print(f"   {name:12s}: {area_ha:7.2f} ha ({percentage:5.2f}%)")

# Calculate stats for 2026
print("\n4. Analyzing 2026 classification within lake boundary...")
with rasterio.open(class_2026_path) as src:
    gdf_boundary_proj = gdf_boundary.to_crs(src.crs)
    out_image, out_transform = mask(src, gdf_boundary_proj.geometry, crop=True)
    data_2026_masked = out_image[0]
    
    valid_mask = data_2026_masked != src.nodata if src.nodata else np.ones_like(data_2026_masked, dtype=bool)
    
    print(f"   Pixels within boundary: {valid_mask.sum():,}")
    
    stats_2026 = {}
    for i, name in enumerate(CLASS_NAMES):
        class_mask = (data_2026_masked == i) & valid_mask
        pixel_count = class_mask.sum()
        area_ha = pixel_count * pixel_area_ha
        percentage = 100 * pixel_count / valid_mask.sum() if valid_mask.sum() > 0 else 0
        
        stats_2026[name] = {
            'pixels': int(pixel_count),
            'area_ha': area_ha,
            'percentage': percentage
        }
        
        if pixel_count > 0:
            print(f"   {name:12s}: {area_ha:7.2f} ha ({percentage:5.2f}%)")

# Create diagnostic image
print("\n5. Creating diagnostic visualization...")

fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 14))

# Load original 2026 RGB
rgb_path = Path("data/raw/sentinel2/2026/2026-11-23-00_00_2026-11-23-23_59_Sentinel-2_L2A_True_color.tiff")
with rasterio.open(rgb_path) as src:
    rgb = src.read([1, 2, 3])
    rgb = np.transpose(rgb, (1, 2, 0))
    # Enhance contrast
    rgb = np.clip(rgb * 3, 0, 1)
    
    ax1.imshow(rgb, extent=[src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top])
    
    # Overlay boundary
    gdf_boundary_rgb = gdf_boundary.to_crs(src.crs)
    gdf_boundary_rgb.boundary.plot(ax=ax1, color='red', linewidth=2)
    
    ax1.set_title('2026 Satellite Image + Lake Boundary', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Longitude')
    ax1.set_ylabel('Latitude')

# 2026 classification
with rasterio.open(class_2026_path) as src:
    data_2026 = src.read(1)
    rgb_2026 = np.zeros((*data_2026.shape, 3), dtype=np.uint8)
    for class_id, color in CLASS_COLORS.items():
        mask_c = data_2026 == class_id
        rgb_2026[mask_c] = [int(color[i:i+2], 16) for i in (1, 3, 5)]
    
    ax2.imshow(rgb_2026, extent=[src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top])
    
    gdf_boundary_class = gdf_boundary.to_crs(src.crs)
    gdf_boundary_class.boundary.plot(ax=ax2, color='yellow', linewidth=2)
    
    ax2.set_title('2026 Classification + Lake Boundary', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Longitude')
    ax2.set_ylabel('Latitude')

# 2020 classification
with rasterio.open(class_2020_path) as src:
    data_2020 = src.read(1)
    rgb_2020 = np.zeros((*data_2020.shape, 3), dtype=np.uint8)
    for class_id, color in CLASS_COLORS.items():
        mask_c = data_2020 == class_id
        rgb_2020[mask_c] = [int(color[i:i+2], 16) for i in (1, 3, 5)]
    
    ax3.imshow(rgb_2020, extent=[src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top])
    
    gdf_boundary_class.boundary.plot(ax=ax3, color='yellow', linewidth=2)
    
    ax3.set_title('2020 Classification + Lake Boundary', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Longitude')
    ax3.set_ylabel('Latitude')

# Bar chart comparison
ax4.set_title('Class Areas Within Lake Boundary', fontsize=12, fontweight='bold')

x = np.arange(len(CLASS_NAMES))
width = 0.35

areas_2020 = [stats_2020[name]['area_ha'] for name in CLASS_NAMES]
areas_2026 = [stats_2026[name]['area_ha'] for name in CLASS_NAMES]

bars1 = ax4.bar(x - width/2, areas_2020, width, label='2020 (April)', alpha=0.8)
bars2 = ax4.bar(x + width/2, areas_2026, width, label='2026 (November)', alpha=0.8)

for i, (bar1, bar2) in enumerate(zip(bars1, bars2)):
    bar1.set_color(CLASS_COLORS[i])
    bar2.set_color(CLASS_COLORS[i])
    bar2.set_alpha(0.6)

ax4.set_ylabel('Area (hectares)', fontweight='bold')
ax4.set_xticks(x)
ax4.set_xticklabels(CLASS_NAMES, rotation=45, ha='right')
ax4.legend()
ax4.grid(axis='y', alpha=0.3)

plt.tight_layout()

output_path = Path("outputs/bellandur_lake_diagnostic.png")
plt.savefig(output_path, dpi=150, bbox_inches='tight')
print(f"   Saved: {output_path}")

# Save statistics
stats_output = {
    'boundary': {
        'name': props['name'],
        'source': props['source'],
        'area_hectares': props['area_hectares'],
        'note': props['note']
    },
    '2020': stats_2020,
    '2026': stats_2026,
    'changes': {}
}

for name in CLASS_NAMES:
    change_ha = stats_2026[name]['area_ha'] - stats_2020[name]['area_ha']
    change_pct = stats_2026[name]['percentage'] - stats_2020[name]['percentage']
    stats_output['changes'][name] = {
        'area_change_ha': change_ha,
        'percentage_change': change_pct
    }

stats_path = Path("outputs/bellandur_lake_stats.json")
with open(stats_path, 'w') as f:
    json.dump(stats_output, f, indent=2)

print(f"   Saved: {stats_path}")

# Print summary
print("\n" + "="*80)
print("ANALYSIS COMPLETE")
print("="*80)
print(f"\nBellandur Lake Boundary: {props['area_hectares']:.2f} hectares")
print(f"\nKey Findings (within lake boundary):")
print(f"\nWATER + WETLAND (actual lake water):")
print(f"  2020: {stats_2020['water']['area_ha'] + stats_2020['wetland']['area_ha']:.2f} ha")
print(f"  2026: {stats_2026['water']['area_ha'] + stats_2026['wetland']['area_ha']:.2f} ha")
print(f"\nFOREST (likely algae/aquatic vegetation):")
print(f"  2020: {stats_2020['forest']['area_ha']:.2f} ha ({stats_2020['forest']['percentage']:.1f}%)")
print(f"  2026: {stats_2026['forest']['area_ha']:.2f} ha ({stats_2026['forest']['percentage']:.1f}%)")
print(f"\n⚠ NOTE: High 'forest' classification within lake boundary suggests")
print(f"   algae blooms or aquatic vegetation being misclassified.")
