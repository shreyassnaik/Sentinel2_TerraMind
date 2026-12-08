"""REST API for land-cover classification service.

Provides endpoints for:
- Health check
- Classification prediction (GeoTIFF input → GeoJSON + classified raster output)
- Result retrieval

Usage:
    python land_cover_api.py
    # API available at http://localhost:8000
    # Docs at http://localhost:8000/docs

Requirements:
    pip install fastapi uvicorn python-multipart
"""

import asyncio
import json
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Coordinate transformation
try:
    from pyproj import Transformer
    PYPROJ_AVAILABLE = True
except ImportError:
    PYPROJ_AVAILABLE = False
    print("Warning: pyproj not available - coordinate reprojection disabled")

# Alert system imports
from alert_models import (
    AlertCreateRequest, AlertCreateResponse, AlertListResponse,
    AlertDetail, AlertStatusUpdateRequest, AlertStatusUpdateResponse,
    AlertNoteRequest, AlertNoteResponse, AlertHistoryResponse,
    AlertStatus, is_valid_status_transition
)
from alert_database import AlertDatabase

# Configuration
TEMP_DIR = Path("temp_uploads")
RESULTS_DIR = Path("temp_results")
MAX_UPLOAD_SIZE_MB = 500
SEGMENTATION_SCRIPT = "segmentation_inference_improved.py"
REQUIRED_BANDS = ['B02', 'B03', 'B04', 'B8A', 'B11', 'B12']

# Ensure directories exist
TEMP_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

# Get Python executable from venv
PYTHON_EXE = Path(sys.executable)

app = FastAPI(
    title="TerraMind Land-Cover Classification API",
    description="""
    Land-cover classification service for Sentinel-2 satellite imagery.
    
    **Classification Method:** Rule-based spectral indices (NDVI, NDWI, MNDWI, NDBI)
    **⚠ Note:** Currently uses spectral index rules, NOT machine learning inference.
    
    **Input:** ZIP archive or directory containing Sentinel-2 bands (B02, B03, B04, B8A, B11, B12)
    **Output:** GeoJSON polygons + classified GeoTIFF
    
    **Classes:**
    - 0: Water
    - 1: Wetland
    - 2: Built-up
    - 3: Forest
    - 4: Cropland
    - 5: Barren
    """,
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Job storage (in-memory - use database for production)
jobs = {}

# Alert database (persistent storage)
alert_db = None  # Initialized in startup event


def extract_zip(zip_path: Path, extract_to: Path) -> None:
    """Extract ZIP archive safely."""
    extract_to.mkdir(parents=True, exist_ok=True)
    
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        # Security check: prevent path traversal
        for member in zip_ref.namelist():
            if member.startswith('..') or member.startswith('/'):
                raise ValueError(f"Unsafe path in ZIP: {member}")
        
        zip_ref.extractall(extract_to)


def validate_bands(data_dir: Path) -> dict:
    """Validate that all required bands are present and readable.
    
    Returns:
        dict with 'valid': bool, 'missing': list, 'found': list, 'errors': list
    """
    result = {
        'valid': True,
        'missing': [],
        'found': [],
        'errors': []
    }
    
    for band_name in REQUIRED_BANDS:
        # Look for band files
        files = list(data_dir.rglob(f"*{band_name}*.tif*"))
        
        if not files:
            result['valid'] = False
            result['missing'].append(band_name)
        else:
            result['found'].append({
                'band': band_name,
                'file': files[0].name,
                'path': str(files[0])
            })
    
    return result


def process_classification(job_id: str, input_dir: Path, output_dir: Path) -> None:
    """Run classification in subprocess and update job status.
    
    This runs synchronously in a background task.
    """
    try:
        jobs[job_id]['status'] = 'processing'
        jobs[job_id]['started'] = datetime.utcnow().isoformat()
        
        # Prepare output paths
        output_tif = output_dir / 'land_cover.tif'
        output_geojson = output_dir / 'land_cover.geojson'
        
        # Run classification script
        cmd = [
            str(PYTHON_EXE),
            SEGMENTATION_SCRIPT,
            '--input', str(input_dir),
            '--output', str(output_tif),
            '--geojson', str(output_geojson)
        ]
        
        print(f"[Job {job_id}] Running: {' '.join(cmd)}")
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=600  # 10 minute timeout
        )
        
        if result.returncode != 0:
            raise RuntimeError(f"Classification failed: {result.stderr}")
        
        # Verify outputs exist
        if not output_tif.exists():
            raise RuntimeError("Output GeoTIFF not created")
        
        if not output_geojson.exists():
            raise RuntimeError("Output GeoJSON not created")
        
        # Load statistics from JSON
        json_path = output_tif.with_suffix('.json')
        statistics = {}
        if json_path.exists():
            with open(json_path) as f:
                statistics = json.load(f)
        
        # Update job status
        jobs[job_id]['status'] = 'completed'
        jobs[job_id]['completed'] = datetime.utcnow().isoformat()
        jobs[job_id]['outputs'] = {
            'geotiff': str(output_tif),
            'geojson': str(output_geojson),
            'statistics': str(json_path)
        }
        jobs[job_id]['statistics'] = statistics
        jobs[job_id]['stdout'] = result.stdout
        
        print(f"[Job {job_id}] Completed successfully")
        
    except subprocess.TimeoutExpired:
        jobs[job_id]['status'] = 'failed'
        jobs[job_id]['error'] = 'Processing timeout (>10 minutes)'
        print(f"[Job {job_id}] Timeout")
        
    except Exception as e:
        jobs[job_id]['status'] = 'failed'
        jobs[job_id]['error'] = str(e)
        print(f"[Job {job_id}] Failed: {e}")
        
        # Include stderr if available
        if 'result' in locals() and hasattr(result, 'stderr'):
            jobs[job_id]['stderr'] = result.stderr


