"""
TEMTO Customer Dashboard (Phase 2.1)

- Read-only customer dashboard for signals and system status.
- NO trading, NO API keys required.
- Designed to run alongside the existing TEMTO engine/GUI on the same machine/VPS.

Run:
  pip install -r webapp/requirements.txt
  python webapp/app.py

Default:
  http://127.0.0.1:8080
"""
from __future__ import annotations

import os
import json
import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from flask import Flask, render_template, jsonify, request

BASE_DIR = Path(__file__).resolve().parent.parent
USER_DATA_DIR = BASE_DIR / "user_data"

DEFAULT_JOURNAL = USER_DATA_DIR / "journal.csv"
DEFAULT_AUDIT = USER_DATA_DIR / "signal_audit.jsonl"
DEFAULT_CONFIG = BASE_DIR / "cryptovision_temto_config.json"

APP_HOST = os.environ.get("TEMTO_DASH_HOST", "127.0.0.1")
APP_PORT = int(os.environ.get("TEMTO_DASH_PORT", "8080"))

app = Flask(__name__)


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _read_config() -> Dict[str, Any]:
    try:
        if DEFAULT_CONFIG.exists():
            return json.loads(DEFAULT_CONFIG.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _read_audit(limit: int = 200) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    path = Path(os.environ.get("TEMTO_AUDIT_PATH", str(DEFAULT_AUDIT)))
    if not path.exists():
        return rows
    try:
        # Read last N lines efficiently
        with path.open("rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            block = 4096
            data = b""
            while size > 0 and data.count(b"\n") <= limit + 5:
                step = min(block, size)
                size -= step
                f.seek(size)
                data = f.read(step) + data
        lines = [ln for ln in data.decode("utf-8", errors="ignore").splitlines() if ln.strip()]
        for ln in lines[-limit:]:
            try:
                rows.append(json.loads(ln))
            except Exception:
                continue
    except Exception:
        return rows
    return rows


def _read_journal(limit: int = 500) -> List[Dict[str, Any]]:
    """
    Supports both legacy header:
      time,ticker,event,price,pos

    and v2 header (preferred):
      time,ticker,event,price,pos,signal_id,candle_close_time_utc
    """
    path = Path(os.environ.get("TEMTO_JOURNAL_PATH", str(DEFAULT_JOURNAL)))
    if not path.exists():
        return []
    try:
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            rows = [r for r in reader]
        return rows[-limit:]
    except Exception:
        return []


def _system_status() -> Dict[str, Any]:
    cfg = _read_config()
    mode = cfg.get("mode") or ("live" if cfg.get("allow_live_trading") else "paper" if cfg.get("paper_mode") else "paper")
    return {
        "server_time": _utc_now(),
        "mode": str(mode).lower(),
        "data_provider": "binance",
        "execution": "customer (pionex optional)",
        "sl_required": True,
        "journal_exists": DEFAULT_JOURNAL.exists(),
        "audit_exists": DEFAULT_AUDIT.exists(),
    }


@app.get("/")
def home():
    status = _system_status()
    journal = list(reversed(_read_journal(limit=50)))
    audit = list(reversed(_read_audit(limit=50)))
    return render_template("index.html", status=status, journal=journal, audit=audit)


@app.get("/history")
def history():
    limit = int(request.args.get("limit", "500"))
    limit = max(1, min(limit, 5000))
    journal = list(reversed(_read_journal(limit=limit)))
    return render_template("history.html", status=_system_status(), journal=journal, limit=limit)


@app.get("/api/status")
def api_status():
    return jsonify(_system_status())


@app.get("/api/signals")
def api_signals():
    limit = int(request.args.get("limit", "200"))
    limit = max(1, min(limit, 5000))
    rows = _read_journal(limit=limit)
    return jsonify({"count": len(rows), "items": rows})


@app.get("/api/audit")
def api_audit():
    limit = int(request.args.get("limit", "200"))
    limit = max(1, min(limit, 5000))
    rows = _read_audit(limit=limit)
    return jsonify({"count": len(rows), "items": rows})


if __name__ == "__main__":
    print(f"TEMTO Customer Dashboard running on http://{APP_HOST}:{APP_PORT}")
    app.run(host=APP_HOST, port=APP_PORT, debug=False)
