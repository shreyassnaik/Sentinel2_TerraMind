# Karnataka Land Cover Classification — Data Acquisition Pipeline

## Purpose

This pipeline acquires and organizes real satellite imagery and reference datasets for Karnataka, India, specifically targeting the **Bellandur–Varthur and Bengaluru Urban region**.

The pipeline enables:
- Searching and downloading Sentinel-2 Level-2A imagery
- Discovering Karnataka reference datasets (land cover, water bodies, boundaries)
- Validating downloaded data
- Generating comprehensive dataset manifests

**THIS IS DATA ACQUISITION ONLY.** No model inference, training, or classification is performed here.

---

## Study Area

**Primary:** Bellandur–Varthur Lake Complex, Bengaluru Urban District, Karnataka, India

**Configuration:** `config.yaml` contains the area of interest (AOI), date range, cloud-cover thresholds, and download safeguards.

---

## Directory Structure

```
land_cover_app/data_acquisition/
├── README.md                          # This file
├── config.yaml                        # Configuration (AOI, dates, sources)
├── requirements-data.txt              # Data acquisition dependencies
├── scripts/
│   ├── discover_sentinel2.py          # Search available scenes
│   ├── download_sentinel2.py          # Download selected scenes
│   ├── prepare_imagery.py             # Clip and prepare GeoTIFFs
│   ├── discover_reference_data.py     # Find reference datasets
│   ├── validate_dataset.py            # Validate downloaded data
│   └── build_manifest.py              # Generate dataset manifest
├── tests/
│   ├── __init__.py
│   ├── test_config.py
│   ├── test_scene_selection.py
│   ├── test_validation.py
│   └── test_manifest.py
├── data/
│   ├── raw/sentinel2/                 # Downloaded scenes
│   ├── processed/sentinel2/           # Clipped GeoTIFFs
│   ├── reference/                     # Reference datasets
│   ├── metadata/                      # JSON manifests
│   └── reports/                       # Validation reports
└── .gitignore                         # Exclude data/ from Git
```

---

## Setup

### Prerequisites

- Python 3.9+
- Windows PowerShell (tested environment)
- Internet connection for downloads
- ~5-10 GB disk space for initial datasets

### Install Dependencies

**DO NOT install these yet.** Review `requirements-data.txt` first.

```powershell
# From the repository root
.venv\Scripts\Activate.ps1
pip install -r land_cover_app\data_acquisition\requirements-data.txt
```

### Authentication (If Required)

**Microsoft Planetary Computer:** Some collections require authentication.
- Create account at: https://planetarycomputer.microsoft.com/
- Get subscription key from: https://planetarycomputer.microsoft.com/account/request
- Set environment variable:
  ```powershell
  $env:PC_SDK_SUBSCRIPTION_KEY = "your-key-here"
  ```

**Copernicus Data Space:** Requires registration.
- Register at: https://dataspace.copernicus.eu/
- Credentials: Store in environment or `.env` file (not in Git)

**Never commit credentials to Git.**

---

## Workflow

### 1. Configure Study Area and Parameters

Edit `config.yaml`:
- Adjust `study_area.bbox` or provide a GeoJSON boundary
- Set `date_range.start` and `date_range.end`
- Configure `cloud_cover_max` threshold
- Set `download.max_size_gb` safeguard

```powershell
# Validate configuration
python land_cover_app\data_acquisition\scripts\discover_sentinel2.py --validate-config
```

### 2. Discover Available Sentinel-2 Scenes

Search the catalogue without downloading:

```powershell
python land_cover_app\data_acquisition\scripts\discover_sentinel2.py
```

This generates `data/metadata/available_scenes.json` with:
- Scene IDs and acquisition dates
- Cloud cover percentages
- Available assets (bands)
- Approximate download sizes
- Data source (Planetary Computer or Copernicus)

### 3. Review Scene Inventory

```powershell
# View available scenes
Get-Content data\metadata\available_scenes.json | ConvertFrom-Json | Format-Table

# Filter by date or cloud cover
python land_cover_app\data_acquisition\scripts\discover_sentinel2.py --date-after 2024-01-01 --cloud-max 20
```

### 4. Download Selected Scene(s)

