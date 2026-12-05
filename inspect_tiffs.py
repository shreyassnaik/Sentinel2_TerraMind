"""Inspect downloaded Sentinel-2 TIFFs."""
import rasterio
from pathlib import Path

data_dir = Path("data/raw/sentinel2/2026")
bands = ['B02', 'B03', 'B04', 'B8A', 'B11', 'B12']

print("Sentinel-2 Band Metadata")
print("=" * 80)

for band in bands:
    files = list(data_dir.glob(f"*{band}*.tiff"))
    if files:
        filepath = files[0]
        with rasterio.open(filepath) as src:
            print(f"\n{band}:")
            print(f"  File: {filepath.name}")
            print(f"  CRS: {src.crs}")
            print(f"  Shape: {src.shape} (H x W)")
            print(f"  Count: {src.count} band(s)")
            print(f"  Dtype: {src.dtypes[0]}")
            print(f"  Nodata: {src.nodata}")
            print(f"  Resolution: {src.res} (X, Y)")
            print(f"  Bounds: {src.bounds}")
            
            # Sample pixel values
            data = src.read(1, window=((0, min(10, src.height)), (0, min(10, src.width))))
            print(f"  Sample values (10x10): min={data.min()}, max={data.max()}, mean={data.mean():.2f}")
