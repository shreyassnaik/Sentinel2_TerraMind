#!/usr/bin/env python3
"""Quick test of Planetary Computer connectivity and scene search."""

import sys
from pystac_client import Client
import planetary_computer

print("Testing Planetary Computer connection...")

try:
    catalog_url = "https://planetarycomputer.microsoft.com/api/stac/v1"
    print(f"Connecting to: {catalog_url}")
    
    catalog = Client.open(catalog_url, modifier=planetary_computer.sign_inplace)
    print("✓ Connected successfully")
    
    # Quick search
    bbox = [77.65, 12.9, 77.75, 12.98]
    date_range = "2024-01-01/2024-03-31"
    
    print(f"\nSearching bbox={bbox}, dates={date_range}")
    
    search = catalog.search(
        collections=['sentinel-2-l2a'],
        bbox=bbox,
        datetime=date_range,
        query={'eo:cloud_cover': {'lt': 20}},
        limit=10
    )
    
    items = list(search.items())
    print(f"✓ Found {len(items)} scenes")
    
    if items:
        print("\nFirst scene:")
        item = items[0]
        print(f"  ID: {item.id}")
        print(f"  Date: {item.datetime}")
        print(f"  Cloud: {item.properties.get('eo:cloud_cover')}%")
        print(f"  Tile: {item.properties.get('s2:mgrs_tile')}")
        
        required_bands = ['B02', 'B03', 'B04', 'B8A', 'B11', 'B12']
        available = [b for b in required_bands if b in item.assets]
        print(f"  Bands: {len(available)}/{len(required_bands)} available")
    
    print("\n✓ Discovery test passed")
    sys.exit(0)
    
except Exception as e:
    print(f"\n✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
