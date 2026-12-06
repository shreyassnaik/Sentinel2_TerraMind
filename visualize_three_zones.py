"""Generate diagnostic visualizations for three-zone monitoring analysis."""
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from pathlib import Path

print("="*80)
print("GENERATING THREE-ZONE VISUALIZATIONS")
print("="*80)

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
    0: '#0000FF',
    1: '#00FFFF',
    2: '#FF0000',
    3: '#228B22',
    4: '#FFFF00',
    5: '#D2691E'
}

LAKE_CATEGORIES = {
    0: 'Open Water',
    1: 'Wetland/Marsh',
    2: 'Vegetated Water',
    3: 'Exposed Surface',
    4: 'Mixed/Uncertain'
}

LAKE_CAT_COLORS = {
    0: '#0000AA',
    1: '#00AAAA',
    2: '#00FF7F',
    3: '#8B4513',
    4: '#808080'
}

output_dir = Path('outputs/bellandur_monitoring')

# Load data
print("\n1. Loading data...")

# Boundary
boundary_path = Path("data/boundaries/bellandur_lake_osm_candidate.geojson")
gdf = gpd.read_file(boundary_path)

# Classifications
with rasterio.open('outputs/land_cover_2020_improved.tif') as src:
    class_2020 = src.read(1)
    transform = src.transform
    crs = src.crs
    bounds = src.bounds
    extent = [bounds.left, bounds.right, bounds.bottom, bounds.top]

with rasterio.open('outputs/land_cover_2026_improved.tif') as src:
    class_2026 = src.read(1)

# Lake analysis
with rasterio.open(output_dir / 'lake_interior_analysis_2020.tif') as src:
    lake_2020 = src.read(1)

with rasterio.open(output_dir / 'lake_interior_analysis_2026.tif') as src:
    lake_2026 = src.read(1)

# Masks
with rasterio.open(output_dir / 'zone1_lake_interior_mask.tif') as src:
    lake_mask = src.read(1)

with rasterio.open(output_dir / 'zone3_buffer_outside_mask.tif') as src:
    buffer_mask = src.read(1)

# Changes
gdf_changes = gpd.read_file(output_dir / 'buffer_change_polygons.geojson')

# RGB imagery
rgb_2020_path = Path('data/raw/sentinel2/2020/2020-04-13-00_00_2020-04-13-23_59_Sentinel-2_L2A_True_color.tiff')
rgb_2026_path = Path('data/raw/sentinel2/2026/2026-11-23-00_00_2026-11-23-23_59_Sentinel-2_L2A_True_color.tiff')

with rasterio.open(rgb_2020_path) as src:
    rgb_2020 = src.read([1, 2, 3])
    rgb_2020 = np.transpose(rgb_2020, (1, 2, 0))
    rgb_2020_enhanced = np.clip(rgb_2020 * 3, 0, 1)
    rgb_extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]

with rasterio.open(rgb_2026_path) as src:
    rgb_2026 = src.read([1, 2, 3])
    rgb_2026 = np.transpose(rgb_2026, (1, 2, 0))
    rgb_2026_enhanced = np.clip(rgb_2026 * 3, 0, 1)

gdf_reproj = gdf.to_crs(crs)
gdf_rgb = gdf.to_crs('EPSG:4326')

# Create colormaps
class_cmap = plt.matplotlib.colors.ListedColormap([CLASS_COLORS[i] for i in range(6)])
lake_cmap = plt.matplotlib.colors.ListedColormap([LAKE_CAT_COLORS[i] for i in range(5)])

print("   Data loaded")

# ============================================================================
# FIGURE 1: Six-Panel Overview
# ============================================================================

print("\n2. Creating six-panel overview...")

fig, axes = plt.subplots(3, 2, figsize=(20, 24))

