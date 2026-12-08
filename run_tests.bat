@echo off
setlocal
py -m unittest discover -s tests -v
if errorlevel 1 (
  echo Tests failed.
  exit /b 1
)
echo All tests passed.
