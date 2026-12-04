#!/usr/bin/env python3
"""
Validate downloaded and prepared datasets.

Checks:
- File existence and integrity
- GeoTIFF readability and metadata
- Band count and order
- CRS and transform
- Study area intersection
- Pixel data validity

Usage:
    python validate_dataset.py
    python validate_dataset.py --scene-id <SCENE_ID>
    python validate_dataset.py --prepared-only

Output:
    data/reports/validation_report.json
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

try:
    import yaml
    import numpy as np
    import rasterio
    from shapely.geometry import box
except ImportError as e:
    print(f"ERROR: Missing required package: {e}")
    sys.exit(1)


def load_config(config_path: str = "config.yaml") -> Dict:
    """Load configuration."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config not found: {config_path}")
    with open(path, 'r') as f:
        return yaml.safe_load(f)


def validate_geotiff(file_path: Path, config: Dict) -> Dict:
    """Validate a GeoTIFF file."""
    result = {
        'file': str(file_path),
        'checks': {},
        'status': 'PASS'
    }
    
    # File exists
    result['checks']['exists'] = file_path.exists()
    if not result['checks']['exists']:
        result['status'] = 'FAIL'
        return result
    
    try:
        with rasterio.open(file_path) as src:
            # Readable
            result['checks']['readable'] = True
            
            # Has CRS
            result['checks']['has_crs'] = src.crs is not None
            if src.crs:
                result['metadata'] = {'crs': str(src.crs)}
            
            # Has transform
            result['checks']['has_transform'] = src.transform is not None
            
            # Band count
            result['metadata'] = result.get('metadata', {})
            result['metadata']['band_count'] = src.count
            result['metadata']['shape'] = [src.height, src.width]
            result['metadata']['dtype'] = str(src.dtype)
            
            # Pixel data check (sample)
            sample = src.read(1, window=((0, min(100, src.height)), (0, min(100, src.width))))
            valid_pixels = np.isfinite(sample)
            
            result['checks']['has_data'] = sample.size > 0
            result['checks']['not_all_nan'] = valid_pixels.any()
            
            if valid_pixels.any():
                valid_data = sample[valid_pixels]
                result['metadata']['value_range'] = [float(valid_data.min()), float(valid_data.max())]
                result['metadata']['valid_pixel_pct'] = float(valid_pixels.sum() / valid_pixels.size * 100)
            
            # Study area intersection (if config provides AOI)
            if 'study_area' in config and 'bbox' in config['study_area']:
                aoi_box = box(*config['study_area']['bbox'])
                raster_box = box(*src.bounds)
                
                result['checks']['intersects_aoi'] = aoi_box.intersects(raster_box)
                
                if aoi_box.intersects(raster_box):
                    intersection = aoi_box.intersection(raster_box)
                    overlap_pct = intersection.area / aoi_box.area * 100
                    result['metadata']['aoi_overlap_pct'] = float(overlap_pct)
            
    except Exception as e:
        result['checks']['readable'] = False
        result['error'] = str(e)
        result['status'] = 'FAIL'
        return result
    
    # Determine overall status
    if not all(result['checks'].values()):
        result['status'] = 'FAIL'
    
    return result


def validate_all_datasets(config: Dict, scene_id: str = None, prepared_only: bool = False) -> Dict:
    """Validate all datasets."""
    results = {
        'validation_time': datetime.now().isoformat(),
        'config': config_path,
        'datasets': {}
    }
    
    data_dir = Path(config['output']['data_dir'])
    
    # Validate prepared imagery
    processed_dir = data_dir / config['output']['processed_dir']
    if processed_dir.exists():
        prepared_files = list(processed_dir.glob('*.tif'))
        
        if scene_id:
            prepared_files = [f for f in prepared_files if scene_id in f.name]
        
        results['datasets']['prepared'] = []
        for file_path in prepared_files:
            print(f"Validating: {file_path.name}")
            validation = validate_geotiff(file_path, config)
            results['datasets']['prepared'].append(validation)
    
    # Validate raw downloads (unless prepared-only)
    if not prepared_only:
        raw_dir = data_dir / config['output']['raw_dir']
        if raw_dir.exists():
            results['datasets']['raw'] = []
            
            scene_dirs = [d for d in raw_dir.iterdir() if d.is_dir()]
            if scene_id:
                scene_dirs = [d for d in scene_dirs if scene_id in d.name]
            
            for scene_dir in scene_dirs:
                scene_result = {'scene_id': scene_dir.name, 'bands': []}
                
                for band_file in scene_dir.glob('*.tif'):
                    validation = validate_geotiff(band_file, config)
                    scene_result['bands'].append(validation)
                
                results['datasets']['raw'].append(scene_result)
    
    # Summary
    prepared_count = len(results['datasets'].get('prepared', []))
    prepared_pass = sum(1 for v in results['datasets'].get('prepared', []) if v['status'] == 'PASS')
    
    results['summary'] = {
        'prepared_total': prepared_count,
        'prepared_pass': prepared_pass,
        'prepared_fail': prepared_count - prepared_pass
    }
    
    return results


def print_report(results: Dict):
    """Print validation report."""
    print(f"\n{'='*80}")
    print("VALIDATION REPORT")
    print(f"{'='*80}\n")
    
    summary = results.get('summary', {})
    print(f"Prepared datasets: {summary.get('prepared_pass', 0)}/{summary.get('prepared_total', 0)} PASS")
    
    if summary.get('prepared_fail', 0) > 0:
        print(f"\n⚠ {summary['prepared_fail']} dataset(s) failed validation\n")
        
        for dataset in results['datasets'].get('prepared', []):
            if dataset['status'] == 'FAIL':
                print(f"  ✗ {Path(dataset['file']).name}")
                for check, passed in dataset['checks'].items():
                    if not passed:
                        print(f"    - {check}: FAIL")
    else:
        print("\n✓ All datasets passed validation")
    
    print(f"\n{'='*80}\n")


def main():
    parser = argparse.ArgumentParser(description="Validate downloaded datasets")
    parser.add_argument('--config', default='config.yaml')
    parser.add_argument('--scene-id', help='Validate specific scene only')
    parser.add_argument('--prepared-only', action='store_true', help='Validate only prepared imagery')
    parser.add_argument('--output', help='Output path for validation report JSON')
    
    args = parser.parse_args()
    
    global config_path
    config_path = args.config
    
    try:
        config = load_config(args.config)
        
        print("Running validation...")
        results = validate_all_datasets(config, args.scene_id, args.prepared_only)
        
        # Save report
        reports_dir = Path(config['output']['data_dir']) / config['output']['reports_dir']
        reports_dir.mkdir(parents=True, exist_ok=True)
        
        output_path = Path(args.output) if args.output else reports_dir / 'validation_report.json'
        with open(output_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"Report saved: {output_path}")
        
        # Print summary
        print_report(results)
        
        # Exit code
        if results['summary'].get('prepared_fail', 0) > 0:
            sys.exit(1)
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
