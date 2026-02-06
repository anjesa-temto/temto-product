# 🚀 TEMTO TRADING BOT - PRODUCTION COMPLETE + CONFIG EDITOR

**Das KOMPLETTE System mit integriertem Config Editor!**

---

## ⚡ SCHNELLSTART:

### Option 1: Config Editor (NEU! ✨)
```
Doppelklick: START_CONFIG_EDITOR.bat
→ Editiere cryptovision_temto_config.json
→ KEIN Fumeln im JSON mehr!
```

### Option 2: Haupt-Menu
```
Doppelklick: START.bat
→ Wähle: [6] CONFIG EDITOR
→ Oder: [3] BOTH (WebApp + Signal Publisher)
```

---

## 🎯 WAS IST NEU:

### ✅ CONFIG EDITOR INTEGRIERT!
```
config_editor.py              ← Neuer Config Editor (644 Zeilen!)
START_CONFIG_EDITOR.bat       ← Direkter Starter
START.ps1 → Option [6]        ← Im Haupt-Menu

EDITIERT:
- pionex_futures (enabled, cooldown, send_on)
- pionex_futures_bots (25 Coins: enabled, url, signal_type)
- coins (25 Coins: enabled)
- Global Settings (mode, paper_start_balance, etc.)
```

---

## 📦 KOMPLETTES SYSTEM:

### 1️⃣ WEBAPP (Port 8080)
```
webapp/app.py (76 KB)
- Flask + Waitress
- API: POST /api/internal/signals
- Token Security (X-TEMTO-TOKEN)
- Rate Limiting
```

### 2️⃣ SIGNAL PUBLISHER
```
run_signal_publisher.py
- Postet Signale alle 2-5s
- POST → /api/internal/signals
- 25 Coins Support
```

### 3️⃣ ORIGINAL CODE
```
src/cryptovision_temto/ (5,456+ Zeilen!)
- Engine (RSI/EMA/MACD/ATR)
- Backtest
- Walk-Forward
- GUI
- ALLES!
```

### 4️⃣ CONFIG EDITOR (NEU! ✨)
```
config_editor.py (644 Zeilen!)
- 3 Tabs (Pionex/Coins/Global)
- Liest/Schreibt cryptovision_temto_config.json
- Dark Theme
- KEIN JSON-Fumeln mehr!
```

---

## 🎯 CONFIG EDITOR FEATURES:

### Tab 1: Pionex Futures Webhooks
```
╔═══════════════════════════════════════════════════╗
║ Pionex Futures - Signal Listener (Webhook)      ║
╠═══════════════════════════════════════════════════╣
║ ☑ Pionex Futures aktiviert                      ║
║ Cooldown: [5] Sek                                ║
║ Send on: ☑ LONG ☑ SHORT ☑ EXIT_LONG ☑ EXIT_SHORT║
╠═══════════════════════════════════════════════════╣
║ Coin      Enabled  Webhook URL      Signal UUID  ║
╠═══════════════════════════════════════════════════╣
║ ADAUSDT    ☑       [https://...]    [uuid...]    ║
║ APTUSDT    ☐       [            ]   [        ]   ║
║ ... (alle 25 Coins)                              ║
╚═══════════════════════════════════════════════════╝
```

### Tab 2: Coins Enable/Disable
```
Aktiviere welche Coins der Bot handeln soll
☑ BTCUSDT  ☑ ETHUSDT  ☑ SOLUSDT
☑ XRPUSDT  ☑ ADAUSDT  ☐ BNBUSDT
... (alle 25 Coins in Grid)
```

### Tab 3: Global Settings
```
Trading Mode: ⦿ Paper / ○ Live
Paper Settings: Balance, Trade Size
Kill Switch, Sound
```

---

## 🚀 VERWENDUNG:

### Config editieren:
```
1. START_CONFIG_EDITOR.bat
2. GUI öffnet (3 Tabs)
3. Editiere Settings
4. Klick: "💾 SPEICHERN"
5. FERTIG!
```

### Bot starten:
```
1. START.bat
2. Wähle: [3] BOTH
3. WebApp + Signal Publisher laufen
4. Signals werden gesendet
```

### Pionex Webhooks konfigurieren:
```
1. START_CONFIG_EDITOR.bat
2. Tab 1: "Pionex Futures Webhooks"
3. ☑ Pionex Futures aktiviert
4. Für jeden Coin:
   - ☑ Enabled
   - URL: https://www.pionex.com/api/v1/trade/webhook?token=...
   - UUID: 550e8400-e29b-41d4-a716-446655440000
5. "💾 SPEICHERN"
→ Bot sendet jetzt Signals an Pionex! ✅
```

---

## 📁 DATEI-STRUKTUR:

