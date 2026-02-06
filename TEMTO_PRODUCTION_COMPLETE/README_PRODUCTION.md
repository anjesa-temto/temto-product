# 🚀 TEMTO TRADING BOT - PRODUCTION COMPLETE

**Das KOMPLETTE System wie du es wolltest!**

---

## ⚡ SCHNELLSTART (3 KLICKS):

```
1. Doppelklick: START.bat
2. Token eingeben (oder Enter für Standard)
3. Wähle: [3] BOTH (WebApp + Signal Publisher)
4. LÄUFT! 🎉
```

**WebApp:** http://127.0.0.1:8080  
**API:** POST http://127.0.0.1:8080/api/internal/signals

---

## 📦 WAS IST DRIN:

### ✅ KOMPLETTES ORIGINAL SYSTEM:
```
├── webapp/                        ← WebApp (Flask + Waitress)
│   ├── app.py (76 KB!)            → Komplette WebApp
│   ├── __init__.py                → Package
│   └── templates/                 → HTML Templates
│
├── run_signal_publisher.py        ← Signal Publisher (Bot → API)
│
├── src/cryptovision_temto/        ← Kompletter Original Code
│   ├── core/                      → Models, Config, Settings
│   ├── engine/                    → Signal Engine
│   ├── ta/                        → Indicators (RSI/EMA/MACD/ATR)
│   ├── signals/                   → Signal Router
│   ├── paper/                     → Paper Trading
│   ├── marketdata/                → Binance API
│   ├── gui/                       → Original GUI
│   ├── backtest/                  → Backtesting
│   └── walkforward/               → Walk-Forward
│
├── config/                        ← 25 Coins Config
│   ├── coin_settings.csv          → SL/TP Bereiche
│   └── coin_strategy_matrix.csv   → Strategy Parameter
│
├── scripts/                       ← Original Scripts
│   ├── run_gui.py                 → Original GUI
│   ├── run_backtest.py            → Backtest
│   └── run_walkforward.py         → Walk-Forward
│
└── START.ps1 / START.bat          ← PowerShell Starter
```

---

## 🎯 SYSTEM-ARCHITEKTUR:

```
┌─────────────────┐
│ SIGNAL PUBLISHER│
│ (Bot)           │
│                 │
│ - 25 Coins      │
│ - 2-5s Interval │
│ - Token Auth    │
└────────┬────────┘
         │
         │ POST /api/internal/signals
         │ Header: X-TEMTO-TOKEN
         ▼
┌─────────────────┐
│   WEBAPP        │
│ (Flask/Waitress)│
│                 │
│ - Port 8080     │
│ - API Endpoints │
│ - Token Security│
│ - Rate Limiting │
└─────────────────┘
```

---

## 🚀 VERWENDUNG:

### Option [3] BOTH (Empfohlen!):
```
Was passiert:
1. Token wird gesetzt (ENV Variable)
2. WebApp startet im Hintergrund (Port 8080)
3. Signal Publisher startet im Vordergrund
4. Publisher postet alle 2-5s Signale
5. WebApp empfängt und loggt Signale

Du siehst:
- Console: Live Signal Output
- Browser: http://127.0.0.1:8080 → WebApp UI
```

### Option [1] WEBAPP ONLY:
```
Nur WebApp starten
Für:
- Andere Clients posten Signale
- API-Only Nutzung
- Browser Access
```

### Option [2] SIGNAL PUBLISHER ONLY:
```
Nur Bot starten
Voraussetzung: WebApp läuft woanders
```

### Option [4] TEST API:
```
Sendet Test-Signal an API
Check ob Token funktioniert
```

### Option [5] ORIGINAL GUI:
```
Startet Original GUI (scripts/run_gui.py)
Komplettes GUI-System
```

---

## 📊 25 COINS:

```
ADAUSDT    APTUSDT    ARBUSDT    AVAXUSDT   BCHUSDT
BNBUSDT    BTCUSDT    DOGEUSDT   DOTUSDT    ETHUSDT
HBARUSDT   INJUSDT    LINKUSDT   LTCUSDT    MATICUSDT
NEARUSDT   OPUSDT     SHIBUSDT   SOLUSDT    SUIUSDT
TONUSDT    TRXUSDT    UNIUSDT    XLMUSDT    XRPUSDT

Config in: config/coin_settings.csv
```

---

## 🔧 ENV VARIABLES:

### Erforderlich:
```powershell
$env:TEMTO_INTERNAL_TOKEN = "your-secret-token-here"
```

### Optional:
```powershell
$env:TEMTO_WEB_INTERNAL_URL = "http://127.0.0.1:8080"
$env:TEMTO_SIGNAL_INTERVAL_MIN = "2"
$env:TEMTO_SIGNAL_INTERVAL_MAX = "5"
$env:TEMTO_SIGNAL_EXCHANGE = "BINANCE"
$env:TEMTO_SIGNAL_TIMEFRAMES = "1m,5m,15m,1h"
$env:TEMTO_SIGNAL_SYMBOLS = "ADAUSDT,APTUSDT,..." (25 Coins)
```

---

## 📋 API ENDPOINTS:

### POST /api/internal/signals (Token Required!)
```
Header: X-TEMTO-TOKEN: your-secret-token-here

Body:
{
  "exchange": "BINANCE",
  "symbol": "BTCUSDT",
  "direction": "LONG",
  "timeframe": "1h",
  "confidence": "75",
  "tags": ["automated"],
  "title": "Signal Title",
  "body": "Signal description",
  "created_by": "temtobot"
}

Response (200):
{
  "status": "success",
  "message": "Signal created"
}

Response (401):
{
  "error": "Unauthorized"
}
```

