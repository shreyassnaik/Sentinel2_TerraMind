"""Finalize Bellandur Lake baseline with validated boundary."""
import sys
import json
from pathlib import Path
import shutil
import geopandas as gpd

print("="*80)
print("FINALIZING BELLANDUR LAKE BASELINE")
print("="*80)

# Check candidate boundary
candidate_path = Path("data/boundaries/bellandur_lake_osm_candidate.geojson")
canonical_path = Path("data/boundaries/bellandur_lake.geojson")
backup_path = Path("data/boundaries/bellandur_lake_approximate_backup.geojson")

print(f"\n1. Checking boundary files...")
print(f"   Candidate: {candidate_path} - {'EXISTS' if candidate_path.exists() else 'MISSING'}")
print(f"   Canonical: {canonical_path} - {'EXISTS' if canonical_path.exists() else 'MISSING'}")
print(f"   Backup:    {backup_path} - {'EXISTS' if backup_path.exists() else 'MISSING'}")

if not candidate_path.exists():
    print("\nERROR: Candidate boundary not found!")
    sys.exit(1)

# Load candidate
gdf_candidate = gpd.read_file(candidate_path)
print(f"\n2. Candidate boundary details:")
print(f"   Source: OSM relation {gdf_candidate.iloc[0]['osm_id']}")
print(f"   Geometry: {gdf_candidate.geometry.iloc[0].geom_type}")
print(f"   Area: {gdf_candidate.to_crs('EPSG:32643').geometry.iloc[0].area / 10000:.2f} ha")
print(f"   Valid: {gdf_candidate.geometry.iloc[0].is_valid}")

# Check if canonical needs update
update_needed = False

if canonical_path.exists():
    gdf_canonical = gpd.read_file(canonical_path)
    
    # Check if it's the approximate ellipse
    if gdf_canonical.geometry.iloc[0].geom_type == 'Polygon':
        canonical_area = gdf_canonical.to_crs('EPSG:32643').geometry.iloc[0].area / 10000
        
        if abs(canonical_area - 459) < 1:  # Approximate ellipse was 459 ha
            print(f"\n   Current canonical is approximate ellipse ({canonical_area:.2f} ha)")
            update_needed = True
        else:
            print(f"\n   Current canonical area: {canonical_area:.2f} ha")
    else:
        print(f"\n   Current canonical: {gdf_canonical.geometry.iloc[0].geom_type}")
else:
    print(f"\n   Canonical boundary missing")
    update_needed = True

# Update canonical if needed
if update_needed:
    print(f"\n3. Updating canonical boundary...")
    
    # Safety check - ensure backup exists
    if not backup_path.exists():
        print(f"   Creating backup of old boundary...")
        if canonical_path.exists():
            shutil.copy2(canonical_path, backup_path)
            print(f"   Saved: {backup_path}")
    
    # Copy candidate to canonical
    shutil.copy2(candidate_path, canonical_path)
    print(f"   Updated: {canonical_path}")
    print(f"   Source: OSM relation 19751547 (315.36 ha)")
else:
    print(f"\n3. Canonical boundary already up-to-date")

# Create methodology file
print(f"\n4. Creating methodology documentation...")

