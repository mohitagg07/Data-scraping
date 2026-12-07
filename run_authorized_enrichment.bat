@echo off
setlocal
cd /d %~dp0
if not exist inputs\authorized_contacts.csv (
  echo Missing inputs\authorized_contacts.csv.
  echo Copy inputs\authorized_contacts_template.csv to that filename and fill it only with authorised/opt-in records.
  pause
  exit /b 2
)
if not exist .venv\Scripts\python.exe py -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
python authorized_contact_enrichment.py --academic-csv output\undergraduate_v5\student_sample_50_UG.csv --contacts-csv inputs\authorized_contacts.csv --out output\undergraduate_v5\student_sample_with_contacts_UG.csv --unmatched-out output\undergraduate_v5\unmatched_authorized_contacts.csv
pause