```powershell
# Download a specific scene by ID
python land_cover_app\data_acquisition\scripts\download_sentinel2.py --scene-id "S2B_MSIL2A_20240115T051659_N0510_R019_T43PGS_20240115T070251"

# Download first N scenes meeting criteria
python land_cover_app\data_acquisition\scripts\download_sentinel2.py --top 1 --cloud-max 15

# Download only required bands (B02, B03, B04, B8A, B11, B12)
python land_cover_app\data_acquisition\scripts\download_sentinel2.py --scene-id <SCENE_ID> --bands-only
```

**Safety:** Downloads are limited by `config.yaml` `max_size_gb`. Script prompts for confirmation before large downloads.

### 5. Prepare Imagery (Optional)

Clip full scenes to study area and stack required bands:

```powershell
# Clip and prepare 6-band GeoTIFF for study area
python land_cover_app\data_acquisition\scripts\prepare_imagery.py --scene-id <SCENE_ID>

# Output: data/processed/sentinel2/<SCENE_ID>_6band.tif
```

This:
- Crops to study area bounding box
- Resamples all bands to 10m resolution (if needed)
- Stacks bands in required order: B02, B03, B04, B8A, B11, B12
- Preserves CRS, transform, and nodata values
- Validates output integrity

### 6. Discover Reference Datasets

```powershell
python land_cover_app\data_acquisition\scripts\discover_reference_data.py
```

Generates `data/metadata/reference_sources.json` with:
- Dataset names and publishers
- Official source URLs
- Coverage, date, resolution
- Licenses and restrictions
- Download method (automated, manual, or restricted)

**Automated downloads** (when API available):
- OpenStreetMap water features
- Administrative boundaries

**Manual downloads** (documented retrieval steps):
- ISRO Bhuvan land cover products
- NRSC LULC datasets
- Bengaluru-specific datasets

### 7. Validate Downloaded Data

```powershell
# Validate all datasets
python land_cover_app\data_acquisition\scripts\validate_dataset.py

# Validate specific scene
python land_cover_app\data_acquisition\scripts\validate_dataset.py --scene-id <SCENE_ID>
```

Checks:
- File existence and integrity
- GeoTIFF readability
- CRS and transform presence
- Band count and order
- Pixel data validity (no all-NaN)
- Study area intersection
- Metadata completeness

### 8. Generate Dataset Manifest

```powershell
python land_cover_app\data_acquisition\scripts\build_manifest.py
```

Creates `data/metadata/dataset_manifest.json` with:
- Complete inventory of all datasets
- Acquisition and processing dates
- Geospatial metadata
- File paths and sizes
- Validation status
- Source attribution and licenses

---

## Data Sources

### Sentinel-2 Level-2A Surface Reflectance

**Primary Source:** Microsoft Planetary Computer STAC API
- Collection: `sentinel-2-l2a`
- API: https://planetarycomputer.microsoft.com/api/stac/v1
- Coverage: Global, 2015–present
- Revisit: 2-5 days (dual-satellite constellation)
- Resolution: 10m (visible/NIR), 20m (SWIR)
- License: Free and open (Copernicus program)

**Fallback Source:** Copernicus Data Space Ecosystem
- API: https://catalogue.dataspace.copernicus.eu/
- Direct download via OData API
- Requires free registration

**Scene Naming Convention:**
```
S2A_MSIL2A_YYYYMMDDTHHMMSS_NXXXX_RRRR_TXXXXX_YYYYMMDDTHHMMSS
├─ S2A/S2B: Satellite (A or B)
├─ MSIL2A: Processing level (L2A = surface reflectance)
├─ First timestamp: Sensing start
├─ NXXXX: Processing baseline
├─ RRRR: Relative orbit number
├─ TXXXXX: Tile identifier (e.g., T43PGS for Bengaluru)
└─ Second timestamp: Processing/product timestamp
```

### Karnataka Reference Datasets

**1. ISRO Bhuvan Land Use / Land Cover**
- Publisher: National Remote Sensing Centre (NRSC)
- Portal: https://bhuvan-app1.nrsc.gov.in/2dresources/bhuvanstore.php
- Coverage: India-wide, state/district level
- Resolution: Varies (1:50,000 scale typical)
- Format: Shapefile, GeoTIFF
- Access: **Manual request** via portal (account required)
- Status: **Non-automated** — documented in reference manifest

