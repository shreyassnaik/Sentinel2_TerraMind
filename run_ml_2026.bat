@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe segmentation_ml_inference.py --input data\raw\sentinel2\2026 --output outputs\ml\land_cover_2026_ml.tif --geojson outputs\ml\land_cover_2026_ml.geojson
pause
