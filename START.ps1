# ============================================================
#   TEMTO TRADING BOT - PRODUCTION COMPLETE
#   PowerShell Starter for Windows
# ============================================================

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "     TEMTO TRADING BOT - PRODUCTION COMPLETE" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Check Python
Write-Host "[INFO] Checking Python..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "[OK] $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "[ERROR] Python not found!" -ForegroundColor Red
    Write-Host "Please install Python from: https://www.python.org" -ForegroundColor Red
    pause
    exit 1
}

# Check/Install requirements
Write-Host "[INFO] Checking requirements..." -ForegroundColor Yellow
if (Test-Path "requirements.txt") {
    pip install -r requirements.txt --quiet
    Write-Host "[OK] Requirements installed" -ForegroundColor Green
}
if (Test-Path "webapp/requirements.txt") {
    pip install -r webapp/requirements.txt --quiet
    Write-Host "[OK] WebApp requirements installed" -ForegroundColor Green
}

Write-Host ""

# Set Token (CRITICAL!)
$token = Read-Host "Enter TEMTO_INTERNAL_TOKEN (or press Enter for default)"
if ([string]::IsNullOrWhiteSpace($token)) {
    $token = "change-this-secret-token-in-production"
    Write-Host "[WARNING] Using default token! Change this in production!" -ForegroundColor Yellow
}
$env:TEMTO_INTERNAL_TOKEN = $token
Write-Host "[OK] Token set: $($token.Substring(0, [Math]::Min(10, $token.Length)))..." -ForegroundColor Green

Write-Host ""
Write-Host "What do you want to start?" -ForegroundColor Cyan
Write-Host ""
Write-Host "[1] WEBAPP ONLY (Port 8080)"
Write-Host "[2] SIGNAL PUBLISHER ONLY"
Write-Host "[3] BOTH (WebApp + Signal Publisher) - RECOMMENDED"
Write-Host "[4] TEST API"
Write-Host "[5] ORIGINAL GUI (scripts/run_gui.py)"
Write-Host "[6] CONFIG EDITOR (cryptovision_temto_config.json) - NEW!" -ForegroundColor Green
Write-Host "[0] EXIT"
Write-Host ""
$choice = Read-Host "Choose (0-6)"

