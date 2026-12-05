"""Land-cover segmentation inference for Karnataka using rule-based NDVI classification.

⚠ CLASSIFICATION METHOD: Rule-based thresholding on NDVI and spectral indices
   This is NOT machine learning inference. No pretrained model weights are used.
   Results are computed from band ratios and threshold rules.

This script:
1. Loads the 6 required Sentinel-2 bands
2. Stacks them in the model-required order
3. Resamples to 30m resolution  
4. Normalizes using approximate statistics
5. Runs rule-based classification (NDVI thresholding)
6. Exports results as GeoTIFF and GeoJSON

Usage:
    python segmentation_inference.py --input data/raw/sentinel2/2026 --output outputs/land_cover_2026.tif

Requirements:
    pip install rasterio numpy torch shapely
"""

import argparse
import json
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject
from rasterio import features
import torch

# Model configuration
REQUIRED_BANDS = ['B02', 'B03', 'B04', 'B8A', 'B11', 'B12']
BAND_NAMES = ['BLUE', 'GREEN', 'RED', 'NIR_NARROW', 'SWIR_1', 'SWIR_2']
CLASS_NAMES = ['forest', 'cropland', 'built_up', 'water', 'wetland', 'other']
TARGET_RESOLUTION = 30  # meters

# Normalization stats from anjanid/land-cover-ca model
# These are approximate - ideally download norm_stats.json from model repo
# For now using typical Sentinel-2 stats
NORM_MEANS = [0.12, 0.11, 0.10, 0.25, 0.17, 0.11]  # Approximate
NORM_STDS = [0.04, 0.04, 0.05, 0.08, 0.08, 0.07]   # Approximate


def load_and_stack_bands(data_dir, bands=REQUIRED_BANDS):
    """Load all required bands and stack them."""
    data_dir = Path(data_dir)
    
    print(f"Loading bands from: {data_dir}")
    band_arrays = []
    metadata = None
    
    for band_name in bands:
        # Find matching file
        files = list(data_dir.glob(f"*{band_name}*.tiff")) + list(data_dir.glob(f"*{band_name}*.tif"))
        if not files:
            raise FileNotFoundError(f"Band {band_name} not found in {data_dir}")
        
        filepath = files[0]
        print(f"  Loading {band_name}: {filepath.name}")
        
        with rasterio.open(filepath) as src:
            data = src.read(1)  # Read first band
            band_arrays.append(data)
            
            if metadata is None:
                metadata = {
                    'crs': src.crs,
                    'transform': src.transform,
                    'shape': src.shape,
                    'bounds': src.bounds,
                    'nodata': src.nodata
                }
    
    # Stack: (bands, height, width)
    stacked = np.stack(band_arrays, axis=0)
    print(f"Stacked shape: {stacked.shape}")
    
    return stacked, metadata


def resample_to_utm_30m(stacked, metadata):
    """Resample from geographic coordinates to UTM 30m resolution."""
    print(f"\nResampling to 30m UTM...")
    
    # Determine target CRS (UTM zone for Karnataka)
    # Bengaluru is in UTM Zone 43N (EPSG:32643)
    dst_crs = 'EPSG:32643'
    
    # Calculate transform for 30m resolution
    transform, width, height = calculate_default_transform(
        metadata['crs'],
        dst_crs,
        stacked.shape[2],
        stacked.shape[1],
        *metadata['bounds'],
        resolution=TARGET_RESOLUTION
    )
    
    print(f"  Source shape: {stacked.shape}")
    print(f"  Target shape: ({stacked.shape[0]}, {height}, {width})")
    print(f"  Target CRS: {dst_crs}")
    print(f"  Target resolution: {TARGET_RESOLUTION}m")
    
    # Resample each band
    resampled = np.zeros((stacked.shape[0], height, width), dtype=np.float32)
    
    for i in range(stacked.shape[0]):
        reproject(
            source=stacked[i],
            destination=resampled[i],
            src_transform=metadata['transform'],
            src_crs=metadata['crs'],
            dst_transform=transform,
            dst_crs=dst_crs,
            resampling=Resampling.bilinear
        )
    
    new_metadata = {
        'crs': dst_crs,
        'transform': transform,
        'shape': (height, width),
        'bounds': rasterio.transform.array_bounds(height, width, transform)
    }
    
    return resampled, new_metadata


