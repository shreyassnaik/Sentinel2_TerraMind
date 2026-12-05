"""Compare 2020 vs 2026 land-cover classification."""
import sys
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import reproject, calculate_default_transform
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import csv

# Class definitions
CLASS_NAMES = ['forest', 'cropland', 'built_up', 'water', 'wetland', 'other']
CLASS_COLORS = {
    0: '#228B22',  # forest - dark green
    1: '#FFD700',  # cropland - yellow
    2: '#DC143C',  # built_up - red
    3: '#1E90FF',  # water - blue
    4: '#00CED1',  # wetland - cyan
    5: '#808080'   # other - gray
}

print("="*80)
print("LAND-COVER COMPARISON: 2020 vs 2026")
print("="*80)

# Step 1: Load existing 2026 classification
print("\n1. Loading 2026 classification...")
path_2026 = Path("outputs/land_cover_2026_improved.tif")
if not path_2026.exists():
    print(f"ERROR: {path_2026} not found")
    sys.exit(1)

with rasterio.open(path_2026) as src:
    data_2026 = src.read(1)
    meta_2026 = src.meta.copy()
    transform_2026 = src.transform
    crs_2026 = src.crs
    bounds_2026 = src.bounds

print(f"   Shape: {data_2026.shape}")
print(f"   CRS: {crs_2026}")
print(f"   Bounds: {bounds_2026}")

# Step 2: Check if 2020 classification exists
print("\n2. Checking for 2020 classification...")
path_2020 = Path("outputs/land_cover_2020_improved.tif")

if not path_2020.exists():
    print("   2020 classification not found, creating it...")
    
    # Import and run classification
    sys.path.insert(0, str(Path.cwd()))
    from segmentation_inference import load_and_stack_bands, resample_to_utm_30m, normalize_bands, run_segmentation_cpu, save_geotiff
    import torch
    
    # Load 2020 bands
    data_dir_2020 = Path("data/raw/sentinel2/2020")
    if not data_dir_2020.exists():
        print(f"ERROR: {data_dir_2020} not found")
        sys.exit(1)
    
    print("   Loading 2020 bands...")
    stacked_2020, metadata_2020 = load_and_stack_bands(data_dir_2020)
    
    print("   Resampling to 30m UTM...")
    resampled_2020, utm_meta_2020 = resample_to_utm_30m(stacked_2020, metadata_2020)
    
    print("   Normalizing...")
    normalized_2020 = normalize_bands(resampled_2020)
    
    print("   Classifying...")
    tensor_2020 = torch.from_numpy(normalized_2020).float().unsqueeze(0)
    prediction_2020 = run_segmentation_cpu(tensor_2020.numpy())
    
    print("   Saving...")
    save_geotiff(prediction_2020, utm_meta_2020, path_2020)
    
    data_2020 = prediction_2020
    meta_2020 = utm_meta_2020
else:
    print("   Loading existing 2020 classification...")
    with rasterio.open(path_2020) as src:
        data_2020 = src.read(1)
        meta_2020 = {
            'crs': src.crs,
            'transform': src.transform,
            'shape': src.shape,
            'bounds': src.bounds
        }

print(f"   Shape: {data_2020.shape}")

# Step 3: Align grids if needed
print("\n3. Aligning spatial grids...")
if data_2020.shape != data_2026.shape:
    print(f"   WARNING: Different shapes - 2020: {data_2020.shape}, 2026: {data_2026.shape}")
    print("   Resampling 2020 to match 2026...")
    
    # Resample 2020 to 2026 grid
    aligned_2020 = np.zeros(data_2026.shape, dtype=data_2020.dtype)
    reproject(
        source=data_2020,
        destination=aligned_2020,
        src_transform=meta_2020['transform'],
        src_crs=meta_2020['crs'],
        dst_transform=transform_2026,
        dst_crs=crs_2026,
        resampling=Resampling.nearest
    )
    data_2020 = aligned_2020
    print(f"   Aligned shape: {data_2020.shape}")

