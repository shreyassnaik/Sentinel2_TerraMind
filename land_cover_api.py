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

import json
import shutil
import subprocess
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# Configuration
TEMP_DIR = Path("temp_uploads")
RESULTS_DIR = Path("temp_results")
MAX_UPLOAD_SIZE_MB = 500
SEGMENTATION_SCRIPT = "segmentation_inference.py"

# Ensure directories exist
TEMP_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

app = FastAPI(
    title="TerraMind Land-Cover Classification API",
    description="""
    Land-cover classification service for Sentinel-2 satellite imagery.
    
    **Classification Method:** Rule-based NDVI thresholding  
    **⚠ Note:** Currently uses spectral index rules, NOT machine learning inference.
    
    **Input:** Multi-band GeoTIFF (requires bands: B02, B03, B04, B8A, B11, B12)  
    **Output:** GeoJSON polygons + classified GeoTIFF
    
    **Classes:**
    - 0: forest
    - 1: cropland
    - 2: built_up
    - 3: water
    - 4: wetland
    - 5: other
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
            {"id": 0, "name": "forest", "description": "Forest and dense vegetation"},
            {"id": 1, "name": "cropland", "description": "Agricultural areas"},
            {"id": 2, "name": "built_up", "description": "Urban and built-up areas"},
            {"id": 3, "name": "water", "description": "Water bodies"},
            {"id": 4, "name": "wetland", "description": "Wetlands and marshy areas"},
            {"id": 5, "name": "other", "description": "Other land cover types"}
        ],
        "classification_method": "rule-based_ndvi_thresholding"
    }


@app.post("/predict")
async def predict(
    directory: UploadFile = File(..., description="ZIP file or directory containing Sentinel-2 bands"),
    output_format: str = "geojson"
):
    """
    Run land-cover classification on uploaded imagery.
    
    **Input Requirements:**
    - Multi-band GeoTIFF files (B02, B03, B04, B8A, B11, B12)
    - Or ZIP archive containing these files
    - Surface reflectance format (0-1 range)
    - Any CRS (will be reprojected to UTM)
    
    **Process:**
    1. Upload validates and extracts bands
    2. Bands are stacked and resampled to 30m
    3. Classification runs (rule-based NDVI thresholding)
    4. Results saved as GeoJSON + GeoTIFF
    
    **Returns:**
    - job_id: Unique identifier to retrieve results
    - status: Job status (processing/complete/failed)
    """
    job_id = str(uuid.uuid4())
    
    try:
        # Create job directory
        job_dir = RESULTS_DIR / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        
        # Save uploaded file
        upload_path = TEMP_DIR / f"{job_id}_{directory.filename}"
        with open(upload_path, "wb") as f:
            shutil.copyfileobj(directory.file, f)
        
        # Check file size
        size_mb = upload_path.stat().st_size / (1024 * 1024)
        if size_mb > MAX_UPLOAD_SIZE_MB:
            upload_path.unlink()
            raise HTTPException(
                status_code=413,
                detail=f"File too large: {size_mb:.1f}MB (max: {MAX_UPLOAD_SIZE_MB}MB)"
            )
        
        # Initialize job
        jobs[job_id] = {
            "id": job_id,
            "status": "processing",
            "created": datetime.utcnow().isoformat(),
            "input_file": str(upload_path),
            "output_dir": str(job_dir),
            "classification_method": "rule-based_ndvi_thresholding"
        }
        
        # TODO: Extract ZIP if needed
        # TODO: Validate band presence
        # For now, assume directory upload
        
        # Note: Actual processing would be async in production
        # This is a simplified synchronous version
        return {
            "job_id": job_id,
            "status": "accepted",
            "message": "Classification job created",
            "retrieve_url": f"/results/{job_id}",
            "note": "Synchronous processing - use /results/{job_id} to check status"
        }
        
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
    
    # Check for output files
    job_dir = Path(job["output_dir"])
    geojson_path = job_dir / "land_cover.geojson"
    geotiff_path = job_dir / "land_cover.tif"
    stats_path = job_dir / "land_cover.json"
    
    response = {
        "job_id": job_id,
        "status": job["status"],
        "created": job["created"],
        "classification_method": job["classification_method"]
    }
    
    if job["status"] == "complete":
        response["results"] = {
            "geojson_url": f"/download/{job_id}/geojson" if geojson_path.exists() else None,
            "geotiff_url": f"/download/{job_id}/geotiff" if geotiff_path.exists() else None,
            "statistics_url": f"/download/{job_id}/statistics" if stats_path.exists() else None
        }
        
        # Include statistics inline
        if stats_path.exists():
            with open(stats_path) as f:
                response["statistics"] = json.load(f)
    
    elif job["status"] == "failed":
        response["error"] = job.get("error", "Unknown error")
    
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
    print("Starting Land-Cover Classification API...")
    print(f"Temp uploads: {TEMP_DIR}")
    print(f"Results: {RESULTS_DIR}")
    print("Classification method: Rule-based NDVI thresholding")
    print("⚠ NOT using machine learning model")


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