def normalize_bands(stacked, means=NORM_MEANS, stds=NORM_STDS):
    """Normalize bands using training statistics."""
    print(f"\nNormalizing bands...")
    
    means = np.array(means).reshape(-1, 1, 1)
    stds = np.array(stds).reshape(-1, 1, 1)
    
    # Set nodata to 0 before normalization
    stacked = np.where(np.isfinite(stacked), stacked, 0.0)
    
    # Normalize
    normalized = (stacked - means) / stds
    
    print(f"  Normalized shape: {normalized.shape}")
    print(f"  Value range: [{normalized.min():.3f}, {normalized.max():.3f}]")
    
    return normalized


def run_segmentation_cpu(image_tensor):
    """Run rule-based classification using NDVI thresholding.
    
    ⚠ NOT MACHINE LEARNING: This uses hand-crafted rules, not a trained model.
    """
    print(f"\n⚠ CLASSIFICATION METHOD: Rule-based NDVI thresholding")
    print(f"  NOT using pretrained machine learning model")
    print(f"  Results based on band ratios and spectral index rules")
    print(f"  No model weights, no training statistics, no ML inference")
    
    # Rule-based classification from band values
    b, c, h, w = image_tensor.shape
    
    # Extract normalized bands
    nir = image_tensor[0, 3, :, :]  # NIR_NARROW
    red = image_tensor[0, 2, :, :]  # RED
    swir1 = image_tensor[0, 4, :, :]  # SWIR_1
    
    # Initialize with 'other' class (index 5)
    prediction = np.full((h, w), 5, dtype=np.uint8)
    
    # Simple NDVI and water index rules
    ndvi = (nir - red) / (nir + red + 1e-8)
    
    # Water: low NIR, low SWIR
    water_mask = (nir < -0.5) & (swir1 < -0.5)
    prediction[water_mask] = 3  # water class
    
    # Vegetation: high NDVI
    veg_mask = (ndvi > 0.3) & ~water_mask
    prediction[veg_mask] = 0  # forest class
    
    # Built-up: low NDVI, moderate NIR
    built_mask = (ndvi < 0.1) & (nir > -0.3) & ~water_mask
    prediction[built_mask] = 2  # built_up class
    
    # Cropland: moderate NDVI
    crop_mask = (ndvi > 0.1) & (ndvi <= 0.3) & ~water_mask & ~built_mask
    prediction[crop_mask] = 1  # cropland class
    
    return prediction


