"""Download and extract Bellandur Lake boundary from Bengaluru Urban Lakes KML."""
import sys
from pathlib import Path
import json

print("="*80)
print("EXTRACTING BELLANDUR LAKE BOUNDARY")
print("="*80)

# Create boundaries directory
boundary_dir = Path("data/boundaries")
boundary_dir.mkdir(parents=True, exist_ok=True)

# Download KML
kml_url = "https://www.data.opencity.in/dataset/lakes-and-ponds-in-bengaluru-district"
kml_path = boundary_dir / "bengaluru_lakes.kml"

print(f"\n1. Downloading Bengaluru Urban Lakes KML...")
print(f"   Source: {kml_url}")

import subprocess
result = subprocess.run([
    "curl", "-L", "-o", str(kml_path),
    "https://www.opencity.in/documents/WaterBodies_Bangalore.kml"
], capture_output=True, text=True)

if result.returncode != 0 or not kml_path.exists():
    print(f"   ERROR: Download failed")
    print(f"   Trying alternative URL...")
    
    # Try direct KML link
    result = subprocess.run([
        "curl", "-L", "-o", str(kml_path),
        "http://103.242.173.42/karnataka/bangalore_waterbodies.kml"
    ], capture_output=True, text=True)
    
    if result.returncode != 0 or not kml_path.exists():
        print(f"   ERROR: Alternative download also failed")
        sys.exit(1)

size_kb = kml_path.stat().st_size / 1024
print(f"   Downloaded: {kml_path} ({size_kb:.1f} KB)")

# Parse KML and find Bellandur
print(f"\n2. Parsing KML and searching for Bellandur Lake...")

try:
    from lxml import etree
    kml_installed = True
except ImportError:
    kml_installed = False

if not kml_installed:
    print("   Installing lxml...")
    subprocess.run([sys.executable, "-m", "pip", "install", "lxml"], 
                   capture_output=True)
    from lxml import etree

# Parse KML
tree = etree.parse(str(kml_path))
root = tree.getroot()

# KML namespace
ns = {'kml': 'http://www.opengis.net/kml/2.2'}

# Find all Placemarks
placemarks = root.findall('.//kml:Placemark', ns)
print(f"   Found {len(placemarks)} water bodies in KML")

# Search for Bellandur
bellandur_found = False
bellandur_placemark = None

for pm in placemarks:
    name_elem = pm.find('kml:name', ns)
    if name_elem is not None:
        name = name_elem.text
        if name and 'bellandur' in name.lower():
            print(f"   Found: {name}")
            bellandur_placemark = pm
            bellandur_found = True
            break

if not bellandur_found:
    print("   Bellandur not found by name, searching for coordinates...")
    # Bellandur Lake approximate center: 12.9344° N, 77.6805° E
    target_lat, target_lon = 12.9344, 77.6805
    
    min_dist = float('inf')
    closest_pm = None
    
    for pm in placemarks:
        coords_elem = pm.find('.//kml:coordinates', ns)
        if coords_elem is not None:
            coords_text = coords_elem.text.strip()
            # Parse first coordinate
            first_coord = coords_text.split()[0]
            lon, lat, *_ = map(float, first_coord.split(','))
            
            # Calculate distance
            dist = ((lat - target_lat)**2 + (lon - target_lon)**2)**0.5
            if dist < min_dist:
                min_dist = dist
                closest_pm = pm
    
    if closest_pm and min_dist < 0.05:  # ~5km radius
        name_elem = closest_pm.find('kml:name', ns)
        name = name_elem.text if name_elem is not None else "Unknown"
        print(f"   Found closest lake: {name} (distance: {min_dist*111:.1f} km)")
        bellandur_placemark = closest_pm
        bellandur_found = True

if not bellandur_found:
    print("   ERROR: Bellandur Lake not found in KML")
    sys.exit(1)

# Extract coordinates
coords_elem = bellandur_placemark.find('.//kml:coordinates', ns)
if coords_elem is None:
    print("   ERROR: No coordinates found in placemark")
    sys.exit(1)

coords_text = coords_elem.text.strip()
coord_pairs = coords_text.split()

# Convert to GeoJSON
print(f"\n3. Converting to GeoJSON...")
print(f"   Coordinate pairs: {len(coord_pairs)}")

coordinates = []
for pair in coord_pairs:
    parts = pair.split(',')
    if len(parts) >= 2:
        lon, lat = float(parts[0]), float(parts[1])
        coordinates.append([lon, lat])

# Close polygon if not closed
if coordinates[0] != coordinates[-1]:
    coordinates.append(coordinates[0])

print(f"   Polygon vertices: {len(coordinates)}")

# Get bounds
lons = [c[0] for c in coordinates]
lats = [c[1] for c in coordinates]
bounds = {
    'west': min(lons),
    'east': max(lons),
    'south': min(lats),
    'north': max(lats)
}

print(f"   Bounds: {bounds['west']:.4f}W, {bounds['east']:.4f}E, {bounds['south']:.4f}S, {bounds['north']:.4f}N")

# Create GeoJSON
name_elem = bellandur_placemark.find('kml:name', ns)
lake_name = name_elem.text if name_elem is not None else "Bellandur Lake"

geojson = {
    "type": "FeatureCollection",
    "name": "Bellandur Lake Boundary",
    "crs": {
        "type": "name",
        "properties": {
            "name": "EPSG:4326"
        }
    },
    "features": [{
        "type": "Feature",
        "properties": {
            "name": lake_name,
            "source": "Bengaluru Urban Lakes (Tanks) Map",
            "source_url": "https://www.data.opencity.in/dataset/lakes-and-ponds-in-bengaluru-district",
            "note": "Reference boundary from Open City Bengaluru. NOT a legally certified cadastral boundary.",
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

print(f"   Saved: {output_path}")

# Calculate approximate area
print(f"\n4. Validating boundary...")

try:
    import geopandas as gpd
    from shapely.geometry import shape
    
    # Read and validate
    gdf = gpd.read_file(output_path)
    
    print(f"   CRS: {gdf.crs}")
    print(f"   Geometry valid: {gdf.geometry.is_valid.all()}")
    
    # Reproject to UTM for area calculation
    gdf_utm = gdf.to_crs("EPSG:32643")  # UTM 43N
    area_m2 = gdf_utm.geometry.area.iloc[0]
    area_ha = area_m2 / 10000
    area_km2 = area_m2 / 1_000_000
    
    print(f"   Area: {area_ha:.2f} hectares ({area_km2:.3f} km²)")
    
    # Update GeoJSON with calculated area
    geojson['features'][0]['properties']['area_hectares'] = round(area_ha, 2)
    geojson['features'][0]['properties']['area_km2'] = round(area_km2, 3)
    
    with open(output_path, 'w') as f:
        json.dump(geojson, f, indent=2)
    
except ImportError:
    print("   geopandas not available, skipping area calculation")

print("\n" + "="*80)
print("BOUNDARY EXTRACTION COMPLETE")
print("="*80)
print(f"\nOutput: {output_path}")
print(f"Name: {lake_name}")
print(f"Vertices: {len(coordinates)}")
print(f"\nSource: Bengaluru Urban Lakes (Tanks) Map")
print("        https://www.data.opencity.in/dataset/lakes-and-ponds-in-bengaluru-district")
print(f"\n⚠ NOTE: This is a REFERENCE boundary, NOT a legally certified cadastral boundary")
