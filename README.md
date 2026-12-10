# TerraMind

TerraMind is a local geospatial monitoring workspace for Bellandur Lake (Bengaluru, India). It combines rule-based Sentinel-2 land-cover classification, change detection outputs, alert/investigation workflows, and a React dashboard for exploring maps, analytics, reports, and supporting 3D context.

This repository contains both the working monitoring application (FastAPI backend + React frontend) and several analysis/utility scripts used to generate or inspect project outputs. The README describes what is implemented in the current codebase; where behavior or data provenance is not fully verifiable from the repository alone, it is marked as unverified.

## Project Overview

**Problem addressed**
- Monitor land-cover conditions around Bellandur Lake across two observation dates.
- Surface land-cover composition, transitions, and buffer-zone change candidates for investigation.
- Provide an operator-facing interface (map, comparison, alerts, analytics, reports) backed by API-served project outputs.

**What TerraMind does (implemented)**
- Runs rule-based land-cover classification from Sentinel-2 band inputs (ZIP upload API) using spectral indices.
- Serves precomputed monitoring outputs (GeoJSON boundaries/candidates, comparison images, monitoring summary, transition matrix, visualization PNGs).
- Supports alert records and investigation workflow (create/list/view/update status/notes/history) stored in a local SQLite database.
- Provides a frontend dashboard with Overview, Change Explorer, Comparison, Alerts, Analytics, Reports, and 3D Lake pages.

**What TerraMind does not claim**
- No validated land-cover accuracy assessment is included in this repository.
- Candidate changes are rule-based/GIS-derived outputs and require field verification.
- The 3D Lake view is an implemented page, but some rendering/data-alignment issues are known (see “3D Visualization”).

## Target Users and Use Cases

**Target users (intended)**
- Environmental monitoring practitioners and analysts.
- Urban/lake researchers and students studying land-cover change.
- Project reviewers/operators investigating potential encroachment or surface-change signals.

**Use cases supported by the current project**
- Review Bellandur Lake monitoring context and key metrics.
- Compare 2020 vs 2026 land-cover outputs (swipe/side-by-side image comparison).
- Explore boundary and buffer-zone candidate polygons on a map.
- Triage candidate alerts (status updates, notes, history).
- View analytics summaries (zone composition, transition matrix, candidate ranking, spectral diagnostics where available).
- Export/download available reports, visualizations, and data files from the Reports page.

## Technology Stack (Confirmed)

**Backend / processing (Python)**
- Python (scripts and API)
- FastAPI + Uvicorn (`land_cover_api.py`) for the REST API
- Pydantic models / SQLite (`alert_models.py`, `alert_database.py`) for alert storage
- Raster/geo processing libraries used by scripts/API: `rasterio`, `numpy`, `pyproj` (optional at runtime for reprojection; required by `requirements.txt`)
- Additional API/runtime deps listed in `requirements.txt`: `python-multipart`, `requests`

**Frontend (Node/React)**
- React 18 + Vite (`frontend/package.json`, `frontend/vite.config.js`)
- React Router
- Tailwind CSS
- Leaflet / React-Leaflet (map views)
- Recharts (charts)
- Three.js + @react-three/fiber + @react-three/drei (3D Lake page)
- Framer Motion / Lucide icons

**Other repository utilities (present, not the main web app path)**
- `inference_sentinel2.py`, `verify_install.py`, `test_model.py`, and `tests/test_preprocessing.py` for a TerraMind/TerraTorch Sentinel-2 embedding extraction workflow (separate utility; see notes below).

## Repository Structure (Important Files/Directories)