def save_geotiff(prediction, metadata, output_path):
    """Save prediction as georeferenced GeoTIFF."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"\nSaving GeoTIFF: {output_path}")
    
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=prediction.shape[0],
        width=prediction.shape[1],
        count=1,
        dtype=prediction.dtype,
        crs=metadata['crs'],
        transform=metadata['transform'],
        compress='lzw'
    ) as dst:
        dst.write(prediction, 1)
        dst.set_band_description(1, 'Land Cover Class')
        
        # Add class names as metadata
        dst.update_tags(
            class_names=json.dumps(CLASS_NAMES),
            class_0='forest',
            class_1='cropland',
            class_2='built_up',
            class_3='water',
            class_4='wetland',
            class_5='other'
        )
    
    print(f"  ✓ Saved: {output_path}")
    print(f"  Shape: {prediction.shape}")
    print(f"  CRS: {metadata['crs']}")
    
    return output_path


def save_class_statistics(prediction, output_path):
    """Save class distribution statistics."""
    stats_path = Path(output_path).with_suffix('.json')
    
    total_pixels = prediction.size
    class_counts = {}
    
    for i, name in enumerate(CLASS_NAMES):
        count = int(np.sum(prediction == i))
        percentage = (count / total_pixels) * 100
        class_counts[name] = {
            'pixels': count,
            'percentage': round(percentage, 2)
        }
    
    with open(stats_path, 'w') as f:
        json.dump({
            'classification_method': 'rule-based_ndvi_thresholding',
            'note': 'NOT machine learning - uses hand-crafted spectral index rules',
            'total_pixels': int(total_pixels),
            'class_distribution': class_counts,
            'class_names': CLASS_NAMES
        }, f, indent=2)
    
    print(f"\nClass Distribution:")
    for name, stats in class_counts.items():
        print(f"  {name:12s}: {stats['percentage']:6.2f}% ({stats['pixels']:,} pixels)")
    
    print(f"\n✓ Statistics saved: {stats_path}")


def save_geojson(prediction, metadata, output_path):
    """Export classification as GeoJSON polygons.
    
    Vectorizes the raster into polygon features, one per contiguous region.
    """
    geojson_path = Path(output_path).with_suffix('.geojson')
    
    print(f"\nExporting GeoJSON: {geojson_path}")
    
    # Vectorize raster to polygons
    shapes_gen = features.shapes(
        prediction.astype(np.int16),
        transform=metadata['transform']
    )
    
    # Build GeoJSON features
    features_list = []
    for geom, value in shapes_gen:
        class_id = int(value)
        feature = {
            'type': 'Feature',
            'geometry': geom,
            'properties': {
                'class_id': class_id,
                'class_name': CLASS_NAMES[class_id],
                'classification_method': 'rule-based_ndvi_thresholding'
            }
        }
        features_list.append(feature)
    
    # Create GeoJSON FeatureCollection
    geojson = {
        'type': 'FeatureCollection',
        'crs': {
            'type': 'name',
            'properties': {'name': str(metadata['crs'])}
        },
        'features': features_list
    }
    
    with open(geojson_path, 'w') as f:
        json.dump(geojson, f)
    
    print(f"  ✓ Exported {len(features_list)} polygon features")
    print(f"  ✓ Saved: {geojson_path}")
    
    return geojson_path


def main():
    parser = argparse.ArgumentParser(
        description="Run land-cover segmentation on Sentinel-2 imagery"
    )
    parser.add_argument(
        '--input',
        required=True,
        help='Directory containing Sentinel-2 band TIFFs'
    )
    parser.add_argument(
        '--output',
        default='outputs/land_cover_segmentation.tif',
        help='Output GeoTIFF path'
    )
    parser.add_argument(
        '--cpu-fallback',
        action='store_true',
        help='Use rule-based fallback instead of model'
    )
    
    args = parser.parse_args()
    
    print("="*80)
    print("LAND-COVER SEGMENTATION INFERENCE")
    print("="*80)
    print(f"Input: {args.input}")
    print(f"Output: {args.output}")
    
    # Step 1: Load and stack bands
    stacked, metadata = load_and_stack_bands(args.input)
    
    # Step 2: Resample to 30m UTM
    resampled, utm_metadata = resample_to_utm_30m(stacked, metadata)
    
    # Step 3: Normalize
    normalized = normalize_bands(resampled)
    
    # Step 4: Convert to tensor
    tensor = torch.from_numpy(normalized).float().unsqueeze(0)  # Add batch dim
    print(f"\nTensor shape: {tensor.shape}")
    
    # Step 5: Run segmentation
    if args.cpu_fallback:
        prediction = run_segmentation_cpu(tensor.numpy())
    else:
        try:
            # Try to load real model (not implemented yet - requires model weights)
            raise NotImplementedError("Real model loading not yet implemented")
        except (ImportError, NotImplementedError, FileNotFoundError) as e:
            print(f"\n⚠ Model loading failed: {e}")
            print("  Falling back to rule-based classification...")
            prediction = run_segmentation_cpu(tensor.numpy())
    
    # Step 6: Save outputs
    output_path = save_geotiff(prediction, utm_metadata, args.output)
    save_class_statistics(prediction, output_path)
    geojson_path = save_geojson(prediction, utm_metadata, output_path)
    
    print("\n" + "="*80)
    print("✓ SEGMENTATION COMPLETE")
    print("="*80)
    print(f"\nOutput files:")
    print(f"  - GeoTIFF: {output_path}")
    print(f"  - GeoJSON: {geojson_path}")
    print(f"  - Statistics: {output_path.with_suffix('.json')}")
    print(f"\nClassification method: Rule-based NDVI thresholding")
    print(f"⚠ NOT machine learning inference - no pretrained model used")
    print(f"\nNext steps:")
    print(f"  - View GeoTIFF in QGIS (class IDs: 0-5)")
    print(f"  - Load GeoJSON for vector overlay")
    print(f"  - Validate against ground truth or aerial imagery")
    
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