```
TEMTO_PRODUCTION_COMPLETE/
│
├── 🆕 CONFIG EDITOR
│   ├── config_editor.py              ← GUI Editor (644 Zeilen!)
│   └── START_CONFIG_EDITOR.bat       ← Direkter Starter
│
├── 📋 CONFIG
│   ├── cryptovision_temto_config.json   ← HAUPT-CONFIG
│   └── config/
│       ├── coin_settings.csv          ← 25 Coins SL/TP
│       └── coin_strategy_matrix.csv   ← Strategy Matrix
│
├── 🌐 WEBAPP
│   └── webapp/
│       ├── app.py (76 KB)             ← Flask App
│       └── templates/
│
├── 🤖 SIGNAL PUBLISHER
│   └── run_signal_publisher.py        ← Bot → API
│
├── 💻 ORIGINAL CODE
│   ├── src/cryptovision_temto/        ← 5,456+ Zeilen!
│   └── scripts/                       ← Backtest, GUI, etc.
│
└── 🚀 STARTER
    ├── START.bat                      ← Haupt-Menu
    ├── START.ps1                      ← PowerShell (6 Optionen)
    └── START_CONFIG_EDITOR.bat        ← Config Editor direkt
```

---

## 🎯 START.ps1 MENU:

```
[1] WEBAPP ONLY
    → Nur WebApp (Port 8080)

[2] SIGNAL PUBLISHER ONLY
    → Nur Bot (sendet Signale)

[3] BOTH (EMPFOHLEN!)
    → WebApp + Signal Publisher zusammen

[4] TEST API
    → Teste API mit Curl

[5] ORIGINAL GUI
    → Startet scripts/run_gui.py

[6] CONFIG EDITOR (NEU! ✨)
    → Editiert cryptovision_temto_config.json
    → 3 Tabs (Pionex/Coins/Global)
    → KEIN JSON-Fumeln!

[0] EXIT
```

---

## ⚙️ CONFIG EDITOR DETAILS:

### Was es editiert:
```json
{
  "pionex_futures": {
    "enabled": true/false,
    "cooldown_seconds": 5,
    "send_on": {
      "LONG": true,
      "SHORT": true,
      "EXIT_LONG": true,
      "EXIT_SHORT": true
    }
  },
  "pionex_futures_bots": {
    "BTCUSDT": {
      "enabled": true,
      "url": "https://pionex.com/...",
      "signal_type": "uuid..."
    },
    ... (25 Coins)
  },
  "coins": {
    "BTCUSDT": {
      "enabled": true
    },
    ... (25 Coins)
  },
  "mode": "paper/live",
  "paper_start_balance_usdt": 1000,
  "paper_trade_usdt": 50,
  "kill_switch": false,
  "sound_enabled": true
}
```

### Speichern:
```
Klick "💾 SPEICHERN"
→ Schreibt zurück in cryptovision_temto_config.json
→ Macht automatisch Backup (.bak)
→ Zeigt Bestätigung
```

---

## 💡 WORKFLOW:

### 1. Config einrichten (EINMAL):
```
START_CONFIG_EDITOR.bat
→ Tab 2: Aktiviere gewünschte Coins
→ Tab 1: Pionex Webhooks konfigurieren (optional)
→ Tab 3: Trading Mode einstellen (Paper/Live)
→ "💾 SPEICHERN"
```

### 2. Bot starten:
```
START.bat → [3] BOTH
→ WebApp läuft (Port 8080)
→ Signal Publisher läuft
→ Sendet Signale für aktive Coins
```

### 3. Config ändern (JEDERZEIT):
```
START_CONFIG_EDITOR.bat
→ Ändere Settings
→ "💾 SPEICHERN"
→ Bot liest neue Config automatisch (bei manchen Settings)
```

---

## 📊 25 COINS:

```
ADAUSDT    APTUSDT    ARBUSDT    AVAXUSDT   BCHUSDT
BNBUSDT    BTCUSDT    DOGEUSDT   DOTUSDT    ETHUSDT
HBARUSDT   INJUSDT    LINKUSDT   LTCUSDT    MATICUSDT
NEARUSDT   OPUSDT     SHIBUSDT   SOLUSDT    SUIUSDT
TONUSDT    TRXUSDT    UNIUSDT    XLMUSDT    XRPUSDT

Alle konfigurierbar im Config Editor! ✅
```

---

## ✅ FEATURES KOMPLETT:

```
✅ WebApp (Flask/Waitress, Port 8080)
✅ Signal Publisher (2-5s, 25 Coins)
✅ Token Security (X-TEMTO-TOKEN)
✅ API (/api/internal/signals)
✅ Original Code (5,456+ Zeilen)
✅ Backtest System
✅ Walk-Forward
✅ Original GUI
✅ Config Editor (NEU! 644 Zeilen!)
✅ 3 Tabs (Pionex/Coins/Global)
✅ Dark Theme
✅ KEIN JSON-Fumeln mehr!
✅ PowerShell Starter
✅ ALLES KOMPLETT!
```

---

## 🎉 ZUSAMMENFASSUNG:

**DU HAST JETZT:**

✅ **Komplettes Production System**  
✅ **Config Editor integriert** (NEU!)  
✅ **3 Tabs** (Pionex/Coins/Global)  
✅ **Liest/Schreibt** cryptovision_temto_config.json  
✅ **KEIN Fumeln** im JSON mehr!  
✅ **25 Coins** komplett konfigurierbar  
✅ **WebApp + Signal Publisher**  
✅ **Original Code** (5,456+ Zeilen)  
✅ **ALLES in einem Paket!**  

**DAS IST DAS KOMPLETTE SYSTEM! 🎯**

---

**VIEL ERFOLG! 🚀💰🎉**
