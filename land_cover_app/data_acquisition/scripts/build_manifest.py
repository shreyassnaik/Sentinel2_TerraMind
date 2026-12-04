#!/usr/bin/env python3
"""
Build comprehensive dataset manifest.

Generates machine-readable inventory of all acquired data with:
- Dataset IDs and sources
- Acquisition and processing dates
- Geospatial metadata
- File paths and sizes
- Validation status
- Attribution and licenses

Usage:
    python build_manifest.py

Output:
    data/metadata/dataset_manifest.json
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

try:
    import yaml
    import rasterio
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


def collect_imagery_info(data_dir: Path, config: Dict) -> List[Dict]:
    """Collect information about prepared imagery."""
    processed_dir = data_dir / config['output']['processed_dir']
    datasets = []
    
    if not processed_dir.exists():
        return datasets
    
    for file_path in processed_dir.glob('*.tif'):
        try:
            with rasterio.open(file_path) as src:
                info = {
                    'type': 'sentinel2_prepared',
                    'file_name': file_path.name,
                    'file_path': str(file_path.relative_to(data_dir)),
                    'file_size_mb': round(file_path.stat().st_size / (1024*1024), 2),
                    'band_count': src.count,
                    'shape': [src.height, src.width],
                    'crs': str(src.crs),
                    'bounds': src.bounds,
                    'resolution_m': abs(src.transform[0]),
                    'dtype': str(src.dtype),
                    'nodata': src.nodata
                }
                
                # Extract scene ID from filename
                scene_id = file_path.stem.replace('_6band', '')
                info['scene_id'] = scene_id
                
                # Try to find associated metadata
                raw_dir = data_dir / config['output']['raw_dir'] / scene_id
                manifest_path = raw_dir / 'download_manifest.json'
                
                if manifest_path.exists():
                    with open(manifest_path, 'r') as f:
                        download_info = json.load(f)
                        info['download_time'] = download_info.get('download_time')
                
                datasets.append(info)
                
        except Exception as e:
            print(f"Warning: Could not read {file_path.name}: {e}")
    
    return datasets


def build_manifest(config: Dict) -> Dict:
    """Build complete dataset manifest."""
    data_dir = Path(config['output']['data_dir'])
    metadata_dir = data_dir / config['output']['metadata_dir']
    
    manifest = {
        'manifest_version': '1.0',
        'generated': datetime.now().isoformat(),
        'project': config['metadata']['project'],
        'purpose': config['metadata']['purpose'],
        'study_area': config['study_area'],
        'date_range': config['date_range'],
        'datasets': {}
    }
    
    # Sentinel-2 imagery
    print("Collecting Sentinel-2 imagery info...")
    imagery_datasets = collect_imagery_info(data_dir, config)
    manifest['datasets']['sentinel2'] = {
        'count': len(imagery_datasets),
        'items': imagery_datasets
    }
    print(f"  Found {len(imagery_datasets)} prepared image(s)")
    
    # Reference data sources
    reference_manifest_path = metadata_dir / 'reference_sources.json'
    if reference_manifest_path.exists():
        with open(reference_manifest_path, 'r') as f:
            ref_data = json.load(f)
            manifest['reference_sources'] = ref_data
    
    # Validation results
    validation_report_path = data_dir / config['output']['reports_dir'] / 'validation_report.json'
    if validation_report_path.exists():
        with open(validation_report_path, 'r') as f:
            validation = json.load(f)
            manifest['validation_summary'] = validation.get('summary', {})
    
    # Attribution
    manifest['attribution'] = {
        'sentinel2': config['metadata']['attribution']['sentinel2'],
        'osm': config['metadata']['attribution']['osm'],
        'license': config['metadata']['attribution']['license']
    }
    
    # Statistics
    manifest['statistics'] = {
        'total_datasets': len(imagery_datasets),
        'total_size_mb': sum(d.get('file_size_mb', 0) for d in imagery_datasets),
        'unique_dates': len(set(d.get('scene_id', '')[:8] for d in imagery_datasets))
    }
    
    return manifest


def print_summary(manifest: Dict):
    """Print manifest summary."""
    print(f"\n{'='*80}")
    print("DATASET MANIFEST SUMMARY")
    print(f"{'='*80}\n")
    
    print(f"Project: {manifest['project']}")
    print(f"Study Area: {manifest['study_area']['name']}")
    print(f"Date Range: {manifest['date_range']['start']} to {manifest['date_range']['end']}\n")
    
    stats = manifest['statistics']
    print(f"Datasets: {stats['total_datasets']}")
    print(f"Total Size: {stats['total_size_mb']:.1f} MB")
    print(f"Unique Dates: {stats['unique_dates']}\n")
    
    if 'validation_summary' in manifest:
        val = manifest['validation_summary']
        print(f"Validation: {val.get('prepared_pass', 0)}/{val.get('prepared_total', 0)} passed\n")
    
    print(f"{'='*80}\n")


def main():
    parser = argparse.ArgumentParser(description="Build dataset manifest")
    parser.add_argument('--config', default='config.yaml')
    parser.add_argument('--output', help='Custom output path')
    
    args = parser.parse_args()
    
    try:
        config = load_config(args.config)
        
        print("Building dataset manifest...")
        manifest = build_manifest(config)
        
        # Save
        metadata_dir = Path(config['output']['data_dir']) / config['output']['metadata_dir']
        metadata_dir.mkdir(parents=True, exist_ok=True)
        
        output_path = Path(args.output) if args.output else metadata_dir / 'dataset_manifest.json'
        with open(output_path, 'w') as f:
            json.dump(manifest, f, indent=2)
        
        print(f"✓ Manifest saved: {output_path}")
        
        print_summary(manifest)
        
        print("Dataset acquisition pipeline complete!")
        print("\nNext steps:")
        print("  - Review manifest for completeness")
        print("  - Verify all required datasets are present")
        print("  - Proceed to model integration phase")
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