# Step 4: Calculate statistics
print("\n4. Calculating statistics...")
total_pixels = data_2020.size
pixel_area_m2 = 30 * 30  # 30m resolution
pixel_area_ha = pixel_area_m2 / 10000

stats_2020 = {}
stats_2026 = {}
for i, name in enumerate(CLASS_NAMES):
    count_2020 = int((data_2020 == i).sum())
    count_2026 = int((data_2026 == i).sum())
    area_2020 = count_2020 * pixel_area_ha
    area_2026 = count_2026 * pixel_area_ha
    
    stats_2020[name] = {
        'pixels': count_2020,
        'area_ha': area_2020,
        'percentage': (count_2020 / total_pixels) * 100
    }
    stats_2026[name] = {
        'pixels': count_2026,
        'area_ha': area_2026,
        'percentage': (count_2026 / total_pixels) * 100
    }

# Change detection
change_mask = (data_2020 != data_2026)
changed_pixels = int(change_mask.sum())
change_percentage = (changed_pixels / total_pixels) * 100

print(f"   Total pixels: {total_pixels:,}")
print(f"   Changed pixels: {changed_pixels:,} ({change_percentage:.1f}%)")
print(f"   Unchanged pixels: {total_pixels - changed_pixels:,} ({100-change_percentage:.1f}%)")

# Step 5: Create visualizations
print("\n5. Creating visualizations...")
output_dir = Path("outputs/comparison")
output_dir.mkdir(parents=True, exist_ok=True)

# Color map function
def apply_colors(data):
    rgb = np.zeros((*data.shape, 3), dtype=np.uint8)
    for class_id, color in CLASS_COLORS.items():
        mask = data == class_id
        rgb[mask] = [int(color[i:i+2], 16) for i in (1, 3, 5)]
    return rgb

# 5a. Individual maps
print("   Creating 2020 map...")
fig, ax = plt.subplots(figsize=(10, 8))
rgb_2020 = apply_colors(data_2020)
ax.imshow(rgb_2020)
ax.set_title('Land Cover Classification - 2020\n(Improved Spectral Indices)', fontsize=14, fontweight='bold')
ax.axis('off')

# Legend
patches = [mpatches.Patch(color=CLASS_COLORS[i], label=f'{CLASS_NAMES[i]} ({stats_2020[CLASS_NAMES[i]]["percentage"]:.1f}%)')
           for i in range(len(CLASS_NAMES))]
ax.legend(handles=patches, loc='upper left', framealpha=0.9)

plt.tight_layout()
plt.savefig(output_dir / 'land_cover_2020.png', dpi=150, bbox_inches='tight')
plt.close()

print("   Creating 2026 map...")
fig, ax = plt.subplots(figsize=(10, 8))
rgb_2026 = apply_colors(data_2026)
ax.imshow(rgb_2026)
ax.set_title('Land Cover Classification - 2026\n(Improved Spectral Indices)', fontsize=14, fontweight='bold')
ax.axis('off')

patches = [mpatches.Patch(color=CLASS_COLORS[i], label=f'{CLASS_NAMES[i]} ({stats_2026[CLASS_NAMES[i]]["percentage"]:.1f}%)')
           for i in range(len(CLASS_NAMES))]
ax.legend(handles=patches, loc='upper left', framealpha=0.9)

plt.tight_layout()
plt.savefig(output_dir / 'land_cover_2026.png', dpi=150, bbox_inches='tight')
plt.close()

# 5b. Side by side
print("   Creating side-by-side comparison...")
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 7))

ax1.imshow(rgb_2020)
ax1.set_title('2020', fontsize=14, fontweight='bold')
ax1.axis('off')

ax2.imshow(rgb_2026)
ax2.set_title('2026', fontsize=14, fontweight='bold')
ax2.axis('off')

patches = [mpatches.Patch(color=CLASS_COLORS[i], label=CLASS_NAMES[i]) for i in range(len(CLASS_NAMES))]
fig.legend(handles=patches, loc='lower center', ncol=6, framealpha=0.9, fontsize=10)

