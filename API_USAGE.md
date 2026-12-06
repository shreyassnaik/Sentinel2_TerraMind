# TerraMind API Usage Guide

## Overview

The TerraMind Land-Cover Classification API provides end-to-end processing of Sentinel-2 satellite imagery for land-cover classification using rule-based spectral indices.

**Status**: ✅ **FULLY FUNCTIONAL** - End-to-end workflow tested and verified

**Classification Method**: Rule-based spectral indices (NDVI, NDWI, MNDWI, NDBI)  
**NOT using machine learning model** - Uses improved spectral thresholding logic

## Quick Start

### 1. Start the API

```powershell
# From TerraMind-Sentinel2 directory
.venv\Scripts\python.exe land_cover_api.py
```

API will be available at: `http://localhost:8000`  
Interactive docs at: `http://localhost:8000/docs`

### 2. Prepare Input Data

Create a ZIP archive containing Sentinel-2 band files:

**Required bands:**
- B02 (Blue)
- B03 (Green)
- B04 (Red)
- B8A (NIR Narrow)
- B11 (SWIR 1)
- B12 (SWIR 2)

**File naming:** Files should contain band identifiers (e.g., `*B02*.tif`, `*B03*.tif`)

**Format:** Surface reflectance, 0-1 range, GeoTIFF format

### 3. Upload and Process

**Using Python:**

```python
import requests

# Upload ZIP
with open('sentinel2_bands.zip', 'rb') as f:
    files = {'file': ('sentinel2_bands.zip', f, 'application/zip')}
    response = requests.post('http://localhost:8000/predict', files=files)

job_data = response.json()
job_id = job_data['job_id']
print(f"Job ID: {job_id}")
print(f"Status: {job_data['status']}")
print(f"Bands found: {job_data['bands_found']}")
```

**Using curl:**

```bash
curl -X POST "http://localhost:8000/predict" \
  -F "file=@sentinel2_bands.zip" \
  -H "accept: application/json"
```

### 4. Poll Job Status

```python
import time

while True:
    response = requests.get(f'http://localhost:8000/results/{job_id}')
    data = response.json()
    
    print(f"Status: {data['status']}")
    
    if data['status'] == 'completed':
        print("Processing complete!")
        print(f"Statistics: {data['statistics']}")
        break
    elif data['status'] == 'failed':
        print(f"Error: {data['error']}")
        break
    
    time.sleep(5)
```

### 5. Download Results

```python
# Download GeoTIFF
response = requests.get(f'http://localhost:8000/download/{job_id}/geotiff')
with open('land_cover.tif', 'wb') as f:
    f.write(response.content)

# Download GeoJSON
response = requests.get(f'http://localhost:8000/download/{job_id}/geojson')
with open('land_cover.geojson', 'wb') as f:
    f.write(response.content)

# Download statistics
response = requests.get(f'http://localhost:8000/download/{job_id}/statistics')
with open('land_cover.json', 'wb') as f:
    f.write(response.content)
```

## API Endpoints

