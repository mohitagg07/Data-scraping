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
python bcu_bu_ug_v6_pipeline.py --pdf-dir output\pdfs --out-dir output\undergraduate_v6
if errorlevel 1 (
  echo V6 pipeline failed. Read the error above.
  pause
  exit /b 1
)
echo.
echo V6 run complete. Inspect output\undergraduate_v6\RUN_REPORT_V6.md
pause
