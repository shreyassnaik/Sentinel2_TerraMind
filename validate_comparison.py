"""Validate the 2020 vs 2026 comparison technical quality."""
import sys
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling

print("="*80)
print("VALIDATION: 2020 vs 2026 COMPARISON")
print("="*80)

# Task 1: Verify outputs exist
print("\n1. Checking comparison outputs...")
output_dir = Path("outputs/comparison")
required_files = [
    'land_cover_2020.png',
    'land_cover_2026.png',
    'land_cover_side_by_side.png',
    'land_cover_change.png',
    'class_area_comparison.png',
    'land_cover_change_stats.csv',
    'change_summary.txt'
]

all_exist = True
for f in required_files:
    path = output_dir / f
    exists = path.exists()
    status = "✓" if exists else "✗"
    print(f"   {status} {f}")
    if not exists:
        all_exist = False

if not all_exist:
    print("\n✗ ERROR: Not all comparison files exist!")
    sys.exit(1)

print("\n✓ All 7 comparison files exist")

# Task 2: Validate source imagery
print("\n2. Validating source imagery...")

# Check 2020 bands
data_dir_2020 = Path("data/raw/sentinel2/2020")
bands_2020 = sorted(data_dir_2020.glob("*.tiff"))
print(f"\n   2020 imagery:")
print(f"   Path: {data_dir_2020}")
print(f"   Bands found: {len(bands_2020)}")

if bands_2020:
    # Read first band for metadata
    with rasterio.open(bands_2020[0]) as src:
        print(f"   Shape: {src.height} x {src.width}")
        print(f"   CRS: {src.crs}")
        print(f"   Resolution: {src.res}")
        print(f"   Bounds: {src.bounds}")
        print(f"   NoData: {src.nodata}")
        
        # Check data range
        data = src.read(1)
        valid_mask = data != src.nodata if src.nodata else np.ones_like(data, dtype=bool)
        valid_data = data[valid_mask]
        print(f"   Valid pixels: {valid_mask.sum():,} / {data.size:,} ({100*valid_mask.sum()/data.size:.1f}%)")
        print(f"   Value range: [{valid_data.min():.4f}, {valid_data.max():.4f}]")
    
    # List bands
    print(f"   Band files:")
    for b in bands_2020:
        print(f"     - {b.name}")

# Check 2026 bands
data_dir_2026 = Path("data/raw/sentinel2/2026")
bands_2026 = sorted(data_dir_2026.glob("*.tiff"))
print(f"\n   2026 imagery:")
print(f"   Path: {data_dir_2026}")
print(f"   Bands found: {len(bands_2026)}")

if bands_2026:
    with rasterio.open(bands_2026[0]) as src:
        print(f"   Shape: {src.height} x {src.width}")
        print(f"   CRS: {src.crs}")
        print(f"   Resolution: {src.res}")
        print(f"   Bounds: {src.bounds}")
        print(f"   NoData: {src.nodata}")
        
        data = src.read(1)
        valid_mask = data != src.nodata if src.nodata else np.ones_like(data, dtype=bool)
        valid_data = data[valid_mask]
        print(f"   Valid pixels: {valid_mask.sum():,} / {data.size:,} ({100*valid_mask.sum()/data.size:.1f}%)")
        print(f"   Value range: [{valid_data.min():.4f}, {valid_data.max():.4f}]")
    
    print(f"   Band files:")
    for b in bands_2026:
        print(f"     - {b.name}")

# Check if dimensions match
if bands_2020 and bands_2026:
    with rasterio.open(bands_2020[0]) as src1, rasterio.open(bands_2026[0]) as src2:
        same_shape = (src1.height, src1.width) == (src2.height, src2.width)
        same_crs = src1.crs == src2.crs
        same_res = src1.res == src2.res
        
        print(f"\n   Imagery compatibility:")
        print(f"   {'✓' if same_shape else '✗'} Same dimensions: {same_shape}")
        print(f"   {'✓' if same_crs else '✗'} Same CRS: {same_crs}")
        print(f"   {'✓' if same_res else '✗'} Same resolution: {same_res}")

# Task 3: Validate classifications
print("\n3. Validating classifications...")

# Load 2020 classification
path_2020 = Path("outputs/land_cover_2020.tif")
if path_2020.exists():
    with rasterio.open(path_2020) as src:
        data_2020 = src.read(1)
        meta_2020 = {
            'shape': (src.height, src.width),
            'crs': src.crs,
            'transform': src.transform,
            'res': src.res,
            'bounds': src.bounds,
            'nodata': src.nodata
        }
    
    print(f"\n   2020 Classification:")
    print(f"   Path: {path_2020}")
    print(f"   Shape: {meta_2020['shape']}")
    print(f"   CRS: {meta_2020['crs']}")
    print(f"   Resolution: {meta_2020['res']}")
    print(f"   NoData: {meta_2020['nodata']}")
    
    # Check class distribution
    unique_classes, counts = np.unique(data_2020, return_counts=True)
    print(f"   Classes present: {unique_classes.tolist()}")
    
    class_names = ['forest', 'cropland', 'built_up', 'water', 'wetland', 'other']
    print(f"   Class distribution:")
    for cls, cnt in zip(unique_classes, counts):
        if cls < len(class_names):
            pct = 100 * cnt / data_2020.size
            print(f"     {cls}: {class_names[cls]:12s} - {cnt:7,} pixels ({pct:5.2f}%)")
else:
    print(f"\n   ✗ 2020 classification not found: {path_2020}")

