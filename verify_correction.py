"""Verify lake classification correction by comparing actual pixel values."""
import numpy as np
import rasterio
import json

print("="*80)
print("TASK 2: VERIFY LAKE CLASSIFICATION CORRECTION")
print("="*80)

# Load both lake analysis rasters
print("\n1. Loading lake interior classification rasters...")

with rasterio.open('outputs/bellandur_monitoring/lake_interior_analysis_2020.tif') as src:
    lake_2020 = src.read(1)
    
with rasterio.open('outputs/bellandur_monitoring/lake_interior_analysis_2026.tif') as src:
    lake_2026 = src.read(1)

with rasterio.open('outputs/bellandur_monitoring/zone1_lake_interior_mask.tif') as src:
    lake_mask = src.read(1)
    transform = src.transform
    
pixel_area_ha = abs(transform.a * transform.e) / 10000

# Load original baseline classification to check for dependency
print("\n2. Loading baseline classifications for comparison...")

with rasterio.open('outputs/land_cover_2020_improved.tif') as src:
    baseline_2020 = src.read(1)
    
with rasterio.open('outputs/land_cover_2026_improved.tif') as src:
    baseline_2026 = src.read(1)

# Category definitions
LAKE_CATEGORIES = {
    0: 'Open Water Candidate',
    1: 'Wetland/Marsh Candidate',
    2: 'Vegetation-Associated Water Candidate',
    3: 'Exposed Surface Candidate',
    4: 'Mixed/Uncertain'
}

# Analyze 2020
print("\n3. Analyzing 2020 lake interior...")
print("-" * 80)

lake_pixels_2020 = lake_2020[lake_mask == 1]
baseline_pixels_2020 = baseline_2020[lake_mask == 1]

unique, counts = np.unique(lake_pixels_2020, return_counts=True)
print(f"Lake interior classification (2020):")
for cat_id, cnt in zip(unique, counts):
    area = cnt * pixel_area_ha
    pct = 100 * cnt / len(lake_pixels_2020)
    print(f"  Cat {cat_id}: {LAKE_CATEGORIES[cat_id]:45s} {cnt:5,} px, {area:7.2f} ha ({pct:5.2f}%)")

# Check overlap with baseline water class (class 0)
veg_water_pixels = lake_pixels_2020 == 2
baseline_water_pixels = baseline_pixels_2020 == 0

overlap = np.sum(veg_water_pixels & baseline_water_pixels)
veg_water_total = np.sum(veg_water_pixels)

print(f"\nDependency check (2020):")
print(f"  Vegetation-Associated Water pixels: {veg_water_total:,}")
print(f"  Baseline Water pixels in lake: {np.sum(baseline_water_pixels):,}")
print(f"  Overlap (Veg Water ∩ Baseline Water): {overlap:,}")
print(f"  Overlap percentage: {100*overlap/veg_water_total if veg_water_total > 0 else 0:.1f}%")

if overlap == veg_water_total:
    print(f"  ✗ WARNING: 100% overlap detected - classification still depends on baseline")
elif overlap > 0.9 * veg_water_total:
    print(f"  ⚠ WARNING: >90% overlap - strong dependency on baseline remains")
else:
    print(f"  ✓ Independence confirmed - overlap < 90%")

# Analyze 2026
print("\n4. Analyzing 2026 lake interior...")
print("-" * 80)

lake_pixels_2026 = lake_2026[lake_mask == 1]
baseline_pixels_2026 = baseline_2026[lake_mask == 1]

unique, counts = np.unique(lake_pixels_2026, return_counts=True)
print(f"Lake interior classification (2026):")
for cat_id, cnt in zip(unique, counts):
    area = cnt * pixel_area_ha
    pct = 100 * cnt / len(lake_pixels_2026)
    print(f"  Cat {cat_id}: {LAKE_CATEGORIES[cat_id]:45s} {cnt:5,} px, {area:7.2f} ha ({pct:5.2f}%)")

# Check overlap with baseline water class
veg_water_pixels = lake_pixels_2026 == 2
baseline_water_pixels = baseline_pixels_2026 == 0

overlap = np.sum(veg_water_pixels & baseline_water_pixels)
veg_water_total = np.sum(veg_water_pixels)

print(f"\nDependency check (2026):")
print(f"  Vegetation-Associated Water pixels: {veg_water_total:,}")
print(f"  Baseline Water pixels in lake: {np.sum(baseline_water_pixels):,}")
print(f"  Overlap (Veg Water ∩ Baseline Water): {overlap:,}")
print(f"  Overlap percentage: {100*overlap/veg_water_total if veg_water_total > 0 else 0:.1f}%")

if overlap == veg_water_total:
    print(f"  ✗ WARNING: 100% overlap detected - classification still depends on baseline")
elif overlap > 0.9 * veg_water_total:
    print(f"  ⚠ WARNING: >90% overlap - strong dependency on baseline remains")
else:
    print(f"  ✓ Independence confirmed - overlap < 90%")

# Load and display JSON stats
print("\n5. Statistics from JSON file:")
print("-" * 80)

with open('outputs/bellandur_monitoring/three_zone_analysis.json') as f:
    stats = json.load(f)

z1_2020 = stats['zone1_lake_interior']['2020']
z1_2026 = stats['zone1_lake_interior']['2026']

print(f"2020 from JSON:")
for cat_id, cat_data in z1_2020['categories'].items():
    print(f"  Cat {cat_id}: {cat_data['name']:45s} {cat_data['pixels']:5,} px, {cat_data['area_ha']:7.2f} ha ({cat_data['percentage']:5.2f}%)")

print(f"\n2026 from JSON:")
for cat_id, cat_data in z1_2026['categories'].items():
    print(f"  Cat {cat_id}: {cat_data['name']:45s} {cat_data['pixels']:5,} px, {cat_data['area_ha']:7.2f} ha ({cat_data['percentage']:5.2f}%)")

print("\n" + "="*80)
print("VERIFICATION COMPLETE")
print("="*80)
