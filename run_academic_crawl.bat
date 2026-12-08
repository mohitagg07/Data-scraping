@echo off
setlocal
py -m prospect_engine.crawler_cli --seeds config/source_seeds.csv --output-dir output/academic_research --max-pages 40 --max-total-pages 1800 --max-college-sites 200 --max-college-pages 2 --max-college-total-pages 400 --max-depth 2
if errorlevel 1 exit /b 1
