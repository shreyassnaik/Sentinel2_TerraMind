"""Sample pixel values from representative regions to diagnose water classification."""
import sys
from pathlib import Path
import numpy as np
import rasterio
from rasterio.mask import mask
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, Polygon

print("="*80)
print("SAMPLING PIXEL VALUES FROM BELLANDUR LAKE")
print("="*80)

# Load boundary
boundary_path = Path("data/boundaries/bellandur_lake.geojson")
gdf = gpd.read_file(boundary_path)
lake_geom = gdf.geometry.iloc[0]

# Load 2026 input bands
print("\n1. Loading 2026 input bands...")
band_dir = Path("data/raw/sentinel2/2026")
bands = {
    'B02': None,  # Blue
    'B03': None,  # Green
    'B04': None,  # Red
    'B8A': None,  # NIR narrow
    'B11': None,  # SWIR1
    'B12': None   # SWIR2
}

for band_name in bands.keys():
    files = list(band_dir.glob(f"*{band_name}*.tiff"))
    if files:
        with rasterio.open(files[0]) as src:
            bands[band_name] = {
                'data': src.read(1),
                'transform': src.transform,
                'crs': src.crs,
                'nodata': src.nodata
            }
        print(f"   Loaded {band_name}")

# Load classification
print("\n2. Loading 2026 classification...")
class_path = Path("outputs/land_cover_2026_improved.tif")
with rasterio.open(class_path) as src:
    classification = src.read(1)
    class_transform = src.transform
    class_crs = src.crs

# Define sampling regions in lat/lon
print("\n3. Defining sampling regions...")

# Center of lake (should be open water or vegetated water)
lake_center = lake_geom.centroid
center_lat, center_lon = lake_center.y, lake_center.x

# Sample 3 regions:
# 1. Lake center (reported as forest, investigating)
# 2. Northern lake area
# 3. Southern lake area
# 4. Eastern shore (land reference)
# 5. Western shore (land reference)

sample_regions = {
    'Lake_Center': Point(center_lon, center_lat),
    'Lake_North': Point(center_lon, center_lat + 0.004),
    'Lake_South': Point(center_lon, center_lat - 0.004),
    'Lake_East': Point(center_lon + 0.008, center_lat),
    'Lake_West': Point(center_lon - 0.008, center_lat),
    'Shore_East': Point(77.6955, center_lat),  # Eastern edge
    'Shore_West': Point(77.6655, center_lat),  # Western edge
}

# Sample pixels
results = []

for region_name, point in sample_regions.items():
    print(f"\n   Sampling {region_name} at ({point.y:.4f}, {point.x:.4f})...")
    
    # Get pixel coordinates in band raster
    band_crs = bands['B02']['crs']
    band_transform = bands['B02']['transform']
    
    # Sample band values
    row, col = rasterio.transform.rowcol(band_transform, point.x, point.y)
    
    if 0 <= row < bands['B02']['data'].shape[0] and 0 <= col < bands['B02']['data'].shape[1]:
        b02 = bands['B02']['data'][row, col]
        b03 = bands['B03']['data'][row, col]
        b04 = bands['B04']['data'][row, col]
        b8a = bands['B8A']['data'][row, col]
        b11 = bands['B11']['data'][row, col]
        b12 = bands['B12']['data'][row, col]
        
        # Calculate indices
        eps = 1e-10
        ndvi = (b8a - b04) / (b8a + b04 + eps)
        ndwi = (b03 - b8a) / (b03 + b8a + eps)
        mndwi = (b03 - b11) / (b03 + b11 + eps)
        ndbi = (b11 - b8a) / (b11 + b8a + eps)
        
        # Get classification at this location
        class_row, class_col = rasterio.transform.rowcol(class_transform, point.x, point.y)
        if 0 <= class_row < classification.shape[0] and 0 <= class_col < classification.shape[1]:
            class_id = classification[class_row, class_col]
            class_names = {0: 'Water', 1: 'Wetland', 2: 'Built-up', 3: 'Forest', 4: 'Cropland', 5: 'Barren'}
            class_name = class_names.get(class_id, 'Unknown')
        else:
            class_name = 'OutOfBounds'
        
        results.append({
            'Region': region_name,
            'Lat': point.y,
            'Lon': point.x,
            'B02_Blue': b02,
            'B03_Green': b03,
            'B04_Red': b04,
            'B8A_NIR': b8a,
            'B11_SWIR1': b11,
            'B12_SWIR2': b12,
            'NDVI': ndvi,
            'NDWI': ndwi,
            'MNDWI': mndwi,
            'NDBI': ndbi,
            'Classified_As': class_name
        })
        
        print(f"      B02={b02:.4f}, B03={b03:.4f}, B04={b04:.4f}")
        print(f"      B8A={b8a:.4f}, B11={b11:.4f}, B12={b12:.4f}")
        print(f"      NDVI={ndvi:.4f}, MNDWI={mndwi:.4f}")
        print(f"      Classified as: {class_name}")
    else:
        print(f"      Out of bounds")

# Save results
print("\n4. Saving results...")
df = pd.DataFrame(results)
output_path = Path("outputs/experimental/pixel_samples.csv")
df.to_csv(output_path, index=False, float_format='%.4f')
print(f"   Saved: {output_path}")

# Analyze classification issue
print("\n" + "="*80)
print("DIAGNOSTIC SUMMARY")
print("="*80)

lake_samples = df[df['Region'].str.contains('Lake')]
if not lake_samples.empty:
    print("\nLake region samples:")
    print(f"  MNDWI range: {lake_samples['MNDWI'].min():.4f} to {lake_samples['MNDWI'].max():.4f}")
    print(f"  NDVI range: {lake_samples['NDVI'].min():.4f} to {lake_samples['NDVI'].max():.4f}")
    print(f"  NIR (B8A) range: {lake_samples['B8A_NIR'].min():.4f} to {lake_samples['B8A_NIR'].max():.4f}")
    print(f"  SWIR1 (B11) range: {lake_samples['B11_SWIR1'].min():.4f} to {lake_samples['B11_SWIR1'].max():.4f}")
    
    print("\nClassification breakdown inside lake:")
    for class_name in lake_samples['Classified_As'].unique():
        count = (lake_samples['Classified_As'] == class_name).sum()
        print(f"  {class_name}: {count} sample(s)")
    
    print("\nCurrent thresholds:")
    print("  Water: MNDWI > 0.3 AND NDVI < 0.2")
    print("  Wetland: 0.1 < MNDWI <= 0.3 AND 0.1 < NDVI < 0.4")
    print("  Forest: NDVI > 0.4")
    
    # Check which samples fail water test
    print("\nWhy samples are NOT classified as water:")
    for _, row in lake_samples.iterrows():
        region = row['Region']
        mndwi = row['MNDWI']
        ndvi = row['NDVI']
        
        reasons = []
        if mndwi <= 0.3:
            reasons.append(f"MNDWI={mndwi:.4f} <= 0.3")
        if ndvi >= 0.2:
            reasons.append(f"NDVI={ndvi:.4f} >= 0.2")
        
        if reasons:
            print(f"  {region}: {', '.join(reasons)}")

print("\n" + "="*80)
