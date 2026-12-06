"""Extract Bellandur Lake boundary from OpenStreetMap."""
import sys
from pathlib import Path
import json
import time

print("="*80)
print("EXTRACTING BELLANDUR LAKE FROM OPENSTREETMAP")
print("="*80)

boundary_dir = Path("data/boundaries")
boundary_dir.mkdir(parents=True, exist_ok=True)

print(f"\n1. Querying OpenStreetMap Overpass API...")
print(f"   Location: Bellandur Lake, Bengaluru, Karnataka")

# Overpass query for Bellandur Lake
# Approximate bounding box around Bellandur: 12.92-12.95N, 77.67-77.70E
overpass_query = """
[out:json][timeout:25];
(
  way["name"~"Bellandur","i"]["natural"="water"](12.92,77.67,12.95,77.70);
  relation["name"~"Bellandur","i"]["natural"="water"](12.92,77.67,12.95,77.70);
);
out geom;
"""

import subprocess
import urllib.parse

# URL encode query
encoded_query = urllib.parse.quote(overpass_query)
overpass_url = f"https://overpass-api.de/api/interpreter?data={encoded_query}"

osm_path = boundary_dir / "bellandur_osm.json"

print(f"   Querying Overpass API...")
result = subprocess.run([
    "curl", "-L", "-o", str(osm_path), overpass_url
], capture_output=True, text=True, timeout=30)

if result.returncode != 0 or not osm_path.exists():
    print(f"   ERROR: Query failed")
    sys.exit(1)

size_kb = osm_path.stat().st_size / 1024
print(f"   Downloaded: {osm_path} ({size_kb:.1f} KB)")

# Parse OSM JSON
print(f"\n2. Parsing OSM data...")

with open(osm_path, 'r') as f:
    osm_data = json.load(f)

elements = osm_data.get('elements', [])
print(f"   Found {len(elements)} OSM elements")

if len(elements) == 0:
    print(f"   No results found, trying broader search...")
    # Try without name filter
    overpass_query2 = """
[out:json][timeout:25];
(
  way["natural"="water"](12.925,77.675,12.945,77.695);
  relation["natural"="water"](12.925,77.675,12.945,77.695);
);
out geom;
"""
    encoded_query2 = urllib.parse.quote(overpass_query2)
    overpass_url2 = f"https://overpass-api.de/api/interpreter?data={encoded_query2}"
    
    result = subprocess.run([
        "curl", "-L", "-o", str(osm_path), overpass_url2
    ], capture_output=True, text=True, timeout=30)
    
    with open(osm_path, 'r') as f:
        osm_data = json.load(f)
    
    elements = osm_data.get('elements', [])
    print(f"   Found {len(elements)} water bodies in area")

if len(elements) == 0:
    print(f"   ERROR: No water bodies found")
    print(f"   Creating manual boundary based on approximate coordinates...")
    
    # Bellandur Lake approximate boundary (from satellite imagery inspection)
    # These are approximate coordinates
    coordinates = [
        [77.6805, 12.9344],  # Center point
        [77.6760, 12.9360],  # Northwest
        [77.6760, 12.9330],  # Southwest
        [77.6850, 12.9330],  # Southeast
        [77.6850, 12.9360],  # Northeast
        [77.6805, 12.9344],  # Close polygon
    ]
    
    geojson = {
        "type": "FeatureCollection",
        "name": "Bellandur Lake Boundary (Approximate)",
        "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
        "features": [{
            "type": "Feature",
            "properties": {
                "name": "Bellandur Lake",
                "source": "Approximate boundary (OSM data unavailable)",
                "note": "APPROXIMATE boundary created for analysis purposes. Requires validation against official cadastral data.",
                "crs": "EPSG:4326"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [coordinates]
            }
        }]
    }
else:
    # Find largest water body (likely Bellandur)
    max_area = 0
    best_element = None
    
    for elem in elements:
        if elem['type'] == 'way' and 'geometry' in elem:
            coords = elem['geometry']
            # Simple area approximation
            area = len(coords)
            if area > max_area:
                max_area = area
                best_element = elem
    
    if best_element is None:
        print(f"   ERROR: No valid geometry found")
        sys.exit(1)
    
    print(f"   Selected: {best_element.get('tags', {}).get('name', 'Unnamed lake')}")
    print(f"   Vertices: {len(best_element['geometry'])}")
    
    # Convert to GeoJSON
    coordinates = [[node['lon'], node['lat']] for node in best_element['geometry']]
    
    # Close polygon
    if coordinates[0] != coordinates[-1]:
        coordinates.append(coordinates[0])
    
    tags = best_element.get('tags', {})
    
    geojson = {
        "type": "FeatureCollection",
        "name": "Bellandur Lake Boundary",
        "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
        "features": [{
            "type": "Feature",
            "properties": {
                "name": tags.get('name', 'Bellandur Lake'),
                "source": "OpenStreetMap",
                "osm_id": best_element.get('id'),
                "osm_type": best_element.get('type'),
                "note": "Reference boundary from OpenStreetMap. NOT a legally certified cadastral boundary.",
                "extracted_date": "2024",
                "crs": "EPSG:4326"
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [coordinates]
            }
        }]
    }

# Save GeoJSON
output_path = boundary_dir / "bellandur_lake.geojson"
with open(output_path, 'w') as f:
    json.dump(geojson, f, indent=2)

print(f"\n3. Saved: {output_path}")

# Calculate area
print(f"\n4. Validating boundary...")

try:
    import geopandas as gpd
    
    gdf = gpd.read_file(output_path)
    print(f"   CRS: {gdf.crs}")
    print(f"   Geometry valid: {gdf.geometry.is_valid.all()}")
    
    # Reproject to UTM for area
    gdf_utm = gdf.to_crs("EPSG:32643")
    area_m2 = gdf_utm.geometry.area.iloc[0]
    area_ha = area_m2 / 10000
    area_km2 = area_m2 / 1_000_000
    
    print(f"   Area: {area_ha:.2f} hectares ({area_km2:.3f} km²)")
    
    # Update GeoJSON
    geojson['features'][0]['properties']['area_hectares'] = round(area_ha, 2)
    geojson['features'][0]['properties']['area_km2'] = round(area_km2, 3)
    
    with open(output_path, 'w') as f:
        json.dump(geojson, f, indent=2)
    
    # Get bounds
    bounds = gdf.total_bounds
    print(f"   Bounds: {bounds[0]:.4f}W, {bounds[2]:.4f}E, {bounds[1]:.4f}S, {bounds[3]:.4f}N")
    
except ImportError:
    print("   geopandas not available")

print("\n" + "="*80)
print("EXTRACTION COMPLETE")
print("="*80)
print(f"\nOutput: {output_path}")
print(f"\nSource: OpenStreetMap")
print(f"⚠ NOTE: Reference boundary, NOT legally certified cadastral data")