```text
.
├── README.md                          # Project documentation (this file)
├── land_cover_api.py                  # FastAPI backend (classification + alerts + data serving)
├── segmentation_inference_improved.py # Rule-based spectral-index land-cover classification
├── alert_database.py                  # SQLite alert/investigation persistence
├── alert_models.py                    # Alert API/data models
├── compare_years.py                   # 2020 vs 2026 comparison visualization generation script
├── requirements.txt                   # Python dependencies (API + processing + utilities)
├── frontend/                          # React/Vite frontend dashboard
│   ├── package.json                   # Frontend scripts/dependencies
│   ├── vite.config.js                 # Dev server + /api proxy to backend
│   └── src/
│       ├── App.jsx                    # Routes/pages
│       ├── services/api.js            # API client
│       ├── pages/                     # Overview, ChangeExplorer, Comparison, Alerts, Analytics, Reports, Lake3D
│       └── components/                # Layout/UI/map/visual components
├── data/
│   ├── boundaries/                    # Bellandur boundary GeoJSON/KML/metadata (OSM-derived files)
│   └── raw/sentinel2/                 # Local raw Sentinel-2 inputs (not fully tracked/documented here)
├── outputs/
│   ├── comparison/                    # Comparison PNG/CSV outputs served by API
│   └── bellandur_monitoring/          # Monitoring GeoJSON/JSON/PNGs served by API
├── docs/                              # Project reports/notes (content varies; some claims may be historical)
├── tests/                             # Python tests (preprocessing/utility-focused)
├── inference_sentinel2.py             # Separate TerraMind embedding extraction utility
├── verify_install.py                  # Environment check for embedding utility
└── test_model.py                      # Smoke test for embedding utility/model loading
```

## Architecture and Workflow (As Implemented)

### High-level flow
1. **Input imagery (Sentinel-2 bands)**
   - For the API `/predict` workflow: upload a ZIP containing required Sentinel-2 band GeoTIFFs.
2. **Band validation and preprocessing (classification path)**
   - API validates required band files by name pattern and extracts ZIP.
   - `segmentation_inference_improved.py` loads bands, resamples to UTM 30m, and computes spectral indices.
3. **Land-cover classification (rule-based)**
   - Pixel classification is performed using spectral-index thresholds/rules (not ML inference).
4. **Outputs (classification path)**
   - Classified GeoTIFF, GeoJSON polygons, and JSON metadata/statistics are written to a job folder under `temp_results/`.
5. **Monitoring/change-analysis artifacts (project outputs)**
   - Precomputed monitoring outputs (boundary/candidates/summary/visualizations/comparison images) are stored under `outputs/` and served by API endpoints.
6. **API layer (FastAPI)**
   - Serves classification jobs, alert CRUD/status/notes/history, and static monitoring/comparison/visualization data.
7. **Frontend (React)**
   - Calls backend via `/api` proxy (Vite dev server) and renders dashboards/maps/charts/reports.

### Frontend pages (routes)
- `/` Overview
- `/explorer` Change Explorer (map-focused investigation view)
- `/comparison` Before/After comparison (2020 vs 2026 images)
- `/alerts` and `/alerts/:id` Alert list/detail workflow
- `/analytics` Analytics visualizations
- `/reports` Reports/downloads
- `/lake-3d` 3D Lake view (lazy-loaded)

## Study Area and Boundary

- **Study area:** Bellandur Lake, Bengaluru, Karnataka, India (as referenced throughout the code and outputs).
- **Boundary file used by monitoring outputs:** `outputs/bellandur_monitoring/bellandur_boundary_osm_19751547.geojson`
- **Boundary metadata/source (local file):** `data/boundaries/bellandur_lake_osm_metadata.json`
  - Source: OpenStreetMap relation `19751547` (Bellandur Lake)
  - CRS: `EPSG:4326` (WGS84 lon/lat)
  - Geometry type: `MultiPolygon`
  - Retrieved: `2026-12-03` (per metadata file)
  - Area (metadata): ~315.36 ha
  - Bounds (metadata): west 77.6430676, south 12.927866, east 77.6799066, north 12.9445961

**Limitations (boundary)**
- OSM boundary is a public reference boundary, not a legally certified cadastral boundary.
- Monitoring outputs and candidate measurements derived from this boundary should be treated as investigative/indicative, not legal evidence.

