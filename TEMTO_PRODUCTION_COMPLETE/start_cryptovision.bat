@echo off
setlocal EnableExtensions

REM Run from project root (folder containing this .bat)
cd /d "%~dp0"

REM Activate venv if present (optional)
if exist ".venv\Scripts\activate.bat" (
  call ".venv\Scripts\activate.bat"
) else if exist "venv\Scripts\activate.bat" (
  call "venv\Scripts\activate.bat"
)

REM Start GUI (console visible for debugging)
python "scripts\run_gui.py"

if errorlevel 1 (
  echo.
  echo ERROR: TEMTO GUI crashed. Please check gui.log
  pause
)

endlocal
