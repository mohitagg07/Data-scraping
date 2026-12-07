@echo off
setlocal
cd /d %~dp0
echo ========================================================
echo  Starting Student Opt-In Registration Portal (FastAPI)
echo ========================================================
echo Portal URL: http://127.0.0.1:8000/register
echo API Docs:   http://127.0.0.1:8000/docs
echo Press CTRL+C to stop the server.
echo ========================================================
python -m uvicorn lead_acquisition.app:app --host 127.0.0.1 --port 8000 --reload
pause