@app.get("/")
async def root():
    """API root - redirect to docs."""
    return {
        "service": "TerraMind Land-Cover Classification API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health")
async def health_check():
    """Service health check."""
    return {
        "status": "healthy",
        "service": "land-cover-classification",
        "timestamp": datetime.utcnow().isoformat(),
        "classification_method": "rule-based_ndvi_thresholding",
        "note": "NOT using machine learning model"
    }


@app.get("/classes")
async def get_classes():
    """Get available land-cover classes."""
    return {
        "classes": [
            {"id": 0, "name": "Water", "description": "Water bodies"},
            {"id": 1, "name": "Wetland", "description": "Wetlands and marshy areas"},
            {"id": 2, "name": "Built-up", "description": "Urban and built-up areas"},
            {"id": 3, "name": "Forest", "description": "Forest and dense vegetation"},
            {"id": 4, "name": "Cropland", "description": "Agricultural areas"},
            {"id": 5, "name": "Barren", "description": "Barren land and sparse vegetation"}
        ],
        "classification_method": "rule-based_spectral_indices",
        "indices_used": ["NDVI", "NDWI", "MNDWI", "NDBI"]
    }


@app.post("/predict")
async def predict(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="ZIP file containing Sentinel-2 bands (B02, B03, B04, B8A, B11, B12)")
):
    """
    Run land-cover classification on uploaded imagery.
    
    **Input Requirements:**
    - ZIP archive containing Sentinel-2 band files (B02, B03, B04, B8A, B11, B12)
    - Files should be named with band identifiers (e.g., *B02*.tif, *B03*.tif)
    - Surface reflectance format (0-1 range)
    - Any CRS (will be reprojected to UTM 43N)
    
    **Process:**
    1. Upload validates and extracts bands
    2. Bands are stacked and resampled to 30m
    3. Classification runs (rule-based spectral indices)
    4. Results saved as GeoJSON + GeoTIFF
    
    **Returns:**
    - job_id: Unique identifier to retrieve results
    - status: Job status (queued/processing/completed/failed)
    - check_url: URL to poll for status
    """
    job_id = str(uuid.uuid4())
    
    try:
        # Create job directory
        job_dir = RESULTS_DIR / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        
        # Save uploaded file
        upload_path = TEMP_DIR / f"{job_id}_{file.filename}"
        
        with open(upload_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Check file size
        size_mb = len(content) / (1024 * 1024)
        if size_mb > MAX_UPLOAD_SIZE_MB:
            upload_path.unlink()
            raise HTTPException(
                status_code=413,
                detail=f"File too large: {size_mb:.1f}MB (max: {MAX_UPLOAD_SIZE_MB}MB)"
            )
        
        # Initialize job
        jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "created": datetime.utcnow().isoformat(),
            "input_file": str(upload_path),
            "output_dir": str(job_dir),
            "classification_method": "rule-based_spectral_indices",
            "filename": file.filename
        }
        
        # Extract if ZIP
        extract_dir = job_dir / "input"
        
        if file.filename.lower().endswith('.zip'):
            try:
                extract_zip(upload_path, extract_dir)
                jobs[job_id]['extracted'] = True
                jobs[job_id]['extract_dir'] = str(extract_dir)
            except Exception as e:
                upload_path.unlink(missing_ok=True)
                shutil.rmtree(job_dir, ignore_errors=True)
                raise HTTPException(
                    status_code=400,
                    detail=f"Invalid ZIP file: {str(e)}"
                )
        else:
            # Assume directory structure already present (for testing)
            raise HTTPException(
                status_code=400,
                detail="Only ZIP files are supported. Please upload a ZIP archive containing band files."
            )
        
        # Validate bands
        validation = validate_bands(extract_dir)
        jobs[job_id]['validation'] = validation
        
        if not validation['valid']:
            upload_path.unlink(missing_ok=True)
            shutil.rmtree(job_dir, ignore_errors=True)
            raise HTTPException(
                status_code=400,
                detail={
                    "error": "Missing required bands",
                    "required": REQUIRED_BANDS,
                    "missing": validation['missing'],
                    "found": [b['band'] for b in validation['found']]
                }
            )
        
        # Queue background processing
        background_tasks.add_task(
            process_classification,
            job_id,
            extract_dir,
            job_dir
        )
        
        return {
            "job_id": job_id,
            "status": "queued",
            "message": "Classification job queued for processing",
            "check_url": f"/results/{job_id}",
            "bands_found": [b['band'] for b in validation['found']]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        if job_id in jobs:
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["error"] = str(e)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/results/{job_id}")
async def get_results(job_id: str):
    """
    Retrieve classification results.
    
    Returns job status and links to output files:
    - GeoJSON: Vector polygons with class attributes
    - GeoTIFF: Classified raster
    - Statistics: Class distribution JSON
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs[job_id]
    
    response = {
        "job_id": job_id,
        "status": job["status"],
        "created": job["created"],
        "classification_method": job["classification_method"]
    }
    
    # Add timing info
    if "started" in job:
        response["started"] = job["started"]
    if "completed" in job:
        response["completed"] = job["completed"]
    
    # Add validation info
    if "validation" in job:
        response["validation"] = {
            "valid": job["validation"]["valid"],
            "bands_found": [b['band'] for b in job["validation"]["found"]],
            "missing_bands": job["validation"]["missing"]
        }
    
    if job["status"] == "completed":
        # Check for output files
        job_dir = Path(job["output_dir"])
        geojson_path = job_dir / "land_cover.geojson"
        geotiff_path = job_dir / "land_cover.tif"
        stats_path = job_dir / "land_cover.json"
        
        response["results"] = {
            "geojson_url": f"/download/{job_id}/geojson" if geojson_path.exists() else None,
            "geotiff_url": f"/download/{job_id}/geotiff" if geotiff_path.exists() else None,
            "statistics_url": f"/download/{job_id}/statistics" if stats_path.exists() else None
        }
        
        # Include statistics inline
        if "statistics" in job:
            response["statistics"] = job["statistics"]
        elif stats_path.exists():
            with open(stats_path) as f:
                response["statistics"] = json.load(f)
    
    elif job["status"] == "failed":
        response["error"] = job.get("error", "Unknown error")
        if "stderr" in job:
            response["stderr"] = job["stderr"]
    
    elif job["status"] == "processing":
        response["message"] = "Classification in progress, please check back shortly"
    
    elif job["status"] == "queued":
        response["message"] = "Job queued, processing will start shortly"
    
    return response


@app.get("/download/{job_id}/{file_type}")
async def download_result(job_id: str, file_type: str):
    """
    Download specific result file.
    
    file_type: geojson | geotiff | statistics
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job_dir = Path(jobs[job_id]["output_dir"])
    
    file_map = {
        "geojson": ("land_cover.geojson", "application/geo+json"),
        "geotiff": ("land_cover.tif", "image/tiff"),
        "statistics": ("land_cover.json", "application/json")
    }
    
    if file_type not in file_map:
        raise HTTPException(status_code=400, detail=f"Invalid file type: {file_type}")
    
    filename, media_type = file_map[file_type]
    filepath = job_dir / filename
    
    if not filepath.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {filename}")
    
    return FileResponse(
        filepath,
        media_type=media_type,
        filename=filename
    )


@app.delete("/results/{job_id}")
async def delete_results(job_id: str):
    """
    Delete job and associated files.
    """
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    
    job = jobs[job_id]
    
    # Clean up files
    try:
        if "input_file" in job:
            Path(job["input_file"]).unlink(missing_ok=True)
        if "output_dir" in job:
            shutil.rmtree(job["output_dir"], ignore_errors=True)
        
        del jobs[job_id]
        
        return {"message": f"Job {job_id} deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# ALERT & INVESTIGATION SYSTEM ENDPOINTS
# =============================================================================

@app.post("/alerts", response_model=AlertCreateResponse, status_code=201)
async def create_alert(request: AlertCreateRequest):
    """
    Create an alert from a detected change candidate.
    
    Automatically prevents duplicates based on monitoring area, dates, 
    change type, and geometry. If a matching alert already exists (and is 
    not dismissed), returns the existing alert ID.
    
    **Note:** This creates a candidate detection record, NOT a confirmed 
    environmental violation. All alerts require field verification.
    """
    try:
        alert_data = request.dict()
        alert_id, is_new = alert_db.create_alert(alert_data)
        
        if is_new:
            return AlertCreateResponse(
                alert_id=alert_id,
                status=AlertStatus.NEW,
                created_at=datetime.utcnow().isoformat(),
                message="Alert created successfully from detected candidate"
            )
        else:
            # Duplicate found, return existing
            existing = alert_db.get_alert(alert_id)
            return AlertCreateResponse(
                alert_id=alert_id,
                status=AlertStatus(existing['status']),
                created_at=existing['created_at'],
                message="Duplicate candidate detected - returning existing alert"
            )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create alert: {str(e)}")


@app.get("/alerts", response_model=AlertListResponse)
async def list_alerts(
    status: Optional[str] = None,
    change_type: Optional[str] = None,
    monitoring_area: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    limit: int = 100,
    offset: int = 0
):
    """
    List alerts with optional filtering.
    
    **Filters:**
    - `status`: Filter by review status (new, under_review, confirmed, dismissed, resolved)
    - `change_type`: Filter by detected change type
    - `monitoring_area`: Filter by monitoring area name (partial match)
    - `date_from`: Filter by detection date (ISO format, inclusive)
    - `date_to`: Filter by detection date (ISO format, inclusive)
    - `limit`: Maximum results to return (default: 100)
    - `offset`: Number of results to skip for pagination
    
    Returns alerts ordered by detection date (newest first).
    """
    try:
        alerts = alert_db.list_alerts(
            status=status,
            change_type=change_type,
            monitoring_area=monitoring_area,
            date_from=date_from,
            date_to=date_to,
            limit=limit,
            offset=offset
        )
        
        # Convert to summary format
        from alert_models import AlertSummary
        summaries = [
            AlertSummary(
                alert_id=a['alert_id'],
                monitoring_area=a['monitoring_area'],
                change_type=a['change_type'],
                area_ha=a['area_ha'],
                status=AlertStatus(a['status']),
                detected_at=a['detected_at'],
                created_at=a['created_at'],
                updated_at=a['updated_at']
            )
            for a in alerts
        ]
        
        return AlertListResponse(count=len(summaries), alerts=summaries)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list alerts: {str(e)}")


@app.get("/alerts/{alert_id}", response_model=AlertDetail)
async def get_alert(alert_id: str):
    """
    Get detailed information for a specific alert.
    
    Returns full alert details including geometry, detection parameters,
    source data references, and current status.
    """
    alert = alert_db.get_alert(alert_id)
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    try:
        # Parse JSON fields
        geometry = json.loads(alert['geometry'])
        
        return AlertDetail(
            alert_id=alert['alert_id'],
            monitoring_area=alert['monitoring_area'],
            boundary_source=alert['boundary_source'],
            boundary_id=alert['boundary_id'],
            change_type=alert['change_type'],
            geometry=geometry,
            area_m2=alert['area_m2'],
            area_ha=alert['area_ha'],
            centroid_x=alert['centroid_x'],
            centroid_y=alert['centroid_y'],
            crs=alert['crs'],
            source_date_1=alert['source_date_1'],
            source_date_2=alert['source_date_2'],
            source_files=alert['source_files'],
            detection_config=alert['detection_config'],
            comparison_id=alert['comparison_id'],
            candidate_key=alert['candidate_key'],
            detected_at=alert['detected_at'],
            status=AlertStatus(alert['status']),
            created_at=alert['created_at'],
            updated_at=alert['updated_at'],
            notes=alert['notes']
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve alert: {str(e)}")


@app.patch("/alerts/{alert_id}/status", response_model=AlertStatusUpdateResponse)
async def update_alert_status(alert_id: str, request: AlertStatusUpdateRequest):
    """
    Update alert review status.
    
    **Status Workflow:**
    - `new` → `under_review`, `dismissed`
    - `under_review` → `confirmed`, `dismissed`, `resolved`
    - `confirmed` → `resolved`
    - `dismissed` → (terminal state)
    - `resolved` → (terminal state)
    
    Invalid transitions will be rejected with 400 error.
    
    Optionally include investigation notes with the status change.
    """
    alert = alert_db.get_alert(alert_id)
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    try:
        old_status = alert['status']
        updated = alert_db.update_status(
            alert_id=alert_id,
            new_status=request.new_status.value,
            notes=request.notes,
            changed_by=request.changed_by
        )
        
        if not updated:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        return AlertStatusUpdateResponse(
            alert_id=alert_id,
            old_status=old_status,
            new_status=request.new_status.value,
            updated_at=datetime.utcnow().isoformat(),
            message=f"Status updated: {old_status} → {request.new_status.value}"
        )
    
    except ValueError as e:
        # Invalid status transition
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update status: {str(e)}")


@app.post("/alerts/{alert_id}/notes", response_model=AlertNoteResponse)
async def add_alert_note(alert_id: str, request: AlertNoteRequest):
    """
    Add an investigation note to an alert.
    
    Notes are appended with timestamp and author attribution.
    All notes are preserved in the alert record.
    """
    success = alert_db.add_note(
        alert_id=alert_id,
        note=request.note,
        author=request.author
    )
    
    if not success:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return AlertNoteResponse(
        alert_id=alert_id,
        note_added=request.note,
        added_at=datetime.utcnow().isoformat(),
        message="Investigation note added successfully"
    )


@app.get("/alerts/{alert_id}/history", response_model=AlertHistoryResponse)
async def get_alert_history(alert_id: str):
    """
    Get status change history for an alert.
    
    Returns all status transitions with timestamps, notes, and attribution.
    Useful for audit trail and investigation tracking.
    """
    alert = alert_db.get_alert(alert_id)
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    try:
        history_records = alert_db.get_history(alert_id)
        
        from alert_models import AlertStatusHistory
        history = [
            AlertStatusHistory(
                history_id=h['history_id'],
                alert_id=h['alert_id'],
                old_status=h['old_status'],
                new_status=h['new_status'],
                changed_at=h['changed_at'],
                changed_by=h['changed_by'],
                notes=h['notes']
            )
            for h in history_records
        ]
        
        return AlertHistoryResponse(alert_id=alert_id, history=history)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history: {str(e)}")


@app.get("/alerts/statistics/summary")
async def get_alert_statistics():
    """
    Get alert statistics summary.
    
    Returns counts by status, change type, and total affected area.
    """
    try:
        stats = alert_db.get_statistics()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve statistics: {str(e)}")


# =============================================================================
# END ALERT ENDPOINTS
# =============================================================================


# =============================================================================
# DATA SERVING ENDPOINTS
# =============================================================================

# Define allowed data directories for security
OUTPUTS_DIR = Path("outputs")
ALLOWED_DATA_DIRS = {
    "geojson": OUTPUTS_DIR / "bellandur_monitoring",
    "visualizations": OUTPUTS_DIR / "bellandur_monitoring" / "visualizations",
    "comparison": OUTPUTS_DIR / "comparison"
}


def reproject_geojson_to_wgs84(geojson_data: dict) -> dict:
    """
    Reproject GeoJSON from UTM (EPSG:32643) to WGS84 (EPSG:4326).
    
    Args:
        geojson_data: GeoJSON dict potentially in UTM coordinates
        
    Returns:
        GeoJSON dict in WGS84 geographic coordinates
    """
    if not PYPROJ_AVAILABLE:
        # Return original if pyproj not available
        return geojson_data
    
    # Check if reprojection is needed
    crs_name = geojson_data.get('crs', {}).get('properties', {}).get('name', '')
    if 'EPSG::32643' not in crs_name and 'EPSG:32643' not in crs_name:
        # Already in geographic coordinates or no CRS specified
        return geojson_data
    
    # Create transformer from UTM Zone 43N to WGS84
    transformer = Transformer.from_crs('EPSG:32643', 'EPSG:4326', always_xy=True)
    
    def reproject_coords(coords, depth=0):
        """Recursively reproject coordinate arrays"""
        if depth == 0:
            # Single coordinate pair [x, y]
            if isinstance(coords[0], (int, float)):
                lon, lat = transformer.transform(coords[0], coords[1])
                return [lon, lat]
        # Nested array of coordinates
        return [reproject_coords(c, depth - 1) for c in coords]
    
    # Determine coordinate nesting depth based on geometry type
    depth_map = {
        'Point': 0,
        'LineString': 1,
        'Polygon': 2,
        'MultiPoint': 1,
        'MultiLineString': 2,
        'MultiPolygon': 3
    }
    
    # Reproject all features
    reprojected = json.loads(json.dumps(geojson_data))  # Deep copy
    
    if 'features' in reprojected:
        for feature in reprojected['features']:
            geom_type = feature['geometry']['type']
            depth = depth_map.get(geom_type, 2)
            feature['geometry']['coordinates'] = reproject_coords(
                feature['geometry']['coordinates'],
                depth
            )
    
    # Update CRS to WGS84
    reprojected['crs'] = {
        "type": "name",
        "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"}
    }
    
    return reprojected


@app.get("/data/geojson/{filename}")
async def get_geojson(filename: str):
    """
    Serve GeoJSON files from the monitoring outputs.
    Automatically reprojects from UTM (EPSG:32643) to WGS84 (EPSG:4326) for web mapping.
    
    **Security:** Only serves files from the allowed geojson directory.
    """
    # Validate filename to prevent path traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    allowed_dir = ALLOWED_DATA_DIRS["geojson"]
    file_path = allowed_dir / filename
    
    # Security check: ensure resolved path is within allowed directory
    try:
        file_path = file_path.resolve()
        allowed_dir = allowed_dir.resolve()
        if not str(file_path).startswith(str(allowed_dir)):
            raise HTTPException(status_code=403, detail="Access denied")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid file path")
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="GeoJSON file not found")
    
    if not file_path.suffix.lower() == ".geojson":
        raise HTTPException(status_code=400, detail="Not a GeoJSON file")
    
    # Load and reproject GeoJSON
    try:
        with open(file_path, 'r') as f:
            geojson_data = json.load(f)
        
        # Reproject to WGS84 for web mapping
        reprojected_data = reproject_geojson_to_wgs84(geojson_data)
        
        return JSONResponse(
            content=reprojected_data,
            media_type="application/geo+json",
            headers={"Content-Disposition": f"inline; filename={filename}"}
        )
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid GeoJSON format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process GeoJSON: {str(e)}")


@app.get("/data/visualizations/{filename}")
async def get_visualization(filename: str):
    """
    Serve visualization PNG files from the monitoring outputs.
    
    **Security:** Only serves files from the allowed visualizations directory.
    """
    # Validate filename to prevent path traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    allowed_dir = ALLOWED_DATA_DIRS["visualizations"]
    file_path = allowed_dir / filename
    
    # Security check: ensure resolved path is within allowed directory
    try:
        file_path = file_path.resolve()
        allowed_dir = allowed_dir.resolve()
        if not str(file_path).startswith(str(allowed_dir)):
            raise HTTPException(status_code=403, detail="Access denied")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid file path")
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Visualization file not found")
    
    if not file_path.suffix.lower() == ".png":
        raise HTTPException(status_code=400, detail="Not a PNG file")
    
    return FileResponse(
        file_path,
        media_type="image/png",
        headers={"Content-Disposition": f"inline; filename={filename}"}
    )


@app.get("/data/comparison/{filename}")
async def get_comparison_data(filename: str):
    """
    Serve comparison data files (PNG visualizations, CSV data).
    
    **Security:** Only serves files from the allowed comparison directory.
    """
    # Validate filename to prevent path traversal
    if ".." in filename or "/" in filename or "\\" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    allowed_dir = ALLOWED_DATA_DIRS["comparison"]
    file_path = allowed_dir / filename
    
    # Security check: ensure resolved path is within allowed directory
    try:
        file_path = file_path.resolve()
        allowed_dir = allowed_dir.resolve()
        if not str(file_path).startswith(str(allowed_dir)):
            raise HTTPException(status_code=403, detail="Access denied")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid file path")
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    
    # Determine media type based on extension
    suffix = file_path.suffix.lower()
    if suffix == ".png":
        media_type = "image/png"
    elif suffix == ".csv":
        media_type = "text/csv"
    elif suffix == ".txt":
        media_type = "text/plain"
    else:
        raise HTTPException(status_code=400, detail="Unsupported file type")
    
    return FileResponse(
        file_path,
        media_type=media_type,
        headers={"Content-Disposition": f"inline; filename={filename}"}
    )


@app.get("/data/monitoring-summary")
async def get_monitoring_summary():
    """
    Get monitoring analysis summary from three_zone_analysis.json.
    
    Returns structured monitoring data for the frontend.
    """
    try:
        analysis_file = OUTPUTS_DIR / "bellandur_monitoring" / "three_zone_analysis.json"
        
        if not analysis_file.exists():
            raise HTTPException(status_code=404, detail="Monitoring analysis not found")
        
        with open(analysis_file, 'r') as f:
            data = json.load(f)
        
        return data
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail="Invalid JSON in analysis file")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load monitoring data: {str(e)}")


