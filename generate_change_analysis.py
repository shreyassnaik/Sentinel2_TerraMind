"""Generate comprehensive change analysis for Bellandur Lake monitoring MVP."""
import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize, shapes
from rasterio.warp import calculate_default_transform, reproject, Resampling
import geopandas as gpd
from shapely.geometry import shape, mapping
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

print("="*80)
print("BELLANDUR LAKE CHANGE ANALYSIS")
print("="*80)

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

output_dir = Path('outputs/bellandur_final_review')
output_dir.mkdir(parents=True, exist_ok=True)

# Load boundary
print("\n1. Loading boundary...")
boundary_path = Path("data/boundaries/bellandur_lake.geojson")
gdf = gpd.read_file(boundary_path)
print(f"   Boundary: {gdf.iloc[0]['name']} ({gdf.to_crs('EPSG:32643').geometry.iloc[0].area / 10000:.2f} ha)")

# Load classifications
print("\n2. Loading classifications...")
class_2020_path = Path('outputs/land_cover_2020_improved.tif')
class_2026_path = Path('outputs/land_cover_2026_improved.tif')

with rasterio.open(class_2020_path) as src_2020, rasterio.open(class_2026_path) as src_2026:
    class_2020 = src_2020.read(1)
    class_2026 = src_2026.read(1)
    
    class_profile = src_2020.profile
    class_transform = src_2020.transform
    class_crs = src_2020.crs
    
    # Verify compatibility
    assert src_2020.crs == src_2026.crs, "CRS mismatch"
    assert src_2020.shape == src_2026.shape, "Shape mismatch"
    assert src_2020.transform == src_2026.transform, "Transform mismatch"
    
    print(f"   2020: {class_2020.shape}, CRS: {class_crs}")
    print(f"   2026: {class_2026.shape}")
    print(f"   ✓ Rasters are spatially compatible")

# Pixel area
pixel_area_m2 = abs(class_transform.a * class_transform.e)
pixel_area_ha = pixel_area_m2 / 10000

#=============================================================================
# WITHIN LAKE BOUNDARY ANALYSIS
#=============================================================================

print("\n3. Analyzing changes within lake boundary...")

# Reproject boundary
gdf_reproj = gdf.to_crs(class_crs)

# Create mask
mask_array = rasterize(
    [(geom, 1) for geom in gdf_reproj.geometry],
    out_shape=class_2020.shape,
    transform=class_transform,
    fill=0,
    dtype='uint8'
)

# Get pixels within boundary
within_mask = mask_array == 1
class_2020_within = class_2020[within_mask]
class_2026_within = class_2026[within_mask]

# Transition matrix
print("\n   Computing transition matrix...")
transition_matrix = np.zeros((6, 6), dtype=int)

for from_class in range(6):
    for to_class in range(6):
        count = np.sum((class_2020_within == from_class) & (class_2026_within == to_class))
        transition_matrix[from_class, to_class] = count

# Save transition matrix
tm_rows = []
for from_class in range(6):
    for to_class in range(6):
        pixels = int(transition_matrix[from_class, to_class])
        area_ha = pixels * pixel_area_ha
        
        tm_rows.append({
            'From_Class_ID': from_class,
            'From_Class': CLASS_NAMES[from_class],
            'To_Class_ID': to_class,
            'To_Class': CLASS_NAMES[to_class],
            'Pixels': pixels,
            'Area_ha': area_ha
        })

df_tm = pd.DataFrame(tm_rows)
tm_path = output_dir / 'transition_matrix.csv'
df_tm.to_csv(tm_path, index=False, float_format='%.2f')
print(f"   Saved: {tm_path}")

# Class area change
print("\n   Computing class area changes...")
change_rows = []

