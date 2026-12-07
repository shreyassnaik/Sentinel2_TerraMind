"""Inspect zone mask files for CRS, extent, and mutual exclusivity."""
import rasterio
from pathlib import Path
import numpy as np

zone_files = [
    "outputs/bellandur_monitoring/zone1_lake_interior_mask.tif",
    "outputs/bellandur_monitoring/zone2_surrounding_mask.tif",
    "outputs/bellandur_monitoring/zone3_buffer_outside_mask.tif"
]

print("ZONE MASK INVENTORY")
print("=" * 80)

masks = []
for zone_file in zone_files:
    path = Path(zone_file)
    if not path.exists():
        print(f"\nERROR: {zone_file} not found!")
        continue
    
    with rasterio.open(path) as src:
        print(f"\n{path.name}")
        print(f"  CRS: {src.crs}")
        print(f"  Bounds: {src.bounds}")
        print(f"  Shape: {src.shape} (height x width)")
        print(f"  Resolution: {src.res} (x, y)")
        print(f"  Dtype: {src.dtypes[0]}")
        print(f"  Count: {src.count} band(s)")
        
        # Read mask
        mask = src.read(1)
        masks.append(mask)
        
        # Count pixels
        total_pixels = mask.size
        zone_pixels = np.sum(mask > 0)
        print(f"  Pixels in zone: {zone_pixels:,} / {total_pixels:,} ({100*zone_pixels/total_pixels:.2f}%)")
        print(f"  Unique values: {np.unique(mask)}")

# Check mutual exclusivity
print("\n" + "=" * 80)
print("MUTUAL EXCLUSIVITY CHECK")
print("=" * 80)

if len(masks) == 3:
    zone1, zone2, zone3 = masks
    
    # Check overlaps
    overlap_12 = np.sum((zone1 > 0) & (zone2 > 0))
    overlap_13 = np.sum((zone1 > 0) & (zone3 > 0))
    overlap_23 = np.sum((zone2 > 0) & (zone3 > 0))
    overlap_all = np.sum((zone1 > 0) & (zone2 > 0) & (zone3 > 0))
    
    print(f"\nZone 1 & Zone 2 overlap: {overlap_12:,} pixels")
    print(f"Zone 1 & Zone 3 overlap: {overlap_13:,} pixels")
    print(f"Zone 2 & Zone 3 overlap: {overlap_23:,} pixels")
    print(f"All zones overlap: {overlap_all:,} pixels")
    
    if overlap_12 == 0 and overlap_13 == 0 and overlap_23 == 0:
        print("\n✓ Zones are mutually exclusive (no overlaps)")
    else:
        print("\n! Zones have overlapping pixels")
    
    # Total coverage
    total_zone_pixels = np.sum((zone1 > 0) | (zone2 > 0) | (zone3 > 0))
    print(f"\nTotal pixels covered by any zone: {total_zone_pixels:,}")
else:
    print("Could not load all zone masks for overlap check")

print("\n" + "=" * 80)
