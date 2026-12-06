"""Verify three-zone analysis claims through direct computation."""
import numpy as np
import rasterio
import geopandas as gpd
from pathlib import Path

print("="*80)
print("THREE-ZONE ANALYSIS VERIFICATION")
print("="*80)

# Class names
CLASS_NAMES = {0: 'Water', 1: 'Wetland', 2: 'Built-up', 3: 'Forest', 4: 'Cropland', 5: 'Barren'}

# Load rasters
print("\n1. Loading rasters...")
with rasterio.open('outputs/land_cover_2020_improved.tif') as src:
    class_2020 = src.read(1)
    transform = src.transform
    pixel_area_ha = abs(transform.a * transform.e) / 10000

with rasterio.open('outputs/land_cover_2026_improved.tif') as src:
    class_2026 = src.read(1)

print(f"   Shape: {class_2020.shape}")
print(f"   Pixel area: {pixel_area_ha:.4f} ha")

# Load masks
print("\n2. Loading zone masks...")
with rasterio.open('outputs/bellandur_monitoring/zone1_lake_interior_mask.tif') as src:
    lake_mask = src.read(1)

with rasterio.open('outputs/bellandur_monitoring/zone3_buffer_outside_mask.tif') as src:
    buffer_mask = src.read(1)

with rasterio.open('outputs/bellandur_monitoring/lake_interior_analysis_2020.tif') as src:
    lake_analysis_2020 = src.read(1)

with rasterio.open('outputs/bellandur_monitoring/lake_interior_analysis_2026.tif') as src:
    lake_analysis_2026 = src.read(1)

# Load change polygons
gdf_changes = gpd.read_file('outputs/bellandur_monitoring/buffer_change_polygons.geojson')

print(f"   Lake mask pixels: {np.sum(lake_mask == 1)}")
print(f"   Buffer mask pixels: {np.sum(buffer_mask == 1)}")

# Verify lake interior analysis
print("\n3. VERIFY LAKE INTERIOR CLASSIFICATION")
print("-" * 80)

lake_pixels = lake_mask == 1

print("Lake analysis 2020:")
unique_2020, counts_2020 = np.unique(lake_analysis_2020[lake_pixels], return_counts=True)
for cat_id, cnt in zip(unique_2020, counts_2020):
    area = cnt * pixel_area_ha
    pct = 100 * cnt / np.sum(lake_pixels)
    cat_name = {0: 'Open Water', 1: 'Wetland/Marsh', 2: 'Vegetated Water', 
                3: 'Exposed Surface', 4: 'Mixed/Uncertain'}.get(cat_id, 'Unknown')
    print(f"  {cat_id}: {cat_name:20s} - {cnt:5,} px, {area:7.2f} ha ({pct:5.2f}%)")

# Check if vegetated water matches baseline water
baseline_water_2020 = (class_2020[lake_pixels] == 0)
veg_water_2020 = (lake_analysis_2020[lake_pixels] == 2)
print(f"\n  Baseline water (class 0): {np.sum(baseline_water_2020):,} px")
print(f"  Vegetated water (cat 2): {np.sum(veg_water_2020):,} px")
print(f"  Overlap: {np.sum(baseline_water_2020 & veg_water_2020):,} px")

print("\nLake analysis 2026:")
unique_2026, counts_2026 = np.unique(lake_analysis_2026[lake_pixels], return_counts=True)
for cat_id, cnt in zip(unique_2026, counts_2026):
    area = cnt * pixel_area_ha
    pct = 100 * cnt / np.sum(lake_pixels)
    cat_name = {0: 'Open Water', 1: 'Wetland/Marsh', 2: 'Vegetated Water',
                3: 'Exposed Surface', 4: 'Mixed/Uncertain'}.get(cat_id, 'Unknown')
    print(f"  {cat_id}: {cat_name:20s} - {cnt:5,} px, {area:7.2f} ha ({pct:5.2f}%)")

baseline_water_2026 = (class_2026[lake_pixels] == 0)
veg_water_2026 = (lake_analysis_2026[lake_pixels] == 2)
print(f"\n  Baseline water (class 0): {np.sum(baseline_water_2026):,} px")
print(f"  Vegetated water (cat 2): {np.sum(veg_water_2026):,} px")
print(f"  Overlap: {np.sum(baseline_water_2026 & veg_water_2026):,} px")

