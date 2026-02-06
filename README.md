# TEMTO Phase 2.1 – Customer Dashboard (read-only)

This patch adds a lightweight customer dashboard (Flask) that exposes:
- Web UI: latest signals + router audit
- JSON API: /api/status, /api/signals, /api/audit

## Install
From project root:

    pip install -r webapp/requirements.txt

## Run
    python webapp/app.py

Open:
    http://127.0.0.1:8080

## Notes
- TEMTO does not trade. This dashboard is read-only and shows signals/audit.
- It reads:
  - user_data/journal.csv
  - user_data/signal_audit.jsonl

## Env overrides
    TEMTO_DASH_HOST=0.0.0.0
    TEMTO_DASH_PORT=8080
    TEMTO_JOURNAL_PATH=/path/to/journal.csv
    TEMTO_AUDIT_PATH=/path/to/signal_audit.jsonl
