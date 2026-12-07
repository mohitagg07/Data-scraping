@echo off
setlocal
cd /d "%~dp0"

echo ======================================================================
echo Running V10 BCU + BU Student Contact Discovery & Extraction Pipeline
echo ======================================================================

python bcu_bu_v10_pipeline.py
if errorlevel 1 (
    echo [ERROR] V10 Pipeline encountered an error!
    exit /b 1
)

echo.
echo [SUCCESS] V10 deliverables generated in output\v10\
pause