switch ($choice) {
    "1" {
        Write-Host ""
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host "  STARTING: WEBAPP" -ForegroundColor Cyan
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "[INFO] Starting with Waitress (production-ready)..." -ForegroundColor Yellow
        Write-Host "[INFO] URL: http://127.0.0.1:8080" -ForegroundColor Green
        Write-Host "[INFO] Token: $($env:TEMTO_INTERNAL_TOKEN.Substring(0,10))..." -ForegroundColor Yellow
        Write-Host ""
        
        python -m waitress --listen=127.0.0.1:8080 webapp.app:app
    }
    
    "2" {
        Write-Host ""
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host "  STARTING: SIGNAL PUBLISHER" -ForegroundColor Cyan
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "[INFO] Make sure WebApp is running on port 8080!" -ForegroundColor Yellow
        Write-Host ""
        
        # Set ENV for Signal Publisher
        $env:TEMTO_WEB_INTERNAL_URL = "http://127.0.0.1:8080"
        $env:TEMTO_SIGNAL_INTERVAL_MIN = "2"
        $env:TEMTO_SIGNAL_INTERVAL_MAX = "5"
        $env:TEMTO_SIGNAL_EXCHANGE = "BINANCE"
        $env:TEMTO_SIGNAL_TIMEFRAMES = "1m,5m,15m,1h"
        
        # 25 Coins!
        $env:TEMTO_SIGNAL_SYMBOLS = "ADAUSDT,APTUSDT,ARBUSDT,AVAXUSDT,BCHUSDT,BNBUSDT,BTCUSDT,DOGEUSDT,DOTUSDT,ETHUSDT,HBARUSDT,INJUSDT,LINKUSDT,LTCUSDT,MATICUSDT,NEARUSDT,OPUSDT,SHIBUSDT,SOLUSDT,SUIUSDT,TONUSDT,TRXUSDT,UNIUSDT,XLMUSDT,XRPUSDT"
        
        python run_signal_publisher.py
    }
    
    "3" {
        Write-Host ""
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host "  STARTING: WEBAPP + SIGNAL PUBLISHER" -ForegroundColor Cyan
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host ""
        
        # Start WebApp in background
        Write-Host "[INFO] Starting WebApp in background..." -ForegroundColor Yellow
        $webappJob = Start-Job -ScriptBlock {
            Set-Location $using:PWD
            $env:TEMTO_INTERNAL_TOKEN = $using:env:TEMTO_INTERNAL_TOKEN
            python -m waitress --listen=127.0.0.1:8080 webapp.app:app
        }
        
        Start-Sleep -Seconds 5
        
        Write-Host "[OK] WebApp started (Job ID: $($webappJob.Id))" -ForegroundColor Green
        Write-Host "[OK] URL: http://127.0.0.1:8080" -ForegroundColor Green
        Write-Host ""
        
        # Set ENV for Signal Publisher
        $env:TEMTO_WEB_INTERNAL_URL = "http://127.0.0.1:8080"
        $env:TEMTO_SIGNAL_INTERVAL_MIN = "2"
        $env:TEMTO_SIGNAL_INTERVAL_MAX = "5"
        $env:TEMTO_SIGNAL_EXCHANGE = "BINANCE"
        $env:TEMTO_SIGNAL_TIMEFRAMES = "1m,5m,15m,1h"
        $env:TEMTO_SIGNAL_SYMBOLS = "ADAUSDT,APTUSDT,ARBUSDT,AVAXUSDT,BCHUSDT,BNBUSDT,BTCUSDT,DOGEUSDT,DOTUSDT,ETHUSDT,HBARUSDT,INJUSDT,LINKUSDT,LTCUSDT,MATICUSDT,NEARUSDT,OPUSDT,SHIBUSDT,SOLUSDT,SUIUSDT,TONUSDT,TRXUSDT,UNIUSDT,XLMUSDT,XRPUSDT"
        
        Write-Host "[INFO] Starting Signal Publisher..." -ForegroundColor Yellow
        Write-Host ""
        
        try {
            python run_signal_publisher.py
        } finally {
            Write-Host ""
            Write-Host "[INFO] Stopping WebApp..." -ForegroundColor Yellow
            Stop-Job -Job $webappJob
            Remove-Job -Job $webappJob
            Write-Host "[OK] WebApp stopped" -ForegroundColor Green
        }
    }
    
    "4" {
        Write-Host ""
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host "  TEST API" -ForegroundColor Cyan
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "[INFO] Testing /api/internal/signals..." -ForegroundColor Yellow
        Write-Host ""
        
        try {
            $body = @{
                ts = 1
                signal = "HOLD"
                symbol = "BTCUSDT"
                exchange = "BINANCE"
                timeframe = "1h"
                direction = "LONG"
                confidence = "75"
                tags = @("test", "automated")
                title = "Test Signal"
                body = "This is a test signal"
                created_by = "temtobot"
            } | ConvertTo-Json
            
            $headers = @{
                "X-TEMTO-TOKEN" = $env:TEMTO_INTERNAL_TOKEN
                "Content-Type" = "application/json"
            }
            
            Write-Host "Sending POST to http://127.0.0.1:8080/api/internal/signals..." -ForegroundColor Yellow
            Write-Host "Token: $($env:TEMTO_INTERNAL_TOKEN.Substring(0,10))..." -ForegroundColor Yellow
            Write-Host ""
            
            $response = Invoke-WebRequest `
                -Method POST `
                -Uri "http://127.0.0.1:8080/api/internal/signals" `
                -Headers $headers `
                -Body $body
            
            Write-Host "[SUCCESS] Response: $($response.StatusCode)" -ForegroundColor Green
            Write-Host $response.Content
        } catch {
            Write-Host "[ERROR] Test failed!" -ForegroundColor Red
            Write-Host $_.Exception.Message -ForegroundColor Red
        }
        
        Write-Host ""
        pause
    }
    
    "5" {
        Write-Host ""
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host "  STARTING: ORIGINAL GUI" -ForegroundColor Cyan
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "[INFO] Starting Original GUI..." -ForegroundColor Yellow
        Write-Host ""
        
        python scripts\run_gui.py
    }
    
    "6" {
        Write-Host ""
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host "  CONFIG EDITOR" -ForegroundColor Cyan
        Write-Host "============================================================" -ForegroundColor Cyan
        Write-Host ""
        Write-Host "[INFO] Starting Config Editor..." -ForegroundColor Yellow
        Write-Host "[INFO] File: cryptovision_temto_config.json" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "Edit your config without touching JSON!" -ForegroundColor Green
        Write-Host "- Tab 1: Pionex Futures Webhooks (25 Coins)" -ForegroundColor Green
        Write-Host "- Tab 2: Coins Enable/Disable" -ForegroundColor Green
        Write-Host "- Tab 3: Global Settings" -ForegroundColor Green
        Write-Host ""
        
        python config_editor.py
    }
    
    "0" {
        Write-Host "Goodbye!" -ForegroundColor Cyan
        exit 0
    }
    
    default {
        Write-Host "[ERROR] Invalid choice!" -ForegroundColor Red
        pause
    }
}

Write-Host ""
Write-Host "Press any key to exit..."
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
