@echo off
setlocal
cd /d %~dp0
echo ========================================================
echo  Running Automated BCU + BU Lead Acquisition Pipeline
echo ========================================================
python -m lead_acquisition.pipeline %*
echo.
echo Pipeline execution complete. Check output/lead_acquisition/RUN_REPORT.md
pause
