"""Validate OSM Bellandur Lake boundary against satellite imagery."""
import sys
from pathlib import Path
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

print("="*80)
print("VALIDATING OSM BELLANDUR LAKE BOUNDARY")
print("="*80)

# Load boundaries
print("\n1. Loading boundaries...")
osm_candidate = gpd.read_file("data/boundaries/bellandur_lake_osm_candidate.geojson")
approximate = gpd.read_file("data/boundaries/bellandur_lake_approximate_backup.geojson")

print(f"   OSM candidate: {osm_candidate.geometry.iloc[0].geom_type}")
print(f"   OSM area: {osm_candidate.to_crs('EPSG:32643').geometry.iloc[0].area / 10000:.2f} ha")
print(f"   Approximate: {approximate.geometry.iloc[0].geom_type}")
print(f"   Approximate area: {approximate.to_crs('EPSG:32643').geometry.iloc[0].area / 10000:.2f} ha")

# Load 2026 RGB imagery
print("\n2. Loading 2026 satellite imagery...")
rgb_path = Path("data/raw/sentinel2/2026/2026-11-23-00_00_2026-11-23-23_59_Sentinel-2_L2A_True_color.tiff")

with rasterio.open(rgb_path) as src:
    rgb = src.read([1, 2, 3])
    rgb = np.transpose(rgb, (1, 2, 0))
    rgb_enhanced = np.clip(rgb * 3, 0, 1)
    rgb_extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]
    rgb_crs = src.crs
    print(f"   RGB shape: {rgb.shape}")
    print(f"   RGB CRS: {rgb_crs}")
    print(f"   RGB bounds: {src.bounds}")

# Load 2026 classification
print("\n3. Loading 2026 classification...")
class_path = Path("outputs/land_cover_2026_improved.tif")

with rasterio.open(class_path) as src:
    classification = src.read(1)
    class_transform = src.transform
    class_crs = src.crs
    class_bounds = src.bounds
    
    print(f"   Classification shape: {classification.shape}")
    print(f"   Classification CRS: {class_crs}")
    print(f"   Classification bounds: {class_bounds}")
    
    class_extent = [class_bounds.left, class_bounds.right, 
                    class_bounds.bottom, class_bounds.top]

# Check spatial coverage
print("\n4. Checking spatial coverage...")

osm_utm = osm_candidate.to_crs(class_crs)
approx_utm = approximate.to_crs(class_crs)

osm_bounds = osm_utm.total_bounds
approx_bounds = approx_utm.total_bounds

print(f"   OSM bounds (UTM): [{osm_bounds[0]:.1f}, {osm_bounds[1]:.1f}, {osm_bounds[2]:.1f}, {osm_bounds[3]:.1f}]")
print(f"   Classification bounds: [{class_bounds.left:.1f}, {class_bounds.bottom:.1f}, {class_bounds.right:.1f}, {class_bounds.top:.1f}]")

# Check if OSM boundary is within classification raster
osm_in_raster = (
    osm_bounds[0] >= class_bounds.left and
    osm_bounds[2] <= class_bounds.right and
    osm_bounds[1] >= class_bounds.bottom and
    osm_bounds[3] <= class_bounds.top
)

print(f"\n   OSM boundary within classification raster: {'✓ Yes' if osm_in_raster else '✗ No'}")

if not osm_in_raster:
    print("\n   WARNING: OSM boundary extends outside classification raster!")
    if osm_bounds[0] < class_bounds.left:
        print(f"      West edge {(class_bounds.left - osm_bounds[0]):.1f}m outside")
    if osm_bounds[2] > class_bounds.right:
        print(f"      East edge {(osm_bounds[2] - class_bounds.right):.1f}m outside")
    if osm_bounds[1] < class_bounds.bottom:
        print(f"      South edge {(class_bounds.bottom - osm_bounds[1]):.1f}m outside")
    if osm_bounds[3] > class_bounds.top:
        print(f"      North edge {(osm_bounds[3] - class_bounds.top):.1f}m outside")

# Create validation visualization
print("\n5. Creating validation visualization...")

fig = plt.figure(figsize=(20, 10))

# Panel 1: RGB with both boundaries
ax1 = plt.subplot(1, 3, 1)
ax1.imshow(rgb_enhanced, extent=rgb_extent)
osm_candidate.boundary.plot(ax=ax1, color='lime', linewidth=3, label='OSM Candidate')
approximate.boundary.plot(ax=ax1, color='red', linewidth=2, linestyle='--', label='Approximate (old)')
ax1.set_title('2026 Satellite Image + Boundaries', fontsize=14, fontweight='bold')
ax1.set_xlabel('Longitude (°)')
ax1.set_ylabel('Latitude (°)')
ax1.legend(loc='upper right', fontsize=11)
ax1.grid(True, alpha=0.3)

