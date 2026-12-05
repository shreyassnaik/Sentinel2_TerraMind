# TerraMind Land-Cover Classification - Quick Start Guide

## Overview
Land-cover classification service for Sentinel-2 satellite imagery covering Karnataka, India (Bellandur-Varthur area).

**Classification Method:** Rule-based NDVI thresholding (NOT machine learning)  
**Output:** GeoJSON polygons + classified GeoTIFF  
**Classes:** forest, cropland, built_up, water, wetland, other

---

## 1. Run Classification on Existing Data

```bash
# Navigate to project
cd "c:\GitHub stuff\wop\TerraMind-Sentinel2"

# Run segmentation
.\.venv\Scripts\python.exe segmentation_inference.py \
  --input data/raw/sentinel2/2026 \
  --output outputs/my_classification.tif \
  --cpu-fallback
```

**Output files:**
- `outputs/my_classification.tif` - Classified raster (uint8, class IDs 0-5)
- `outputs/my_classification.geojson` - Vector polygons
- `outputs/my_classification.json` - Class statistics

**Runtime:** <5 seconds on CPU

---

## 2. Start REST API

```bash
# Start API server
.\.venv\Scripts\python.exe land_cover_api.py

# API will be available at:
# - http://localhost:8000
# - Interactive docs: http://localhost:8000/docs
```

**Test API:**
```bash
# In another terminal:
.\.venv\Scripts\python.exe test_api.py
```

---

## 3. View Results in QGIS

1. Open QGIS
2. **Add Raster:** Drag `outputs/land_cover_2026_v2.tif` into QGIS
3. **Style Raster:**
   - Right-click layer → Properties → Symbology
   - Render type: Paletted/Unique values
   - Classify → Assign colors:
     - 0 (forest): Dark green
     - 1 (cropland): Yellow
     - 2 (built_up): Red
     - 3 (water): Blue
     - 4 (wetland): Cyan
     - 5 (other): Gray
4. **Add Vector:** Drag `outputs/land_cover_2026_v2.geojson` for polygon overlay
5. **Add Basemap:** Web → QuickMapServices → Google Satellite

---

## 4. Use API Programmatically

```python
import requests

BASE_URL = "http://localhost:8000"

# Check health
health = requests.get(f"{BASE_URL}/health").json()
print(health["status"])  # "healthy"

# Get available classes
classes = requests.get(f"{BASE_URL}/classes").json()
for cls in classes["classes"]:
    print(f"{cls['id']}: {cls['name']}")

# Submit classification job (placeholder - needs file upload)
# response = requests.post(f"{BASE_URL}/predict", files={"directory": ...})
# job_id = response.json()["job_id"]

# Retrieve results
# results = requests.get(f"{BASE_URL}/results/{job_id}").json()
```

---

## 5. File Locations

**Input Data:**
- `data/raw/sentinel2/2026/` - 6 Sentinel-2 bands (B02-B12) + RGB
- `data/raw/sentinel2/2020/` - Older dataset also available

**Output Data:**
- `outputs/land_cover_2026_v2.tif` - Latest classified raster
- `outputs/land_cover_2026_v2.geojson` - Vector polygons
- `outputs/land_cover_2026_v2.json` - Statistics

**Scripts:**
- `segmentation_inference.py` - Core classification pipeline
- `land_cover_api.py` - REST API server
- `test_api.py` - API integration tests
- `validate_output.py` - Output validation

**Documentation:**
- `COMPLETION_REPORT.md` - Full implementation report
- `AUDIT_REPORT.md` - Project audit
- `QUICKSTART.md` - This file

---

## 6. Expected Output

**Classification Results (Bellandur-Varthur):**
- Built-up areas: ~50% (urban Bengaluru)
- Forest/vegetation: ~25%
- Water bodies: ~6% (Bellandur & Varthur lakes)
- Other: ~17%
- Cropland: ~2%
- Wetland: 0% (not detected with current thresholds)

**Output Format:**
- GeoTIFF: Single-band raster, uint8, class IDs 0-5
- GeoJSON: Polygon features with class_id and class_name properties
- JSON: Class distribution statistics

---

## 7. Troubleshooting

**"Module not found" errors:**
```bash
# Install missing dependencies
.\.venv\Scripts\pip install rasterio numpy torch shapely fastapi uvicorn
```

**API won't start:**
```bash
# Check port 8000 is available
# Try different port:
# Edit land_cover_api.py, change port=8000 to port=8001
```

**Classification fails:**
```bash
# Check input directory has all 6 bands:
dir data\raw\sentinel2\2026\*.tiff
# Should see: B02, B03, B04, B8A, B11, B12
```

**GeoJSON not created:**
```bash
# Install shapely
.\.venv\Scripts\pip install shapely
```

---

## 8. Important Notes

⚠ **Classification Method:** Rule-based NDVI thresholding, NOT machine learning  
⚠ **No Model Inference:** Pretrained model weights not downloaded  
⚠ **Validation Needed:** Visual inspection recommended, no ground truth comparison  
✅ **Integration Ready:** API can be used by other team applications  

---

## 9. Next Steps

1. **Visual Validation:** Load outputs in QGIS and compare with RGB imagery
2. **Team Integration:** Connect API to other applications
3. **ML Model:** Download anjanid/land-cover-ca weights for ML inference (optional)
4. **Production:** Add authentication, database, async processing for deployment

---

## Support

**Documentation:**
- API Docs: http://localhost:8000/docs (when API running)
- Full Report: `COMPLETION_REPORT.md`
- Audit: `AUDIT_REPORT.md`

**Files Changed:**
- `segmentation_inference.py` - Classification pipeline
- `land_cover_api.py` - REST API
- All changes in branch `shr`
