@echo off
title ArcticStream Frontend
echo.
echo  ╔══════════════════════════════════════╗
echo  ║   ArcticStream — Frontend Server     ║
echo  ╚══════════════════════════════════════╝
echo.
echo  Serving frontend at: http://localhost:5500
echo  Make sure backend is running on port 8000
echo.
echo  Press Ctrl+C to stop
echo ----------------------------------------

cd /d "%~dp0frontend"
python serve.py
pause