**2. OpenStreetMap Water Features**
- Publisher: OpenStreetMap contributors
- API: Overpass API
- Coverage: Global, community-mapped
- Format: GeoJSON
- Access: **Automated** via scripts
- License: ODbL (attribution required)
- Quality: Varies; not ground truth

**3. Karnataka Administrative Boundaries**
- Source: OpenStreetMap or GADM
- Coverage: State, district, taluk boundaries
- Format: GeoJSON
- Access: **Automated**
- Use: Study area definition and validation

**4. Bengaluru Water Bodies (BBMP/KSPCB)**
- Publisher: Bengaluru civic/pollution control sources
- Availability: **Uncertain** — requires investigation
- Status: Documented in reference manifest if found

---

## Required Sentinel-2 Bands

The candidate land-cover model (anjanid/land-cover-ca) expects these 6 bands in this exact order:

| Band Name | Sentinel-2 | Native Resolution | Purpose |
|---|---|---|---|
| BLUE | B02 | 10m | Visible spectrum |
| GREEN | B03 | 10m | Visible spectrum |
| RED | B04 | 10m | Visible spectrum |
| NIR_NARROW | B8A | 20m | Vegetation index |
| SWIR_1 | B11 | 20m | Moisture content |
| SWIR_2 | B12 | 20m | Soil/rock discrimination |

**Resampling Note:** B8A, B11, B12 are natively 20m and must be resampled to 10m for stacking. This is handled by `prepare_imagery.py` with bilinear interpolation.

---

## Configuration

### config.yaml Structure

```yaml
study_area:
  name: "Bellandur-Varthur Lakes, Bengaluru"
  bbox:  # WGS84 [west, south, east, north]
    - 77.6500  # West longitude
    - 12.9000  # South latitude
    - 77.7500  # East longitude
    - 12.9800  # North latitude
  crs: "EPSG:4326"
  
date_range:
  start: "2024-01-01"
  end: "2024-03-31"
  
sentinel2:
  cloud_cover_max: 20  # percent
  collection: "sentinel-2-l2a"
  required_bands:
    - "B02"  # Blue
    - "B03"  # Green
    - "B04"  # Red
    - "B8A"  # NIR Narrow
    - "B11"  # SWIR 1
    - "B12"  # SWIR 2
  
download:
  max_size_gb: 5.0
  retry_attempts: 3
  timeout_seconds: 300
  
output:
  data_dir: "land_cover_app/data_acquisition/data"
  overwrite: false
```

---

## Validation Checks

Each validation reports PASS/FAIL with details:

**GeoTIFF Validation:**
- ✅ File exists and is readable
- ✅ Has CRS and affine transform
- ✅ Correct band count (6 for prepared imagery)
- ✅ Nonempty pixel data (not all NaN)
- ✅ Intersects study area
- ✅ Reasonable pixel value ranges

**Metadata Validation:**
- ✅ Scene ID present
- ✅ Acquisition date valid
- ✅ Cloud cover metadata available
- ✅ Source attribution complete

**Study Area Validation:**
- ✅ AOI geometry is valid
- ✅ AOI bounds are reasonable
- ✅ AOI intersects available imagery

---

## Limitations and Known Issues

### Imagery Limitations

1. **Cloud Cover:** Even scenes marked <20% cloud may have clouds over study area
   - **Mitigation:** Visual inspection of downloaded scenes
   
2. **Seasonal Variation:** Vegetation/water vary by season
   - **Recommendation:** Acquire dry season (Dec–Mar) and monsoon (Jun–Sep) scenes
   
3. **Resolution Mismatch:** 20m SWIR bands resampled to 10m
   - **Impact:** Some detail loss in moisture/soil discrimination
   
4. **Tile Boundaries:** Study area may span multiple Sentinel-2 tiles
   - **Current:** Single tile (T43PGS) for Bengaluru
   - **Future:** Multi-tile mosaicking if needed

### Reference Data Limitations

