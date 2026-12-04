#!/usr/bin/env python3
"""
Discover available Sentinel-2 Level-2A scenes for the configured study area.

This script searches satellite imagery catalogues (Microsoft Planetary Computer,
Copernicus Data Space) without downloading data. It generates a JSON inventory
of available scenes with metadata for user review and selection.

Usage:
    python discover_sentinel2.py                    # Search with config defaults
    python discover_sentinel2.py --validate-config  # Only validate configuration
    python discover_sentinel2.py --date-after 2024-01-01 --cloud-max 15
    python discover_sentinel2.py --source planetary_computer

Output:
    data/metadata/available_scenes.json
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

try:
    import yaml
    from pystac_client import Client
    import planetary_computer
    from shapely.geometry import box
except ImportError as e:
    print(f"ERROR: Missing required package: {e}")
    print("Install dependencies: pip install -r requirements-data.txt")
    sys.exit(1)


class Sentinel2Discoverer:
    """Search and catalog Sentinel-2 imagery from STAC providers."""
    
    def __init__(self, config_path: str = "config.yaml"):
        """Initialize with configuration file."""
        self.config_path = Path(config_path)
        self.config = self._load_config()
        self.catalog_client = None
        
    def _load_config(self) -> Dict:
        """Load and validate configuration."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Configuration file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        # Validate required fields
        required = ['study_area', 'date_range', 'sentinel2', 'output']
        for field in required:
            if field not in config:
                raise ValueError(f"Missing required config field: {field}")
        
        return config
    
    def validate_config(self) -> bool:
        """Validate configuration without searching."""
        print("Validating configuration...")
        
        try:
            # Study area
            bbox = self.config['study_area']['bbox']
            if len(bbox) != 4:
                raise ValueError("bbox must have 4 values: [west, south, east, north]")
            if bbox[0] >= bbox[2] or bbox[1] >= bbox[3]:
                raise ValueError("Invalid bbox: check longitude/latitude order")
            
            print(f"  ✓ Study area: {self.config['study_area']['name']}")
            print(f"    BBox: {bbox}")
            
            # Date range
            start = datetime.fromisoformat(self.config['date_range']['start'])
            end = datetime.fromisoformat(self.config['date_range']['end'])
            if start >= end:
                raise ValueError("start date must be before end date")
            
            print(f"  ✓ Date range: {start.date()} to {end.date()}")
            
            # Sentinel-2 parameters
            cloud_max = self.config['sentinel2']['cloud_cover_max']
            if not 0 <= cloud_max <= 100:
                raise ValueError("cloud_cover_max must be 0-100")
            
            print(f"  ✓ Cloud cover max: {cloud_max}%")
            
            # Required bands
            bands = self.config['sentinel2']['required_bands']
            print(f"  ✓ Required bands: {', '.join(bands)}")
            
            # Output directory
            data_dir = Path(self.config['output']['data_dir'])
            print(f"  ✓ Output directory: {data_dir}")
            
            print("\nConfiguration is valid.")
            return True
            
        except Exception as e:
            print(f"\n✗ Configuration error: {e}")
            return False
    
    def connect_catalog(self, source: str = "planetary_computer") -> None:
        """Connect to STAC catalog."""
        if source == "planetary_computer":
            if not self.config['sources']['planetary_computer']['enabled']:
                raise ValueError("Planetary Computer source is disabled in config")
            
            api_url = self.config['sources']['planetary_computer']['api_url']
            print(f"Connecting to Planetary Computer STAC API: {api_url}")
            self.catalog_client = Client.open(api_url, modifier=planetary_computer.sign_inplace)
            
        elif source == "copernicus":
            raise NotImplementedError("Copernicus Data Space integration not yet implemented")
        else:
            raise ValueError(f"Unknown source: {source}")
    
    def search_scenes(
        self, 
        date_after: Optional[str] = None, 
        cloud_max: Optional[int] = None
    ) -> List[Dict]:
        """
        Search for Sentinel-2 scenes matching criteria.
        
        Args:
            date_after: Override start date (YYYY-MM-DD)
            cloud_max: Override maximum cloud cover (0-100)
        
        Returns:
            List of scene metadata dictionaries
        """
        # Build search parameters
        bbox = self.config['study_area']['bbox']
        geometry = box(bbox[0], bbox[1], bbox[2], bbox[3])
        
        start_date = date_after if date_after else self.config['date_range']['start']
        end_date = self.config['date_range']['end']
        
        cloud_threshold = cloud_max if cloud_max is not None else self.config['sentinel2']['cloud_cover_max']
        
        collection = self.config['sentinel2']['collection']
        
        print(f"\nSearching {collection}...")
        print(f"  Area: {self.config['study_area']['name']}")
        print(f"  BBox: {bbox}")
        print(f"  Date range: {start_date} to {end_date}")
        print(f"  Cloud cover max: {cloud_threshold}%")
        
        # Search catalog
        search = self.catalog_client.search(
            collections=[collection],
            bbox=bbox,
            datetime=f"{start_date}/{end_date}",
            query={"eo:cloud_cover": {"lt": cloud_threshold}}
        )
        
        # Collect items
        items = list(search.items())
        
        print(f"\nFound {len(items)} scenes")
        
        if not items:
            print("\nNo scenes found. Try:")
            print("  - Expanding date range")
            print("  - Increasing cloud cover threshold")
            print("  - Checking study area coordinates")
            return []
        
        # Extract metadata
        scenes = []
        required_bands = set(self.config['sentinel2']['required_bands'])
        
        for item in items:
            # Get available assets
            available_bands = [k for k in item.assets.keys() if k.startswith('B')]
            has_required = required_bands.issubset(set(available_bands))
            
            # Estimate download size (rough approximation)
            # Typical Sentinel-2 band: ~100-150 MB @ 10m, ~25-35 MB @ 20m
            size_estimate_mb = 0
            for band in required_bands:
                if band in item.assets:
                    # Rough size based on resolution
                    if band in ['B02', 'B03', 'B04']:  # 10m bands
                        size_estimate_mb += 120
                    else:  # 20m bands
                        size_estimate_mb += 30
            
            scene_meta = {
                'scene_id': item.id,
                'datetime': item.datetime.isoformat() if item.datetime else None,
                'cloud_cover': item.properties.get('eo:cloud_cover'),
                'tile_id': item.properties.get('s2:mgrs_tile'),
                'processing_baseline': item.properties.get('s2:processing_baseline'),
                'platform': item.properties.get('platform'),
                'available_bands': available_bands,
                'has_required_bands': has_required,
                'missing_bands': list(required_bands - set(available_bands)),
                'estimated_size_mb': round(size_estimate_mb),
                'bbox': item.bbox,
                'geometry': item.geometry,
                'assets': {k: {'href': v.href, 'type': v.media_type} 
                          for k, v in item.assets.items() if k in required_bands or k == 'SCL'},
                'source': 'planetary_computer',
                'stac_item': item.to_dict()  # Save full STAC item for later
            }
            
            scenes.append(scene_meta)
        
        # Sort by date and cloud cover
        scenes.sort(key=lambda x: (x['datetime'] or '', x['cloud_cover'] or 100))
        
        return scenes
    
    def save_inventory(self, scenes: List[Dict], output_path: Optional[Path] = None) -> Path:
        """Save scene inventory to JSON."""
        if output_path is None:
            metadata_dir = Path(self.config['output']['data_dir']) / self.config['output']['metadata_dir']
            metadata_dir.mkdir(parents=True, exist_ok=True)
            output_path = metadata_dir / 'available_scenes.json'
        
        inventory = {
            'generated': datetime.now(timezone.utc).isoformat(),
            'study_area': self.config['study_area'],
            'date_range': self.config['date_range'],
            'search_parameters': {
                'collection': self.config['sentinel2']['collection'],
                'cloud_cover_max': self.config['sentinel2']['cloud_cover_max'],
                'required_bands': self.config['sentinel2']['required_bands']
            },
            'scene_count': len(scenes),
            'scenes': scenes
        }
        
        with open(output_path, 'w') as f:
            json.dump(inventory, f, indent=2)
        
        print(f"\nInventory saved: {output_path}")
        return output_path
    
    def print_summary(self, scenes: List[Dict]) -> None:
        """Print human-readable summary of available scenes."""
        if not scenes:
            return
        
        print("\n" + "="*80)
        print("AVAILABLE SENTINEL-2 SCENES")
        print("="*80)
        
        for i, scene in enumerate(scenes[:10], 1):  # Show first 10
            print(f"\n[{i}] Scene ID: {scene['scene_id']}")
            print(f"    Date: {scene['datetime'][:10] if scene['datetime'] else 'Unknown'}")
            print(f"    Cloud: {scene['cloud_cover']:.1f}%")
            print(f"    Tile: {scene['tile_id']}")
            print(f"    Bands: {len(scene['available_bands'])} available")
            bands_status = '✓ All' if scene['has_required_bands'] else f"✗ Missing {scene['missing_bands']}"
            print(f"    Required bands: {bands_status}")
            print(f"    Est. size: ~{scene['estimated_size_mb']} MB")
        
        if len(scenes) > 10:
            print(f"\n... and {len(scenes) - 10} more scenes")
        
        print("\n" + "="*80)
        print(f"Total scenes: {len(scenes)}")
        print(f"Total estimated size: ~{sum(s['estimated_size_mb'] for s in scenes)} MB")
        print("="*80)


