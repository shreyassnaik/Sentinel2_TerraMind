"""Verify Bellandur Lake boundary alignment and input data."""
import sys
from pathlib import Path
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

print("="*80)
print("VERIFYING BELLANDUR BOUNDARY AND INPUT DATA")
print("="*80)

# 1. Load boundary
print("\n1. Loading boundary...")
boundary_path = Path("data/boundaries/bellandur_lake.geojson")
gdf = gpd.read_file(boundary_path)

print(f"   Path: {boundary_path}")
print(f"   Name: {gdf.iloc[0]['name']}")
print(f"   Area: {gdf.iloc[0]['area_hectares']:.2f} ha")
print(f"   CRS: {gdf.crs}")
bounds = gdf.total_bounds
print(f"   Bounds: [{bounds[0]:.4f}, {bounds[1]:.4f}, {bounds[2]:.4f}, {bounds[3]:.4f}]")

# 2. Check input bands
print("\n2. Checking 2026 input bands...")
band_dir = Path("data/raw/sentinel2/2026")
bands = ['B02', 'B03', 'B04', 'B8A', 'B11', 'B12']

band_info = {}
for band in bands:
    files = list(band_dir.glob(f"*{band}*.tiff"))
    if files:
        filepath = files[0]
        with rasterio.open(filepath) as src:
            band_info[band] = {
                'path': filepath,
                'crs': src.crs,
                'shape': src.shape,
                'transform': src.transform,
                'bounds': src.bounds,
                'nodata': src.nodata,
                'dtype': src.dtypes[0]
            }
            
            # Sample data
            data = src.read(1)
            valid_data = data[data != src.nodata] if src.nodata else data
            
            print(f"   {band}: shape={src.shape}, CRS={src.crs}")
            print(f"        Range: [{valid_data.min():.4f}, {valid_data.max():.4f}]")
            print(f"        Mean: {valid_data.mean():.4f}, Std: {valid_data.std():.4f}")

# 3. Check RGB overlay
print("\n3. Creating boundary overlay on RGB image...")
rgb_path = Path("data/raw/sentinel2/2026/2026-11-23-00_00_2026-11-23-23_59_Sentinel-2_L2A_True_color.tiff")

with rasterio.open(rgb_path) as src:
    rgb = src.read([1, 2, 3])
    rgb = np.transpose(rgb, (1, 2, 0))
    rgb_enhanced = np.clip(rgb * 3, 0, 1)
    
    # Reproject boundary to image CRS
    gdf_reproj = gdf.to_crs(src.crs)
    
    fig, ax = plt.subplots(figsize=(12, 10))
    ax.imshow(rgb_enhanced, extent=[src.bounds.left, src.bounds.right, 
                                     src.bounds.bottom, src.bounds.top])
    gdf_reproj.boundary.plot(ax=ax, color='red', linewidth=3, label='Lake Boundary')
    
    ax.set_title('2026 Satellite Image + Bellandur Lake Boundary\n(Red line = approximate boundary)', 
                 fontsize=14, fontweight='bold')
    ax.set_xlabel('Longitude')
    ax.set_ylabel('Latitude')
    ax.legend(loc='upper right')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    output_path = Path("outputs/experimental")
    output_path.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path / "boundary_verification.png", dpi=150, bbox_inches='tight')
    print(f"   Saved: {output_path / 'boundary_verification.png'}")

# 4. Check classification alignment
print("\n4. Checking classification raster alignment...")
class_2026_path = Path("outputs/land_cover_2026_improved.tif")

with rasterio.open(class_2026_path) as src:
    print(f"   Classification CRS: {src.crs}")
    print(f"   Shape: {src.shape}")
    print(f"   Bounds: {src.bounds}")
    print(f"   Transform: {src.transform}")
    print(f"   NoData: {src.nodata}")
    
    # Check if boundary overlaps classification
    gdf_class = gdf.to_crs(src.crs)
    class_bounds = src.bounds
    boundary_bounds = gdf_class.total_bounds
    
    overlap_check = (
        boundary_bounds[0] < class_bounds.right and
        boundary_bounds[2] > class_bounds.left and
        boundary_bounds[1] < class_bounds.top and
        boundary_bounds[3] > class_bounds.bottom
    )
    print(f"   Boundary overlaps classification: {overlap_check}")

# 5. Inspect classifier code
print("\n5. Inspecting classifier thresholds...")
classifier_path = Path("segmentation_inference_improved.py")

if classifier_path.exists():
    with open(classifier_path, 'r') as f:
        lines = f.readlines()
    
    # Find threshold definitions
    in_function = False
    for i, line in enumerate(lines):
        if 'def run_segmentation_improved' in line:
            in_function = True
        elif in_function:
            if 'mndwi' in line.lower() or 'ndvi' in line.lower() or 'ndwi' in line.lower():
                print(f"   Line {i+1}: {line.strip()}")
            if 'return prediction' in line:
                break
else:
    print(f"   Classifier not found: {classifier_path}")

print("\n" + "="*80)
print("VERIFICATION COMPLETE")
print("="*80)
print("\nCheck outputs/experimental/boundary_verification.png")
print("to verify boundary alignment with visible lake shoreline.")
