@echo off
setlocal
cd /d %~dp0
if not exist .venv\Scripts\python.exe py -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python bcu_bu_ug_v5_pipeline.py --pdf-dir output\pdfs --out-dir output\undergraduate_v5
pause
