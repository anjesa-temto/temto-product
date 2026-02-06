# TEMTO Trading Bot GUI Starter
Write-Host ""
Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  TEMTO TRADING BOT - Complete GUI" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Starting GUI..." -ForegroundColor Yellow
Write-Host ""

python temto_gui_complete.py

Write-Host ""
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