def main():
    parser = argparse.ArgumentParser(
        description="Discover Sentinel-2 scenes for Karnataka land cover classification",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python discover_sentinel2.py
  python discover_sentinel2.py --validate-config
  python discover_sentinel2.py --date-after 2024-01-01 --cloud-max 15
  python discover_sentinel2.py --source planetary_computer --no-save
        """
    )
    
    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    parser.add_argument(
        '--validate-config',
        action='store_true',
        help='Only validate configuration without searching'
    )
    parser.add_argument(
        '--date-after',
        help='Override start date (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--cloud-max',
        type=int,
        help='Override maximum cloud cover percentage (0-100)'
    )
    parser.add_argument(
        '--source',
        default='planetary_computer',
        choices=['planetary_computer', 'copernicus'],
        help='Data source to search (default: planetary_computer)'
    )
    parser.add_argument(
        '--no-save',
        action='store_true',
        help='Do not save inventory to file'
    )
    parser.add_argument(
        '--output',
        help='Custom output path for inventory JSON'
    )
    
    args = parser.parse_args()
    
    try:
        # Initialize discoverer
        discoverer = Sentinel2Discoverer(args.config)
        
        # Validate configuration
        if not discoverer.validate_config():
            sys.exit(1)
        
        if args.validate_config:
            print("\n✓ Configuration validation complete.")
            sys.exit(0)
        
        # Connect to catalog
        discoverer.connect_catalog(args.source)
        
        # Search scenes
        scenes = discoverer.search_scenes(
            date_after=args.date_after,
            cloud_max=args.cloud_max
        )
        
        if not scenes:
            sys.exit(1)
        
        # Print summary
        discoverer.print_summary(scenes)
        
        # Save inventory
        if not args.no_save:
            output_path = Path(args.output) if args.output else None
            discoverer.save_inventory(scenes, output_path)
            print("\nNext step: Review inventory and download selected scenes")
            print("  python download_sentinel2.py --scene-id <SCENE_ID>")
        
        print("\n✓ Discovery complete.")
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