### GET /health

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "land-cover-classification",
  "timestamp": "2026-12-06T06:46:53.158269",
  "classification_method": "rule-based_spectral_indices"
}
```

### GET /classes

Get available land-cover classes.

**Response:**
```json
{
  "classes": [
    {"id": 0, "name": "Water", "description": "Water bodies"},
    {"id": 1, "name": "Wetland", "description": "Wetlands and marshy areas"},
    {"id": 2, "name": "Built-up", "description": "Urban and built-up areas"},
    {"id": 3, "name": "Forest", "description": "Forest and dense vegetation"},
    {"id": 4, "name": "Cropland", "description": "Agricultural areas"},
    {"id": 5, "name": "Barren", "description": "Barren land and sparse vegetation"}
  ]
}
```

### POST /predict

Submit classification job.

**Parameters:**
- `file`: ZIP archive containing Sentinel-2 bands (required)

**Response (success):**
```json
{
  "job_id": "0925e937-6518-4280-a68a-2fa57965223d",
  "status": "queued",
  "message": "Classification job queued for processing",
  "check_url": "/results/0925e937-6518-4280-a68a-2fa57965223d",
  "bands_found": ["B02", "B03", "B04", "B8A", "B11", "B12"]
}
```

**Response (error - missing bands):**
```json
{
  "detail": {
    "error": "Missing required bands",
    "required": ["B02", "B03", "B04", "B8A", "B11", "B12"],
    "missing": ["B03", "B04"],
    "found": ["B02", "B8A", "B11", "B12"]
  }
}
```

### GET /results/{job_id}

Get job status and results.

**Response (queued):**
```json
{
  "job_id": "...",
  "status": "queued",
  "created": "2026-12-06T06:46:53.158269",
  "classification_method": "rule-based_spectral_indices",
  "message": "Job queued, processing will start shortly"
}
```

**Response (processing):**
```json
{
  "job_id": "...",
  "status": "processing",
  "created": "2026-12-06T06:46:53.158269",
  "started": "2026-12-06T06:46:55.123456",
  "classification_method": "rule-based_spectral_indices",
  "message": "Classification in progress, please check back shortly"
}
```

**Response (completed):**
```json
{
  "job_id": "...",
  "status": "completed",
  "created": "2026-12-06T06:46:53.158269",
  "started": "2026-12-06T06:46:55.123456",
  "completed": "2026-12-06T06:47:02.345678",
  "classification_method": "rule-based_spectral_indices",
  "results": {
    "geotiff_url": "/download/.../geotiff",
    "geojson_url": "/download/.../geojson",
    "statistics_url": "/download/.../statistics"
  },
  "statistics": {
    "class_names": ["Water", "Wetland", "Built-up", "Forest", "Cropland", "Barren"],
    "crs": "EPSG:32643",
    "resolution_m": 30,
    "shape": [184, 260],
    "method": "rule-based spectral indices (improved)",
    "indices_used": ["NDVI", "NDWI", "MNDWI", "NDBI"],
    "class_distribution": {
      "forest": {"pixels": 22416, "percentage": 46.86},
      "cropland": {"pixels": 11810, "percentage": 24.69},
      "built_up": {"pixels": 9433, "percentage": 19.72},
      "water": {"pixels": 258, "percentage": 0.54},
      "wetland": {"pixels": 25, "percentage": 0.05},
      "other": {"pixels": 3898, "percentage": 8.15}
    }
  }
}
```

**Response (failed):**
```json
{
  "job_id": "...",
  "status": "failed",
  "created": "2026-12-06T06:46:53.158269",
  "classification_method": "rule-based_spectral_indices",
  "error": "Classification failed: ...",
  "stderr": "..."
}
```

### GET /download/{job_id}/{file_type}

Download result files.

**Parameters:**
- `file_type`: `geotiff`, `geojson`, or `statistics`

**Response:** File download

### DELETE /results/{job_id}

Delete job and cleanup files.

**Response:**
```json
{
  "message": "Job ... deleted"
}
```

## Output Format

### GeoTIFF (land_cover.tif)

- **Format:** Single-band GeoTIFF
- **CRS:** EPSG:32643 (UTM 43N for Bengaluru region)
- **Resolution:** 30m × 30m
- **Data type:** uint8
- **Values:** 0-5 representing land-cover classes
- **Compression:** LZW

**Class mapping:**
- 0: Water
- 1: Wetland
- 2: Built-up
- 3: Forest
- 4: Cropland
- 5: Barren

### GeoJSON (land_cover.geojson)

Vector polygons with class attributes.

**Structure:**
```json
{
  "type": "FeatureCollection",
  "crs": {
    "type": "name",
    "properties": {"name": "EPSG:32643"}
  },
  "features": [
    {
      "type": "Feature",
      "properties": {
        "class_id": 0,
        "class_name": "Water"
      },
      "geometry": {
        "type": "Polygon",
        "coordinates": [...]
      }
    }
  ]
}
```

### Statistics JSON (land_cover.json)

Classification metadata and statistics.

## Testing

Run the comprehensive test suite:

```powershell
# Start API in one terminal
.venv\Scripts\python.exe land_cover_api.py