## Datasets and Imagery (Verified / Partially Verified)

### Observation dates (confirmed in project outputs/code)
- `2020-04-13` and `2026-11-23` (see `outputs/bellandur_monitoring/three_zone_analysis.json` and UI labels)
- Seasonal caveat noted in analysis metadata: April (dry/pre-monsoon context) vs November (wet/post-monsoon context)

### Sentinel-2 inputs (classification workflow)
- The API expects a ZIP containing Sentinel-2 band GeoTIFFs with band identifiers in filenames.
- Required bands (confirmed by `land_cover_api.py` / `segmentation_inference_improved.py`):
  - `B02` (Blue), `B03` (Green), `B04` (Red), `B8A` (NIR narrow), `B11` (SWIR1), `B12` (SWIR2)
- Input format: GeoTIFF (`.tif`/`.tiff`) bands; API validates file presence by name pattern.
- Reflectance handling (confirmed in classifier): raw reflectance values in 0-1 range are expected for index calculations; scaling/normalization utilities exist in code.

### Spatial reference / resolution (confirmed in code/outputs)
- Classification resampling target: 30 m (`TARGET_RESOLUTION = 30` in `segmentation_inference_improved.py`)
- Resampling target CRS in classifier: `EPSG:32643` (UTM Zone 43N, Bengaluru region)
- Comparison/classification raster outputs in `outputs/` include 30 m-classified GeoTIFFs (e.g., `land_cover_2020_improved.tif`, `land_cover_2026_improved.tif`) used by project scripts.

### Local raw data location (present, not fully documented)
- `data/raw/sentinel2/` exists in the repository structure (contents not exhaustively documented here).
- `compare_years.py` references local raw 2020 input under `data/raw/sentinel2/2020` when generating a missing 2020 classification. This path is project-specific and may require local data preparation.

### How to obtain/prepare inputs (verified guidance)
- Obtain Sentinel-2 L2A imagery for the Bellandur area from a source you trust (e.g., Copernicus data access services). *Specific download steps are not scripted in this repo and are therefore not fully documented here.*
- Prepare a ZIP containing the required band GeoTIFF files (`B02`, `B03`, `B04`, `B8A`, `B11`, `B12`) with those band names present in filenames.
- Upload the ZIP to the backend `POST /predict` endpoint (UI integration for upload is not the primary workflow exposed in the current frontend pages).

## Land-Cover Classes (Actual Implementation)

There are two class naming schemes in the repository for different artifacts. This is important when interpreting outputs.

### A. Classification API / improved classifier (`segmentation_inference_improved.py`, `/classes`)
Class IDs and labels used by the classifier/API:
- `0` = `forest`
- `1` = `cropland`
- `2` = `built_up`
- `3` = `water`
- `4` = `wetland`
- `5` = `other` (API `/classes` describes this as "Barren land and sparse vegetation"; classifier code comments also include bare soil/roads/sparse veg/shadows under "other")

### B. Monitoring summary zone-2 labels (`outputs/bellandur_monitoring/three_zone_analysis.json`)
Zone 2 (surrounding land) class names in the monitoring summary JSON are:
- `0` Water
- `1` Wetland
- `2` Built-up
- `3` Forest
- `4` Cropland
- `5` Barren

### C. 3D Lake page legend (frontend display labels)
`frontend/src/pages/Lake3D.jsx` currently defines display labels/colors as:
- `0` Water, `1` Wetland, `2` Built-up, `3` Forest, `4` Cropland, `5` Barren

**Note:** The class IDs are consistent in ordering across these components, but naming/color palettes differ between some scripts and UI components (for example `compare_years.py` uses a different color palette than the 3D legend). See “3D Visualization” and “Limitations”.

## Spectral Indices (Implemented)

The improved rule-based classifier (`segmentation_inference_improved.py`) computes the following indices on raw reflectance bands:

