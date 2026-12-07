@echo off
setlocal
cd /d %~dp0
if not exist .venv\Scripts\python.exe py -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python bcu_bu_scraper.py run --out-dir output --max-pages 120 --max-depth 2 --max-pdfs 50 --delay 1.2
pause