### Test mit PowerShell:
```powershell
$env:TEMTO_INTERNAL_TOKEN = "your-token"

Invoke-WebRequest `
  -Method POST `
  -Uri http://127.0.0.1:8080/api/internal/signals `
  -Headers @{ "X-TEMTO-TOKEN" = $env:TEMTO_INTERNAL_TOKEN } `
  -Body '{"ts": 1, "signal":"HOLD"}' `
  -ContentType "application/json"
```

---

## 📈 ERWARTETE AUSGABE:

### WebApp (Hintergrund):
```
INFO:waitress:Serving on http://127.0.0.1:8080
INFO:werkzeug:Starting Waitress on http://127.0.0.1:8080
```

### Signal Publisher (Vordergrund):
```
[14:00:00] → POST /api/internal/signals
[14:00:00]    symbol=BTCUSDT, direction=LONG, timeframe=1h, conf=75
[14:00:00] ✓ 200 OK (created_id: signal_...)

[14:00:03] → POST /api/internal/signals
[14:00:03]    symbol=ETHUSDT, direction=SHORT, timeframe=5m, conf=68
[14:00:03] ✓ 200 OK (created_id: signal_...)

[14:00:07] → POST /api/internal/signals
[14:00:07]    symbol=SOLUSDT, direction=LONG, timeframe=15m, conf=82
[14:00:07] ✓ 200 OK (created_id: signal_...)
...
```

---

## 🎯 FEATURES:

### ✅ INFRASTRUKTUR:
- Windows PowerShell
- Waitress Server (Production-Ready)
- Port 8080
- Stabiler Dauerprozess

### ✅ WEBAPP:
- Flask Framework
- Token-basierte Security
- Rate Limiting
- API Endpoints
- Browser UI

### ✅ SIGNAL PUBLISHER:
- 2-5 Sekunden Interval
- 25 Coins
- Random Signals (LONG/SHORT)
- Token Authentication
- Error Handling

### ✅ CONFIG:
- coin_settings.csv (25 Coins, SL/TP)
- coin_strategy_matrix.csv (Strategy Parameter)
- cryptovision_temto_config.json (Main Config)

### ✅ ORIGINAL CODE:
- src/cryptovision_temto/ (Kompletter Code)
- Engine (RSI/EMA/MACD/ATR)
- Backtest
- Walk-Forward
- GUI
- Alles!

---

## 📁 STRUKTUR ERKLÄRT:

```
TEMTO_PRODUCTION_COMPLETE/
│
├── 0_START_HIER
│   ├── START.bat                  ← Windows Starter
│   ├── START.ps1                  ← PowerShell Script (Menu)
│   └── README.md                  ← Diese Datei
│
├── 1_SIGNAL_PUBLISHER
│   └── run_signal_publisher.py    ← Bot → WebApp
│
├── 2_WEBAPP
│   └── webapp/
│       ├── __init__.py            ← Package
│       ├── app.py (76 KB!)        ← Komplette WebApp
│       ├── templates/             ← HTML
│       └── user_data/             ← Data
│
├── 3_CONFIG
│   └── config/
│       ├── coin_settings.csv      ← 25 Coins (SL/TP)
│       └── coin_strategy_matrix.csv ← Strategy Parameter
│
├── 4_ENGINE
│   └── src/cryptovision_temto/
│       ├── core/                  ← Models, Config
│       ├── engine/                ← Signal Engine
│       ├── ta/                    ← Indicators
│       ├── signals/               ← Router
│       ├── paper/                 ← Paper Trading
│       ├── marketdata/            ← Binance API
│       ├── gui/                   ← Original GUI
│       ├── backtest/              ← Backtesting
│       └── walkforward/           ← Walk-Forward
│
├── 5_SCRIPTS
│   └── scripts/
│       ├── run_gui.py             ← Original GUI
│       ├── run_backtest.py        ← Backtest
│       └── run_walkforward.py     ← Walk-Forward
│
└── 6_DATA (Auto-generiert)
    ├── data/                      ← Bot Data
    ├── backtest_results/          ← Backtest Results
    └── user_data/                 ← WebApp Data
```

---

## 💻 MANUELLE COMMANDS:

### WebApp starten:
```powershell
$env:TEMTO_INTERNAL_TOKEN = "your-token"
python -m waitress --listen=127.0.0.1:8080 webapp.app:app
```

### Signal Publisher starten:
```powershell
$env:TEMTO_INTERNAL_TOKEN = "your-token"
$env:TEMTO_WEB_INTERNAL_URL = "http://127.0.0.1:8080"
python run_signal_publisher.py
```

### Original GUI starten:
```powershell
python scripts\run_gui.py
```

### Backtest starten:
```powershell
python scripts\run_backtest.py --days 30
```

---

## 🎉 ZUSAMMENFASSUNG:

**DU HAST JETZT:**

✅ **Komplettes Original System** (100%!)  
✅ **WebApp** (Flask + Waitress, Port 8080)  
✅ **Signal Publisher** (2-5s, 25 Coins)  
✅ **Token Security** (X-TEMTO-TOKEN)  
✅ **API Endpoints** (/api/internal/signals)  
✅ **25 Coins Config** (SL/TP, Strategy)  
✅ **Kompletter Engine Code** (RSI/EMA/MACD/ATR)  
✅ **Backtest System**  
✅ **Walk-Forward**  
✅ **Original GUI**  
✅ **Windows-Ready** (PowerShell)  
✅ **ALLES KOMPLETT!**  

**GENAU WIE DU ES WOLLTEST! 🎯**

---

**VIEL ERFOLG MIT DEINEM PRODUCTION SYSTEM! 🚀💰**
