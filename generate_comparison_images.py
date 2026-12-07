"""Generate comparison images with lake boundary for the before/after comparison feature.

This script creates properly colored classification PNGs with the OSM boundary overlay
for use in the frontend comparison page.
"""

from pathlib import Path
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

print("="*80)
print("GENERATING COMPARISON IMAGES WITH BOUNDARY")
print("="*80)

# Class definitions (CURRENT/CORRECT)
CLASS_NAMES = {
    0: 'Water',
    1: 'Wetland',
    2: 'Built-up',
    3: 'Forest',
    4: 'Cropland',
    5: 'Barren'
}

CLASS_COLORS = {
    0: '#0000FF',  # Blue - Water
    1: '#00FFFF',  # Cyan - Wetland
    2: '#FF0000',  # Red - Built-up
    3: '#228B22',  # Forest Green - Forest
    4: '#FFFF00',  # Yellow - Cropland
    5: '#D2691E'   # Brown - Barren
}

# File paths
boundary_path = Path("data/boundaries/bellandur_lake_osm_candidate.geojson")
class_2020_path = Path("outputs/land_cover_2020_improved.tif")
class_2026_path = Path("outputs/land_cover_2026_improved.tif")
output_dir = Path("outputs/comparison")

output_dir.mkdir(parents=True, exist_ok=True)

# Load OSM boundary
print("\n1. Loading OSM boundary...")
boundary_gdf = gpd.read_file(boundary_path)
print(f"   File: {boundary_path}")
print(f"   Name: {boundary_gdf.iloc[0]['name']}")
print(f"   CRS: {boundary_gdf.crs}")

# Create colormap
print("\n2. Creating colormap...")
colors_list = [CLASS_COLORS[i] for i in range(6)]
cmap = plt.matplotlib.colors.ListedColormap(colors_list)
print(f"   Classes: {', '.join(CLASS_NAMES.values())}")

# Generate 2020 comparison image
print("\n3. Generating 2020 comparison image...")
with rasterio.open(class_2020_path) as src:
    class_2020 = src.read(1)
    transform = src.transform
    bounds = src.bounds
    extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]
    crs = src.crs
    
print(f"   Raster: {class_2020_path}")
print(f"   Shape: {class_2020.shape}")
print(f"   CRS: {crs}")

# Reproject boundary to match classification CRS
boundary_reproj = boundary_gdf.to_crs(crs)

# Create figure for 2020
fig, ax = plt.subplots(figsize=(16, 12))
ax.imshow(class_2020, cmap=cmap, vmin=0, vmax=5, extent=extent)
boundary_reproj.boundary.plot(ax=ax, color='#00FF00', linewidth=2.5, zorder=10)

ax.set_xlim(extent[0], extent[1])
ax.set_ylim(extent[2], extent[3])
ax.axis('off')
plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

output_2020 = output_dir / 'land_cover_2020.png'
plt.savefig(output_2020, dpi=150, bbox_inches='tight', pad_inches=0)
print(f"   Saved: {output_2020}")
plt.close()

# Generate 2026 comparison image
print("\n4. Generating 2026 comparison image...")
with rasterio.open(class_2026_path) as src:
    class_2026 = src.read(1)
    transform = src.transform
    bounds = src.bounds
    extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]
    
print(f"   Raster: {class_2026_path}")
print(f"   Shape: {class_2026.shape}")

# Create figure for 2026
fig, ax = plt.subplots(figsize=(16, 12))
ax.imshow(class_2026, cmap=cmap, vmin=0, vmax=5, extent=extent)
boundary_reproj.boundary.plot(ax=ax, color='#00FF00', linewidth=2.5, zorder=10)

ax.set_xlim(extent[0], extent[1])
ax.set_ylim(extent[2], extent[3])
ax.axis('off')
plt.subplots_adjust(left=0, right=1, top=1, bottom=0)

output_2026 = output_dir / 'land_cover_2026.png'
plt.savefig(output_2026, dpi=150, bbox_inches='tight', pad_inches=0)
print(f"   Saved: {output_2026}")
plt.close()

# Verify class values
print("\n5. Verifying class values...")
unique_2020 = np.unique(class_2020)
unique_2026 = np.unique(class_2026)
print(f"   2020 classes present: {unique_2020}")
print(f"   2026 classes present: {unique_2026}")

# Check water class
water_pixels_2020 = np.sum(class_2020 == 0)
water_pixels_2026 = np.sum(class_2026 == 0)
print(f"   2020 water pixels (class 0): {water_pixels_2020:,}")
print(f"   2026 water pixels (class 0): {water_pixels_2026:,}")

# Check if water is correctly colored (not forest)
print(f"\n6. Color verification:")
print(f"   Water (class 0) = {CLASS_COLORS[0]} (Blue)")
print(f"   Forest (class 3) = {CLASS_COLORS[3]} (Forest Green)")
print(f"   ✓ Water will render as blue, NOT green")

print("\n" + "="*80)
print("COMPARISON IMAGES GENERATED SUCCESSFULLY")
print("="*80)
print(f"\nOutputs:")
print(f"  - {output_2020}")
print(f"  - {output_2026}")
print(f"\nBoundary overlay: Lake boundary (green outline) at linewidth=2.5")
print(f"Classification colors: Water=Blue, Wetland=Cyan, Built-up=Red,")
print(f"                      Forest=Green, Cropland=Yellow, Barren=Brown")
print(f"\nThese images are ready for use in the frontend comparison page.")
print("="*80)
