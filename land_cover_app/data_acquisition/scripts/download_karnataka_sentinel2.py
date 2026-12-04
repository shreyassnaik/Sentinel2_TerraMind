#!/usr/bin/env python3
"""
Simple Sentinel-2 downloader for Karnataka land-cover study area.

Downloads six required bands (B02, B03, B04, B8A, B11, B12) for a selected scene
from Microsoft Planetary Computer.

Usage:
    python download_karnataka_sentinel2.py              # List available scenes
    python download_karnataka_sentinel2.py --scene-num 1  # Download first scene

Dependencies:
    pip install pystac-client planetary-computer requests pyyaml
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

try:
    import yaml
    from pystac_client import Client
    import planetary_computer
    import requests
except ImportError as e:
    print(f"ERROR: Missing dependency: {e}")
    print("\nInstall required packages:")
    print("  pip install pystac-client planetary-computer requests pyyaml")
    sys.exit(1)


# Study area configuration
STUDY_AREA = {
    'name': 'Bellandur-Varthur Lakes, Bengaluru',
    'bbox': [77.6500, 12.9000, 77.7500, 12.9800],  # [west, south, east, north]
    'date_start': '2024-01-01',
    'date_end': '2024-03-31',
    'cloud_max': 20,
    'tile_expected': 'T43PGS'
}

# Required bands for land-cover model
REQUIRED_BANDS = ['B02', 'B03', 'B04', 'B8A', 'B11', 'B12']

# Download settings
DOWNLOAD_CONFIG = {
    'max_size_gb': 2.0,
    'timeout_seconds': 300,
    'retry_attempts': 3,
    'chunk_size_mb': 10
}

# Output directory
OUTPUT_DIR = Path('data/raw/sentinel2')


def search_scenes(cloud_max=None):
    """Search for Sentinel-2 scenes covering the study area."""
    print(f"\n{'='*80}")
    print("SEARCHING FOR SENTINEL-2 SCENES")
    print(f"{'='*80}")
    print(f"Study Area: {STUDY_AREA['name']}")
    print(f"BBox: {STUDY_AREA['bbox']}")
    print(f"Date Range: {STUDY_AREA['date_start']} to {STUDY_AREA['date_end']}")
    print(f"Cloud Cover Max: {cloud_max or STUDY_AREA['cloud_max']}%")
    print(f"Required Bands: {', '.join(REQUIRED_BANDS)}")
    
    # Connect to Planetary Computer
    catalog_url = "https://planetarycomputer.microsoft.com/api/stac/v1"
    print(f"\nConnecting to: {catalog_url}")
    
    try:
        catalog = Client.open(catalog_url, modifier=planetary_computer.sign_inplace)
    except Exception as e:
        print(f"ERROR: Failed to connect to catalog: {e}")
        sys.exit(1)
    
    # Search
    bbox = STUDY_AREA['bbox']
    date_range = f"{STUDY_AREA['date_start']}/{STUDY_AREA['date_end']}"
    cloud_threshold = cloud_max if cloud_max is not None else STUDY_AREA['cloud_max']
    
    try:
        search = catalog.search(
            collections=['sentinel-2-l2a'],
            bbox=bbox,
            datetime=date_range,
            query={'eo:cloud_cover': {'lt': cloud_threshold}}
        )
        
        items = list(search.items())
        print(f"\nFound {len(items)} scene(s)")
        
    except Exception as e:
        print(f"ERROR: Search failed: {e}")
        sys.exit(1)
    
    if not items:
        print("\nNo scenes found. Try:")
        print("  - Expanding date range")
        print("  - Increasing cloud cover threshold")
        return []
    
    # Extract scene metadata
    scenes = []
    for item in items:
        # Check band availability
        available_bands = [k for k in item.assets.keys() if k in REQUIRED_BANDS]
        missing_bands = [b for b in REQUIRED_BANDS if b not in item.assets]
        
        # Estimate size (rough approximation)
        # Typical: B02-B04 ~120MB each @10m, B8A/B11/B12 ~30MB each @20m
        size_mb = 0
        for band in REQUIRED_BANDS:
            if band in item.assets:
                if band in ['B02', 'B03', 'B04']:
                    size_mb += 120
                else:
                    size_mb += 30
        
        scene = {
            'id': item.id,
            'datetime': item.datetime.isoformat() if item.datetime else None,
            'date': item.datetime.strftime('%Y-%m-%d') if item.datetime else 'Unknown',
            'cloud_cover': item.properties.get('eo:cloud_cover', 999),
            'tile': item.properties.get('s2:mgrs_tile', 'Unknown'),
            'platform': item.properties.get('platform', 'Unknown'),
            'available_bands': available_bands,
            'missing_bands': missing_bands,
            'has_all_bands': len(missing_bands) == 0,
            'estimated_size_mb': size_mb,
            'assets': {k: item.assets[k].href for k in REQUIRED_BANDS if k in item.assets},
            'bbox': item.bbox
        }
        scenes.append(scene)
    
    # Sort by cloud cover
    scenes.sort(key=lambda x: (x['cloud_cover'], x['date']))
    
    return scenes


def display_scenes(scenes):
    """Display available scenes for selection."""
    print(f"\n{'='*80}")
    print("AVAILABLE SCENES")
    print(f"{'='*80}\n")
    
    for i, scene in enumerate(scenes, 1):
        status = '✓' if scene['has_all_bands'] else '✗'
        print(f"[{i}] {scene['id']}")
        print(f"    Date: {scene['date']}")
        print(f"    Cloud Cover: {scene['cloud_cover']:.1f}%")
        print(f"    Tile: {scene['tile']}")
        print(f"    Bands: {status} {len(scene['available_bands'])}/{len(REQUIRED_BANDS)} available")
        if scene['missing_bands']:
            print(f"    Missing: {', '.join(scene['missing_bands'])}")
        print(f"    Est. Size: ~{scene['estimated_size_mb']} MB ({scene['estimated_size_mb']/1024:.2f} GB)")
        print()
    
    total_size_gb = sum(s['estimated_size_mb'] for s in scenes) / 1024
    print(f"Total estimated size (all scenes): {total_size_gb:.2f} GB")
    print(f"{'='*80}\n")


def confirm_download(scene):
    """Ask user to confirm download."""
    print(f"\nReady to download scene: {scene['id']}")
    print(f"  Date: {scene['date']}")
    print(f"  Cloud Cover: {scene['cloud_cover']:.1f}%")
    print(f"  Bands: {len(scene['available_bands'])} files")
    print(f"  Estimated Size: ~{scene['estimated_size_mb']} MB ({scene['estimated_size_mb']/1024:.2f} GB)")
    
    if scene['estimated_size_mb'] / 1024 > DOWNLOAD_CONFIG['max_size_gb']:
        print(f"\n⚠ WARNING: Size exceeds limit of {DOWNLOAD_CONFIG['max_size_gb']} GB")
        print("  Adjust DOWNLOAD_CONFIG['max_size_gb'] in script if needed")
    
    response = input("\nProceed with download? [y/N]: ").strip().lower()
    return response in ['y', 'yes']


def download_file(url, output_path, retries=3):
    """Download a file with retry logic."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Sign URL for Planetary Computer
    signed_url = planetary_computer.sign(url)
    
    for attempt in range(retries):
        try:
            print(f"    Downloading: {output_path.name} ", end='', flush=True)
            
            response = requests.get(
                signed_url,
                stream=True,
                timeout=DOWNLOAD_CONFIG['timeout_seconds']
            )
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            chunk_size = DOWNLOAD_CONFIG['chunk_size_mb'] * 1024 * 1024
            
            with open(output_path, 'wb') as f:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=chunk_size):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        # Simple progress indicator
                        progress = downloaded / total_size * 100 if total_size else 0
                        print(f"\r    Downloading: {output_path.name} ({progress:.0f}%)", end='', flush=True)
            
            print(f"\r    ✓ Downloaded: {output_path.name} ({downloaded/1024/1024:.1f} MB)")
            return True
            
        except Exception as e:
            print(f"\r    ✗ Attempt {attempt + 1}/{retries} failed: {e}")
            if attempt < retries - 1:
                wait_time = 2 ** attempt
                print(f"    Retrying in {wait_time}s...")
                time.sleep(wait_time)
            else:
                print(f"    ✗ Failed after {retries} attempts")
                return False
    
    return False