for class_id in range(6):
    count_2020 = np.sum(class_2020_within == class_id)
    count_2026 = np.sum(class_2026_within == class_id)
    
    area_2020 = count_2020 * pixel_area_ha
    area_2026 = count_2026 * pixel_area_ha
    change_ha = area_2026 - area_2020
    change_pct = (change_ha / area_2020 * 100) if area_2020 > 0 else 0
    
    change_rows.append({
        'Class_ID': class_id,
        'Class': CLASS_NAMES[class_id],
        'Area_2020_ha': area_2020,
        'Area_2026_ha': area_2026,
        'Change_ha': change_ha,
        'Change_percent': change_pct
    })
    
    print(f"     {CLASS_NAMES[class_id]:10s}: {area_2020:7.2f} → {area_2026:7.2f} ha ({change_ha:+6.2f} ha)")

df_change = pd.DataFrame(change_rows)
change_path = output_dir / 'class_area_change.csv'
df_change.to_csv(change_path, index=False, float_format='%.2f')
print(f"   Saved: {change_path}")

#=============================================================================
# BUFFER ZONE ANALYSIS
#=============================================================================

print("\n4. Analyzing 100m buffer zone outside lake...")

# Create 100m buffer
print("   Creating 100m buffer...")
gdf_buffer = gdf_reproj.copy()
gdf_buffer.geometry = gdf_buffer.geometry.buffer(100)

# Buffer mask (outside lake, within 100m)
buffer_mask_full = rasterize(
    [(geom, 1) for geom in gdf_buffer.geometry],
    out_shape=class_2020.shape,
    transform=class_transform,
    fill=0,
    dtype='uint8'
)

# Buffer only (exclude lake itself)
buffer_only_mask = (buffer_mask_full == 1) & (mask_array == 0)

print(f"   Buffer pixels: {np.sum(buffer_only_mask):,}")

# Identify candidate changes in buffer
# Focus on transitions TO built-up
class_2020_buffer = class_2020[buffer_only_mask]
class_2026_buffer = class_2026[buffer_only_mask]

# Candidate change types
candidates = {
    'Vegetation_to_BuiltUp': (class_2020_buffer == 3) & (class_2026_buffer == 2),  # Forest
    'Cropland_to_BuiltUp': (class_2020_buffer == 4) & (class_2026_buffer == 2),
    'Barren_to_BuiltUp': (class_2020_buffer == 5) & (class_2026_buffer == 2),
    'Water_to_BuiltUp': (class_2020_buffer == 0) & (class_2026_buffer == 2),
    'Wetland_to_BuiltUp': (class_2020_buffer == 1) & (class_2026_buffer == 2)
}

print(f"\n   Candidate changes in buffer:")

candidate_summary = []
total_to_built = 0

for change_type, mask_1d in candidates.items():
    count = np.sum(mask_1d)
    area_ha = count * pixel_area_ha
    total_to_built += count
    
    candidate_summary.append({
        'Change_Type': change_type,
        'Pixels': int(count),
        'Area_ha': area_ha
    })
    
    print(f"     {change_type:25s}: {count:4d} pixels ({area_ha:5.2f} ha)")

print(f"   Total to Built-up: {total_to_built} pixels ({total_to_built * pixel_area_ha:.2f} ha)")

# Create change mask in full raster
change_mask_2d = np.zeros(class_2020.shape, dtype=np.uint8)

# Reconstruct 2D positions
buffer_indices = np.where(buffer_only_mask)
to_buildup_1d = (class_2020_buffer != 2) & (class_2026_buffer == 2)

# Map back to 2D
change_positions = (buffer_indices[0][to_buildup_1d], buffer_indices[1][to_buildup_1d])
change_mask_2d[change_positions] = 1

# Convert change pixels to polygons
print(f"\n   Converting change pixels to polygons...")

change_geoms = []
for geom, value in shapes(change_mask_2d.astype('uint8'), mask=change_mask_2d==1, transform=class_transform):
    if value == 1:
        change_geoms.append(shape(geom))

print(f"   Found {len(change_geoms)} change polygons")

# Create GeoDataFrame
if change_geoms:
    gdf_changes = gpd.GeoDataFrame(
        {
            'change_type': ['To_Built-up'] * len(change_geoms),
            'area_m2': [geom.area for geom in change_geoms],
            'area_ha': [geom.area / 10000 for geom in change_geoms]
        },
        geometry=change_geoms,
        crs=class_crs
    )
    
    # Save as GeoJSON
    changes_path = output_dir / 'buffer_change_candidates.geojson'
    gdf_changes.to_file(changes_path, driver='GeoJSON')
    print(f"   Saved: {changes_path}")
