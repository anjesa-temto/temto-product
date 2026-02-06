@echo off
cd /d C:\cryptovision_temto_v5\Temto

start cmd /k python scripts\run_gui.py
start cmd /k python webapp\app.py
