@echo off
setlocal
py -m prospect_engine.crawler_cli --seeds config/source_seeds.csv --output-dir output/academic_research --max-pages 40 --max-total-pages 1800 --max-depth 2
if errorlevel 1 exit /b 1
