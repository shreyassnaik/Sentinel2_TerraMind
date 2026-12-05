@echo off
cd /d "%~dp0"
echo ================================================================================
echo CLASSIFYING 2020 WITH IMPROVED METHOD
echo ================================================================================
.venv\Scripts\python.exe segmentation_inference_improved.py --input data\raw\sentinel2\2020 --output outputs\land_cover_2020_improved.tif --geojson outputs\land_cover_2020_improved.geojson
if errorlevel 1 (
    echo ERROR: 2020 classification failed
    pause
    exit /b 1
)
echo.
echo ================================================================================
echo CLASSIFYING 2026 WITH IMPROVED METHOD
echo ================================================================================
.venv\Scripts\python.exe segmentation_inference_improved.py --input data\raw\sentinel2\2026 --output outputs\land_cover_2026_improved.tif --geojson outputs\land_cover_2026_improved.geojson
if errorlevel 1 (
    echo ERROR: 2026 classification failed
    pause
    exit /b 1
)
echo.
echo ================================================================================
echo SUCCESS - Both years classified
echo ================================================================================
pause
