@echo off
title TEMTO - Start ALL Components
cls
echo.
echo ============================================================
echo   TEMTO - START ALL COMPONENTS PARALLEL
echo ============================================================
echo.
echo Starting all components in separate windows...
echo.

REM Set Token
set TEMTO_INTERNAL_TOKEN=change-this-in-production

echo [1/4] Starting WebApp...
start "TEMTO WebApp" cmd /k "python -m waitress --host=0.0.0.0 --port=8080 webapp.app:app"
timeout /t 2 /nobreak >nul

echo [2/4] Starting Signal Publisher...
start "TEMTO Signal Publisher" cmd /k "python run_signal_publisher.py"
timeout /t 2 /nobreak >nul

echo [3/4] Starting Original GUI...
start "TEMTO Original GUI" cmd /k "python scripts\run_gui.py"
timeout /t 2 /nobreak >nul

echo [4/4] Starting Config Editor...
start "TEMTO Config Editor" cmd /k "python config_editor.py"
timeout /t 2 /nobreak >nul

echo.
echo ============================================================
echo   ALL COMPONENTS STARTED!
echo ============================================================
echo.
echo WebApp:           http://localhost:8080
echo Signal Publisher: Running in background
echo Original GUI:     Window opened
echo Config Editor:    Window opened
echo.
echo Close this window when done.
echo.
pause
