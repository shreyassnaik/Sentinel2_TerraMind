# TerraMind MVP — Quick Start

## ✅ Status: COMPLETE AND TESTED

---

## Option 1: Command-Line (Bellandur Lake Analysis)

### View Existing Results
```powershell
cd "c:\GitHub stuff\wop\TerraMind-Sentinel2"
explorer outputs\bellandur_final_review
```

**Files available:**
- `transition_matrix.csv` - 36 class transitions
- `class_area_change.csv` - 2020→2026 changes
- `buffer_change_candidates.geojson` - 9 change polygons
- `buffer_change_map.png` - 4-panel visualization
- `monitoring_summary.json` - Complete analysis
- `methodology_and_limitations.txt` - Documentation

### Regenerate Analysis
```powershell
# Classify 2026 imagery
.venv\Scripts\python.exe segmentation_inference_improved.py --input data/raw/sentinel2/2026 --output outputs/land_cover_2026.tif --geojson outputs/land_cover_2026.geojson

# Generate change analysis
.venv\Scripts\python.exe generate_change_analysis.py
```

---

## Option 2: REST API (General Classification)

### Start API
```powershell
cd "c:\GitHub stuff\wop\TerraMind-Sentinel2"
.venv\Scripts\python.exe land_cover_api.py
```

**API available at:** `http://localhost:8000`  
**Interactive docs:** `http://localhost:8000/docs`

### Test API
```powershell
# In another terminal
.venv\Scripts\python.exe test_api_workflow.py
```

**Expected:** All 7 tests pass in ~10 seconds

### Use API (Python)
```python
import requests

# Upload ZIP with bands B02, B03, B04, B8A, B11, B12
with open('sentinel2_bands.zip', 'rb') as f:
    files = {'file': ('bands.zip', f, 'application/zip')}
    response = requests.post('http://localhost:8000/predict', files=files)

job_id = response.json()['job_id']

# Check status
result = requests.get(f'http://localhost:8000/results/{job_id}').json()
print(result['status'])  # queued → processing → completed

# Download when complete
tif = requests.get(f'http://localhost:8000/download/{job_id}/geotiff').content
with open('land_cover.tif', 'wb') as f:
    f.write(tif)
```

### Use API (curl)
```bash
# Upload
curl -X POST "http://localhost:8000/predict" -F "file=@bands.zip"

# Check status
curl "http://localhost:8000/results/{job_id}"

# Download
curl "http://localhost:8000/download/{job_id}/geotiff" -o land_cover.tif
curl "http://localhost:8000/download/{job_id}/geojson" -o land_cover.geojson
```

---

## Key Results (Bellandur Lake)

**Boundary:** OSM relation 19751547, 315.36 ha, validated  
**Classifications:** 2020 (April) and 2026 (November), 30m resolution

**Within-Lake Changes:**
- Water: -3.06 ha (likely seasonal)
- Wetland: +2.79 ha (likely seasonal)

**Buffer Zone (100m):**
- **3.06 ha changed to Built-up** (candidates, not confirmed)
- 9 georeferenced polygons requiring field verification

**Classification Classes:**
0. Water
1. Wetland  
2. Built-up
3. Forest
4. Cropland
5. Barren

---

## Documentation

📖 **Complete API Guide:** `API_USAGE.md` (580 lines)  
📊 **MVP Report:** `MVP_COMPLETION_REPORT.md` (completion status)  
🧪 **Test Script:** `test_api_workflow.py` (automated testing)  
📁 **Outputs:** `outputs/bellandur_final_review/` (12 files)

---

## Troubleshooting

**API won't start:**
```powershell
# Check dependencies
.venv\Scripts\python.exe -m pip install fastapi uvicorn python-multipart requests
```

**Tests fail:**
- Ensure API is running in separate terminal
- Check `data/raw/sentinel2/2026/` has band files

**Processing fails:**
- Verify ZIP contains B02, B03, B04, B8A, B11, B12
- Check files are GeoTIFF format
- Ensure reflectance values 0-1 range

---

## Next Steps

1. **Field validation:** Verify 3.06 ha buffer candidates
2. **Same-season imagery:** Get April 2026 for fair comparison  
3. **Official boundary:** Request from KLCDA/KSRSAC
4. **Frontend:** Build web UI for stakeholder access

---

**MVP Status:** ✅ Complete and verified  
**Last Updated:** December 6, 2026