- **NDVI** (vegetation): `NDVI = (NIR - RED) / (NIR + RED)`
- **NDWI** (water index): `NDWI = (GREEN - NIR) / (GREEN + NIR)`
- **MNDWI** (modified water index): `MNDWI = (GREEN - SWIR1) / (GREEN + SWIR1)`
- **NDBI** (built-up index): `NDBI = (SWIR1 - NIR) / (SWIR1 + NIR)`

Band mapping used by the classifier:
- `B02` = BLUE
- `B03` = GREEN
- `B04` = RED
- `B8A` = NIR (narrow)
- `B11` = SWIR1
- `B12` = SWIR2

### Rule-based classification logic (summary of implemented rules)
The classifier applies a deterministic decision tree (order matters):
1. **Water**: high MNDWI and low NDVI (`mndwi > 0.3` and `ndvi < 0.2`)
2. **Wetland**: moderate water signal + some vegetation (`mndwi > 0.1 and <= 0.3`, `ndvi > 0.1 and < 0.4`, not water)
3. **Built-up**: high NDBI, low NDVI, moderate-high SWIR (`ndbi > 0.0`, `ndvi < 0.2`, `swir1 > 0.1`, excluding water/wetland)
4. **Forest**: high NDVI (`ndvi > 0.4`)
5. **Cropland**: moderate NDVI (`ndvi > 0.2 and <= 0.4`)
6. **Other**: remaining pixels

This is a heuristic/rule-based method. Thresholds were not validated against ground truth in this repository.

## Change Detection and Candidate Alerts

### What the application identifies (confirmed)
- **Buffer-zone change candidate polygons** (GeoJSON) for Bellandur monitoring outputs (e.g., `outputs/bellandur_monitoring/buffer_change_polygons.geojson`).
- The monitoring summary (`three_zone_analysis.json`) reports buffer-zone candidate metrics (count, total area, mean area) and metadata/limitations.
- The comparison workflow generates before/after land-cover maps and a change visualization/statistics (`outputs/comparison/`).
- The Alerts API can store and manage alert records (including geometry, area, source dates, status, notes, history).

### How to interpret candidate results
- “Candidate” indicates a detected signal from rule-based classification/change analysis, not a confirmed real-world event.
- Results can be affected by seasonality, classification uncertainty, spatial resolution, and boundary/reference-data limitations.
- Manual review and field verification are required before treating candidates as confirmed encroachment or land-use change.

### Alert workflow (implemented API behavior)
- Create alert records (`POST /alerts`)
- List/filter alerts (`GET /alerts`)
- View alert details/history (`GET /alerts/{id}`, `GET /alerts/{id}/history`)
- Update status (`PATCH /alerts/{id}/status`) with transition validation
- Add notes (`POST /alerts/{id}/notes`)
- Summary statistics (`GET /alerts/statistics/summary`)

## 3D Visualization (Current State)

The frontend includes a **3D Lake** page (`/lake-3d`, `frontend/src/pages/Lake3D.jsx`) that loads:
- Bellandur boundary GeoJSON (`/api/data/geojson/bellandur_boundary_osm_19751547.geojson`)
- Buffer change candidate GeoJSON (`/api/data/geojson/buffer_change_polygons.geojson`)
- Comparison PNGs (`/api/data/comparison/land_cover_2020.png` and `land_cover_2026.png`) as textures

**Current implemented UI features (code-level)**
- Date toggle (2020/2026)
- Display mode toggle (imagery/classification/base)
- Candidate visibility toggle
- Camera orbit/zoom/reset interactions
- Candidate selection/hover panel

**Known current limitations (important)**
- The 3D page currently uses the same comparison PNG for both “imagery” and “classification” modes.
- The comparison PNGs are matplotlib figure exports (not georeferenced/cropped class rasters aligned to the lake mesh extent), so texture placement/alignment may not represent true class pixels on the 3D surface.
- The 3D legend palette/labels do not exactly match the comparison PNG palette used by `compare_years.py`.
- A candidate/boundary placement issue was identified during inspection (coordinate/sign placement relative to the lake surface). Visual/runtime confirmation and repair status should be verified in the running app before relying on this view.

