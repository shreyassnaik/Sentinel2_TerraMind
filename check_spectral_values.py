"""Check actual spectral index values in the lake to understand classification."""
import numpy as np
import rasterio
from pathlib import Path

print("="*80)
print("SPECTRAL INDEX DIAGNOSTIC")
print("="*80)

# Load indices from source bands
bands_2020_dir = Path('data/raw/sentinel2/2020')

def load_band(band_dir, band_name):
    """Load a single Sentinel-2 band."""
    files = list(band_dir.glob(f"*{band_name}*.tif*"))
    if not files:
        raise FileNotFoundError(f"Band {band_name} not found in {band_dir}")
    
    with rasterio.open(files[0]) as src:
        return src.read(1)

# Load classification grid info
with rasterio.open('outputs/land_cover_2020_improved.tif') as src:
    baseline_2020 = src.read(1)

with rasterio.open('outputs/bellandur_monitoring/zone1_lake_interior_mask.tif') as src:
    lake_mask = src.read(1)

# Calculate indices for lake pixels
print("\n1. Loading 2020 bands...")
green = load_band(bands_2020_dir, 'B03').astype(float)
red = load_band(bands_2020_dir, 'B04').astype(float)
nir = load_band(bands_2020_dir, 'B8A').astype(float)
swir1 = load_band(bands_2020_dir, 'B11').astype(float)

print(f"   Green shape: {green.shape}")
print(f"   Lake mask shape: {lake_mask.shape}")

# Need to resample if shapes don't match
if green.shape != lake_mask.shape:
    print("\n2. Need resampling - loading from three_zone script outputs...")
    # Just analyze the already-computed results
    with rasterio.open('outputs/bellandur_monitoring/lake_interior_analysis_2020.tif') as src:
        lake_class = src.read(1)
    
    lake_pixels = lake_class[lake_mask == 1]
    baseline_pixels = baseline_2020[lake_mask == 1]
    
    print(f"\n3. Lake classification breakdown:")
    print(f"   Total lake pixels: {len(lake_pixels):,}")
    
    # For category 2 (vegetation-associated water)
    cat2_mask = lake_pixels == 2
    cat2_count = np.sum(cat2_mask)
    
    print(f"\n4. Category 2 (Vegetation-Associated Water) analysis:")
    print(f"   Count: {cat2_count:,} pixels")
    
    # What are the baseline classes for these pixels?
    cat2_baseline = baseline_pixels[cat2_mask]
    unique_baseline, counts_baseline = np.unique(cat2_baseline, return_counts=True)
    
    print(f"   Baseline classes within Category 2:")
    baseline_names = {0: 'Water', 1: 'Wetland', 2: 'Built-up', 3: 'Forest', 4: 'Cropland', 5: 'Barren'}
    for bl_class, bl_count in zip(unique_baseline, counts_baseline):
        pct = 100 * bl_count / cat2_count
        print(f"     {bl_class}: {baseline_names.get(bl_class, 'Unknown'):12s} - {bl_count:5,} px ({pct:5.1f}%)")
    
    # The key question: why does MNDWI > 0.0 AND NDVI > 0.3 select exactly the baseline water pixels?
    print(f"\n5. Analysis:")
    print(f"   The corrected rule is: MNDWI > 0.0 AND NDVI > 0.3")
    print(f"   But result is 100% overlap with baseline Water class")
    print(f"   This means:")
    print(f"     - Either the spectral thresholds naturally match water classification")
    print(f"     - Or there's still cached code being executed")
    
    # Check the JSON to see if category names were updated
    import json
    with open('outputs/bellandur_monitoring/three_zone_analysis.json') as f:
        stats = json.load(f)
    
    cat_name = stats['zone1_lake_interior']['2020']['categories']['2']['name']
    print(f"\n6. Category name in JSON: '{cat_name}'")
    if 'Candidate' in cat_name:
        print(f"   ✓ JSON has updated names - classification WAS re-run")
    else:
        print(f"   ✗ JSON has old names - classification was NOT re-run with new code")

print("\n" + "="*80)