else:
    print(f"   No change polygons to save")
    gdf_changes = gpd.GeoDataFrame(geometry=[], crs=class_crs)
    changes_path = output_dir / 'buffer_change_candidates.geojson'
    gdf_changes.to_file(changes_path, driver='GeoJSON')

#=============================================================================
# CHANGE MAP VISUALIZATION
#=============================================================================

print(f"\n5. Creating change map visualization...")

# Load RGB imagery for context
rgb_path = Path('data/raw/sentinel2/2026/2026-11-23-00_00_2026-11-23-23_59_Sentinel-2_L2A_True_color.tiff')

with rasterio.open(rgb_path) as src:
    rgb = src.read([1, 2, 3])
    rgb = np.transpose(rgb, (1, 2, 0))
    rgb_enhanced = np.clip(rgb * 3, 0, 1)
    rgb_extent = [src.bounds.left, src.bounds.right, src.bounds.bottom, src.bounds.top]

# Create figure
fig, axes = plt.subplots(2, 2, figsize=(20, 16))

# Panel 1: 2026 imagery with boundary and buffer
ax = axes[0, 0]
ax.imshow(rgb_enhanced, extent=rgb_extent)
gdf.boundary.plot(ax=ax, color='lime', linewidth=2.5, label='Lake Boundary')
gdf_buffer.to_crs('EPSG:4326').boundary.plot(ax=ax, color='orange', linewidth=2, linestyle='--', label='100m Buffer')
ax.set_title('2026 Satellite Image\nLake Boundary + 100m Buffer', fontsize=13, fontweight='bold')
ax.set_xlabel('Longitude (°)')
ax.set_ylabel('Latitude (°)')
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3)

# Panel 2: 2020 classification
ax = axes[0, 1]
colors_list = [CLASS_COLORS[i] for i in range(6)]
cmap = plt.matplotlib.colors.ListedColormap(colors_list)
extent = [class_transform.c, class_transform.c + class_2020.shape[1] * class_transform.a,
          class_transform.f + class_2020.shape[0] * class_transform.e, class_transform.f]
