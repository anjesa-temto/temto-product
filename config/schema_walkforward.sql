PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS wf_run (
  run_id TEXT PRIMARY KEY,
  strategy_id TEXT NOT NULL,
  schema_version TEXT NOT NULL,
  created_at TEXT NOT NULL,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS wf_window (
  window_id TEXT PRIMARY KEY,
  run_id TEXT NOT NULL,
  symbol TEXT NOT NULL,
  select_start_ms INTEGER NOT NULL,
  select_end_ms INTEGER NOT NULL,
  oos_start_ms INTEGER NOT NULL,
  oos_end_ms INTEGER NOT NULL,
  FOREIGN KEY(run_id) REFERENCES wf_run(run_id)
);

CREATE TABLE IF NOT EXISTS wf_metrics (
  window_id TEXT PRIMARY KEY,
  trades INTEGER NOT NULL,
  net_return_pct REAL NOT NULL,
  max_drawdown_pct REAL NOT NULL,
  profit_factor REAL NOT NULL,
  ev_per_trade REAL NOT NULL,
  win_rate REAL NOT NULL,
  avg_win REAL NOT NULL,
  avg_loss REAL NOT NULL,
  pass_gates INTEGER NOT NULL,
  score REAL NOT NULL,
  FOREIGN KEY(window_id) REFERENCES wf_window(window_id)
);

CREATE TABLE IF NOT EXISTS wf_trade (
  trade_id TEXT PRIMARY KEY,
  window_id TEXT NOT NULL,
  symbol TEXT NOT NULL,
  side TEXT NOT NULL,
  entry_time_ms INTEGER NOT NULL,
  exit_time_ms INTEGER NOT NULL,
  entry_price REAL NOT NULL,
  exit_price REAL NOT NULL,
  pnl_pct REAL NOT NULL,
  reason TEXT NOT NULL,
  FOREIGN KEY(window_id) REFERENCES wf_window(window_id)
);

CREATE INDEX IF NOT EXISTS idx_wf_window_run_symbol ON wf_window(run_id, symbol);
CREATE INDEX IF NOT EXISTS idx_wf_trade_window_symbol ON wf_trade(window_id, symbol);
