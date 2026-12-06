"""Retrieve Bellandur Lake boundary from OpenStreetMap relation 19751547."""
import sys
import json
import time
from pathlib import Path
import requests
import geopandas as gpd
from shapely.geometry import shape, mapping

print("="*80)
print("RETRIEVING BELLANDUR LAKE FROM OPENSTREETMAP")
print("="*80)

# OSM relation ID for Bellandur Lake
RELATION_ID = 19751547

print(f"\nTarget: OSM Relation {RELATION_ID}")
print("Source: https://in.geoview.info/bellandur_lake%2C19751547r")

# Try multiple Overpass API endpoints
endpoints = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter",
]

# Overpass query to get the complete multipolygon geometry
query = f"""
[out:json][timeout:60];
relation({RELATION_ID});
out geom;
"""

osm_data = None
used_endpoint = None

print(f"\nTrying Overpass API endpoints...")

headers = {
    'User-Agent': 'TerraMind-Sentinel2/1.0 (Bellandur Lake monitoring research)',
}

for endpoint in endpoints:
    try:
        print(f"\n  Trying: {endpoint}")
        response = requests.post(
            endpoint,
            data={"data": query},
            headers=headers,
            timeout=60
        )
        
        if response.status_code == 200:
            osm_data = response.json()
            used_endpoint = endpoint
            print(f"  ✓ Success!")
            break
        else:
            print(f"  ✗ HTTP {response.status_code}: {response.text[:200]}")
            
    except requests.exceptions.Timeout:
        print(f"  ✗ Timeout")
    except requests.exceptions.RequestException as e:
        print(f"  ✗ Error: {e}")
    
    time.sleep(2)  # Be polite to servers

if osm_data is None:
    print("\n" + "="*80)
    print("ERROR: Could not retrieve data from any Overpass endpoint")
    print("="*80)
    sys.exit(1)

# Parse OSM data
print(f"\n" + "="*80)
print("PARSING OSM DATA")
print("="*80)

elements = osm_data.get('elements', [])

if not elements:
    print("ERROR: No elements returned")
    sys.exit(1)

relation = elements[0]
print(f"\nRelation ID: {relation.get('id')}")
print(f"Type: {relation.get('type')}")

# Extract tags
tags = relation.get('tags', {})
print(f"\nTags:")
for key, value in tags.items():
    print(f"  {key}: {value}")

# Extract geometry
# OSM multipolygon relations have 'members' with 'outer' and 'inner' roles
members = relation.get('members', [])

if not members:
    print("\nERROR: No members in relation")
    sys.exit(1)

print(f"\nMembers: {len(members)}")

# Build polygon geometry
outer_ways = []
inner_ways = []

for member in members:
    role = member.get('role', '')
    geometry = member.get('geometry', [])
    
    if not geometry:
        print(f"  Warning: Member {member.get('ref')} has no geometry")
        continue
    
    # Convert OSM geometry to coordinate list
    coords = [(point['lon'], point['lat']) for point in geometry]
    
    if role == 'outer':
        outer_ways.append(coords)
        print(f"  Outer way: {len(coords)} points")
    elif role == 'inner':
        inner_ways.append(coords)
        print(f"  Inner way: {len(coords)} points")

if not outer_ways:
    print("\nERROR: No outer ways found")
    sys.exit(1)

# For simple case: single outer ring
if len(outer_ways) == 1 and len(inner_ways) == 0:
    # Simple polygon
    coords = outer_ways[0]
    
    # Ensure closed ring
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    
    geom = {
        "type": "Polygon",
        "coordinates": [coords]
    }
    
elif len(outer_ways) == 1 and len(inner_ways) > 0:
    # Polygon with holes
    outer = outer_ways[0]
    if outer[0] != outer[-1]:
        outer.append(outer[0])
    
    holes = []
    for inner in inner_ways:
        if inner[0] != inner[-1]:
            inner.append(inner[0])
        holes.append(inner)
    
    geom = {
        "type": "Polygon",
        "coordinates": [outer] + holes
    }
    
else:
    # MultiPolygon
    print(f"\nNote: Multiple outer ways detected - creating MultiPolygon")
    polygons = []
    
    for outer in outer_ways:
        if outer[0] != outer[-1]:
            outer.append(outer[0])
        polygons.append([outer])
    
    geom = {
        "type": "MultiPolygon",
        "coordinates": polygons
    }

# Create GeoDataFrame
print(f"\n" + "="*80)
print("CREATING GEOJSON")
print("="*80)