@app.get("/data/transition-matrix")
async def get_transition_matrix():
    """
    Get land cover transition matrix from transition_matrix.csv.
    
    Returns transition data as JSON for interactive visualization.
    """
    try:
        import csv
        
        matrix_file = OUTPUTS_DIR / "bellandur_final_review" / "transition_matrix.csv"
        
        if not matrix_file.exists():
            raise HTTPException(status_code=404, detail="Transition matrix not found")
        
        transitions = []
        with open(matrix_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                transitions.append({
                    'from_class_id': int(row['From_Class_ID']),
                    'from_class': row['From_Class'],
                    'to_class_id': int(row['To_Class_ID']),
                    'to_class': row['To_Class'],
                    'pixels': int(row['Pixels']),
                    'area_ha': float(row['Area_ha'])
                })
        
        return {
            'transitions': transitions,
            'class_count': 6,
            'note': 'Transition matrix showing pixel-level changes from 2020 to 2026'
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load transition matrix: {str(e)}")


# =============================================================================
# END DATA SERVING ENDPOINTS
# =============================================================================


@app.on_event("startup")
async def startup_event():
    """Clean up old temp files and initialize alert database on startup."""
    global alert_db
    
    print("="*80)
    print("TerraMind Land-Cover Classification API")
    print("="*80)
    print(f"Python: {PYTHON_EXE}")
    print(f"Temp uploads: {TEMP_DIR.absolute()}")
    print(f"Results: {RESULTS_DIR.absolute()}")
    print(f"Classification script: {SEGMENTATION_SCRIPT}")
    print(f"Required bands: {', '.join(REQUIRED_BANDS)}")
    print("Classification method: Rule-based spectral indices")
    print("Indices: NDVI, NDWI, MNDWI, NDBI")
    print("⚠ NOT using machine learning model")
    print("-"*80)
    print("Initializing Alert & Investigation System...")
    
    # Initialize alert database
    alert_db = AlertDatabase()
    print(f"Alert database: {alert_db.db_path}")
    print("="*80)


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown."""
    print("Shutting down API...")


if __name__ == "__main__":
    uvicorn.run(
        "land_cover_api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
