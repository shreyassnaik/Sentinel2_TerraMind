"""Validate OSM boundary against 2020 imagery."""
import sys
from pathlib import Path
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt

print("="*80)
print("VALIDATING OSM BOUNDARY AGAINST 2020 IMAGERY")
print("="*80)

# Load OSM boundary
osm_candidate = gpd.read_file("data/boundaries/bellandur_lake_osm_candidate.geojson")
approximate = gpd.read_file("data/boundaries/bellandur_lake_approximate_backup.geojson")

# Load 2020 RGB imagery
print("\n1. Loading 2020 satellite imagery...")
rgb_path = Path("data/raw/sentinel2/2020/2020-04-13-00_00_2020-04-13-23_59_Sentinel-2_L2A_True_color.tiff")

with rasterio.open(rgb_path) as src:
    rgb = src.read([1, 2, 3])
    rgb = np.transpose(rgb, (1, 2, 0))
    rgb_enhanced = np.clip(rgb * 3, 0, 1)
    rgb_extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
    print(f"   RGB shape: {rgb.shape}")
    print(f"   RGB CRS: {src.crs}")

# Load 2020 classification
print("\n2. Loading 2020 classification...")
class_path = Path("outputs/land_cover_2020_improved.tif")

with rasterio.open(class_path) as src:
    classification = src.read(1)
    class_crs = src.crs
    class_bounds = src.bounds
    class_extent = [class_bounds.left, class_bounds.right, 
                    class_bounds.bottom, class_bounds.top]

osm_utm = osm_candidate.to_crs(class_crs)
approx_utm = approximate.to_crs(class_crs)

# Create visualization
print("\n3. Creating 2020 validation visualization...")

fig, axes = plt.subplots(1, 2, figsize=(18, 9))

# Panel 1: RGB with OSM boundary
ax = axes[0]
ax.imshow(rgb_enhanced, extent=rgb_extent)
osm_candidate.boundary.plot(ax=ax, color='lime', linewidth=3, label='OSM Boundary')
ax.set_title('2020 Satellite Image (April 13) + OSM Boundary', fontsize=13, fontweight='bold')
ax.set_xlabel('Longitude (°)')
ax.set_ylabel('Latitude (°)')
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3)

# Panel 2: Classification with OSM boundary
ax = axes[1]
colors = ['#0000FF', '#00FFFF', '#FF0000', '#228B22', '#FFFF00', '#D2691E']
cmap = plt.matplotlib.colors.ListedColormap(colors)
ax.imshow(classification, cmap=cmap, vmin=0, vmax=5, extent=class_extent)
osm_utm.boundary.plot(ax=ax, color='lime', linewidth=3, label='OSM Boundary')
ax.set_title('2020 Classification + OSM Boundary', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3)

plt.tight_layout()

output_path = Path('outputs/experimental/bellandur_osm_2020_validation.png')
plt.savefig(output_path, dpi=150, bbox_inches='tight')
print(f"   Saved: {output_path}")

plt.close()

print("\n" + "="*80)
print("2020 VALIDATION COMPLETE")
print("="*80)
print(f"\nOutput: {output_path}")
print("\nVisual check: Does OSM boundary align with visible lake in 2020 imagery?")
print("="*80)