shapely_geom = shape(geom)

# Validate geometry
if not shapely_geom.is_valid:
    print(f"\nWarning: Geometry is invalid, attempting to fix...")
    shapely_geom = shapely_geom.buffer(0)
    if shapely_geom.is_valid:
        print("  ✓ Fixed")
    else:
        print("  ✗ Could not fix geometry")

gdf = gpd.GeoDataFrame(
    {
        'name': [tags.get('name', 'Bellandur Lake')],
        'name_en': [tags.get('name:en', '')],
        'osm_id': [relation.get('id')],
        'osm_type': ['relation'],
        'natural': [tags.get('natural', '')],
        'water': [tags.get('water', '')],
        'wikidata': [tags.get('wikidata', '')],
        'source': ['OpenStreetMap'],
        'retrieved': ['2026-12-03'],
    },
    geometry=[shapely_geom],
    crs='EPSG:4326'
)

# Calculate basic info
print(f"\nGeometry type: {shapely_geom.geom_type}")
print(f"CRS: {gdf.crs}")
print(f"Is valid: {shapely_geom.is_valid}")

# Get bounds
bounds = shapely_geom.bounds
print(f"\nBounds (lon/lat):")
print(f"  West:  {bounds[0]:.6f}°")
print(f"  South: {bounds[1]:.6f}°")
print(f"  East:  {bounds[2]:.6f}°")
print(f"  North: {bounds[3]:.6f}°")

# Compare with published extent
print(f"\nPublished extent (NGT report):")
print(f"  Lat:  12.9277° N to 12.9464° N")
print(f"  Lon:  77.6420° E to 77.6807° E")

lat_match = (12.9277 <= bounds[1] <= 12.9464) and (12.9277 <= bounds[3] <= 12.9464)
lon_match = (77.6420 <= bounds[0] <= 77.6807) and (77.6420 <= bounds[2] <= 77.6807)

print(f"\nExtent comparison:")
print(f"  Latitude overlap: {'✓ Yes' if lat_match else '✗ No'}")
print(f"  Longitude overlap: {'✓ Yes' if lon_match else '✗ No'}")

# Calculate area in projected CRS (UTM 43N for Bangalore)
gdf_utm = gdf.to_crs('EPSG:32643')
area_m2 = gdf_utm.geometry.iloc[0].area
area_ha = area_m2 / 10000
area_km2 = area_m2 / 1000000

print(f"\nArea (UTM 43N projection):")
print(f"  {area_m2:,.0f} m²")
print(f"  {area_ha:.2f} hectares")
print(f"  {area_km2:.3f} km²")

# Save candidate boundary
output_dir = Path("data/boundaries")
output_dir.mkdir(parents=True, exist_ok=True)

candidate_path = output_dir / "bellandur_lake_osm_candidate.geojson"

gdf.to_file(candidate_path, driver='GeoJSON')

print(f"\n" + "="*80)
print("SAVED CANDIDATE BOUNDARY")
print("="*80)
print(f"\nFile: {candidate_path}")
print(f"Source: OpenStreetMap relation {RELATION_ID}")
print(f"Endpoint: {used_endpoint}")
print(f"Retrieved: 2026-12-03")
print(f"\nNote: This is a public reference boundary from OSM contributors.")
print("It is NOT a legally certified cadastral boundary.")

# Save metadata
metadata = {
    "source": "OpenStreetMap",
    "relation_id": RELATION_ID,
    "url": f"https://www.openstreetmap.org/relation/{RELATION_ID}",
    "reference_url": "https://in.geoview.info/bellandur_lake%2C19751547r",
    "endpoint": used_endpoint,
    "retrieved": "2026-12-03",
    "crs": "EPSG:4326",
    "geometry_type": shapely_geom.geom_type,
    "is_valid": shapely_geom.is_valid,
    "bounds": {
        "west": bounds[0],
        "south": bounds[1],
        "east": bounds[2],
        "north": bounds[3]
    },
    "area": {
        "hectares": area_ha,
        "square_kilometers": area_km2
    },
    "tags": tags,
    "note": "Public reference boundary from OSM contributors. Not a legally certified cadastral boundary."
}

metadata_path = output_dir / "bellandur_lake_osm_metadata.json"
with open(metadata_path, 'w') as f:
    json.dump(metadata, f, indent=2)

print(f"\nMetadata: {metadata_path}")

print("\n" + "="*80)
