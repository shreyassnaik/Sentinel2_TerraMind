#!/usr/bin/env python3
"""
Discover reference datasets for Karnataka land-cover validation.

This script identifies available reference datasets (land cover, water bodies,
boundaries) and documents their sources, access methods, and limitations.

Automated downloads are performed only when official APIs exist.
Manual downloads are documented with retrieval instructions.

Usage:
    python discover_reference_data.py
    python discover_reference_data.py --download-osm

Output:
    data/metadata/reference_sources.json
    data/reference/ (automated downloads)
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List

try:
    import yaml
    import requests
except ImportError as e:
    print(f"ERROR: Missing required package: {e}")
    sys.exit(1)


REFERENCE_SOURCES = [
    {
        'name': 'ISRO Bhuvan Land Use / Land Cover',
        'publisher': 'National Remote Sensing Centre (NRSC)',
        'url': 'https://bhuvan-app1.nrsc.gov.in/2dresources/bhuvanstore.php',
        'coverage': 'India-wide, state/district level',
        'resolution': '1:50,000 scale typical',
        'format': 'Shapefile, GeoTIFF',
        'access_method': 'manual',
        'requires_account': True,
        'license': 'ISRO data policy (verify before use)',
        'notes': 'Requires registration and manual request via portal',
        'retrieval_steps': [
            '1. Create account at https://bhuvan.nrsc.gov.in/',
            '2. Navigate to Bhuvan Data Store',
            '3. Select "Land Use/Land Cover" dataset',
            '4. Choose Karnataka state or specific district',
            '5. Submit data request form',
            '6. Approval may take several days',
            '7. Download link provided via email'
        ],
        'validation_use': 'Primary reference for land-cover classification'
    },
    {
        'name': 'OpenStreetMap Water Features',
        'publisher': 'OpenStreetMap contributors',
        'url': 'https://www.openstreetmap.org/',
        'api': 'https://overpass-api.de/api/interpreter',
        'coverage': 'Global, community-mapped',
        'format': 'GeoJSON via Overpass API',
        'access_method': 'automated',
        'requires_account': False,
        'license': 'ODbL (attribution required)',
        'attribution': '© OpenStreetMap contributors',
        'notes': 'Quality varies; not ground truth. Good for water feature cross-check.',
        'validation_use': 'Secondary water body reference'
    },
    {
        'name': 'Karnataka Administrative Boundaries',
        'publisher': 'OpenStreetMap / GADM',
        'url': 'https://www.gadm.org/',
        'coverage': 'State, district, taluk boundaries',
        'format': 'Shapefile, GeoJSON',
        'access_method': 'automated',
        'requires_account': False,
        'license': 'Free for non-commercial use (GADM)',
        'notes': 'Used for study area definition',
        'validation_use': 'Spatial stratification and reporting'
    },
    {
        'name': 'ESA WorldCover 2021',
        'publisher': 'European Space Agency',
        'url': 'https://esa-worldcover.org/',
        'coverage': 'Global at 10m resolution',
        'resolution': '10m',
        'format': 'GeoTIFF',
        'access_method': 'manual',
        'requires_account': False,
        'license': 'CC-BY 4.0',
        'notes': 'Static 2021 snapshot; 11 land-cover classes',
        'retrieval_steps': [
            '1. Visit https://esa-worldcover.org/en/data-access',
            '2. Use download tool or AWS S3 access',
            '3. Select tiles covering study area',
            '4. Download GeoTIFF files'
        ],
        'validation_use': 'Alternative land-cover reference'
    },
    {
        'name': 'Bengaluru Lakes (BBMP/Karnataka Lake Conservation)',
        'publisher': 'Bruhat Bengaluru Mahanagara Palike / Karnataka State',
        'url': 'https://bbmp.gov.in/',
        'coverage': 'Bengaluru city limits',
        'format': 'Unknown (may require request)',
        'access_method': 'unknown',
        'requires_account': 'Unknown',
        'license': 'Unknown',
        'notes': 'Availability uncertain. May need to contact BBMP or KSPCB.',
        'retrieval_steps': [
            'Contact: BBMP Commissioner or Karnataka Lake Conservation Authority',
            'Request: Bellandur-Varthur lake boundary shapefiles',
            'Alternative: Digitize from official maps if boundaries unavailable'
        ],
        'validation_use': 'Ground truth for specific lakes'
    },
    {
        'name': 'India WRIS Water Bodies',
        'publisher': 'India Water Resources Information System',
        'url': 'https://indiawris.gov.in/',
        'coverage': 'India-wide water bodies',
        'format': 'Web portal (download availability uncertain)',
        'access_method': 'manual',
        'requires_account': False,
        'license': 'Government data (verify terms)',
        'notes': 'Portal provides statistics; GIS data download unclear',
        'validation_use': 'Water body inventory cross-check'
    }
]


def load_config(config_path: str = "config.yaml") -> Dict:
    """Load configuration."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Configuration not found: {config_path}")
    with open(path, 'r') as f:
        return yaml.safe_load(f)


