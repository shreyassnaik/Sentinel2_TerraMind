"""Retrieve Bellandur Lake boundary using OSM API directly."""
import sys
import json
import time
from pathlib import Path
import requests
import geopandas as gpd
from shapely.geometry import shape, mapping, Polygon
from shapely.ops import unary_union

print("="*80)
print("RETRIEVING BELLANDUR LAKE FROM OSM API")
print("="*80)

RELATION_ID = 19751547

headers = {
    'User-Agent': 'TerraMind-Sentinel2/1.0 (Bellandur Lake monitoring research)',
}

# Try OSM API for relation full data
print(f"\nFetching relation {RELATION_ID} from OSM API...")

try:
    url = f"https://www.openstreetmap.org/api/0.6/relation/{RELATION_ID}/full.json"
    print(f"URL: {url}")
    
    response = requests.get(url, headers=headers, timeout=60)
    
    if response.status_code != 200:
        print(f"ERROR: HTTP {response.status_code}")
        print(response.text[:500])
        sys.exit(1)
    
    data = response.json()
    print("✓ Success!")
    
except Exception as e:
    print(f"ERROR: {e}")
    sys.exit(1)

# Parse elements
elements = data.get('elements', [])
print(f"\nTotal elements: {len(elements)}")

# Find the relation
relation = None
nodes_dict = {}
ways_dict = {}

for elem in elements:
    if elem['type'] == 'node':
        nodes_dict[elem['id']] = (elem['lon'], elem['lat'])
    elif elem['type'] == 'way':
        ways_dict[elem['id']] = elem['nodes']
    elif elem['type'] == 'relation' and elem['id'] == RELATION_ID:
        relation = elem

if not relation:
    print("ERROR: Relation not found in response")
    sys.exit(1)

print(f"\nRelation found:")
print(f"  ID: {relation['id']}")
print(f"  Members: {len(relation['members'])}")

tags = relation.get('tags', {})
print(f"\n Tags:")
for k, v in tags.items():
    print(f"    {k}: {v}")

# Build geometry from members
outer_rings = []
inner_rings = []

for member in relation['members']:
    if member['type'] != 'way':
        continue
    
    way_id = member['ref']
    role = member['role']
    
    if way_id not in ways_dict:
        print(f"  Warning: Way {way_id} not found in data")
        continue
    
    node_ids = ways_dict[way_id]
    coords = []
    
    for node_id in node_ids:
        if node_id in nodes_dict:
            coords.append(nodes_dict[node_id])
        else:
            print(f"  Warning: Node {node_id} not found")
    
    if len(coords) < 3:
        print(f"  Warning: Way {way_id} has only {len(coords)} coordinates")
        continue
    
    # Ensure closed
    if coords[0] != coords[-1]:
        coords.append(coords[0])
    
    if role == 'outer':
        outer_rings.append(coords)
        print(f"  Outer way {way_id}: {len(coords)} points")
    elif role == 'inner':
        inner_rings.append(coords)
        print(f"  Inner way {way_id}: {len(coords)} points")

if not outer_rings:
    print("\nERROR: No outer rings found")
    sys.exit(1)

# Create polygon
print(f"\nConstructing geometry...")
print(f"  Outer rings: {len(outer_rings)}")
print(f"  Inner rings: {len(inner_rings)}")

if len(outer_rings) == 1:
    # Simple polygon or polygon with holes
    geom = Polygon(outer_rings[0], holes=inner_rings if inner_rings else None)
else:
    # Multiple outer rings - multipolygon
    polygons = [Polygon(ring) for ring in outer_rings]
    geom = unary_union(polygons)

print(f"  Geometry type: {geom.geom_type}")
print(f"  Is valid: {geom.is_valid}")

if not geom.is_valid:
    print("  Attempting to fix...")
    geom = geom.buffer(0)
    print(f"  Fixed: {geom.is_valid}")

# Create GeoDataFrame
gdf = gpd.GeoDataFrame(
    {
        'name': [tags.get('name', 'Bellandur Lake')],
        'name_en': [tags.get('name:en', '')],
        'osm_id': [RELATION_ID],
        'osm_type': ['relation'],
        'natural': [tags.get('natural', '')],
        'water': [tags.get('water', '')],
        'wikidata': [tags.get('wikidata', '')],
        'source': ['OpenStreetMap'],
        'retrieved': ['2026-12-03'],
    },
    geometry=[geom],
    crs='EPSG:4326'
)

# Calculate statistics
bounds = geom.bounds
print(f"\nBounds (lon/lat):")
print(f"  West:  {bounds[0]:.6f}°")
print(f"  South: {bounds[1]:.6f}°")
print(f"  East:  {bounds[2]:.6f}°")
print(f"  North: {bounds[3]:.6f}°")

print(f"\nPublished extent (NGT report):")
print(f"  Lat:  12.9277° N to 12.9464° N")
print(f"  Lon:  77.6420° E to 77.6807° E")

lat_overlap = (bounds[1] <= 12.9464 and bounds[3] >= 12.9277)
lon_overlap = (bounds[0] <= 77.6807 and bounds[2] >= 77.6420)

print(f"\nExtent comparison:")
print(f"  Latitude overlap: {'✓ Yes' if lat_overlap else '✗ No'}")
print(f"  Longitude overlap: {'✓ Yes' if lon_overlap else '✗ No'}")

# Area calculation
gdf_utm = gdf.to_crs('EPSG:32643')
area_m2 = gdf_utm.geometry.iloc[0].area
area_ha = area_m2 / 10000
area_km2 = area_m2 / 1000000

print(f"\nArea (UTM 43N projection):")
print(f"  {area_m2:,.0f} m²")
print(f"  {area_ha:.2f} hectares")
print(f"  {area_km2:.3f} km²")

# Save
output_dir = Path("data/boundaries")
output_dir.mkdir(parents=True, exist_ok=True)

candidate_path = output_dir / "bellandur_lake_osm_candidate.geojson"
gdf.to_file(candidate_path, driver='GeoJSON')

print(f"\n" + "="*80)
print("SAVED CANDIDATE BOUNDARY")
print("="*80)
print(f"\nFile: {candidate_path}")
print(f"Source: OpenStreetMap relation {RELATION_ID}")
print(f"Retrieved: 2026-12-03")
print(f"\nNote: This is a public reference boundary from OSM contributors.")
print("It is NOT a legally certified cadastral boundary.")

# Save metadata
metadata = {
    "source": "OpenStreetMap",
    "relation_id": RELATION_ID,
    "url": f"https://www.openstreetmap.org/relation/{RELATION_ID}",
    "api_endpoint": f"https://www.openstreetmap.org/api/0.6/relation/{RELATION_ID}/full.json",
    "retrieved": "2026-12-03",
    "crs": "EPSG:4326",
    "geometry_type": geom.geom_type,
    "is_valid": geom.is_valid,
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
