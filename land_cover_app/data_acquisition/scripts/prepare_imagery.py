#!/usr/bin/env python3
"""
Prepare downloaded Sentinel-2 imagery for land-cover classification.

This script:
- Clips full scenes to study area
- Resamples 20m bands to 10m resolution
- Stacks required bands in correct order
- Preserves geospatial metadata
- Validates output integrity

Usage:
    python prepare_imagery.py --scene-id <SCENE_ID>
    python prepare_imagery.py --scene-id <SCENE_ID> --no-clip
    python prepare_imagery.py --all-scenes

Output:
    data/processed/sentinel2/<scene_id>_6band.tif
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import yaml
    import numpy as np
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.warp import reproject, calculate_default_transform
    from rasterio.windows import from_bounds
    from shapely.geometry import box
except ImportError as e:
    print(f"ERROR: Missing required package: {e}")
    print("Install dependencies: pip install -r requirements-data.txt")
    sys.exit(1)


class ImageryPreparator:
    """Prepare Sentinel-2 imagery for processing."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize with configuration."""
        self.config_path = Path(config_path)
        self.config = self._load_config()
        
    def _load_config(self) -> Dict:
        """Load configuration."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def get_aoi_bounds(self) -> Tuple[float, float, float, float]:
        """Get study area bounds with optional buffer."""
        bbox = self.config['study_area']['bbox']
        buffer_m = self.config['processing'].get('aoi_buffer_m', 0)
        
        if buffer_m > 0:
            # Simple buffer in degrees (approximate)
            # 1 degree ≈ 111 km, so buffer_degrees = buffer_m / 111000
            buffer_deg = buffer_m / 111000
            return (
                bbox[0] - buffer_deg,
                bbox[1] - buffer_deg,
                bbox[2] + buffer_deg,
                bbox[3] + buffer_deg
            )
        
        return tuple(bbox)
    
    def find_scene_data(self, scene_id: str) -> Optional[Path]:
        """Locate downloaded scene directory."""
        raw_dir = Path(self.config['output']['data_dir']) / self.config['output']['raw_dir']
        scene_dir = raw_dir / scene_id
        
        if not scene_dir.exists():
            return None
        
        # Check for download manifest
        manifest_path = scene_dir / 'download_manifest.json'
        if manifest_path.exists():
            with open(manifest_path, 'r') as f:
                manifest = json.load(f)
            if not manifest.get('success'):
                raise ValueError(f"Scene download incomplete: {scene_id}")
        
        return scene_dir
    
    def load_band(
        self, 
        band_path: Path, 
        target_resolution: int = 10,
        bounds: Optional[Tuple] = None
    ) -> Tuple[np.ndarray, Dict]:
        """
        Load and optionally resample/clip a band.
        
        Args:
            band_path: Path to band GeoTIFF
            target_resolution: Target resolution in meters
            bounds: Clip bounds (west, south, east, north) in source CRS
        
        Returns:
            Tuple of (array, metadata)
        """
        with rasterio.open(band_path) as src:
            # Get source resolution
            src_resolution = abs(src.transform[0])
            
            # Determine if resampling needed
            needs_resample = abs(src_resolution - target_resolution) > 0.1
            
            # Calculate window if bounds provided
            window = None
            if bounds:
                window = from_bounds(*bounds, transform=src.transform)
            
            # Read data
            if window:
                data = src.read(1, window=window)
                transform = src.window_transform(window)
            else:
                data = src.read(1)
                transform = src.transform
            
            # Resample if needed
            if needs_resample:
                # Calculate new dimensions
                scale_factor = src_resolution / target_resolution
                new_height = int(data.shape[0] * scale_factor)
                new_width = int(data.shape[1] * scale_factor)
                
                # Prepare output array
                resampled = np.empty((new_height, new_width), dtype=data.dtype)
                
                # Reproject
                reproject(
                    source=data,
                    destination=resampled,
                    src_transform=transform,
                    dst_transform=rasterio.transform.from_origin(
                        transform[2],  # west
                        transform[5],  # north
                        target_resolution,
                        target_resolution
                    ),
                    src_crs=src.crs,
                    dst_crs=src.crs,
                    resampling=Resampling.bilinear
                )
                
                data = resampled
                transform = rasterio.transform.from_origin(
                    transform[2],
                    transform[5],
                    target_resolution,
                    target_resolution
                )
            
            metadata = {
                'crs': src.crs,
                'transform': transform,
                'nodata': src.nodata,
                'height': data.shape[0],
                'width': data.shape[1],
                'dtype': data.dtype
            }
            
            return data, metadata
    
    def stack_bands(
        self,
        scene_dir: Path,
        output_path: Path,
        clip_to_aoi: bool = True
    ) -> Dict:
        """
        Stack required bands into a single GeoTIFF.
        
        Args:
            scene_dir: Directory containing downloaded bands
            output_path: Output path for stacked GeoTIFF
            clip_to_aoi: Clip to study area bounds
        
        Returns:
            Processing metadata dictionary
        """
        required_bands = self.config['sentinel2']['required_bands']
        target_resolution = self.config['sentinel2']['target_resolution']
        
        print(f"\nPreparing {len(required_bands)}-band stack...")
        print(f"  Required bands: {', '.join(required_bands)}")
        print(f"  Target resolution: {target_resolution}m")
        
        # Get clip bounds if requested
        bounds = None
        if clip_to_aoi:
            # Need to convert AOI bounds to scene CRS
            # For simplicity, assuming UTM 43N (EPSG:32643) for Karnataka
            # In production, should detect from first band
            bounds_wgs84 = self.get_aoi_bounds()
            print(f"  Clipping to AOI: {bounds_wgs84}")
            
            # Read first band to get CRS
            first_band_path = scene_dir / f"{required_bands[0]}.tif"
            with rasterio.open(first_band_path) as src:
                scene_crs = src.crs
                
                # Transform bounds to scene CRS
                from rasterio.warp import transform_bounds
                bounds = transform_bounds('EPSG:4326', scene_crs, *bounds_wgs84)
        
        # Load and stack bands
        band_arrays = []
        metadata = None
        
        for band_name in required_bands:
            band_path = scene_dir / f"{band_name}.tif"
            
            if not band_path.exists():
                raise FileNotFoundError(f"Band file not found: {band_path}")
            
            print(f"  Loading {band_name}...")
            
            array, band_meta = self.load_band(band_path, target_resolution, bounds)
            band_arrays.append(array)
            
            # Store metadata from first band
            if metadata is None:
                metadata = band_meta
            else:
                # Verify all bands match
                if array.shape != (metadata['height'], metadata['width']):
                    raise ValueError(f"Band {band_name} shape mismatch: {array.shape} vs expected {(metadata['height'], metadata['width'])}")
        
        # Stack into 3D array
        stacked = np.stack(band_arrays, axis=0)
        print(f"  Stacked shape: {stacked.shape}")
        
        # Write output
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with rasterio.open(
            output_path,
            'w',
            driver='GTiff',
            height=metadata['height'],
            width=metadata['width'],
            count=len(required_bands),
            dtype=metadata['dtype'],
            crs=metadata['crs'],
            transform=metadata['transform'],
            nodata=metadata['nodata'],
            compress='lzw',
            tiled=True,
            blockxsize=256,
            blockysize=256
        ) as dst:
            dst.write(stacked)
            
            # Set band descriptions
            for i, band_name in enumerate(required_bands, 1):
                dst.set_band_description(i, band_name)
        
        print(f"  ✓ Saved: {output_path}")
        
        # Return processing metadata
        result = {
            'scene_id': scene_dir.name,
            'output_path': str(output_path.relative_to(Path(self.config['output']['data_dir']))),
            'bands': required_bands,
            'shape': stacked.shape,
            'dtype': str(metadata['dtype']),
            'crs': str(metadata['crs']),
            'resolution_m': target_resolution,
            'clipped_to_aoi': clip_to_aoi,
            'bounds': bounds if bounds else 'full scene',
            'file_size_mb': output_path.stat().st_size / (1024 * 1024)
        }
        
        return result
    
    def validate_output(self, output_path: Path) -> bool:
        """Validate prepared imagery."""
        print(f"\nValidating output: {output_path.name}")
        
        try:
            with rasterio.open(output_path) as src:
                # Check band count
                expected_bands = len(self.config['sentinel2']['required_bands'])
                if src.count != expected_bands:
                    print(f"  ✗ Band count: {src.count} (expected {expected_bands})")
                    return False
                print(f"  ✓ Band count: {src.count}")
                
                # Check CRS
                if src.crs is None:
                    print(f"  ✗ CRS: missing")
                    return False
                print(f"  ✓ CRS: {src.crs}")
                
                # Check transform
                if src.transform is None:
                    print(f"  ✗ Transform: missing")
                    return False
                print(f"  ✓ Transform: OK")
                
                # Check data
                sample = src.read(1, window=((0, min(100, src.height)), (0, min(100, src.width))))
                if sample.size == 0:
                    print(f"  ✗ Data: empty")
                    return False
                
                valid_pixels = np.isfinite(sample)
                if not valid_pixels.any():
                    print(f"  ✗ Data: all NaN")
                    return False
                
                valid_pct = valid_pixels.sum() / valid_pixels.size * 100
                print(f"  ✓ Data: {valid_pct:.1f}% valid pixels (sample)")
                
                # Check pixel value ranges (reflectance 0-1 typical)
                valid_data = sample[valid_pixels]
                data_min, data_max = valid_data.min(), valid_data.max()
                print(f"  ✓ Value range: [{data_min:.4f}, {data_max:.4f}]")
                
                if data_min < -0.5 or data_max > 2.0:
                    print(f"  ⚠ Values outside typical reflectance range")
                
            print(f"  ✓ Validation passed")
            return True
            
        except Exception as e:
            print(f"  ✗ Validation failed: {e}")
            return False
    
    def prepare_scene(self, scene_id: str, clip_to_aoi: bool = True) -> Dict:
        """Prepare a single scene."""
        print(f"\n{'='*80}")
        print(f"Preparing scene: {scene_id}")
        print(f"{'='*80}")
        
        # Find scene data
        scene_dir = self.find_scene_data(scene_id)
        if not scene_dir:
            raise FileNotFoundError(f"Scene data not found: {scene_id}\nRun download_sentinel2.py first")
        
        # Prepare output path
        processed_dir = Path(self.config['output']['data_dir']) / self.config['output']['processed_dir']
        output_path = processed_dir / f"{scene_id}_6band.tif"
        
        # Check if already exists
        if output_path.exists() and not self.config['output'].get('overwrite', False):
            print(f"\nOutput already exists: {output_path}")
            print(f"Use --overwrite to regenerate")
            
            # Validate existing
            if self.validate_output(output_path):
                return {'scene_id': scene_id, 'status': 'already_exists', 'output_path': str(output_path)}
            else:
                print("Existing file failed validation, regenerating...")
        
        # Stack bands
        result = self.stack_bands(scene_dir, output_path, clip_to_aoi)
        
        # Validate
        if self.validate_output(output_path):
            result['status'] = 'success'
        else:
            result['status'] = 'validation_failed'
        
        return result


def main():
    parser = argparse.ArgumentParser(
        description="Prepare Sentinel-2 imagery for land-cover classification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Prepare single scene (clipped to AOI)
  python prepare_imagery.py --scene-id S2B_MSIL2A_20240115T051659_N0510_R019_T43PGS_20240115T070251
  
  # Prepare without clipping
  python prepare_imagery.py --scene-id <SCENE_ID> --no-clip
  
  # Prepare all downloaded scenes
  python prepare_imagery.py --all-scenes
        """
    )
    
    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--scene-id',
        help='Scene ID to prepare'
    )
    parser.add_argument(
        '--all-scenes',
        action='store_true',
        help='Prepare all downloaded scenes'
    )
    parser.add_argument(
        '--no-clip',
        action='store_true',
        help='Do not clip to study area (keep full scene)'
    )
    parser.add_argument(
        '--overwrite',
        action='store_true',
        help='Overwrite existing output files'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize preparator
        preparator = ImageryPreparator(args.config)
        
        # Override config if specified
        if args.overwrite:
            preparator.config['output']['overwrite'] = True
        
        # Determine scenes to prepare
        if args.all_scenes:
            # Find all downloaded scenes
            raw_dir = Path(preparator.config['output']['data_dir']) / preparator.config['output']['raw_dir']
            scene_dirs = [d for d in raw_dir.iterdir() if d.is_dir()]
            scene_ids = [d.name for d in scene_dirs]
            
            if not scene_ids:
                print("No downloaded scenes found")
                sys.exit(1)
            
            print(f"Found {len(scene_ids)} downloaded scene(s)")
        
        elif args.scene_id:
            scene_ids = [args.scene_id]
        
        else:
            print("ERROR: Specify --scene-id or --all-scenes")
            sys.exit(1)
        
        # Prepare scenes
        results = []
        for scene_id in scene_ids:
            try:
                result = preparator.prepare_scene(
                    scene_id,
                    clip_to_aoi=not args.no_clip
                )
                results.append(result)
            except Exception as e:
                print(f"\n✗ Failed to prepare {scene_id}: {e}")
                results.append({'scene_id': scene_id, 'status': 'error', 'error': str(e)})
        
        # Summary
        success_count = sum(1 for r in results if r.get('status') in ['success', 'already_exists'])
        print(f"\n{'='*80}")
        print(f"PREPARATION COMPLETE: {success_count}/{len(results)} successful")
        print(f"{'='*80}")
        
        if success_count < len(results):
            print("\n⚠ Some scenes failed. Check logs above for details.")
            sys.exit(1)
        else:
            print("\n✓ All scenes prepared successfully")
            print("\nNext step: Validate datasets")
            print("  python validate_dataset.py")
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
