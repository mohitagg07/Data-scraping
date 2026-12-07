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
python -m unittest discover -s tests -v
if errorlevel 1 echo One or more tests failed. Review the test output above.
pause