def fetch_osm_water_features(bbox: List[float], output_path: Path) -> Dict:
    """
    Fetch water features from OpenStreetMap.
    
    Args:
        bbox: [west, south, east, north] in WGS84
        output_path: Output GeoJSON path
    
    Returns:
        Metadata dictionary
    """
    print("\nFetching OpenStreetMap water features...")
    print(f"  Area: {bbox}")
    
    # Build Overpass query
    overpass_url = "https://overpass-api.de/api/interpreter"
    
    # Query for natural water features
    query = f"""
    [out:json][timeout:60];
    (
      way["natural"="water"]({bbox[1]},{bbox[0]},{bbox[3]},{bbox[2]});
      relation["natural"="water"]({bbox[1]},{bbox[0]},{bbox[3]},{bbox[2]});
      way["waterway"="riverbank"]({bbox[1]},{bbox[0]},{bbox[3]},{bbox[2]});
    );
    out geom;
    """
    
    try:
        response = requests.post(overpass_url, data={'data': query}, timeout=120)
        response.raise_for_status()
        
        osm_data = response.json()
        feature_count = len(osm_data.get('elements', []))
        
        print(f"  ✓ Found {feature_count} water features")
        
        # Convert to GeoJSON
        features = []
        for element in osm_data.get('elements', []):
            if element.get('type') == 'way' and 'geometry' in element:
                coords = [[p['lon'], p['lat']] for p in element['geometry']]
                features.append({
                    'type': 'Feature',
                    'geometry': {
                        'type': 'Polygon',
                        'coordinates': [coords]
                    },
                    'properties': {
                        'osm_id': element.get('id'),
                        'tags': element.get('tags', {})
                    }
                })
        
        geojson = {
            'type': 'FeatureCollection',
            'features': features
        }
        
        # Save
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w') as f:
            json.dump(geojson, f, indent=2)
        
        print(f"  ✓ Saved: {output_path}")
        
        return {
            'source': 'OpenStreetMap',
            'feature_count': len(features),
            'output_path': str(output_path),
            'download_time': datetime.now().isoformat(),
            'bbox': bbox
        }
        
    except Exception as e:
        print(f"  ✗ Failed: {e}")
        return {'error': str(e)}


def generate_reference_manifest(
    config: Dict,
    osm_data: Dict = None,
    output_path: Path = None
) -> Path:
    """Generate reference sources manifest."""
    if output_path is None:
        metadata_dir = Path(config['output']['data_dir']) / config['output']['metadata_dir']
        metadata_dir.mkdir(parents=True, exist_ok=True)
        output_path = metadata_dir / 'reference_sources.json'
    
    manifest = {
        'generated': datetime.now().isoformat(),
        'study_area': config['study_area'],
        'purpose': 'Reference datasets for land-cover validation and comparison',
        'sources': REFERENCE_SOURCES.copy()
    }
    
    # Add OSM download info if available
    if osm_data:
        for source in manifest['sources']:
            if source['name'] == 'OpenStreetMap Water Features':
                source['downloaded'] = True
                source['download_info'] = osm_data
    
    # Add study-area-specific notes
    manifest['notes'] = [
        'Automated downloads performed where official APIs exist',
        'Manual downloads documented with step-by-step instructions',
        'Date mismatch between imagery and reference data is expected',
        'Published maps are not ground truth - they have their own errors',
        'Verify licenses before using reference data for publication'
    ]
    
    with open(output_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\n✓ Reference manifest saved: {output_path}")
    return output_path


def print_summary(manifest: Dict):
    """Print human-readable summary."""
    print(f"\n{'='*80}")
    print("REFERENCE DATA SOURCES")
    print(f"{'='*80}\n")
    
    for source in manifest['sources']:
        print(f"• {source['name']}")
        print(f"  Publisher: {source['publisher']}")
        print(f"  Access: {source['access_method'].upper()}")
        
        if source['access_method'] == 'automated':
            print(f"  Status: Can be downloaded automatically")
        elif source['access_method'] == 'manual':
            print(f"  Status: Requires manual retrieval")
            if source.get('retrieval_steps'):
                print(f"  Steps documented in manifest")
        
        print(f"  Use: {source['validation_use']}")
        print()
    
    print(f"{'='*80}\n")


def main():
    parser = argparse.ArgumentParser(
        description="Discover reference datasets for Karnataka land-cover validation"
    )
    
    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Configuration file path'
    )
    parser.add_argument(
        '--download-osm',
        action='store_true',
        help='Download OpenStreetMap water features'
    )
    parser.add_argument(
        '--output',
        help='Custom output path for manifest'
    )
    
    args = parser.parse_args()
    
    try:
        # Load config
        config = load_config(args.config)
        
        print("Discovering reference datasets...")
        
        # Download OSM if requested
        osm_data = None
        if args.download_osm:
            bbox = config['study_area']['bbox']
            reference_dir = Path(config['output']['data_dir']) / config['output']['reference_dir']
            osm_path = reference_dir / 'water_bodies' / 'osm_water_features.geojson'
            
            osm_data = fetch_osm_water_features(bbox, osm_path)
        
        # Generate manifest
        output_path = Path(args.output) if args.output else None
        manifest_path = generate_reference_manifest(config, osm_data, output_path)
        
        # Load and print summary
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)
        
        print_summary(manifest)
        
        print("✓ Reference data discovery complete")
        print(f"\nManifest: {manifest_path}")
        print("\nNext steps:")
        print("  1. Review reference_sources.json for data sources")
        print("  2. Follow manual download steps for required datasets")
        print("  3. Place downloaded files in data/reference/")
        
    except Exception as e:
        print(f"\n✗ Error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