ax.imshow(class_2020, cmap=cmap, vmin=0, vmax=5, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='lime', linewidth=2)
ax.set_title('2020 Classification (April 13)', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.grid(True, alpha=0.3)

# Panel 3: 2026 classification
ax = axes[1, 0]
ax.imshow(class_2026, cmap=cmap, vmin=0, vmax=5, extent=extent)
gdf_reproj.boundary.plot(ax=ax, color='lime', linewidth=2)
ax.set_title('2026 Classification (November 23)', fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.grid(True, alpha=0.3)

# Panel 4: Change detection in buffer
ax = axes[1, 1]
ax.imshow(class_2026, cmap=cmap, vmin=0, vmax=5, extent=extent, alpha=0.6)
gdf_reproj.boundary.plot(ax=ax, color='lime', linewidth=2.5, label='Lake Boundary')
gdf_buffer.boundary.plot(ax=ax, color='orange', linewidth=2, linestyle='--', label='100m Buffer')

# Highlight changes
if len(gdf_changes) > 0:
    gdf_changes.plot(ax=ax, color='red', edgecolor='darkred', linewidth=1, alpha=0.8, label='Change to Built-up')

ax.set_title(f'Buffer Change Detection\n{total_to_built} pixels ({total_to_built * pixel_area_ha:.2f} ha) changed to Built-up', 
            fontsize=13, fontweight='bold')
ax.set_xlabel('Easting (m)')
ax.set_ylabel('Northing (m)')
ax.legend(loc='upper right')
ax.grid(True, alpha=0.3)

# Add legend
legend_elements = [Patch(facecolor=CLASS_COLORS[i], label=CLASS_NAMES[i]) for i in range(6)]
fig.legend(handles=legend_elements, loc='lower center', ncol=6, fontsize=11, frameon=True)

fig.suptitle('Bellandur Lake Change Analysis (2020-2026)\nCandidate Changes in 100m Buffer Zone', 
            fontsize=16, fontweight='bold', y=0.98)

fig.text(0.5, 0.02,
         'Note: Changes shown are CANDIDATES requiring field verification, not confirmed encroachment.\n' +
         'Seasonal differences (April vs November) and classification uncertainty affect results.',
         ha='center', fontsize=10, style='italic', color='gray')

plt.tight_layout(rect=[0, 0.03, 1, 0.97])

map_path = output_dir / 'buffer_change_map.png'
plt.savefig(map_path, dpi=200, bbox_inches='tight')
print(f"   Saved: {map_path}")
plt.close()

#=============================================================================
# MONITORING SUMMARY JSON
#=============================================================================

print(f"\n6. Creating monitoring summary...")

summary = {
    'project': 'TerraMind Application 5 - Bellandur Lake Monitoring MVP',
    'date_generated': '2026-12-03',
    'boundary': {
        'source': 'OpenStreetMap relation 19751547',
        'type': 'MultiPolygon',
        'area_ha': 315.36,
        'note': 'Public reference boundary, not legal cadastral'
    },
    'dates': {
        '2020': {
            'acquisition': '2020-04-13',
            'season': 'Pre-monsoon (dry)'
        },
        '2026': {
            'acquisition': '2026-11-23',
            'season': 'Post-monsoon (wet)'
        },
        'time_gap_years': 6.6
    },
    'within_lake': {
        'classified_area_ha': 314.46,
        'total_pixels': 3494,
        'class_areas_2020': {CLASS_NAMES[i]: float(df_change[df_change['Class_ID']==i]['Area_2020_ha'].values[0]) for i in range(6)},
        'class_areas_2026': {CLASS_NAMES[i]: float(df_change[df_change['Class_ID']==i]['Area_2026_ha'].values[0]) for i in range(6)},
        'significant_changes': [
            {
                'class': row['Class'],
                'change_ha': float(row['Change_ha']),
                'change_percent': float(row['Change_percent'])
            }
            for _, row in df_change[abs(df_change['Change_ha']) > 1.0].iterrows()
        ]
    },
    'buffer_zone': {
        'buffer_distance_m': 100,
        'total_buffer_pixels': int(np.sum(buffer_only_mask)),
        'candidate_changes': candidate_summary,
        'total_to_buildup_ha': float(total_to_built * pixel_area_ha),
        'note': 'Candidates require field verification, not confirmed encroachment'
    },
    'limitations': [
        'OSM boundary is not legal cadastral boundary',
        '30m resolution limits detail',
        'Rule-based classification not validated against ground truth',
        'Seasonal difference (April vs November) affects comparability',
        'No intermediate dates for trend analysis',
        'Classification errors possible in all classes'
    ],
    'outputs': {
        'transition_matrix': 'transition_matrix.csv',
        'class_area_change': 'class_area_change.csv',
        'buffer_changes': 'buffer_change_candidates.geojson',
        'change_map': 'buffer_change_map.png',
        'methodology': 'methodology_and_limitations.txt'
    }
}

summary_path = output_dir / 'monitoring_summary.json'
with open(summary_path, 'w', encoding='utf-8') as f:
    json.dump(summary, f, indent=2)

print(f"   Saved: {summary_path}")

print("\n" + "="*80)
print("CHANGE ANALYSIS COMPLETE")
print("="*80)
print(f"\nOutputs:")
print(f"  1. {tm_path}")
print(f"  2. {change_path}")
print(f"  3. {changes_path}")
print(f"  4. {map_path}")
print(f"  5. {summary_path}")

print(f"\nKey Findings:")
print(f"  Within Lake:")
for _, row in df_change[abs(df_change['Change_ha']) > 1.0].iterrows():
    print(f"    {row['Class']:10s}: {row['Change_ha']:+6.2f} ha ({row['Change_percent']:+6.1f}%)")

print(f"\n  Buffer Zone (100m):")
print(f"    Total change to Built-up: {total_to_built * pixel_area_ha:.2f} ha")
print(f"    CAUTION: Candidates requiring field verification")

print("="*80)