1. **Date Mismatch:** Reference maps may be years old
   - **Action:** Document reference date vs. imagery date
   
2. **Not Ground Truth:** Published maps have their own errors
   - **Accuracy:** NRSC LULC typically 85-90% (stated, not verified)
   
3. **Manual Downloads:** Some datasets require ISRO account approval
   - **Timeline:** May take days or weeks
   
4. **License Ambiguity:** Some government datasets lack clear licenses
   - **Assumption:** Public data for research/education use

### Download Limitations

1. **Rate Limits:** Planetary Computer/Copernicus may throttle requests
   - **Mitigation:** Retry logic with exponential backoff
   
2. **Authentication:** PC requires subscription key for some operations
   - **Setup:** Environment variable `PC_SDK_SUBSCRIPTION_KEY`
   
3. **Network:** Large downloads (1-5 GB per scene) need stable connection
   - **Mitigation:** Resumable downloads where supported

---

## Troubleshooting

### "No scenes found"
- Check date range (Sentinel-2 starts 2015-06-23)
- Expand cloud cover threshold
- Verify study area bounds are correct
- Confirm internet connection

### "Authentication failed"
- Set `PC_SDK_SUBSCRIPTION_KEY` environment variable
- Verify subscription key is active
- Try fallback source (Copernicus)

### "Download size exceeds limit"
- Increase `max_size_gb` in config.yaml
- Download only required bands (--bands-only)
- Process scenes one at a time

### "GeoTIFF validation failed"
- Check CRS is preserved (should be UTM 43N for Karnataka)
- Verify band count matches expected (6 bands)
- Inspect with: `gdalinfo data/processed/sentinel2/<FILE>.tif`

### "Reference data not found"
- Some datasets require manual download from ISRO
- Follow documented steps in `reference_sources.json`
- OpenStreetMap data may be incomplete for rural areas

---

## Commands Quick Reference

```powershell
# 1. Validate configuration
python scripts\discover_sentinel2.py --validate-config

# 2. Search scenes
python scripts\discover_sentinel2.py --date-after 2024-01-01 --cloud-max 20

# 3. Download scene
python scripts\download_sentinel2.py --scene-id <SCENE_ID> --bands-only

# 4. Prepare imagery
python scripts\prepare_imagery.py --scene-id <SCENE_ID>

# 5. Discover references
python scripts\discover_reference_data.py

# 6. Validate all
python scripts\validate_dataset.py

# 7. Build manifest
python scripts\build_manifest.py

# 8. Run tests
python -m pytest tests/ -v
```

---

## Next Steps (After Data Acquisition)

**NOT PART OF THIS TASK:**
- Model integration and inference
- Classification pipeline
- API development
- Frontend/visualization
- Training or fine-tuning

These require separate approval and implementation phases.

---

## Support and Documentation

**Sentinel-2 Resources:**
- User Guide: https://sentinels.copernicus.eu/web/sentinel/user-guides/sentinel-2-msi
- Band Information: https://custom-scripts.sentinel-hub.com/sentinel-2/bands/
- Planetary Computer Docs: https://planetarycomputer.microsoft.com/docs/

**STAC Specification:**
- STAC API: https://stacspec.org/
- PySTAC Client: https://pystac-client.readthedocs.io/

**ISRO/NRSC:**
- Bhuvan Portal: https://bhuvan.nrsc.gov.in/
- Data Request: https://bhuvan-app1.nrsc.gov.in/2dresources/bhuvanstore.php

---

## License and Attribution

**This Pipeline:** Part of TerraMind-Sentinel2 land-cover classification project.

**Data Licenses:**
- Sentinel-2: Free and open (Copernicus program)
- OpenStreetMap: ODbL (attribution required)
- ISRO/NRSC: Refer to individual dataset licenses
- Dynamic World: CC-BY 4.0

**Required Attribution:**
- Copernicus Sentinel data [YEAR]
- OpenStreetMap contributors
- Specific dataset citations in generated manifests

---

## Changelog

**v1.0 (2026-12-03):**
- Initial pipeline implementation
- Bellandur-Varthur study area
- Planetary Computer integration
- Reference data discovery framework
- Validation and manifest generation
