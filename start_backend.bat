@echo off
title ArcticStream Backend
echo.
echo  ============================================
echo    ArcticStream  --  Backend  (FastAPI)
echo  ============================================
echo.
echo  Database : SQLite (ott_platform.db) -- auto created
echo  Admin    : admin@ottplatform.com / Admin@123
echo  API Docs : http://localhost:8000/api/docs
echo.

cd /d "%~dp0backend"

echo  Installing dependencies...
pip install -r requirements.txt -q
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo  ERROR: pip install failed.
    echo  Make sure Python 3.10+ is installed and in PATH.
    pause
    exit /b 1
)
echo  Dependencies ready.
echo.
echo  Starting server on http://localhost:8000
echo  Press Ctrl+C to stop
echo  --------------------------------------------

python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
pause