fig.suptitle('Land Cover Comparison: 2020 vs 2026\nBellandur-Varthur, Bengaluru, Karnataka', 
             fontsize=16, fontweight='bold', y=0.98)

plt.tight_layout(rect=[0, 0.05, 1, 0.96])
plt.savefig(output_dir / 'land_cover_side_by_side.png', dpi=150, bbox_inches='tight')
plt.close()

# 5c. Change map
print("   Creating change map...")
fig, ax = plt.subplots(figsize=(10, 8))

# Create change visualization
change_rgb = np.ones((*data_2020.shape, 3), dtype=np.uint8) * 220  # Light gray for unchanged
change_rgb[change_mask] = [255, 0, 0]  # Red for changed

ax.imshow(change_rgb)
ax.set_title(f'Land Cover Change: 2020 → 2026\n{changed_pixels:,} pixels changed ({change_percentage:.1f}%)', 
             fontsize=14, fontweight='bold')
ax.axis('off')

patches = [
    mpatches.Patch(color='lightgray', label=f'Unchanged ({100-change_percentage:.1f}%)'),
    mpatches.Patch(color='red', label=f'Changed ({change_percentage:.1f}%)')
]
ax.legend(handles=patches, loc='upper left', framealpha=0.9)

plt.tight_layout()
plt.savefig(output_dir / 'land_cover_change.png', dpi=150, bbox_inches='tight')
plt.close()

# 5d. Bar chart
print("   Creating area comparison chart...")
fig, ax = plt.subplots(figsize=(12, 6))

x = np.arange(len(CLASS_NAMES))
width = 0.35

areas_2020 = [stats_2020[name]['area_ha'] for name in CLASS_NAMES]
areas_2026 = [stats_2026[name]['area_ha'] for name in CLASS_NAMES]

bars1 = ax.bar(x - width/2, areas_2020, width, label='2020', alpha=0.8)
bars2 = ax.bar(x + width/2, areas_2026, width, label='2026', alpha=0.8)

# Color bars
for i, (bar1, bar2) in enumerate(zip(bars1, bars2)):
    bar1.set_color(CLASS_COLORS[i])
    bar2.set_color(CLASS_COLORS[i])
    bar2.set_alpha(0.6)

