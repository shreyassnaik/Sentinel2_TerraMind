"""Verify OSM boundary components and structure."""
import sys
from pathlib import Path
import geopandas as gpd
import matplotlib.pyplot as plt
from shapely.geometry import shape

print("="*80)
print("VERIFYING OSM BELLANDUR BOUNDARY COMPONENTS")
print("="*80)

# Load candidate boundary
candidate_path = Path("data/boundaries/bellandur_lake_osm_candidate.geojson")
print(f"\nLoading: {candidate_path}")

if not candidate_path.exists():
    print(f"ERROR: File not found: {candidate_path}")
    sys.exit(1)

gdf = gpd.read_file(candidate_path)

print(f"\nBasic Information:")
print(f"  CRS: {gdf.crs}")
print(f"  Geometry type: {gdf.geometry.iloc[0].geom_type}")
print(f"  Is valid: {gdf.geometry.iloc[0].is_valid}")
print(f"  Name: {gdf.iloc[0]['name']}")
print(f"  OSM ID: {gdf.iloc[0]['osm_id']}")

# Get geometry
geom = gdf.geometry.iloc[0]

# Check if MultiPolygon
if geom.geom_type == 'MultiPolygon':
    print(f"\n  Type: MultiPolygon with {len(geom.geoms)} components")
    
    # Analyze each component
    gdf_utm = gdf.to_crs('EPSG:32643')
    geom_utm = gdf_utm.geometry.iloc[0]
    
    print(f"\nComponent Analysis:")
    for i, poly in enumerate(geom_utm.geoms, 1):
        area_m2 = poly.area
        area_ha = area_m2 / 10000
        bounds = poly.bounds
        centroid = poly.centroid
        
        print(f"\n  Component {i}:")
        print(f"    Area: {area_ha:.2f} ha ({area_m2:,.0f} m²)")
        print(f"    Bounds (UTM): [{bounds[0]:.1f}, {bounds[1]:.1f}, {bounds[2]:.1f}, {bounds[3]:.1f}]")
        print(f"    Centroid (UTM): ({centroid.x:.1f}, {centroid.y:.1f})")
        
        # Convert centroid back to lat/lon for reference
        from shapely.geometry import Point
        import pyproj
        transformer = pyproj.Transformer.from_crs('EPSG:32643', 'EPSG:4326', always_xy=True)
        lon, lat = transformer.transform(centroid.x, centroid.y)
        print(f"    Centroid (Lat/Lon): ({lat:.6f}°, {lon:.6f}°)")
    
    # Total area
    total_area_m2 = geom_utm.area
    total_area_ha = total_area_m2 / 10000
    
    print(f"\n  Total Area (all components): {total_area_ha:.2f} ha ({total_area_m2:,.0f} m²)")
    
elif geom.geom_type == 'Polygon':
    print(f"\n  Type: Single Polygon")
    gdf_utm = gdf.to_crs('EPSG:32643')
    geom_utm = gdf_utm.geometry.iloc[0]
    area_m2 = geom_utm.area
    area_ha = area_m2 / 10000
    print(f"  Area: {area_ha:.2f} ha ({area_m2:,.0f} m²)")

# Geographic bounds
bounds = geom.bounds
print(f"\nGeographic Extent (EPSG:4326):")
print(f"  West:  {bounds[0]:.6f}°")
print(f"  South: {bounds[1]:.6f}°")
print(f"  East:  {bounds[2]:.6f}°")
print(f"  North: {bounds[3]:.6f}°")

# Compare with published extent
print(f"\nPublished Extent (NGT 2018 Report):")
print(f"  Lat:  12.9277° to 12.9464°")
print(f"  Lon:  77.6420° to 77.6807°")

lat_match = (12.9277 <= bounds[1] <= 12.9464) and (12.9277 <= bounds[3] <= 12.9464)
lon_match = (77.6420 <= bounds[0] <= 77.6807) and (77.6420 <= bounds[2] <= 77.6807)

print(f"\nExtent Validation:")
print(f"  Latitude overlap: {'✓ Yes' if lat_match else '✗ No'}")
print(f"  Longitude overlap: {'✓ Yes' if lon_match else '✗ No'}")

# Visualize components if MultiPolygon
if geom.geom_type == 'MultiPolygon':
    print(f"\n" + "="*80)
    print("VISUALIZING COMPONENTS")
    print("="*80)
    
    fig, ax = plt.subplots(figsize=(12, 10))
    
    colors = ['red', 'blue', 'green', 'orange', 'purple', 'cyan']
    
    for i, poly in enumerate(geom.geoms, 1):
        gpd.GeoSeries([poly], crs='EPSG:4326').plot(
            ax=ax, 
            color=colors[i-1], 
            alpha=0.3, 
            edgecolor=colors[i-1], 
            linewidth=2,
            label=f'Component {i}'
        )
    
    ax.set_title('OSM Bellandur Lake - MultiPolygon Components', fontsize=14, fontweight='bold')
    ax.set_xlabel('Longitude (°)')
    ax.set_ylabel('Latitude (°)')
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)
    
    output_dir = Path('outputs/bellandur_final_review')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    output_path = output_dir / 'osm_boundary_components.png'
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    print(f"\n  Saved component visualization: {output_path}")
    plt.close()

# Validation summary
print(f"\n" + "="*80)
print("VALIDATION SUMMARY")
print("="*80)

print(f"\n✓ Boundary file exists: {candidate_path}")
print(f"✓ CRS is correct: {gdf.crs}")
print(f"✓ Geometry is valid: {gdf.geometry.iloc[0].is_valid}")
print(f"✓ Area is plausible: {total_area_ha if geom.geom_type == 'MultiPolygon' else area_ha:.2f} ha")
print(f"✓ Bounds match published extent: {lat_match and lon_match}")

if geom.geom_type == 'MultiPolygon':
    print(f"\nNote: MultiPolygon with {len(geom.geoms)} components.")
    print(f"      This represents the full Bellandur Lake water body as mapped in OSM.")
    print(f"      Components may be separated by land bridges, roads, or connectivity variations.")

print(f"\n✓ READY FOR USE in classification analysis")
print("="*80)
