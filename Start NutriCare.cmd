@echo off
cd /d "%~dp0"
set PYTHONPATH=.packages
if not exist dist\index.html call npm.cmd run build
if errorlevel 1 goto failed
python -m uvicorn app:app --port 8011 --host 127.0.0.1
:failed
pause