ax.set_ylabel('Area (hectares)', fontsize=12, fontweight='bold')
ax.set_title('Land Cover Area Comparison: 2020 vs 2026', fontsize=14, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(CLASS_NAMES, rotation=45, ha='right')
ax.legend()
ax.grid(axis='y', alpha=0.3)

plt.tight_layout()
plt.savefig(output_dir / 'class_area_comparison.png', dpi=150, bbox_inches='tight')
plt.close()

# Step 6: Save CSV
print("\n6. Saving statistics to CSV...")
csv_path = output_dir / 'land_cover_change_stats.csv'
with open(csv_path, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['Class', '2020_Pixels', '2020_Area_ha', '2020_Percent',
                     '2026_Pixels', '2026_Area_ha', '2026_Percent',
                     'Change_Pixels', 'Change_Area_ha', 'Change_Percent'])
    
    for i, name in enumerate(CLASS_NAMES):
        s2020 = stats_2020[name]
        s2026 = stats_2026[name]
        change_px = s2026['pixels'] - s2020['pixels']
        change_ha = s2026['area_ha'] - s2020['area_ha']
        change_pct = s2026['percentage'] - s2020['percentage']
        
        writer.writerow([
            name,
            s2020['pixels'], f"{s2020['area_ha']:.2f}", f"{s2020['percentage']:.2f}",
            s2026['pixels'], f"{s2026['area_ha']:.2f}", f"{s2026['percentage']:.2f}",
            change_px, f"{change_ha:.2f}", f"{change_pct:.2f}"
        ])

# Step 7: Create summary
print("\n7. Creating summary...")
summary_path = output_dir / 'change_summary.txt'
with open(summary_path, 'w') as f:
    f.write("LAND-COVER CHANGE ANALYSIS: 2020 vs 2026\n")
    f.write("="*80 + "\n\n")
    f.write("Study Area: Bellandur-Varthur Lakes, Bengaluru, Karnataka, India\n")
    f.write("Classification Method: Rule-based NDVI thresholding (NOT machine learning)\n")
    f.write("Resolution: 30m UTM\n")
    f.write(f"CRS: {crs_2026}\n\n")
    
    f.write("KEY FINDINGS:\n")
    f.write("-" * 80 + "\n")
    f.write(f"Total Area: {total_pixels * pixel_area_ha:.2f} hectares\n")
    f.write(f"Changed Pixels: {changed_pixels:,} ({change_percentage:.1f}%)\n")
    f.write(f"Unchanged Pixels: {total_pixels - changed_pixels:,} ({100-change_percentage:.1f}%)\n\n")
    
    f.write("AREA CHANGES BY CLASS:\n")
    f.write("-" * 80 + "\n")
    for name in CLASS_NAMES:
        s2020 = stats_2020[name]
        s2026 = stats_2026[name]
        change_ha = s2026['area_ha'] - s2020['area_ha']
        change_pct = s2026['percentage'] - s2020['percentage']
        direction = "+" if change_ha > 0 else ("-" if change_ha < 0 else "=")
        
        f.write(f"\n{name.upper()}:\n")
        f.write(f"  2020: {s2020['area_ha']:.2f} ha ({s2020['percentage']:.2f}%)\n")
        f.write(f"  2026: {s2026['area_ha']:.2f} ha ({s2026['percentage']:.2f}%)\n")
        f.write(f"  Change: {direction} {abs(change_ha):.2f} ha ({change_pct:+.2f}%)\n")
    
    f.write("\n" + "="*80 + "\n")
    f.write("\nLIMITATIONS:\n")
    f.write("-" * 80 + "\n")
    f.write("1. Classification Method: Rule-based NDVI, not ML model\n")
    f.write("2. Validation: No ground truth comparison performed\n")
    f.write("3. Seasonal Differences: April 2020 vs November 2026 (different seasons)\n")
    f.write("4. Cloud Cover: Different cloud conditions may affect results\n")
    f.write("5. Resolution: Changes < 30m may not be detected\n")
    f.write("6. Accuracy: Results are preliminary, not verified classifications\n\n")
    
    f.write("INTERPRETATION NOTES:\n")
    f.write("-" * 80 + "\n")
    f.write("- Built-up area changes may reflect urban development\n")
    f.write("- Water area changes may reflect seasonal variation\n")
    f.write("- Vegetation changes may reflect agricultural cycles or seasonal patterns\n")
    f.write("- Wetland class: Low detection rate (thresholds may need adjustment)\n")

print(f"\n✓ Summary saved: {summary_path}")

# Step 8: Print results
print("\n" + "="*80)
print("COMPARISON COMPLETE")
print("="*80)
print("\nOutput files created:")
print(f"  - {output_dir / 'land_cover_2020.png'}")
print(f"  - {output_dir / 'land_cover_2026.png'}")
print(f"  - {output_dir / 'land_cover_side_by_side.png'}")
print(f"  - {output_dir / 'land_cover_change.png'}")
print(f"  - {output_dir / 'class_area_comparison.png'}")
print(f"  - {csv_path}")
print(f"  - {summary_path}")

print("\nKey Findings:")
for name in CLASS_NAMES:
    s2020 = stats_2020[name]
    s2026 = stats_2026[name]
    change_ha = s2026['area_ha'] - s2020['area_ha']
    if abs(change_ha) > 1:  # Only show significant changes
        direction = "increased" if change_ha > 0 else "decreased"
        print(f"  {name.capitalize()}: {direction} by {abs(change_ha):.1f} ha")

print(f"\nTotal changed: {change_percentage:.1f}% of study area")
print("\n⚠ Note: Results based on rule-based NDVI classification, not ML model")
print("   Different seasons (April 2020 vs Nov 2026) may affect comparison")
