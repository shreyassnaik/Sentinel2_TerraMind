"""ML inference using anjanid/land-cover-ca pretrained model."""
import argparse
import json
from pathlib import Path
import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject
from rasterio import features
import torch

# Model configuration from anjanid/land-cover-ca
REQUIRED_BANDS = ['B02', 'B03', 'B04', 'B8A', 'B11', 'B12']
BAND_NAMES = ['BLUE', 'GREEN', 'RED', 'NIR_NARROW', 'SWIR_1', 'SWIR_2']
CLASS_NAMES = ['forest', 'cropland', 'built_up', 'water', 'wetland', 'other']
TARGET_RESOLUTION = 30  # meters

MODEL_DIR = Path("models/land_cover_ca_v2")


def load_and_stack_bands(data_dir, bands=REQUIRED_BANDS):
    """Load all required bands and stack them."""
    data_dir = Path(data_dir)
    
    print(f"Loading bands from: {data_dir}")
    band_arrays = []
    metadata = None
    
    for band_name in bands:
        files = list(data_dir.glob(f"*{band_name}*.tiff")) + list(data_dir.glob(f"*{band_name}*.tif"))
        if not files:
            raise FileNotFoundError(f"Band {band_name} not found in {data_dir}")
        
        filepath = files[0]
        print(f"  Loading {band_name}: {filepath.name}")
        
        with rasterio.open(filepath) as src:
            data = src.read(1)
            band_arrays.append(data)
            
            if metadata is None:
                metadata = {
                    'crs': src.crs,
                    'transform': src.transform,
                    'shape': src.shape,
                    'bounds': src.bounds,
                    'nodata': src.nodata
                }
    
    stacked = np.stack(band_arrays, axis=0)
    print(f"Stacked shape: {stacked.shape}")
    
    return stacked, metadata


def resample_to_utm_30m(stacked, metadata):
    """Resample from geographic coordinates to UTM 30m resolution."""
    print(f"\nResampling to 30m UTM...")
    
    dst_crs = 'EPSG:32643'  # UTM 43N for Bengaluru
    
    transform, width, height = calculate_default_transform(
        metadata['crs'],
        dst_crs,
        stacked.shape[2],
        stacked.shape[1],
        *metadata['bounds'],
        resolution=TARGET_RESOLUTION
    )
    
    print(f"  Source: {stacked.shape[1]}x{stacked.shape[2]} pixels")
    print(f"  Target: {height}x{width} pixels @ {TARGET_RESOLUTION}m")
    
    resampled = np.zeros((stacked.shape[0], height, width), dtype=stacked.dtype)
    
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
    
    utm_metadata = {
        'crs': dst_crs,
        'transform': transform,
        'shape': (height, width),
        'width': width,
        'height': height
    }
    
    return resampled, utm_metadata


def normalize_bands_ml(stacked, norm_stats):
    """Normalize bands using model's normalization statistics."""
    print(f"\nNormalizing bands using ML model stats...")
    
    means = np.array(norm_stats['mean']).reshape(-1, 1, 1)
    stds = np.array(norm_stats['std']).reshape(-1, 1, 1)
    
    # Replace nodata (0) with 0 before normalization (as per model docs)
    normalized = (stacked - means) / (stds + 1e-8)
    
    return normalized.astype(np.float32)


def load_ml_model():
    """Load the pretrained ML model."""
    print(f"\nLoading ML model from {MODEL_DIR}...")
    
    # Load normalization stats
    norm_stats_path = MODEL_DIR / "norm_stats.json"
    with open(norm_stats_path, 'r') as f:
        norm_stats = json.load(f)
    
    print(f"  Bands: {norm_stats['bands']}")
    print(f"  Classes: {norm_stats['classes']}")
    
    try:
        from terratorch.tasks import SemanticSegmentationTask
        from safetensors.torch import load_file
        import yaml
        
        # Load config
        config_path = MODEL_DIR / "terratorch_config.yaml"
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        print(f"  Creating model task...")
        
        # Create task WITHOUT loading pretrained backbone
        # (we'll load full model weights including backbone)
        model_config = config['model']['init_args']
        model_args = model_config['model_args']
        
        # Remove backbone loading args
        model_args_clean = {
            'backbone': 'prithvi_eo_v2_300',
            'backbone_bands': model_args['backbone_bands'],
            'backbone_pretrained': False,  # Don't load base weights
            'decoder': model_args['decoder'],
            'decoder_channels': model_args['decoder_channels'],
            'necks': model_args['necks'],
            'num_classes': model_args['num_classes']
        }
        
        task = SemanticSegmentationTask(
            model_factory=model_config['model_factory'],
            model_args=model_args_clean,
            loss=model_config['loss'],
            class_names=model_config['class_names'],
            class_weights=model_config['class_weights'],  # Include class weights
            ignore_index=model_config['ignore_index']
        )
        
        # Load full model weights
        weights_path = MODEL_DIR / "land_cover_ca_v2_fp16.safetensors"
        print(f"  Loading weights from {weights_path.name}...")
        
        state_dict = load_file(str(weights_path))
        
        # Convert fp16 to fp32
        state_dict_fp32 = {k: v.float() if v.dtype == torch.float16 else v 
                           for k, v in state_dict.items()}
        
        # Load weights (allow extra keys like criterion.weight)
        task.load_state_dict(state_dict_fp32, strict=False)
        
        task.eval()
        print(f"  Model loaded successfully!")
        
        return task, norm_stats
        
    except ImportError as e:
        print(f"\n  ERROR: Missing dependency: {e}")
        print(f"  Please install: pip install terratorch safetensors pyyaml")
        raise
    except Exception as e:
        print(f"\n  ERROR loading model: {e}")
        raise


