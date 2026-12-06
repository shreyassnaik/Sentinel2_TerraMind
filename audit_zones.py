"""Audit three-zone masks for consistency and coverage."""
import numpy as np
import rasterio
from pathlib import Path

print("="*80)
print("TASK 1: AUDIT THREE ZONES")
print("="*80)

# Load all zone masks
print("\n1. Loading zone masks...")

with rasterio.open('outputs/bellandur_monitoring/zone1_lake_interior_mask.tif') as src:
    lake_mask = src.read(1)
    profile = src.profile
    transform = src.transform
    crs = src.crs
    bounds = src.bounds
    
print(f"Zone 1 - Lake Interior:")
print(f"  Shape: {lake_mask.shape}")
print(f"  CRS: {crs}")
print(f"  Transform: {transform}")
print(f"  Bounds: {bounds}")
print(f"  Dtype: {lake_mask.dtype}")
print(f"  Unique values: {np.unique(lake_mask)}")
lake_pixels = np.sum(lake_mask == 1)
pixel_area_ha = abs(transform.a * transform.e) / 10000
lake_area = lake_pixels * pixel_area_ha
print(f"  Pixels (value=1): {lake_pixels:,}")
print(f"  Area: {lake_area:.2f} ha")

with rasterio.open('outputs/bellandur_monitoring/zone3_buffer_outside_mask.tif') as src:
    buffer_mask = src.read(1)
    buffer_crs = src.crs
    buffer_transform = src.transform
    
print(f"\nZone 3 - Outside Buffer:")
print(f"  Shape: {buffer_mask.shape}")
print(f"  CRS: {buffer_crs}")
print(f"  Transform: {buffer_transform}")
print(f"  Dtype: {buffer_mask.dtype}")
print(f"  Unique values: {np.unique(buffer_mask)}")
buffer_pixels = np.sum(buffer_mask == 1)
buffer_area = buffer_pixels * pixel_area_ha
print(f"  Pixels (value=1): {buffer_pixels:,}")
print(f"  Area: {buffer_area:.2f} ha")

with rasterio.open('outputs/bellandur_monitoring/zone2_surrounding_mask.tif') as src:
    surrounding_mask = src.read(1)
    surr_crs = src.crs
    surr_transform = src.transform
    
print(f"\nZone 2 - Surrounding Land:")
print(f"  Shape: {surrounding_mask.shape}")
print(f"  CRS: {surr_crs}")
print(f"  Transform: {surr_transform}")
print(f"  Dtype: {surrounding_mask.dtype}")
print(f"  Unique values: {np.unique(surrounding_mask)}")
surrounding_pixels = np.sum(surrounding_mask == 1)
surrounding_area = surrounding_pixels * pixel_area_ha
print(f"  Pixels (value=1): {surrounding_pixels:,}")
print(f"  Area: {surrounding_area:.2f} ha")

# Check consistency
print("\n2. Consistency Checks:")
print("-" * 80)

# Same dimensions
dims_match = (lake_mask.shape == buffer_mask.shape == surrounding_mask.shape)
print(f"  Dimensions match: {dims_match}")

# Same CRS
crs_match = (crs == buffer_crs == surr_crs)
print(f"  CRS match: {crs_match}")

# Same transform
trans_match = (transform == buffer_transform == surr_transform)
print(f"  Transform match: {trans_match}")

# Check overlaps
lake_buffer_overlap = np.sum((lake_mask == 1) & (buffer_mask == 1))
lake_surr_overlap = np.sum((lake_mask == 1) & (surrounding_mask == 1))
buffer_surr_overlap = np.sum((buffer_mask == 1) & (surrounding_mask == 1))

print(f"\n3. Overlap Analysis:")
print("-" * 80)
print(f"  Lake ∩ Buffer: {lake_buffer_overlap} pixels")
print(f"  Lake ∩ Surrounding: {lake_surr_overlap} pixels")
print(f"  Buffer ∩ Surrounding: {buffer_surr_overlap} pixels")

if lake_buffer_overlap == 0 and lake_surr_overlap == 0 and buffer_surr_overlap == 0:
    print(f"  ✓ No overlaps - zones are mutually exclusive")
else:
    print(f"  ✗ OVERLAPS DETECTED")

# Coverage analysis
total_scene_pixels = lake_mask.size
total_classified = lake_pixels + buffer_pixels + surrounding_pixels
unclassified = total_scene_pixels - total_classified

print(f"\n4. Coverage Analysis:")
print("-" * 80)
print(f"  Total scene pixels: {total_scene_pixels:,}")
print(f"  Lake pixels: {lake_pixels:,} ({100*lake_pixels/total_scene_pixels:.2f}%)")
print(f"  Buffer pixels: {buffer_pixels:,} ({100*buffer_pixels/total_scene_pixels:.2f}%)")
print(f"  Surrounding pixels: {surrounding_pixels:,} ({100*surrounding_pixels/total_scene_pixels:.2f}%)")
print(f"  Total classified: {total_classified:,} ({100*total_classified/total_scene_pixels:.2f}%)")
print(f"  Unclassified: {unclassified:,} ({100*unclassified/total_scene_pixels:.2f}%)")

# Check if surrounding land analysis exists
print(f"\n5. Surrounding Land Analysis Status:")
print("-" * 80)

import json
stats_path = Path('outputs/bellandur_monitoring/three_zone_analysis.json')
if stats_path.exists():
    with open(stats_path) as f:
        stats = json.load(f)
    
    if 'zone2_surrounding_land' in stats:
        z2_2020 = stats['zone2_surrounding_land']['2020']
        z2_2026 = stats['zone2_surrounding_land']['2026']
        
        print(f"  ✓ Zone 2 statistics found in JSON")
        print(f"  2020 total pixels: {z2_2020['total_pixels']:,}")
        print(f"  2020 total area: {z2_2020['total_area_ha']:.2f} ha")
        print(f"  2020 classes: {len(z2_2020['classes'])}")
        print(f"  2026 total pixels: {z2_2026['total_pixels']:,}")
        print(f"  2026 total area: {z2_2026['total_area_ha']:.2f} ha")
        print(f"  2026 classes: {len(z2_2026['classes'])}")
    else:
        print(f"  ✗ Zone 2 statistics NOT found in JSON")
else:
    print(f"  ✗ Statistics JSON not found")

print("\n" + "="*80)
print("ZONE AUDIT COMPLETE")
print("="*80)