methodology = f"""BELLANDUR LAKE MONITORING - METHODOLOGY AND LIMITATIONS

Date: 2026-12-03
Project: TerraMind Application 5 - Karnataka Lake Monitoring MVP

================================================================================
1. BOUNDARY SOURCE
================================================================================

File: data/boundaries/bellandur_lake.geojson

Source: OpenStreetMap
Feature: Relation 19751547
Type: MultiPolygon (5 components)
Area: 315.36 hectares
Geographic extent:
  Latitude:  12.9279° to 12.9446° N
  Longitude: 77.6431° to 77.6799° E

Retrieved: 2026-12-03 via OSM API
URL: https://www.openstreetmap.org/relation/19751547

IMPORTANT: This is a PUBLIC REFERENCE BOUNDARY from OpenStreetMap contributors.
It is NOT a legally certified cadastral boundary from Karnataka government
survey records. For legal/regulatory purposes, obtain official boundary from:
  - Karnataka Lake Conservation and Development Authority (KLCDA)
  - Karnataka State Remote Sensing Applications Centre (KSRSAC)
  - Survey of India cadastral records

================================================================================
2. CLASSIFICATION METHOD
================================================================================

Type: Rule-based spectral index classification
Satellite: Sentinel-2 L2A (surface reflectance)
Resolution: 30 meters
Bands used: B02 (Blue), B03 (Green), B04 (Red), B8A (NIR), B11 (SWIR1), B12 (SWIR2)

Indices:
  - NDVI = (NIR - Red) / (NIR + Red)
  - MNDWI = (Green - SWIR1) / (Green + SWIR1)
  - NDWI = (Green - NIR) / (Green + NIR)
  - NDBI = (SWIR1 - NIR) / (SWIR1 + NIR)

Class definitions:
  0 - Water:    MNDWI > 0.3 AND NDVI < 0.2
  1 - Wetland:  0.1 < MNDWI ≤ 0.3 AND 0.1 < NDVI < 0.4
  2 - Built-up: NDBI > 0.0 AND NDVI < 0.2 AND SWIR1 > 0.1
  3 - Forest:   NDVI > 0.4
  4 - Cropland: 0.2 < NDVI ≤ 0.4
  5 - Barren:   All remaining pixels

Classifier: segmentation_inference_improved.py

================================================================================
3. ACQUISITION DATES
================================================================================

2020 Baseline:
  Date: 2020-04-13
  Season: Pre-monsoon (dry season)
  Scene: Sentinel-2 L2A True Color

2026 Comparison:
  Date: 2026-11-23
  Season: Post-monsoon (wet season)
  Scene: Sentinel-2 L2A True Color

Time gap: ~6.6 years
Seasonal difference: April (dry) vs November (wet)

================================================================================
4. CLASSIFICATION RESULTS
================================================================================

Classified area: 314.46 ha (3,494 pixels)
Polygon area: 315.36 ha
Difference: 0.90 ha (0.3%) due to pixel-center sampling at edges

2020 (April 13) - Within Lake Boundary:
  Water:     294.84 ha (93.76%)
  Wetland:    11.52 ha ( 3.66%)
  Built-up:    1.62 ha ( 0.52%)
  Forest:      0.00 ha ( 0.00%)
  Cropland:    0.09 ha ( 0.03%)
  Barren:      6.39 ha ( 2.03%)

2026 (November 23) - Within Lake Boundary:
  Water:     291.78 ha (92.79%)
  Wetland:    14.31 ha ( 4.55%)
  Built-up:    1.71 ha ( 0.54%)
  Forest:      0.09 ha ( 0.03%)
  Cropland:    0.00 ha ( 0.00%)
  Barren:      6.57 ha ( 2.09%)

================================================================================
5. LIMITATIONS
================================================================================

Boundary Limitations:
  1. OSM boundary is not a legal cadastral boundary
  2. Shoreline definition unknown (high/low water mark unclear)
  3. Mapping date unknown (OSM edit history by multiple contributors)
  4. MultiPolygon structure may reflect roads/bridges or mapping artifacts

Classification Limitations:
  1. 30m resolution - fine details not captured
  2. Rule-based thresholds not tuned specifically for eutrophic lakes
  3. No ground-truth validation or field observations
  4. No dedicated aquatic vegetation class
  5. Seasonal variation (April vs November) affects water level and vegetation
  6. Image conditions (cloud, haze, sun angle) differ between dates

Temporal Limitations:
  1. Only two dates - insufficient for robust trend analysis
  2. Different seasons complicate direct comparison
  3. Small area differences (<5 ha) may be seasonal variation, not change
  4. No intermediate dates to assess trend direction

Accuracy Limitations:
  1. No accuracy assessment performed
  2. No high-resolution reference imagery
  3. No confusion matrix or validation metrics
  4. Classification errors possible in all classes

================================================================================
6. APPROPRIATE USE CASES
================================================================================

Suitable for:
  - Preliminary water spread monitoring
  - Proof-of-concept lake classification system
  - MVP demonstration
  - Identifying future data and validation needs
  - Planning field surveys or higher-resolution imagery acquisition

NOT suitable for:
  - Legal encroachment determination
  - Regulatory enforcement actions
  - Court proceedings or litigation
  - Peer-reviewed research publication (without validation)
  - Precise water volume or depth estimation
  - Authoritative boundary delineation

================================================================================
7. RECOMMENDATIONS FOR OPERATIONAL USE
================================================================================

If this system is to be used operationally, the following are required:

1. Boundary:
   - Obtain official cadastral boundary from KLCDA/KSRSAC
   - Validate OSM boundary against official records
   - Document shoreline definition (survey mark, high water, etc.)

2. Classification:
   - Conduct field validation campaign
   - Collect ground-truth samples across all classes
   - Calculate accuracy metrics (overall, producer's, user's)
   - Consider supervised classification trained on Karnataka lakes
   - Add dedicated aquatic vegetation class

3. Temporal:
   - Acquire imagery from same season (e.g., all November)
   - Obtain more frequent temporal coverage (monthly or quarterly)
   - Establish baseline from multiple years to assess normal variation

4. Validation:
   - Acquire high-resolution imagery (Worldview, Pleiades, Planet)
   - Conduct drone/UAV surveys
   - Cross-reference with water quality data
   - Compare with historical maps and surveys

5. Integration:
   - Link with water quality monitoring data
   - Integrate with BBMP/KSPCB compliance records
   - Coordinate with field inspection teams
   - Establish reporting workflow for candidate changes

================================================================================
8. CHANGE DETECTION APPROACH
================================================================================

Method: Pixel-level comparison of 2020 and 2026 classifications

Within lake boundary:
  - Calculate class-to-class transition matrix
  - Report area changes for each class
  - Identify significant transitions (e.g., water to built-up)

Outside lake (100m buffer):
  - Detect potential encroachment candidates
  - Focus on transitions to built-up class
  - Report as candidates requiring field verification, not confirmed encroachment

Limitations:
  - Seasonal differences affect comparability
  - Classification errors propagate to change detection
  - Small changes (<1 ha) within measurement uncertainty
  - No validation of detected changes

================================================================================
9. OUTPUT FILES
================================================================================

Baseline:
  - data/boundaries/bellandur_lake.geojson (OSM boundary)
  - outputs/land_cover_2020_improved.tif (2020 classification)
  - outputs/land_cover_2026_improved.tif (2026 classification)

Review:
  - outputs/bellandur_final_review/bellandur_classification_review.png
  - outputs/bellandur_final_review/bellandur_2020_classification.png
  - outputs/bellandur_final_review/bellandur_2026_classification.png
  - outputs/bellandur_final_review/class_area_within_boundary.csv
  - outputs/bellandur_final_review/baseline_sanity_check.txt

Change Analysis (to be generated):
  - outputs/bellandur_final_review/transition_matrix.csv
  - outputs/bellandur_final_review/class_area_change.csv
  - outputs/bellandur_final_review/buffer_change_candidates.geojson
  - outputs/bellandur_final_review/buffer_change_map.png
  - outputs/bellandur_final_review/monitoring_summary.json

================================================================================
END OF METHODOLOGY
================================================================================
"""

output_dir = Path('outputs/bellandur_final_review')
output_dir.mkdir(parents=True, exist_ok=True)

methodology_path = output_dir / 'methodology_and_limitations.txt'
with open(methodology_path, 'w', encoding='utf-8') as f:
    f.write(methodology)

print(f"   Saved: {methodology_path}")

print(f"\n" + "="*80)
print("BASELINE FINALIZED")
print("="*80)
print(f"\n✓ Boundary: {canonical_path}")
print(f"✓ Methodology: {methodology_path}")
print(f"✓ Status: Ready for change analysis")
print("="*80)
