#!/usr/bin/env python3
"""
Download selected Sentinel-2 scenes from available inventory.

This script downloads Sentinel-2 imagery assets for selected scenes,
with safeguards for size limits, resume capability, and verification.

Usage:
    python download_sentinel2.py --scene-id S2B_MSIL2A_20240115T...
    python download_sentinel2.py --top 1 --cloud-max 15
    python download_sentinel2.py --scene-id <ID> --bands-only
    python download_sentinel2.py --list-available

Output:
    data/raw/sentinel2/<scene_id>/<band>.tif
"""

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urlparse

try:
    import yaml
    import requests
    from tqdm import tqdm
    import planetary_computer
    import rasterio
    from rasterio.windows import from_bounds
except ImportError as e:
    print(f"ERROR: Missing required package: {e}")
    print("Install dependencies: pip install -r requirements-data.txt")
    sys.exit(1)


class Sentinel2Downloader:
    """Download Sentinel-2 imagery with safeguards and verification."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize with configuration."""
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.inventory = None
        
    def _load_config(self) -> Dict:
        """Load configuration."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def load_inventory(self, inventory_path: Optional[Path] = None) -> Dict:
        """Load scene inventory from discover step."""
        if inventory_path is None:
            metadata_dir = Path(self.config['output']['data_dir']) / self.config['output']['metadata_dir']
            inventory_path = metadata_dir / 'available_scenes.json'
        
        if not inventory_path.exists():
            raise FileNotFoundError(
                f"Scene inventory not found: {inventory_path}\n"
                "Run discover_sentinel2.py first to generate inventory."
            )
        
        with open(inventory_path, 'r') as f:
            self.inventory = json.load(f)
        
        return self.inventory
    
    def list_available_scenes(self) -> None:
        """Print available scenes from inventory."""
        if not self.inventory:
            self.load_inventory()
        
        scenes = self.inventory.get('scenes', [])
        
        print(f"\n{'='*80}")
        print(f"AVAILABLE SCENES ({len(scenes)} total)")
        print(f"{'='*80}\n")
        
        for i, scene in enumerate(scenes[:20], 1):  # Show first 20
            print(f"[{i:2d}] {scene['scene_id']}")
            print(f"     Date: {scene['datetime'][:10] if scene['datetime'] else 'Unknown'}")
            print(f"     Cloud: {scene['cloud_cover']:.1f}% | Tile: {scene['tile_id']}")
            print(f"     Size: ~{scene['estimated_size_mb']} MB")
            print()
        
        if len(scenes) > 20:
            print(f"... and {len(scenes) - 20} more scenes\n")
        
        print(f"{'='*80}\n")
    
    def select_scenes(
        self, 
        scene_id: Optional[str] = None, 
        top_n: Optional[int] = None,
        cloud_max: Optional[int] = None
    ) -> List[Dict]:
        """
        Select scenes to download.
        
        Args:
            scene_id: Specific scene ID to download
            top_n: Download first N scenes (sorted by cloud cover)
            cloud_max: Filter by maximum cloud cover
        
        Returns:
            List of selected scene dictionaries
        """
        if not self.inventory:
            self.load_inventory()
        
        scenes = self.inventory.get('scenes', [])
        
        if not scenes:
            raise ValueError("No scenes in inventory")
        
        # Filter by specific ID
        if scene_id:
            selected = [s for s in scenes if s['scene_id'] == scene_id]
            if not selected:
                raise ValueError(f"Scene ID not found in inventory: {scene_id}")
            return selected
        
        # Filter by cloud cover
        if cloud_max is not None:
            scenes = [s for s in scenes if (s.get('cloud_cover') or 100) <= cloud_max]
        
        # Select top N
        if top_n is not None:
            scenes = scenes[:top_n]
        
        return scenes
    
    def check_size_limit(self, scenes: List[Dict]) -> bool:
        """Check if total download size exceeds configured limit."""
        total_mb = sum(s.get('estimated_size_mb', 0) for s in scenes)
        total_gb = total_mb / 1024
        max_gb = self.config['download']['max_size_gb']
        
        print(f"\nDownload size check:")
        print(f"  Estimated total: {total_mb} MB ({total_gb:.2f} GB)")
        print(f"  Configured limit: {max_gb} GB")
        
        if total_gb > max_gb:
            print(f"  ✗ EXCEEDS LIMIT")
            return False
        else:
            print(f"  ✓ Within limit")
            return True
    
    def confirm_download(self, scenes: List[Dict]) -> bool:
        """Prompt user to confirm download."""
        print(f"\nReady to download {len(scenes)} scene(s):")
        for scene in scenes:
            print(f"  - {scene['scene_id']} (~{scene['estimated_size_mb']} MB)")
        
        total_mb = sum(s.get('estimated_size_mb', 0) for s in scenes)
        print(f"\nTotal estimated size: ~{total_mb} MB ({total_mb/1024:.2f} GB)")
        
        response = input("\nProceed with download? [y/N]: ").strip().lower()
        return response in ['y', 'yes']
    
    def download_asset(
        self, 
        url: str, 
        output_path: Path,
        resume: bool = True
    ) -> bool:
        """
        Download a single asset with progress bar and resume capability.
        
        Args:
            url: Asset URL (may need signing)
            output_path: Local output path
            resume: Enable resume for interrupted downloads
        
        Returns:
            True if successful, False otherwise
        """
        # Sign URL if from Planetary Computer
        if 'planetarycomputer' in url:
            url = planetary_computer.sign(url)
        
        # Check if file exists and resume is enabled
        headers = {}
        mode = 'wb'
        initial_pos = 0
        
        if resume and output_path.exists():
            existing_size = output_path.stat().st_size
            headers['Range'] = f'bytes={existing_size}-'
            mode = 'ab'
            initial_pos = existing_size
        
        # Configure retry parameters
        max_retries = self.config['download']['retry_attempts']
        timeout = self.config['download']['timeout_seconds']
        
        for attempt in range(max_retries):
            try:
                response = requests.get(url, headers=headers, stream=True, timeout=timeout)
                
                # Handle range request
                if response.status_code == 416:  # Range not satisfiable
                    # File is complete
                    return True
                
                response.raise_for_status()
                
                # Get total size
                total_size = int(response.headers.get('content-length', 0)) + initial_pos
                
                # Create parent directory
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Download with progress bar
                chunk_size = self.config['download']['chunk_size_mb'] * 1024 * 1024
                
                with open(output_path, mode) as f:
                    with tqdm(
                        total=total_size,
                        initial=initial_pos,
                        unit='B',
                        unit_scale=True,
                        unit_divisor=1024,
                        desc=output_path.name
                    ) as pbar:
                        for chunk in response.iter_content(chunk_size=chunk_size):
                            if chunk:
                                f.write(chunk)
                                pbar.update(len(chunk))
                
                return True
                
            except requests.exceptions.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    print(f"\n  Retry {attempt + 1}/{max_retries} after {wait_time}s: {e}")
                    time.sleep(wait_time)
                else:
                    print(f"\n  ✗ Download failed after {max_retries} attempts: {e}")
                    return False
        
        return False
    
    def download_scene(
        self, 
        scene: Dict, 
        bands_only: bool = False,
        clip_to_aoi: bool = False
    ) -> Dict:
        """
        Download all assets for a scene.
        
        Args:
            scene: Scene metadata dictionary
            bands_only: Download only required bands (not full assets)
            clip_to_aoi: Clip to study area during download
        
        Returns:
            Dictionary with download results
        """
        scene_id = scene['scene_id']
        print(f"\nDownloading scene: {scene_id}")
        print(f"  Date: {scene['datetime'][:10] if scene['datetime'] else 'Unknown'}")
        print(f"  Cloud: {scene['cloud_cover']:.1f}%")
        
        # Prepare output directory
        raw_dir = Path(self.config['output']['data_dir']) / self.config['output']['raw_dir']
        scene_dir = raw_dir / scene_id
        scene_dir.mkdir(parents=True, exist_ok=True)
        
        # Determine which assets to download
        if bands_only:
            required_bands = self.config['sentinel2']['required_bands']
            # Add SCL for cloud masking if requested
            if self.config['processing'].get('apply_cloud_mask', False):
                required_bands = required_bands + ['SCL']
            assets_to_download = {k: v for k, v in scene['assets'].items() if k in required_bands}
        else:
            assets_to_download = scene['assets']
        
        # Download each asset
        results = {
            'scene_id': scene_id,
            'download_time': time.strftime('%Y-%m-%d %H:%M:%S'),
            'assets': {},
            'success': True
        }
        
        for asset_name, asset_info in assets_to_download.items():
            url = asset_info['href']
            output_path = scene_dir / f"{asset_name}.tif"
            
            print(f"\n  Downloading {asset_name}...")
            
            success = self.download_asset(url, output_path)
            
            results['assets'][asset_name] = {
                'path': str(output_path.relative_to(Path(self.config['output']['data_dir']))),
                'success': success,
                'size_bytes': output_path.stat().st_size if output_path.exists() else 0
            }
            
            if not success:
                results['success'] = False
        
        # Save download manifest
        manifest_path = scene_dir / 'download_manifest.json'
        with open(manifest_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        status = "✓ Complete" if results['success'] else "✗ Incomplete"
        print(f"\n  {status}")
        print(f"  Output: {scene_dir}")
        
        return results
    
    def download_scenes(
        self,
        scenes: List[Dict],
        bands_only: bool = False,
        skip_existing: bool = True
    ) -> List[Dict]:
        """Download multiple scenes."""
        results = []
        
        for i, scene in enumerate(scenes, 1):
            print(f"\n{'='*80}")
            print(f"Scene {i}/{len(scenes)}")
            print(f"{'='*80}")
            
            # Check if already downloaded
            if skip_existing:
                scene_dir = Path(self.config['output']['data_dir']) / self.config['output']['raw_dir'] / scene['scene_id']
                manifest_path = scene_dir / 'download_manifest.json'
                
                if manifest_path.exists():
                    with open(manifest_path, 'r') as f:
                        existing = json.load(f)
                    if existing.get('success'):
                        print(f"  Scene already downloaded: {scene['scene_id']}")
                        print(f"  Skipping (use --no-skip-existing to re-download)")
                        results.append(existing)
                        continue
            
            # Download scene
            result = self.download_scene(scene, bands_only=bands_only)
            results.append(result)
        
        return results


def main():
    parser = argparse.ArgumentParser(
        description="Download Sentinel-2 scenes for Karnataka land cover classification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # List available scenes
  python download_sentinel2.py --list-available
  
  # Download specific scene
  python download_sentinel2.py --scene-id S2B_MSIL2A_20240115T051659_N0510_R019_T43PGS_20240115T070251
  
  # Download first scene with <15% clouds
  python download_sentinel2.py --top 1 --cloud-max 15
  
  # Download only required bands (not full scene)
  python download_sentinel2.py --scene-id <ID> --bands-only
        """
    )
    
    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--scene-id',
        help='Specific scene ID to download'
    )
    parser.add_argument(
        '--top',
        type=int,
        help='Download first N scenes (sorted by cloud cover)'
    )
    parser.add_argument(
        '--cloud-max',
        type=int,
        help='Filter by maximum cloud cover percentage'
    )
    parser.add_argument(
        '--bands-only',
        action='store_true',
        help='Download only required bands (not full scene assets)'
    )
    parser.add_argument(
        '--list-available',
        action='store_true',
        help='List available scenes from inventory'
    )
    parser.add_argument(
        '--no-confirm',
        action='store_true',
        help='Skip download confirmation prompt'
    )
    parser.add_argument(
        '--no-skip-existing',
        action='store_true',
        help='Re-download scenes even if already downloaded'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize downloader
        downloader = Sentinel2Downloader(args.config)
        
        # List available scenes
        if args.list_available:
            downloader.list_available_scenes()
            sys.exit(0)
        
        # Select scenes to download
        if not args.scene_id and not args.top:
            print("ERROR: Specify --scene-id or --top N to select scenes")
            print("Use --list-available to see available scenes")
            sys.exit(1)
        
        scenes = downloader.select_scenes(
            scene_id=args.scene_id,
            top_n=args.top,
            cloud_max=args.cloud_max
        )
        
        if not scenes:
            print("No scenes selected")
            sys.exit(1)
        
        # Check size limit
        if not downloader.check_size_limit(scenes):
            print("\n✗ Total size exceeds configured limit")
            print("  Adjust config.yaml download.max_size_gb or select fewer scenes")
            sys.exit(1)
        
        # Confirm download
        if not args.no_confirm:
            if not downloader.confirm_download(scenes):
                print("\nDownload cancelled.")
                sys.exit(0)
        
        # Download scenes
        print(f"\n{'='*80}")
        print("STARTING DOWNLOADS")
        print(f"{'='*80}")
        
        results = downloader.download_scenes(
            scenes,
            bands_only=args.bands_only,
            skip_existing=not args.no_skip_existing
        )
        
        # Summary
        success_count = sum(1 for r in results if r.get('success'))
        print(f"\n{'='*80}")
        print(f"DOWNLOAD COMPLETE: {success_count}/{len(results)} successful")
        print(f"{'='*80}")
        
        if success_count < len(results):
            print("\n⚠ Some downloads failed. Check logs above for details.")
            sys.exit(1)
        else:
            print("\n✓ All downloads successful")
            print("\nNext step: Prepare imagery for processing")
            print("  python prepare_imagery.py --scene-id <SCENE_ID>")
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