**Status:** implemented/experimental. Do not treat the 3D view as a validated spatial rendering of classification pixels until the known issues are fixed and visually verified.

## Installation and Setup (Verified)

### Prerequisites
- Python 3.9+ (repository also contains a tested embedding-utility environment on Python 3.14.7; see notes below)
- Node.js + npm (required for frontend; version not pinned in repo)
- Git (optional, for cloning)

### Python environment (backend / scripts)
From the repository root:

```powershell
python -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Notes:
- `requirements.txt` includes `torch` and `terratorch` (used by the separate embedding utility scripts). If you only need the FastAPI monitoring app and rule-based classification workflow, you may still need to install dependencies carefully depending on your environment; the repository does not provide a separate minimal backend-only requirements file.
- `pyproj` is included in `requirements.txt` and is used by the API for GeoJSON reprojection when needed.

### Frontend dependencies
```powershell
cd frontend
npm install
```

## Running the Backend and Frontend (Verified Commands)

### 1) Start the backend API
From the repository root (with Python environment activated):

```powershell
python land_cover_api.py
```

- Backend binds to `0.0.0.0:8000` (see `land_cover_api.py`)
- Local URL: `http://localhost:8000`
- Interactive API docs (FastAPI default): `http://localhost:8000/docs`

### 2) Start the frontend (development)
In a second terminal:

```powershell
cd frontend
npm run dev
```

- Frontend dev server: `http://localhost:5173` (Vite config)
- Vite proxies `/api/*` to `http://localhost:8000/*` (see `frontend/vite.config.js`)

### 3) Open the app
- Visit `http://localhost:5173`

## API Documentation (Verified Endpoints)

Base URL (direct backend): `http://localhost:8000`  
Frontend proxy base: `/api` (maps to backend root)

### Core / classification
- `GET /` — API info
- `GET /health` — health check
- `GET /classes` — class IDs/names/descriptions (rule-based spectral indices)
- `POST /predict` — upload ZIP of Sentinel-2 bands for classification (`multipart/form-data`, field name `file`)
- `GET /results/{job_id}` — job status/results
- `GET /download/{job_id}/{file_type}` — download `geojson`, `geotiff`, or `statistics`
- `DELETE /results/{job_id}` — delete job files

### Alerts / investigation
- `POST /alerts` — create alert
- `GET /alerts` — list alerts (filters: `status`, `change_type`, `limit`, `offset`)
- `GET /alerts/{alert_id}` — alert detail
- `PATCH /alerts/{alert_id}/status` — update alert status
- `POST /alerts/{alert_id}/notes` — add note
- `GET /alerts/{alert_id}/history` — status/note history
- `GET /alerts/statistics/summary` — alert statistics

### Monitoring data serving (used by frontend)
- `GET /data/geojson/{filename}` — serves GeoJSON from `outputs/bellandur_monitoring` (reprojects UTM to WGS84 when needed)
- `GET /data/visualizations/{filename}` — serves PNG visualizations from `outputs/bellandur_monitoring/visualizations`
- `GET /data/comparison/{filename}` — serves comparison files from `outputs/comparison` (PNG/CSV/TXT)
- `GET /data/monitoring-summary` — returns `outputs/bellandur_monitoring/three_zone_analysis.json`
- `GET /data/transition-matrix` — returns parsed transition matrix JSON from `outputs/bellandur_final_review/transition_matrix.csv` (if present)

### Example requests (PowerShell / curl)

Health check:
```powershell
curl http://localhost:8000/health
```

List classes:
```powershell
curl http://localhost:8000/classes
```

Submit classification ZIP:
```powershell
curl -X POST "http://localhost:8000/predict" -F "file=@sentinel2_bands.zip"
```