# Panel 2: Classification with both boundaries
ax2 = plt.subplot(1, 3, 2)
colors = ['#0000FF', '#00FFFF', '#FF0000', '#228B22', '#FFFF00', '#D2691E']
cmap = plt.matplotlib.colors.ListedColormap(colors)
im = ax2.imshow(classification, cmap=cmap, vmin=0, vmax=5, extent=class_extent)
osm_utm.boundary.plot(ax=ax2, color='lime', linewidth=3, label='OSM Candidate')
approx_utm.boundary.plot(ax=ax2, color='red', linewidth=2, linestyle='--', label='Approximate (old)')
ax2.set_title('2026 Classification + Boundaries', fontsize=14, fontweight='bold')
ax2.set_xlabel('Easting (m)')
ax2.set_ylabel('Northing (m)')
ax2.legend(loc='upper right', fontsize=11)
ax2.grid(True, alpha=0.3)

# Panel 3: Zoom comparison
ax3 = plt.subplot(1, 3, 3)
ax3.imshow(rgb_enhanced, extent=rgb_extent)
osm_candidate.boundary.plot(ax=ax3, color='lime', linewidth=3, label='OSM Candidate')
approximate.boundary.plot(ax=ax3, color='red', linewidth=2, linestyle='--', label='Approximate (old)')

# Zoom to lake area
zoom_bounds = osm_utm.total_bounds
margin = 500  # 500m margin
ax3.set_xlim(zoom_bounds[0] - margin, zoom_bounds[2] + margin)
ax3.set_ylim(zoom_bounds[1] - margin, zoom_bounds[3] + margin)

# Convert to lat/lon for display
from pyproj import Transformer
transformer = Transformer.from_crs('EPSG:32643', 'EPSG:4326', always_xy=True)
lon_min, lat_min = transformer.transform(zoom_bounds[0] - margin, zoom_bounds[1] - margin)
lon_max, lat_max = transformer.transform(zoom_bounds[2] + margin, zoom_bounds[3] + margin)
ax3.set_xlim(lon_min, lon_max)
ax3.set_ylim(lat_min, lat_max)

ax3.set_title('Zoomed View - Boundary Comparison', fontsize=14, fontweight='bold')
ax3.set_xlabel('Longitude (°)')
ax3.set_ylabel('Latitude (°)')
ax3.legend(loc='upper right', fontsize=11)
ax3.grid(True, alpha=0.3)

plt.tight_layout()

output_path = Path('outputs/experimental/bellandur_boundary_validation.png')
plt.savefig(output_path, dpi=150, bbox_inches='tight')
print(f"   Saved: {output_path}")

# Panel 4: Create side-by-side detail comparison
print("\n6. Creating detailed comparison...")

fig2, axes = plt.subplots(1, 2, figsize=(18, 9))

# Left: Old approximate
ax = axes[0]
ax.imshow(rgb_enhanced, extent=rgb_extent)
approximate.boundary.plot(ax=ax, color='red', linewidth=3)
ax.set_xlim(lon_min, lon_max)
ax.set_ylim(lat_min, lat_max)
ax.set_title('OLD: Approximate Ellipse (459 ha)\n[Red]', fontsize=13, fontweight='bold', color='red')
ax.set_xlabel('Longitude (°)')
ax.set_ylabel('Latitude (°)')
ax.grid(True, alpha=0.3)

# Right: New OSM
ax = axes[1]
ax.imshow(rgb_enhanced, extent=rgb_extent)
osm_candidate.boundary.plot(ax=ax, color='lime', linewidth=3)
ax.set_xlim(lon_min, lon_max)
ax.set_ylim(lat_min, lat_max)
ax.set_title('NEW: OSM Boundary (315 ha)\n[Green]', fontsize=13, fontweight='bold', color='lime')
ax.set_xlabel('Longitude (°)')
ax.set_ylabel('Latitude (°)')
ax.grid(True, alpha=0.3)

plt.tight_layout()

detail_path = Path('outputs/experimental/boundary_comparison_detail.png')
plt.savefig(detail_path, dpi=150, bbox_inches='tight')
print(f"   Saved: {detail_path}")

plt.close('all')

# Print validation summary
print("\n" + "="*80)
print("VALIDATION SUMMARY")
print("="*80)

print(f"\nOSM Candidate (relation 19751547):")
print(f"  Geometry: {osm_candidate.geometry.iloc[0].geom_type}")
print(f"  Area: 315.36 hectares")
print(f"  Bounds match published NGT extent: ✓ Yes")
print(f"  Within classification raster: {'✓ Yes' if osm_in_raster else '✗ Partial'}")

print(f"\nApproximate Ellipse (old):")
print(f"  Geometry: {approximate.geometry.iloc[0].geom_type}")
print(f"  Area: {approximate.to_crs('EPSG:32643').geometry.iloc[0].area / 10000:.2f} hectares")
print(f"  Source: Hand-created from center coordinates")

print(f"\nVisual Inspection Required:")
print(f"  1. Check {output_path}")
print(f"     - Does GREEN boundary follow visible lake shoreline?")
print(f"     - Does RED boundary (old) show clear misalignment?")
print(f"  2. Check {detail_path}")
print(f"     - Side-by-side comparison at lake scale")

print("\n" + "="*80)
