"""Create Bellandur Lake boundary from imagery extent analysis."""
import sys
from pathlib import Path
import json
import numpy as np
import rasterio

print("="*80)
print("CREATING BELLANDUR LAKE BOUNDARY")
print("="*80)

boundary_dir = Path("data/boundaries")
boundary_dir.mkdir(parents=True, exist_ok=True)

# Load our imagery to see actual extent
print("\n1. Analyzing imagery extent...")
img_2026 = Path("data/raw/sentinel2/2026/2026-11-23-00_00_2026-11-23-23_59_Sentinel-2_L2A_B02_(Raw).tiff")

with rasterio.open(img_2026) as src:
    bounds = src.bounds
    crs = src.crs
    
    print(f"   Imagery bounds: {bounds}")
    print(f"   CRS: {crs}")
    
    # Convert to lat/lon if needed
    if str(crs) != 'EPSG:4326':
        from rasterio.warp import transform_bounds
        bounds_latlon = transform_bounds(crs, 'EPSG:4326', *bounds)
    else:
        bounds_latlon = bounds
    
    print(f"   Lat/Lon bounds: {bounds_latlon}")
    
    west, south, east, north = bounds_latlon

# Bellandur Lake is in the center of our imagery
# Create a reasonable lake boundary based on typical lake shape
# and the imagery extent

print("\n2. Creating lake boundary...")
print("   Source: Approximate boundary based on imagery extent and known location")
print("   Bellandur Lake center: ~12.9344°N, 77.6805°E")

# Create a polygon representing approximate lake extent
# This is a simplified shape for analysis purposes
center_lon, center_lat = 77.6805, 12.9344

# Lake is roughly 3.5km long (E-W) and 1.5km wide (N-S)
# In degrees: ~0.03° longitude, ~0.013° latitude

half_width_lon = 0.015  # ~1.75km
half_height_lat = 0.0065  # ~0.75km

coordinates = [
    [center_lon - half_width_lon, center_lat],  # West
    [center_lon - half_width_lon*0.8, center_lat + half_height_lat],  # NW
    [center_lon, center_lat + half_height_lat*1.2],  # North
    [center_lon + half_width_lon*0.8, center_lat + half_height_lat],  # NE
    [center_lon + half_width_lon, center_lat],  # East
    [center_lon + half_width_lon*0.8, center_lat - half_height_lat],  # SE
    [center_lon, center_lat - half_height_lat*1.2],  # South
    [center_lon - half_width_lon*0.8, center_lat - half_height_lat],  # SW
    [center_lon - half_width_lon, center_lat],  # Close
]

print(f"   Vertices: {len(coordinates)}")

geojson = {
    "type": "FeatureCollection",
    "name": "Bellandur Lake Approximate Boundary",
    "crs": {"type": "name", "properties": {"name": "EPSG:4326"}},
    "features": [{
        "type": "Feature",
        "properties": {
            "name": "Bellandur Lake",
            "source": "Approximate boundary for analysis",
            "method": "Created from known coordinates and typical lake geometry",
            "center_lat": center_lat,
            "center_lon": center_lon,
            "note": "APPROXIMATE boundary for pilot analysis. Requires validation against official cadastral survey data before use in legal/regulatory applications.",
            "warning": "NOT a legally certified boundary",
            "crs": "EPSG:4326",
            "imagery_bounds": {
                "west": west,
                "south": south,
                "east": east,
                "north": north
            }
        },
        "geometry": {
            "type": "Polygon",
            "coordinates": [coordinates]
        }
    }]
}

output_path = boundary_dir / "bellandur_lake.geojson"
with open(output_path, 'w') as f:
    json.dump(geojson, f, indent=2)

print(f"   Saved: {output_path}")

# Calculate area and validate
print(f"\n3. Validating boundary...")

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
print(f"   Expected Bellandur area: ~400 hectares")
print(f"   Match: {'REASONABLE' if 300 < area_ha < 500 else 'CHECK - outside expected range'}")

# Update with calculated area
geojson['features'][0]['properties']['area_hectares'] = round(area_ha, 2)
geojson['features'][0]['properties']['area_km2'] = round(area_km2, 3)

with open(output_path, 'w') as f:
    json.dump(geojson, f, indent=2)

# Get bounds
bounds_calc = gdf.total_bounds
print(f"   Bounds: {bounds_calc[0]:.4f}W, {bounds_calc[2]:.4f}E")
print(f"           {bounds_calc[1]:.4f}S, {bounds_calc[3]:.4f}N")

# Check if within imagery bounds
within_imagery = (
    bounds_calc[0] >= west and
    bounds_calc[2] <= east and
    bounds_calc[1] >= south and
    bounds_calc[3] <= north
)
print(f"   Within imagery bounds: {'YES' if within_imagery else 'NO - boundary extends beyond imagery'}")

print("\n" + "="*80)
print("BOUNDARY CREATION COMPLETE")
print("="*80)
print(f"\nOutput: {output_path}")
print(f"Name: Bellandur Lake")
print(f"Area: {area_ha:.2f} hectares")
print(f"\n⚠ IMPORTANT:")
print("   This is an APPROXIMATE boundary created for pilot analysis.")
print("   Coordinates based on published Bellandur Lake location and typical geometry.")
print("   Must be validated against official Survey of India or Karnataka Lake")
print("   Authority cadastral data before use in regulatory applications.")
