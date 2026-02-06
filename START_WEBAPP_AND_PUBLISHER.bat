@echo off
title TEMTO - WebApp + Signal Publisher
cls
echo.
echo ============================================================
echo   TEMTO - WebApp + Signal Publisher
echo ============================================================
echo.

REM Set Token
set TEMTO_INTERNAL_TOKEN=change-this-in-production

echo Starting WebApp...
start "TEMTO WebApp" cmd /k "python -m waitress --host=0.0.0.0 --port=8080 webapp.app:app"
timeout /t 2 /nobreak >nul

echo Starting Signal Publisher...
start "TEMTO Signal Publisher" cmd /k "python run_signal_publisher.py"

echo.
echo ============================================================
echo   BOTH STARTED!
echo ============================================================
echo.
echo WebApp:           http://localhost:8080
echo Signal Publisher: Running
echo.
pause