def run_ml_inference(image_tensor, model):
    """Run ML model inference."""
    print(f"\n[ML INFERENCE] Using pretrained anjanid/land-cover-ca model")
    print(f"  Model: Prithvi-EO-2.0-300M fine-tuned for land cover")
    print(f"  Training: 636 chips from Ontario, Canada (Lake Simcoe)")
    print(f"  Test IoU: 0.5145 (whole block), 0.4040 (shoreline)")
    
    with torch.no_grad():
        # Input: (batch, channels, height, width)
        output = model(image_tensor)
        
        # Extract logits from ModelOutput
        if hasattr(output, 'output'):
            logits = output.output
        elif isinstance(output, dict) and 'output' in output:
            logits = output['output']
        else:
            logits = output
        
        # Get class predictions
        prediction = torch.argmax(logits, dim=1).squeeze().cpu().numpy()
    
    # Print class statistics
    unique, counts = np.unique(prediction, return_counts=True)
    print(f"\n  Classification results:")
    for cls, cnt in zip(unique, counts):
        pct = 100 * cnt / prediction.size
        print(f"    {cls}: {CLASS_NAMES[cls]:12s} - {cnt:7,} pixels ({pct:5.2f}%)")
    
    return prediction.astype(np.uint8)


def save_geotiff(prediction, metadata, output_path):
    """Save prediction as GeoTIFF."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"\nSaving GeoTIFF: {output_path}")
    
    with rasterio.open(
        output_path,
        'w',
        driver='GTiff',
        height=metadata['height'],
        width=metadata['width'],
        count=1,
        dtype=prediction.dtype,
        crs=metadata['crs'],
        transform=metadata['transform'],
        compress='lzw'
    ) as dst:
        dst.write(prediction, 1)
    
    print(f"  Saved: {output_path}")


def prediction_to_geojson(prediction, transform, crs, output_path):
    """Convert prediction raster to GeoJSON polygons."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"\nGenerating GeoJSON: {output_path}")
    
    geojson = {
        "type": "FeatureCollection",
        "crs": {
            "type": "name",
            "properties": {"name": str(crs)}
        },
        "features": []
    }
    
    # Vectorize each class
    for class_id in range(len(CLASS_NAMES)):
        mask = (prediction == class_id).astype(np.uint8)
        
        if mask.sum() == 0:
            continue
        
        shapes = list(features.shapes(mask, mask=mask, transform=transform))
        
        for geom, value in shapes:
            if value == 1:
                feature = {
                    "type": "Feature",
                    "properties": {
                        "class_id": int(class_id),
                        "class_name": CLASS_NAMES[class_id]
                    },
                    "geometry": geom
                }
                geojson["features"].append(feature)
    
    with open(output_path, 'w') as f:
        json.dump(geojson, f, indent=2)
    
    print(f"  Features: {len(geojson['features'])}")
    print(f"  Saved: {output_path}")


def main():
    parser = argparse.ArgumentParser(description='Land-cover classification using ML model')
    parser.add_argument('--input', type=str, required=True, help='Input directory with Sentinel-2 bands')
    parser.add_argument('--output', type=str, required=True, help='Output GeoTIFF path')
    parser.add_argument('--geojson', type=str, help='Optional GeoJSON output path')
    
    args = parser.parse_args()
    
    print("="*80)
    print("LAND-COVER CLASSIFICATION - ML MODEL")
    print("="*80)
    
    # Load ML model
    model, norm_stats = load_ml_model()
    
    # Load and stack bands
    stacked, metadata = load_and_stack_bands(args.input)
    
    # Resample to 30m UTM
    resampled, utm_metadata = resample_to_utm_30m(stacked, metadata)
    
    # Normalize using ML model's statistics
    normalized = normalize_bands_ml(resampled, norm_stats)
    
    # Prepare tensor
    tensor = torch.from_numpy(normalized).unsqueeze(0)  # Add batch dimension
    
    # Run ML inference
    prediction = run_ml_inference(tensor, model)
    
    # Save GeoTIFF
    save_geotiff(prediction, utm_metadata, args.output)
    
    # Save GeoJSON if requested
    if args.geojson:
        prediction_to_geojson(
            prediction,
            utm_metadata['transform'],
            utm_metadata['crs'],
            args.geojson
        )
    
    # Save metadata JSON
    json_path = Path(args.output).with_suffix('.json')
    metadata_out = {
        'class_names': CLASS_NAMES,
        'crs': str(utm_metadata['crs']),
        'resolution_m': TARGET_RESOLUTION,
        'shape': prediction.shape,
        'method': 'ML inference (anjanid/land-cover-ca)',
        'model': 'Prithvi-EO-2.0-300M fine-tuned',
        'training_location': 'Lake Simcoe, Ontario, Canada',
        'test_iou': 0.5145
    }
    
    # Add class statistics
    unique, counts = np.unique(prediction, return_counts=True)
    class_stats = {}
    for cls, cnt in zip(unique, counts):
        class_stats[CLASS_NAMES[cls]] = {
            'pixels': int(cnt),
            'percentage': float(100 * cnt / prediction.size)
        }
    metadata_out['class_distribution'] = class_stats
    
    with open(json_path, 'w') as f:
        json.dump(metadata_out, f, indent=2)
    
    print(f"\nMetadata: {json_path}")
    print("="*80)
    print("ML CLASSIFICATION COMPLETE")
    print("="*80)


if __name__ == '__main__':
    main()
