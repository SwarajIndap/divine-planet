@echo off
cd /d "%~dp0"
py -c "import swisseph" 2>nul
if errorlevel 1 (
  echo Installing Swiss Ephemeris calculation library...
  py -m pip install -r requirements.txt
  if errorlevel 1 (echo Installation failed. Check your internet connection and Python installation.& pause & exit /b 1)
)
echo Starting Divine Planet...
start "" http://127.0.0.1:5000
py app.py
pause
