@echo off
setlocal
cd /d %~dp0
if not exist .venv\Scripts\python.exe py -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)
python bcu_bu_ug_v5_pipeline.py --pdf-dir output\pdfs --out-dir output\undergraduate_v5
if errorlevel 1 (
  echo V5 pipeline failed. Read the error above.
  pause
  exit /b 1
)
echo.
echo V5 run complete. Inspect output\undergraduate_v5\RUN_REPORT_UG_V5.md
pause