Get monitoring summary:
```powershell
curl http://localhost:8000/data/monitoring-summary
```

List alerts:
```powershell
curl "http://localhost:8000/alerts?status=new&limit=50&offset=0"
```

## Outputs and Reports

### API-generated classification outputs (per job)
Stored under `temp_results/{job_id}/` (created by API):
- `land_cover.tif` (classified GeoTIFF)
- `land_cover.geojson` (vectorized polygons)
- `land_cover.json` (metadata/statistics; includes class distribution and indices used)

### Monitoring/comparison outputs used by the dashboard (repository `outputs/`)
Examples present in this repository:
- `outputs/comparison/`
  - `land_cover_2020.png`, `land_cover_2026.png`
  - `land_cover_change.png`, `land_cover_side_by_side.png`
  - `land_cover_change_stats.csv`, `class_area_comparison.png`, `change_summary.txt` (if present)
- `outputs/bellandur_monitoring/`
  - `bellandur_boundary_osm_19751547.geojson`
  - `buffer_change_polygons.geojson`
  - `three_zone_analysis.json`
  - `three_zone_overview.png`, `buffer_zone_changes.png`, etc.
  - `visualizations/*.png` (analytics/report images)

### Report downloads
The Reports page supports downloading available files (GeoJSON/PNG/CSV/JSON/TXT depending on the item) via backend-served endpoints and/or direct file URLs.

## Limitations and Verification Notes

- **Rule-based classification:** Current classification is based on spectral-index thresholds, not a trained ML land-cover model.
- **No validated accuracy metrics:** No ground-truth validation or accuracy metrics are included in the repository.
- **Seasonal mismatch:** 2020 (April) and 2026 (November) observations differ seasonally; this can affect change signals.
- **Spatial resolution:** 30 m classification resolution limits small-feature detection and boundary precision.
- **Boundary limitations:** OSM lake boundary is a reference boundary, not legal/cadastral.
- **Candidate changes require verification:** Buffer/candidate outputs are investigative signals and should be field-verified.
- **3D view status:** 3D Lake page is implemented but has known data-alignment/rendering limitations (see “3D Visualization”).
- **Repository contains mixed artifacts:** Some scripts/docs are historical or experimental; this README focuses on verifiable current behavior.

## Troubleshooting (Common Issues)

- **Frontend loads but data panels show errors**
  - Ensure the backend is running on `http://localhost:8000` before starting/using the frontend.
  - Confirm Vite proxy is active (`frontend/vite.config.js` proxies `/api` to `http://localhost:8000`).

- **`/predict` fails with missing bands**
  - ZIP must include files whose names contain `B02`, `B03`, `B04`, `B8A`, `B11`, `B12`.

- **`/predict` rejects non-ZIP uploads**
  - The API currently accepts ZIP uploads for band bundles.

- **GeoJSON/visualization endpoints return 404**
  - Confirm the requested file exists under `outputs/bellandur_monitoring/`, `outputs/bellandur_monitoring/visualizations/`, or `outputs/comparison/`.

- **CORS or port conflicts**
  - Backend uses port `8000`; frontend dev uses port `5173`. Stop conflicting processes or adjust locally (if you change ports, keep frontend proxy/backend settings consistent).

- **Large model/utility dependencies install slowly**
  - `requirements.txt` includes packages used by the separate TerraMind embedding utility (`torch`, `terratorch`). Installation may be heavy on some machines.

## Additional Utility (Separate from Main Web App)

The repository also includes a Sentinel-2 embedding extraction utility:
- `inference_sentinel2.py` (CLI + reusable functions)
- `verify_install.py` (environment checks)
- `test_model.py` (model smoke test)
- `tests/test_preprocessing.py` (preprocessing tests)

This utility uses TerraTorch/TerraMind model registry for feature extraction and is separate from the rule-based Bellandur monitoring web application described above. Use the commands in those scripts’ docstrings/CLI help if you need that workflow.