# Load 2026 classification
path_2026 = Path("outputs/land_cover_2026_v2.tif")
if path_2026.exists():
    with rasterio.open(path_2026) as src:
        data_2026 = src.read(1)
        meta_2026 = {
            'shape': (src.height, src.width),
            'crs': src.crs,
            'transform': src.transform,
            'res': src.res,
            'bounds': src.bounds,
            'nodata': src.nodata
        }
    
    print(f"\n   2026 Classification:")
    print(f"   Path: {path_2026}")
    print(f"   Shape: {meta_2026['shape']}")
    print(f"   CRS: {meta_2026['crs']}")
    print(f"   Resolution: {meta_2026['res']}")
    print(f"   NoData: {meta_2026['nodata']}")
    
    unique_classes, counts = np.unique(data_2026, return_counts=True)
    print(f"   Classes present: {unique_classes.tolist()}")
    print(f"   Class distribution:")
    for cls, cnt in zip(unique_classes, counts):
        if cls < len(class_names):
            pct = 100 * cnt / data_2026.size
            print(f"     {cls}: {class_names[cls]:12s} - {cnt:7,} pixels ({pct:5.2f}%)")
else:
    print(f"\n   ✗ 2026 classification not found: {path_2026}")

# Check grid alignment
if path_2020.exists() and path_2026.exists():
    print(f"\n   Grid alignment:")
    same_shape = meta_2020['shape'] == meta_2026['shape']
    same_crs = meta_2020['crs'] == meta_2026['crs']
    same_res = meta_2020['res'] == meta_2026['res']
    same_bounds = meta_2020['bounds'] == meta_2026['bounds']
    
    print(f"   {'✓' if same_shape else '✗'} Same shape: {same_shape}")
    print(f"   {'✓' if same_crs else '✗'} Same CRS: {same_crs}")
    print(f"   {'✓' if same_res else '✗'} Same resolution: {same_res}")
    print(f"   {'✓' if same_bounds else '✗'} Same bounds: {same_bounds}")
    
    if same_shape and same_crs:
        print(f"\n   ✓ Grids are aligned for pixel-wise comparison")
    else:
        print(f"\n   ⚠ Grids are NOT aligned - comparison may be inaccurate")

# Task 4: Analyze classification problems
print("\n4. Analyzing classification quality...")

print("\n   Known issues with rule-based NDVI classification:")
print("   1. Wetland class: 0 pixels in both years (thresholds never trigger)")
print("   2. Water vs shadows: May misclassify dark urban shadows as water")
print("   3. Built-up vs bare soil: Both have low NDVI, hard to distinguish")
print("   4. Forest vs cropland: Arbitrary NDVI=0.3 threshold")
print("   5. Seasonal variation: April 2020 vs November 2026 affects NDVI")

# Check for suspicious patterns
if path_2020.exists() and path_2026.exists():
    # Check for wetland
    wetland_2020 = (data_2020 == 4).sum()
    wetland_2026 = (data_2026 == 4).sum()
    
    print(f"\n   Wetland pixels detected:")
    print(f"   2020: {wetland_2020} (0.00%)")
    print(f"   2026: {wetland_2026} (0.00%)")
    if wetland_2020 == 0 and wetland_2026 == 0:
        print(f"   ✗ PROBLEM: Wetland class never detected - thresholds ineffective")
    
    # Check for extreme class dominance
    for cls_id, name in enumerate(class_names):
        pct_2020 = 100 * (data_2020 == cls_id).sum() / data_2020.size
        pct_2026 = 100 * (data_2026 == cls_id).sum() / data_2026.size
        
        if pct_2020 > 60 or pct_2026 > 60:
            print(f"   ⚠ WARNING: '{name}' dominates classification ({max(pct_2020, pct_2026):.1f}%)")
    
    # Check change percentage
    changes = (data_2020 != data_2026).sum()
    change_pct = 100 * changes / data_2020.size
    print(f"\n   Pixel changes: {changes:,} / {data_2020.size:,} ({change_pct:.1f}%)")
    
    if change_pct > 70:
        print(f"   ✗ PROBLEM: Excessive change ({change_pct:.1f}%) suggests classification instability")
    elif change_pct > 50:
        print(f"   ⚠ WARNING: High change rate ({change_pct:.1f}%) - verify seasonal effects")
    else:
        print(f"   ✓ Moderate change rate indicates reasonable stability")

# Task 5: Check area calculations
print("\n5. Validating area calculations...")

if path_2020.exists() and path_2026.exists():
    # Read CSV
    import csv
    csv_path = output_dir / 'land_cover_change_stats.csv'
    
    with open(csv_path, 'r') as f:
        reader = csv.DictReader(f)
        csv_data = list(reader)
    
    # Verify area calculations
    pixel_res = 30  # meters
    pixel_area_ha = (pixel_res * pixel_res) / 10000
    
    print(f"\n   Pixel resolution: {pixel_res}m x {pixel_res}m")
    print(f"   Pixel area: {pixel_area_ha} hectares")
    
    print(f"\n   Verifying CSV calculations:")
    for row in csv_data:
        class_name = row['Class']
        pixels_2026 = int(row['2026_Pixels'])
        area_csv = float(row['2026_Area_ha'])
        area_calc = pixels_2026 * pixel_area_ha
        
        diff = abs(area_csv - area_calc)
        status = "✓" if diff < 0.01 else "✗"
        print(f"   {status} {class_name:12s}: CSV={area_csv:8.2f} ha, Calculated={area_calc:8.2f} ha, Diff={diff:.4f}")

print("\n" + "="*80)
print("VALIDATION COMPLETE")
print("="*80)