# Key check: Are pixels being forced into water classes?
print("\n  CHECK: Are all lake pixels forced into water-related categories?")
print(f"  Total lake pixels: {np.sum(lake_pixels)}")
print(f"  Open Water (0): {np.sum(lake_analysis_2026[lake_pixels] == 0)}")
print(f"  Wetland (1): {np.sum(lake_analysis_2026[lake_pixels] == 1)}")
print(f"  Vegetated Water (2): {np.sum(lake_analysis_2026[lake_pixels] == 2)}")
print(f"  Exposed Surface (3): {np.sum(lake_analysis_2026[lake_pixels] == 3)}")
print(f"  Mixed/Uncertain (4): {np.sum(lake_analysis_2026[lake_pixels] == 4)}")
water_related = np.sum((lake_analysis_2026[lake_pixels] == 0) | 
                       (lake_analysis_2026[lake_pixels] == 1) |
                       (lake_analysis_2026[lake_pixels] == 2))
print(f"  Water-related (0,1,2): {water_related} ({100*water_related/np.sum(lake_pixels):.1f}%)")

# Verify buffer change calculation
print("\n4. VERIFY BUFFER CHANGE CALCULATION")
print("-" * 80)

buffer_pixels = buffer_mask == 1

# Extract buffer classifications
buffer_2020 = class_2020[buffer_pixels]
buffer_2026 = class_2026[buffer_pixels]

print(f"Buffer zone pixels: {np.sum(buffer_pixels)}")
print(f"Buffer zone area: {np.sum(buffer_pixels) * pixel_area_ha:.2f} ha")

# Calculate transitions to built-up
transitions = {}
for from_cls in range(6):
    to_buildup = (buffer_2020 == from_cls) & (buffer_2026 == 2)
    count = np.sum(to_buildup)
    if count > 0:
        area_ha = count * pixel_area_ha
        transitions[f"{CLASS_NAMES[from_cls]}_to_BuiltUp"] = {
            'pixels': count,
            'area_ha': area_ha
        }
        print(f"  {CLASS_NAMES[from_cls]:10s} → Built-up: {count:5,} px ({area_ha:6.2f} ha)")

# Total change to built-up (excluding already built-up)
total_to_buildup = np.sum((buffer_2020 != 2) & (buffer_2026 == 2))
total_area_ha = total_to_buildup * pixel_area_ha

print(f"\n  Total change to Built-up: {total_to_buildup} px ({total_area_ha:.2f} ha)")
print(f"  (Excluding already Built-up pixels)")

# Verify polygon count
print(f"\n  Change polygons in GeoJSON: {len(gdf_changes)}")
if len(gdf_changes) > 0:
    total_poly_area = gdf_changes['area_ha'].sum()
    print(f"  Total polygon area: {total_poly_area:.2f} ha")

# Verify boundary
print("\n5. VERIFY BOUNDARY USAGE")
print("-" * 80)

boundary_path = Path("data/boundaries/bellandur_lake_osm_candidate.geojson")
gdf_boundary = gpd.read_file(boundary_path)

osm_id = gdf_boundary.iloc[0]['osm_id']
boundary_area_utm = gdf_boundary.to_crs('EPSG:32643').geometry.iloc[0].area / 10000

print(f"  Boundary file: {boundary_path}")
print(f"  OSM ID: {osm_id}")
print(f"  Boundary area: {boundary_area_utm:.2f} ha")
print(f"  Source: {gdf_boundary.iloc[0]['source']}")

if osm_id == 19751547:
    print(f"  ✓ Using OSM relation 19751547")
else:
    print(f"  ✗ NOT using OSM relation 19751547")

print("\n" + "="*80)
print("VERIFICATION SUMMARY")
print("="*80)

# Calculate totals
total_lake_pixels = np.sum(lake_pixels)
veg_water_2020_pct = 100 * np.sum(veg_water_2020) / total_lake_pixels
veg_water_2026_pct = 100 * np.sum(veg_water_2026) / total_lake_pixels

print(f"\n1. LAKE INTERIOR CLASSIFICATION:")
print(f"   2020 Vegetated Water: {np.sum(veg_water_2020):,} px ({veg_water_2020_pct:.2f}%)")
print(f"   2026 Vegetated Water: {np.sum(veg_water_2026):,} px ({veg_water_2026_pct:.2f}%)")
print(f"   Claim: ~93% vegetated water")
print(f"   Status: {'PASS' if 92 <= veg_water_2020_pct <= 95 and 92 <= veg_water_2026_pct <= 94 else 'FAIL'}")

print(f"\n2. BUFFER CHANGE CALCULATION:")
print(f"   Total change to Built-up: {total_to_buildup} px ({total_area_ha:.2f} ha)")
print(f"   Claim: 3.06 ha")
print(f"   Status: {'PASS' if abs(total_area_ha - 3.06) < 0.01 else 'FAIL'}")

print(f"\n3. BOUNDARY USAGE:")
print(f"   OSM relation: {osm_id}")
print(f"   Claim: OSM relation 19751547")
print(f"   Status: {'PASS' if osm_id == 19751547 else 'FAIL'}")

print("\n" + "="*80)
