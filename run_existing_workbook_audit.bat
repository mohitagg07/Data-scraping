@echo off
setlocal
cd /d %~dp0
python bcu_bu_source_audit.py --input-dir inputs --output-dir existing_workbook_audit
pause