def download_scene(scene):
    """Download all required bands for a scene."""
    scene_id = scene['id']
    scene_dir = OUTPUT_DIR / scene_id
    scene_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\n{'='*80}")
    print(f"DOWNLOADING SCENE: {scene_id}")
    print(f"{'='*80}")
    print(f"Output: {scene_dir}\n")
    
    results = {
        'scene_id': scene_id,
        'date': scene['date'],
        'cloud_cover': scene['cloud_cover'],
        'tile': scene['tile'],
        'download_time': datetime.now().isoformat(),
        'source': 'Microsoft Planetary Computer',
        'bands': {},
        'success': True
    }
    
    # Download each band
    for band_name in REQUIRED_BANDS:
        if band_name not in scene['assets']:
            print(f"  ⚠ Skipping {band_name}: not available")
            results['bands'][band_name] = {'status': 'unavailable'}
            results['success'] = False
            continue
        
        url = scene['assets'][band_name]
        output_path = scene_dir / f"{band_name}.tif"
        
        success = download_file(url, output_path)
        
        results['bands'][band_name] = {
            'path': str(output_path.relative_to(OUTPUT_DIR.parent)),
            'status': 'success' if success else 'failed',
            'size_bytes': output_path.stat().st_size if output_path.exists() else 0
        }
        
        if not success:
            results['success'] = False
    
    # Save metadata
    metadata_path = scene_dir / 'download_metadata.json'
    with open(metadata_path, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n{'='*80}")
    if results['success']:
        print("✓ DOWNLOAD COMPLETE")
        print(f"\nAll {len([b for b in results['bands'].values() if b['status'] == 'success'])} bands downloaded successfully")
    else:
        print("⚠ DOWNLOAD INCOMPLETE")
        failed = [k for k, v in results['bands'].items() if v['status'] != 'success']
        print(f"\nFailed/unavailable bands: {', '.join(failed)}")
    
    print(f"\nOutput directory: {scene_dir}")
    print(f"Metadata saved: {metadata_path}")
    print(f"{'='*80}\n")
    
    # Print next steps
    print("IMPORTANT - Band Resolution Information:")
    print("  B02, B03, B04: Native 10m resolution")
    print("  B8A, B11, B12: Native 20m resolution")
    print("\nBefore model inference:")
    print("  - Resample 20m bands to 10m (use prepare_imagery.py or similar)")
    print("  - Stack bands in correct order")
    print("  - Verify CRS and spatial alignment")
    print("  - Check for nodata/cloud pixels\n")
    
    return results


def main():
    parser = argparse.ArgumentParser(
        description="Download Sentinel-2 imagery for Karnataka land-cover study",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        '--scene-num',
        type=int,
        help='Scene number to download (1-based index from list)'
    )
    parser.add_argument(
        '--cloud-max',
        type=int,
        help=f'Maximum cloud cover %% (default: {STUDY_AREA["cloud_max"]})'
    )
    parser.add_argument(
        '--list-only',
        action='store_true',
        help='List available scenes without downloading'
    )
    
    args = parser.parse_args()
    
    # Search for scenes
    scenes = search_scenes(cloud_max=args.cloud_max)
    
    if not scenes:
        print("\nNo scenes found matching criteria")
        sys.exit(1)
    
    # Display available scenes
    display_scenes(scenes)
    
    if args.list_only:
        print("Use --scene-num N to download a specific scene")
        sys.exit(0)
    
    # Select scene
    if args.scene_num:
        if args.scene_num < 1 or args.scene_num > len(scenes):
            print(f"ERROR: Invalid scene number. Must be 1-{len(scenes)}")
            sys.exit(1)
        scene = scenes[args.scene_num - 1]
    else:
        print("No scene selected. Use --scene-num N to download")
        print("Example: python download_karnataka_sentinel2.py --scene-num 1")
        sys.exit(0)
    
    # Check if scene has all required bands
    if not scene['has_all_bands']:
        print(f"\n⚠ WARNING: Scene is missing required bands: {', '.join(scene['missing_bands'])}")
        response = input("Continue anyway? [y/N]: ").strip().lower()
        if response not in ['y', 'yes']:
            print("Download cancelled")
            sys.exit(0)
    
    # Confirm download
    if not confirm_download(scene):
        print("\nDownload cancelled")
        sys.exit(0)
    
    # Download
    results = download_scene(scene)
    
    # Exit with appropriate code
    sys.exit(0 if results['success'] else 1)


if __name__ == '__main__':
    main()