# Panel 1: 2020 RGB + boundary
ax = axes[0, 0]
ax.imshow(rgb_2020_enhanced, extent=rgb_extent)
gdf_rgb.boundary.plot(ax=ax, color='lime', linewidth=2.5, label='Lake Boundary')
ax.set_title('2020 Satellite Image (April 13)\nLake Boundary', fontsize=13, fontweight='bold')
ax.set_xlabel('Longitude (°)')
ax.set_ylabel('Latitude (°)')
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3)

# Panel 2: 2026 RGB + boundary
ax = axes[0, 1]
ax.imshow(rgb_2026_enhanced, extent=rgb_extent)
gdf_rgb.boundary.plot(ax=ax, color='lime', linewidth=2.5, label='Lake Boundary')
ax.set_title('2026 Satellite Image (November 23)\nLake Boundary', fontsize=13, fontweight='bold')
ax.set_xlabel('Longitude (°)')
ax.set_ylabel('Latitude (°)')
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3)

# Panel 3: 2020 Baseline classification
ax = axes[1, 0]
ax.imshow(class_2020, cmap=class_cmap, vmin=0, vmax=5, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='lime', linewidth=2)
ax.set_title('2020 Baseline Land-Cover Classification', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.grid(True, alpha=0.3)

# Panel 4: 2026 Baseline classification
ax = axes[1, 1]
ax.imshow(class_2026, cmap=class_cmap, vmin=0, vmax=5, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='lime', linewidth=2)
ax.set_title('2026 Baseline Land-Cover Classification', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.grid(True, alpha=0.3)

# Panel 5: 2020 Lake-specific analysis
ax = axes[2, 0]
# Show lake analysis overlaid on baseline
display_2020 = class_2020.copy().astype(float)
display_2020[lake_mask == 1] = lake_2020[lake_mask == 1]
ax.imshow(display_2020, cmap=lake_cmap, vmin=0, vmax=4, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='white', linewidth=2, linestyle='--')
ax.set_title('2020 Lake Interior Analysis\n(Vegetated Water, Exposed Surfaces)', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.grid(True, alpha=0.3)

# Panel 6: 2026 Lake-specific analysis
ax = axes[2, 1]
display_2026 = class_2026.copy().astype(float)
display_2026[lake_mask == 1] = lake_2026[lake_mask == 1]
ax.imshow(display_2026, cmap=lake_cmap, vmin=0, vmax=4, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='white', linewidth=2, linestyle='--')
ax.set_title('2026 Lake Interior Analysis\n(Vegetated Water, Exposed Surfaces)', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.grid(True, alpha=0.3)

# Add legends
baseline_legend = [Patch(facecolor=CLASS_COLORS[i], label=CLASS_NAMES[i]) for i in range(6)]
lake_legend = [Patch(facecolor=LAKE_CAT_COLORS[i], label=LAKE_CATEGORIES[i]) for i in range(5)]

fig.legend(handles=baseline_legend, loc='lower left', ncol=6, fontsize=11, 
          title='Baseline Classes', frameon=True, bbox_to_anchor=(0.05, 0.02))
fig.legend(handles=lake_legend, loc='lower right', ncol=5, fontsize=11,
          title='Lake Interior Categories', frameon=True, bbox_to_anchor=(0.95, 0.02))

fig.suptitle('Bellandur Lake Three-Zone Monitoring Analysis (2020-2026)\nBaseline Classification + Lake-Specific Analysis', 
            fontsize=16, fontweight='bold', y=0.995)

fig.text(0.5, 0.01,
         'Note: Lake analysis identifies vegetated water surfaces (potential aquatic vegetation/algae). 2020=April (dry), 2026=November (wet).',
         ha='center', fontsize=10, style='italic', color='gray')

plt.tight_layout(rect=[0, 0.03, 1, 0.99])

overview_path = output_dir / 'three_zone_overview.png'
plt.savefig(overview_path, dpi=200, bbox_inches='tight')
print(f"   Saved: {overview_path}")
plt.close()

# ============================================================================
# FIGURE 2: Buffer Zone Change Detection
# ============================================================================

print("\n3. Creating buffer change detection figure...")

fig, axes = plt.subplots(2, 2, figsize=(20, 16))

# Panel 1: 2026 imagery with zones
ax = axes[0, 0]
ax.imshow(rgb_2026_enhanced, extent=rgb_extent)
gdf_rgb.boundary.plot(ax=ax, color='lime', linewidth=2.5, label='Lake Boundary')
# Show buffer in geographic CRS
gdf_buffered = gdf.to_crs('EPSG:32643')
gdf_buffered.geometry = gdf_buffered.geometry.buffer(100)
gdf_buffered.to_crs('EPSG:4326').boundary.plot(ax=ax, color='orange', linewidth=2, 
                                                 linestyle='--', label='100m Buffer')
ax.set_title('2026 Image with Analysis Zones', fontsize=13, fontweight='bold')
ax.set_xlabel('Longitude (°)')
ax.set_ylabel('Latitude (°)')
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3)

# Panel 2: Zone masks
ax = axes[0, 1]
zone_display = np.zeros_like(lake_mask, dtype=float)
zone_display[lake_mask == 1] = 1  # Lake = 1
zone_display[buffer_mask == 1] = 2  # Buffer = 2
zone_cmap = plt.matplotlib.colors.ListedColormap(['white', '#00FF00', '#FFA500'])
ax.imshow(zone_display, cmap=zone_cmap, vmin=0, vmax=2, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='black', linewidth=2)
ax.set_title('Analysis Zones\n1=Lake Interior, 2=100m Buffer', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.grid(True, alpha=0.3)

# Panel 3: 2020 buffer classification
ax = axes[1, 0]
buffer_display_2020 = np.ma.masked_where(buffer_mask == 0, class_2020)
ax.imshow(class_2020, cmap='Greys', vmin=0, vmax=5, extent=extent, alpha=0.3)
ax.imshow(buffer_display_2020, cmap=class_cmap, vmin=0, vmax=5, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='lime', linewidth=2)
ax.set_title('2020 Buffer Zone Classification', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.grid(True, alpha=0.3)

# Panel 4: 2026 buffer + changes
ax = axes[1, 1]
buffer_display_2026 = np.ma.masked_where(buffer_mask == 0, class_2026)
ax.imshow(class_2026, cmap='Greys', vmin=0, vmax=5, extent=extent, alpha=0.3)
ax.imshow(buffer_display_2026, cmap=class_cmap, vmin=0, vmax=5, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='lime', linewidth=2)

if len(gdf_changes) > 0:
    gdf_changes.plot(ax=ax, facecolor='red', edgecolor='darkred', 
                     linewidth=1.5, alpha=0.7, label='Change to Built-up')

ax.set_title('2026 Buffer Zone + Candidate Changes\n9 polygons, 3.06 ha to Built-up', 
            fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3)

# Add legend
legend_elements = [Patch(facecolor=CLASS_COLORS[i], label=CLASS_NAMES[i]) for i in range(6)]
fig.legend(handles=legend_elements, loc='lower center', ncol=6, fontsize=11, frameon=True)

fig.suptitle('Buffer Zone Change Detection (100m Outside Lake)\nCandidate Changes 2020→2026', 
            fontsize=16, fontweight='bold', y=0.98)

fig.text(0.5, 0.02,
         'Note: Changes are CANDIDATES requiring field verification, not confirmed encroachment.',
         ha='center', fontsize=10, style='italic', color='gray')

plt.tight_layout(rect=[0, 0.03, 1, 0.97])

buffer_path = output_dir / 'buffer_zone_changes.png'
plt.savefig(buffer_path, dpi=200, bbox_inches='tight')
print(f"   Saved: {buffer_path}")
plt.close()

# ============================================================================
# FIGURE 3: Lake Interior Diagnostic
# ============================================================================

print("\n4. Creating lake interior diagnostic figure...")

fig, axes = plt.subplots(2, 3, figsize=(24, 14))

# 2020 panels
axes[0, 0].imshow(rgb_2020_enhanced, extent=rgb_extent)
gdf_rgb.boundary.plot(ax=axes[0, 0], color='yellow', linewidth=2)
axes[0, 0].set_title('2020 RGB Image\n(April 13 - Dry Season)', fontweight='bold')
axes[0, 0].grid(True, alpha=0.3)

axes[0, 1].imshow(class_2020, cmap=class_cmap, vmin=0, vmax=5, extent=extent)
gdf_reproj.boundary.plot(ax=axes[0, 1], color='white', linewidth=2)
axes[0, 1].set_title('2020 Baseline Classification\n(6-class land cover)', fontweight='bold')
axes[0, 1].grid(True, alpha=0.3)

axes[0, 2].imshow(lake_2020, cmap=lake_cmap, vmin=0, vmax=4, extent=extent)
gdf_reproj.boundary.plot(ax=axes[0, 2], color='white', linewidth=2)
axes[0, 2].set_title('2020 Lake Interior Analysis\n94% Vegetated Water', fontweight='bold')
axes[0, 2].grid(True, alpha=0.3)

# 2026 panels
axes[1, 0].imshow(rgb_2026_enhanced, extent=rgb_extent)
gdf_rgb.boundary.plot(ax=axes[1, 0], color='yellow', linewidth=2)
axes[1, 0].set_title('2026 RGB Image\n(November 23 - Wet Season)', fontweight='bold')
axes[1, 0].grid(True, alpha=0.3)

axes[1, 1].imshow(class_2026, cmap=class_cmap, vmin=0, vmax=5, extent=extent)
gdf_reproj.boundary.plot(ax=axes[1, 1], color='white', linewidth=2)
axes[1, 1].set_title('2026 Baseline Classification\n(6-class land cover)', fontweight='bold')
axes[1, 1].grid(True, alpha=0.3)

axes[1, 2].imshow(lake_2026, cmap=lake_cmap, vmin=0, vmax=4, extent=extent)
gdf_reproj.boundary.plot(ax=axes[1, 2], color='white', linewidth=2)
axes[1, 2].set_title('2026 Lake Interior Analysis\n93% Vegetated Water', fontweight='bold')
axes[1, 2].grid(True, alpha=0.3)

# Add legends
baseline_legend = [Patch(facecolor=CLASS_COLORS[i], label=CLASS_NAMES[i]) for i in range(6)]
lake_legend = [Patch(facecolor=LAKE_CAT_COLORS[i], label=LAKE_CATEGORIES[i]) for i in range(5)]

fig.legend(handles=baseline_legend, loc='lower left', ncol=6, fontsize=11,
          title='Baseline Classes', frameon=True, bbox_to_anchor=(0.05, 0.01))
fig.legend(handles=lake_legend, loc='lower right', ncol=5, fontsize=11,
          title='Lake Interior Categories', frameon=True, bbox_to_anchor=(0.95, 0.01))

fig.suptitle('Bellandur Lake Interior Detailed Analysis\nIdentifying Vegetated Water Surfaces (Potential Aquatic Vegetation/Algae)', 
            fontsize=16, fontweight='bold')

fig.text(0.5, 0.005,
         'Lake-specific analysis shows ~93% of lake interior has vegetated water signature (MNDWI water signal + elevated NDVI). ' +
         'This suggests significant aquatic vegetation, algae, or emergent plants. Ground validation recommended.',
         ha='center', fontsize=10, style='italic', color='gray', wrap=True)

plt.tight_layout(rect=[0, 0.03, 1, 0.98])

lake_diagnostic_path = output_dir / 'lake_interior_diagnostic.png'
plt.savefig(lake_diagnostic_path, dpi=200, bbox_inches='tight')
print(f"   Saved: {lake_diagnostic_path}")
plt.close()

print("\n" + "="*80)
print("VISUALIZATIONS COMPLETE")
print("="*80)
print(f"\nGenerated figures:")
print(f"  1. {overview_path}")
print(f"  2. {buffer_path}")
print(f"  3. {lake_diagnostic_path}")
print("="*80)
