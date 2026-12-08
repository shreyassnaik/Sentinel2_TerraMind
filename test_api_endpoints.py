#!/usr/bin/env python3
"""Quick test to verify API endpoints are serving data correctly."""

import requests
import sys

BASE_URL = "http://localhost:8000"

endpoints = [
    "/data/geojson/bellandur_boundary_osm_19751547.geojson",
    "/data/geojson/buffer_change_polygons.geojson",
    "/data/comparison/land_cover_2020.png",
    "/data/comparison/land_cover_2026.png",
]

print("Testing API endpoints...")
print("=" * 60)

all_ok = True
for endpoint in endpoints:
    url = BASE_URL + endpoint
    try:
        response = requests.get(url, timeout=5)
        if response.status_code == 200:
            content_type = response.headers.get('content-type', 'unknown')
            size = len(response.content)
            print(f"✓ {endpoint}")
            print(f"  Status: {response.status_code}, Type: {content_type}, Size: {size:,} bytes")
        else:
            print(f"✗ {endpoint}")
            print(f"  Status: {response.status_code}")
            all_ok = False
    except Exception as e:
        print(f"✗ {endpoint}")
        print(f"  Error: {e}")
        all_ok = False
    print()

print("=" * 60)
if all_ok:
    print("All endpoints OK!")
    sys.exit(0)
else:
    print("Some endpoints failed!")
    sys.exit(1)
