@echo off
cd /d "%~dp0"
echo ========================================
echo REGENERATING WITH IMPROVED CLASSIFIER
echo ========================================
.venv\Scripts\python.exe regenerate_comparison_improved.py
echo.
echo ========================================
echo RUNNING VALIDATION
echo ========================================
.venv\Scripts\python.exe validate_comparison.py
pause
