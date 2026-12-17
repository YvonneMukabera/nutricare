@echo off
cd /d "%~dp0"
set "DATABASE_URL=sqlite:///lecturer.db"
if not exist .packages\uvicorn\__init__.py (
    python -m pip install --target .packages -r requirements.txt
    if errorlevel 1 goto failed
)
if not exist node_modules\.bin\vite.cmd (
    call npm.cmd ci
    if errorlevel 1 goto failed
)
call npm.cmd run build
if errorlevel 1 goto failed
call "Start NutriCare.cmd"
exit /b
:failed
echo Setup failed. Check Python, Node.js and your internet connection.
pause
exit /b 1
