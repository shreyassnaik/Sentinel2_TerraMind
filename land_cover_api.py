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


@app.on_event("startup")
async def startup_event():
    """Clean up old temp files on startup."""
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
