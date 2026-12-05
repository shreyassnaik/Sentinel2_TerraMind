"""Validate the segmentation output."""
import rasterio
import numpy as np
import json

print("Validating segmentation output...")
print("="*80)

# Load GeoTIFF
with rasterio.open('outputs/land_cover_2026.tif') as src:
    data = src.read(1)
    
    print("\nGeoTIFF Metadata:")
    print(f"  Shape: {data.shape}")
    print(f"  Dtype: {data.dtype}")
    print(f"  CRS: {src.crs}")
    print(f"  Transform: {src.transform}")
    print(f"  Nodata: {src.nodata}")
    print(f"  Bounds: {src.bounds}")
    
    print("\nClass Distribution:")
    unique = np.unique(data)
    print(f"  Unique class IDs: {unique}")
    
    total = data.size
    for i in range(6):
        count = (data == i).sum()
        pct = (count / total) * 100
        print(f"  Class {i}: {count:6d} pixels ({pct:5.2f}%)")

# Load JSON
with open('outputs/land_cover_2026.json') as f:
    stats = json.load(f)
    
print("\nJSON Statistics:")
print(f"  Total pixels (JSON): {stats['total_pixels']}")
print(f"  Total pixels (TIFF): {data.size}")
print(f"  Match: {stats['total_pixels'] == data.size}")

print("\nClass Names:")
for name, info in stats['class_distribution'].items():
    print(f"  {name}: {info['percentage']:.2f}%")

print("\n" + "="*80)
print("✓ Validation complete")