# Run tests in another terminal
.venv\Scripts\python.exe test_api_workflow.py
```

**Tests performed:**
1. Health check
2. Classes endpoint
3. Upload valid ZIP
4. Upload invalid ZIP (missing bands) - should reject
5. Poll job status until completion
6. Download and validate GeoTIFF
7. Download and validate GeoJSON
8. Verify statistics

**Test results (verified 2026-12-06):**
- ✅ All 7 tests passed
- ✅ Upload to download: ~7 seconds
- ✅ GeoTIFF: 184×260 pixels, EPSG:32643, all 6 classes present
- ✅ GeoJSON: 3437 features, valid geometry
- ✅ Invalid uploads rejected with clear error messages

## Classification Logic

The API uses `segmentation_inference_improved.py` which implements:

**Spectral Indices:**
- **NDVI** = (NIR - RED) / (NIR + RED) → vegetation
- **NDWI** = (GREEN - NIR) / (GREEN + NIR) → water
- **MNDWI** = (GREEN - SWIR1) / (GREEN + SWIR1) → water (better discrimination)
- **NDBI** = (SWIR1 - NIR) / (SWIR1 + NIR) → built-up areas

**Classification Rules:**
1. Water: MNDWI > 0.3 AND NDVI < 0.2
2. Wetland: 0.1 < MNDWI ≤ 0.3 AND 0.1 < NDVI < 0.4
3. Built-up: NDBI > 0 AND NDVI < 0.2 AND SWIR1 > 0.1
4. Forest: NDVI > 0.4
5. Cropland: 0.2 < NDVI ≤ 0.4
6. Barren: Everything else

**Processing Steps:**
1. Load and stack required bands
2. Reproject to UTM 43N (EPSG:32643)
3. Resample to 30m resolution
4. Calculate spectral indices on raw reflectance (0-1 scale)
5. Apply classification rules
6. Generate GeoTIFF and vectorize to GeoJSON
7. Calculate class statistics

## Limitations

1. **Not ML-based:** Uses rule-based thresholding, not machine learning
2. **Fixed thresholds:** Spectral thresholds may not generalize to all regions
3. **Region-specific:** UTM zone 43N hardcoded for Bengaluru
4. **Resolution:** 30m resolution limits detail
5. **No validation:** Classification accuracy not measured against ground truth
6. **In-memory storage:** Job state stored in memory (lost on restart)
7. **Synchronous processing:** Background tasks run synchronously (suitable for local MVP)
8. **No authentication:** API has no access control

## Production Deployment Considerations

For production use, consider:

1. **Database:** Store job state in persistent database (PostgreSQL, MongoDB)
2. **Queue system:** Use Celery + Redis for async task processing
3. **Authentication:** Add API key or OAuth authentication
4. **Scaling:** Deploy on cloud infrastructure with auto-scaling
5. **Storage:** Use object storage (S3, Azure Blob) for results
6. **Monitoring:** Add logging, metrics, and error tracking
7. **Rate limiting:** Prevent abuse with rate limits
8. **Validation:** Add more comprehensive input validation
9. **Region handling:** Make UTM zone dynamic based on input location
10. **Model integration:** Replace rule-based logic with trained ML model

## Troubleshooting

**API won't start:**
- Check Python environment: `.venv\Scripts\python.exe --version`
- Verify dependencies: `.venv\Scripts\python.exe -m pip list`
- Check port 8000 not in use: `netstat -ano | findstr :8000`

**Upload fails:**
- Verify ZIP contains all 6 required bands
- Check file naming includes band identifiers (B02, B03, etc.)
- Ensure files are GeoTIFF format (.tif or .tiff)
- Verify file size < 500MB

**Processing fails:**
- Check API logs for error details
- Verify input rasters have CRS and geotransform
- Ensure reflectance values in 0-1 range
- Check segmentation_inference_improved.py exists

**Downloads fail:**
- Confirm job status is 'completed'
- Check temp_results/{job_id}/ directory exists
- Verify output files were created

## Example: Complete Workflow

```python
import requests
import time
from pathlib import Path

API_BASE = "http://localhost:8000"

# 1. Check health
health = requests.get(f"{API_BASE}/health").json()
print(f"API Status: {health['status']}")

# 2. Upload data
zip_path = Path("data/raw/sentinel2/2026_bands.zip")
with open(zip_path, 'rb') as f:
    files = {'file': (zip_path.name, f, 'application/zip')}
    response = requests.post(f"{API_BASE}/predict", files=files)

job = response.json()
job_id = job['job_id']
print(f"Job ID: {job_id}")
print(f"Bands found: {job['bands_found']}")

# 3. Poll until complete
while True:
    result = requests.get(f"{API_BASE}/results/{job_id}").json()
    status = result['status']
    print(f"Status: {status}")
    
    if status == 'completed':
        # 4. Download results
        tif_data = requests.get(f"{API_BASE}/download/{job_id}/geotiff").content
        Path("output.tif").write_bytes(tif_data)
        
        geojson_data = requests.get(f"{API_BASE}/download/{job_id}/geojson").content
        Path("output.geojson").write_bytes(geojson_data)
        
        # 5. Show statistics
        stats = result['statistics']['class_distribution']
        for cls, data in stats.items():
            print(f"{cls:10s}: {data['pixels']:7,} px ({data['percentage']:5.2f}%)")
        
        break
    
    elif status == 'failed':
        print(f"Error: {result['error']}")
        break
    
    time.sleep(5)
```

## Support

For issues or questions:
1. Check API logs: Terminal where `land_cover_api.py` is running
2. Check test output: `test_api_workflow.py` for reference implementation
3. Verify input format matches requirements above
4. Check existing Bellandur outputs in `outputs/bellandur_final_review/` as reference

## Version History

**v1.0.0** (2026-12-06)
- Initial release
- End-to-end processing workflow implemented
- ZIP upload and extraction
- Band validation
- Async background processing
- GeoTIFF and GeoJSON output generation
- Statistics calculation
- Full test suite
- Comprehensive documentation
