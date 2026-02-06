# -*- coding: utf-8 -*-
from __future__ import annotations

import threading
import tkinter as tk
import logging
from tkinter import ttk, messagebox
from dataclasses import dataclass
from typing import Dict, Any, Optional, List, Tuple

import numpy as np

# Public Binance REST (no key needed)
import requests
logger = logging.getLogger("cryptovision.gui.coin_strategy_window")


@dataclass
class RowWidgets:
    enabled_var: tk.BooleanVar
    profile_var: tk.StringVar
    profile_box: ttk.Combobox
    rsi_len: tk.Entry
    bLong60: tk.Entry
    bShort60: tk.Entry
    bLong240: tk.Entry
    bShort240: tk.Entry
    sl_pct: tk.Entry
    tp_pct: tk.Entry


def _safe_float(s: str, default: float) -> float:
    try:
        return float(str(s).strip().replace(",", "."))
    except Exception:
        return float(default)


def _safe_int(s: str, default: int) -> int:
    try:
        return int(float(str(s).strip().replace(",", ".")))
    except Exception:
        return int(default)


def _fetch_klines_close(symbol: str, interval: str = "1h", limit: int = 500, timeout: int = 10) -> np.ndarray:
    url = "https://api.binance.com/api/v3/klines"
    params = {"symbol": symbol.upper(), "interval": interval, "limit": int(limit)}
    r = requests.get(url, params=params, timeout=timeout)
    r.raise_for_status()
    data = r.json()
    closes = [float(x[4]) for x in data]  # close at index 4
    return np.asarray(closes, dtype=np.float64)


def _rsi_wilder(closes: np.ndarray, length: int) -> np.ndarray:
    # Simple Wilder RSI
    length = max(2, int(length))
    delta = np.diff(closes, prepend=closes[0])
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)

    # Wilder smoothing
    avg_gain = np.zeros_like(closes, dtype=np.float64)
    avg_loss = np.zeros_like(closes, dtype=np.float64)

    avg_gain[length] = np.mean(gain[1:length+1])
    avg_loss[length] = np.mean(loss[1:length+1])

    for i in range(length + 1, len(closes)):
        avg_gain[i] = (avg_gain[i-1] * (length - 1) + gain[i]) / length
        avg_loss[i] = (avg_loss[i-1] * (length - 1) + loss[i]) / length

    rs = np.divide(avg_gain, avg_loss, out=np.zeros_like(avg_gain), where=avg_loss != 0)
    rsi = 100.0 - (100.0 / (1.0 + rs))
    rsi[: length] = np.nan
    return rsi


def _optimize_rsi_len(
    closes: np.ndarray,
    long_thr: float,
    short_thr: float,
    candidates: List[int],
    horizon: int = 6,
    min_signals: int = 10,
) -> Tuple[int, Dict[str, float]]:
    """
    Bewertet RSI-Längen über ein einfaches Signal-Modell:
      - LONG-Signal: RSI kreuzt von unten über long_thr
      - SHORT-Signal: RSI kreuzt von oben unter short_thr
    Erfolg, wenn Return nach `horizon` Kerzen die richtige Richtung hat.
    Score kombiniert Trefferquote + durchschnittlichen Return.

    Returns: (best_len, diagnostics)
    """
    best_len = int(candidates[0])
    best_score = -1e18
    best_diag = {"score": best_score, "hit_rate": 0.0, "avg_ret": 0.0, "signals": 0.0}

    if len(closes) < 200:
        return best_len, {"score": -1.0, "hit_rate": 0.0, "avg_ret": 0.0, "signals": 0.0}

    for L in candidates:
        rsi = _rsi_wilder(closes, L)
        # indices where we can evaluate future return
        max_i = len(closes) - horizon - 1
        if max_i <= 50:
            continue

        signals = 0
        hits = 0
        rets: List[float] = []

        for i in range(2, max_i):
            if np.isnan(rsi[i-1]) or np.isnan(rsi[i]):
                continue

            # cross above long_thr
            if rsi[i-1] < long_thr <= rsi[i]:
                signals += 1
                ret = (closes[i + horizon] - closes[i]) / closes[i]
                rets.append(ret)
                if ret > 0:
                    hits += 1

            # cross below short_thr
            elif rsi[i-1] > short_thr >= rsi[i]:
                signals += 1
                ret = (closes[i + horizon] - closes[i]) / closes[i]
                rets.append(-ret)  # invert: short wins when price drops
                if ret < 0:
                    hits += 1

        if signals < min_signals:
            continue

        hit_rate = hits / float(signals)
        avg_ret = float(np.mean(rets)) if rets else 0.0

        # Score: hit_rate dominates, avg_ret refines, signals stabilizes
        score = (hit_rate * 100.0) + (avg_ret * 1000.0) + (np.sqrt(signals) * 0.25)

        if score > best_score:
            best_score = score
            best_len = int(L)
            best_diag = {"score": float(score), "hit_rate": float(hit_rate), "avg_ret": float(avg_ret), "signals": float(signals)}

    return best_len, best_diag


class CoinStrategyWindow:
    """
    Coin Strategie Window:
    - Zeigt nur enabled=true Coins
    - Editiert rsi_len + Thresholds + SL/TP
    - Auto-Optimize findet rsi_len pro Coin anhand 1h Daten (Binance public)
    """

    def __init__(self, parent, config: Dict[str, Any], on_save_callback=None, on_after_save=None):
        self.parent = parent
        self.config = config
        self.on_save_callback = on_save_callback
        self.on_after_save = on_after_save

        self.win = tk.Toplevel(parent)
        self.win.title("Coin Strategie – RSI pro Coin")
        self.win.geometry("1080x560")
        self.win.configure(bg="#0d1117")

        self.rows: Dict[str, RowWidgets] = {}
        self.status_var = tk.StringVar(value="Bereit.")
        # Baseline ("Normal") defaults snapshot
        self._baseline_defaults = {
            "rsi_len": self.config.get("rsi_len", 14),
            "bLong60": self.config.get("bLong60", 42.0),
            "bShort60": self.config.get("bShort60", 58.0),
            "bLong240": self.config.get("bLong240", 42.0),
            "bShort240": self.config.get("bShort240", 58.0),
            "sl_pct": self.config.get("sl_pct", 3.35),
            "tp_pct": self.config.get("tp_pct", 8.25),
        }
        self._build()

    def _build(self):
        title = tk.Label(
            self.win,
            text="Coin Strategie (Pro Coin RSI + Basen)",
            fg="#c9d1d9",
            bg="#0d1117",
            font=("Segoe UI", 12, "bold"),
        )
        title.pack(anchor="w", padx=12, pady=(10, 2))

        info = tk.Label(
            self.win,
            text="Alle Coins werden angezeigt. 'On' schaltet enabled=true/false.",
            fg="#8b949e",
            bg="#0d1117",
            font=("Segoe UI", 9),
        )
        info.pack(anchor="w", padx=12, pady=(0, 6))

        # Strategy Preset (Manuell/Aggressiv/Normal/Konservativ)
        preset_frame = tk.Frame(self.win, bg="#0d1117")
        preset_frame.pack(fill="x", padx=10, pady=(0, 6))
        tk.Label(preset_frame, text="Preset:", fg="#c9d1d9", bg="#0d1117").pack(side="left")
        self.preset_var = tk.StringVar(value=str(self.config.get("strategy_preset", "Manuell")))
        preset_box = ttk.Combobox(
            preset_frame,
            textvariable=self.preset_var,
            values=["Manuell", "Aggressiv", "Normal", "Konservativ", "OPTIMIZED 2026"],
            width=14,
            state="readonly",
        )
        preset_box.pack(side="left", padx=6)
        tk.Button(preset_frame, text="Profile einstellen", command=self._open_profile_editor, bg="#21262d", fg="#c9d1d9", relief="flat").pack(side="left", padx=10)
        preset_box.bind("<<ComboboxSelected>>", lambda e: self._apply_preset(self.preset_var.get()))
        tk.Label(preset_frame, text="(wirkt sofort)", fg="#8b949e", bg="#0d1117").pack(side="left", padx=6)

        frame = tk.Frame(self.win, bg="#0d1117")
        frame.pack(fill="both", expand=True, padx=10, pady=6)

        cols = ["Coin", "On", "Profil", "RSI Len", "bLong60", "bShort60", "bLong240", "bShort240", "SL%", "TP%"]
        for j, c in enumerate(cols):
            tk.Label(frame, text=c, fg="#58a6ff", bg="#0d1117", font=("Segoe UI", 9, "bold")).grid(row=0, column=j, padx=4, pady=4, sticky="w")

        enabled = [(t, m) for t, m in (self.config.get("coins", {}) or {}).items()]
        enabled.sort(key=lambda x: x[0])

        base_rsi = int(self.config.get("rsi_len", 14))
        base_long60 = float(self.config.get("bLong60", 40.0))
        base_short60 = float(self.config.get("bShort60", 72.0))
        base_long240 = float(self.config.get("bLong240", 37.0))
        base_short240 = float(self.config.get("bShort240", 67.0))
        base_sl = float(self.config.get("sl_pct", 3.35))
        base_tp = float(self.config.get("tp_pct", 8.25))

        ov_all = self.config.get("coin_overrides", {}) or {}

        def mk_entry(r, c, value, w=8):
            e = tk.Entry(frame, width=w, bg="#161b22", fg="#c9d1d9", insertbackground="#c9d1d9", relief="solid", bd=1)
            e.grid(row=r, column=c, padx=4, pady=3, sticky="w")
            e.insert(0, str(value))
            return e

        
        profile_values = ["Manuell", "Aggressiv", "Normal", "Konservativ", "OPTIMIZED 2026"]

        def _profile_offsets(pname: str) -> tuple[float, float, dict]:
            pname = (pname or "Manuell").strip()
            profs = (self.config.get("profiles", {}) or {})
            prof = (profs.get(pname, {}) or {})
            try:
                off60 = float(prof.get("rsi_offset60", 0.0))
            except Exception:
                off60 = 0.0
            try:
                off240 = float(prof.get("rsi_offset240", 0.0))
            except Exception:
                off240 = 0.0
            return off60, off240, prof

        def _apply_profile_to_row(ticker: str, pname: str):
            # Apply profile offsets to THIS row's threshold fields (does not auto-save)
            pname = (pname or "Manuell").strip()
            w = self.rows.get(ticker)
            if not w:
                return
            if pname == "Manuell":
                return

            off60, off240, prof = _profile_offsets(pname)

            # Start from global baseline defaults (Normal snapshot)
            baseL60 = float(self._baseline_defaults.get("bLong60", base_long60))
            baseL240 = float(self._baseline_defaults.get("bLong240", base_long240))

            # Optional profile overrides for SL/TP if provided
            prof_sl = prof.get("sl_pct", None)
            prof_tp = prof.get("tp_pct", None)

            # Set values (keep shorts symmetric to current baseline unless you want separate offsets later)
            newL60 = max(1.0, min(99.0, baseL60 + off60))
            newL240 = max(1.0, min(99.0, baseL240 + off240))

            w.bLong60.delete(0, tk.END); w.bLong60.insert(0, f"{newL60:.1f}")
            w.bLong240.delete(0, tk.END); w.bLong240.insert(0, f"{newL240:.1f}")

            # Keep bShort as-is (your strategy uses LONG triggers primarily). If you want, we can mirror:
            # w.bShort60 / w.bShort240 can remain untouched.
            if prof_sl is not None:
                w.sl_pct.delete(0, tk.END); w.sl_pct.insert(0, str(prof_sl))
            if prof_tp is not None:
                w.tp_pct.delete(0, tk.END); w.tp_pct.insert(0, str(prof_tp))

        for i, (ticker, meta) in enumerate(enabled, start=1):
            tk.Label(frame, text=f"{ticker}", fg="#c9d1d9", bg="#0d1117", font=("Segoe UI", 9, "bold")).grid(row=i, column=0, padx=4, pady=3, sticky="w")

            ov = ov_all.get(ticker, {}) or {}

            # On/Off per coin (writes to config['coins'][ticker]['enabled'])
            en_var = tk.BooleanVar(value=bool((meta or {}).get("enabled", False)))
            chk = tk.Checkbutton(frame, variable=en_var, bg="#0d1117", activebackground="#0d1117")
            chk.grid(row=i, column=1, padx=6, pady=3, sticky="w")

            # Per-coin profile selection (optional override)
            prof_default = str(ov.get("profile", "Manuell"))
            prof_var = tk.StringVar(value=prof_default if prof_default in profile_values else "Manuell")
            prof_box = ttk.Combobox(frame, textvariable=prof_var, values=profile_values, width=12, state="readonly")
            prof_box.grid(row=i, column=2, padx=4, pady=3, sticky="w")

            rsi_len = int(ov.get("rsi_len", base_rsi))
            bL60 = float(ov.get("bLong60", base_long60))
            bS60 = float(ov.get("bShort60", base_short60))
            bL240 = float(ov.get("bLong240", base_long240))
            bS240 = float(ov.get("bShort240", base_short240))
            sl = float(ov.get("sl_pct", base_sl))
            tp = float(ov.get("tp_pct", base_tp))

            w = RowWidgets(
                enabled_var=en_var,
                profile_var=prof_var,
                profile_box=prof_box,
                rsi_len=mk_entry(i, 3, rsi_len, 8),
                bLong60=mk_entry(i, 4, bL60, 8),
                bShort60=mk_entry(i, 5, bS60, 8),
                bLong240=mk_entry(i, 6, bL240, 8),
                bShort240=mk_entry(i, 7, bS240, 8),
                sl_pct=mk_entry(i, 8, sl, 6),
                tp_pct=mk_entry(i, 9, tp, 6),
            )
            self.rows[ticker] = w

            # Bind profile change to apply offsets immediately
            prof_box.bind("<<ComboboxSelected>>", lambda e, t=ticker: _apply_profile_to_row(t, self.rows[t].profile_var.get()))




        # Apply preset once UI rows exist
        try:
            if hasattr(self, "preset_var") and self.preset_var.get() and self.preset_var.get() != "Manuell":
                self._apply_preset(self.preset_var.get(), init=True)
        except Exception as _e:
            # never crash the window because of presets
            self.status_var.set(f"Preset konnte nicht angewendet werden: {_e}")

        bottom = tk.Frame(self.win, bg="#0d1117")
        bottom.pack(fill="x", padx=10, pady=(6, 10))

        tk.Label(bottom, textvariable=self.status_var, fg="#8b949e", bg="#0d1117").pack(side="left")

        tk.Button(bottom, text="Auto-Optimize RSI", command=self._auto_optimize, bg="#21262d", fg="#c9d1d9").pack(side="right", padx=6)
        tk.Button(bottom, text="Save", command=self._save, bg="#21262d", fg="#c9d1d9").pack(side="right", padx=6)
        tk.Button(bottom, text="Close", command=self.win.destroy, bg="#21262d", fg="#c9d1d9").pack(side="right", padx=6)

    def _apply_preset(self, preset_name: str, init: bool=False):
        """Apply a strategy preset to *all* coins by writing global defaults and clearing per-coin overrides."""
        preset_name = (preset_name or "Manuell").strip()
        self.config["strategy_preset"] = preset_name
        logger.info("Apply preset=%s init=%s", preset_name, init)

        if preset_name == "Manuell":
            if not init:
                self.status_var.set("Preset: Manuell (keine automatische Änderung)")
            return

        base = dict(self._baseline_defaults)

        # Preset definitions (simple, transparent heuristics)
        if preset_name == "Normal":
            vals = base
        elif preset_name == "Aggressiv":
            # more trades: higher long-thresholds, lower short-thresholds
            vals = {
                **base,
                "bLong60": float(base["bLong60"]) + 4.0,
                "bShort60": float(base["bShort60"]) - 4.0,
                "bLong240": float(base["bLong240"]) + 4.0,
                "bShort240": float(base["bShort240"]) - 4.0,
                "sl_pct": float(base["sl_pct"]) + 0.65,
                "tp_pct": float(base["tp_pct"]) - 0.75,
            }
        elif preset_name == "Konservativ":
            # fewer trades: lower long-thresholds, higher short-thresholds
            vals = {
                **base,
                "bLong60": float(base["bLong60"]) - 4.0,
                "bShort60": float(base["bShort60"]) + 4.0,
                "bLong240": float(base["bLong240"]) - 4.0,
                "bShort240": float(base["bShort240"]) + 4.0,
                "sl_pct": max(0.5, float(base["sl_pct"]) - 0.35),
                "tp_pct": float(base["tp_pct"]) + 0.75,
            }
        else:
            vals = base

        # Clamp RSI thresholds to sane range
        for k in ("bLong60","bShort60","bLong240","bShort240"):
            vals[k] = max(1.0, min(99.0, float(vals[k])))

        # Write as global defaults and clear per-coin overrides
        self.config.update({
            "rsi_len": int(round(float(vals["rsi_len"]))),
            "bLong60": float(vals["bLong60"]),
            "bShort60": float(vals["bShort60"]),
            "bLong240": float(vals["bLong240"]),
            "bShort240": float(vals["bShort240"]),
            "sl_pct": float(vals["sl_pct"]),
            "tp_pct": float(vals["tp_pct"]),
        })
        self.config["coin_overrides"] = {}

        # Update UI rows
        for _ticker, w in self.rows.items():
            w.rsi_len.set(str(self.config["rsi_len"]))
            w.bLong60.set(f"{self.config['bLong60']:.1f}")
            w.bShort60.set(f"{self.config['bShort60']:.1f}")
            w.bLong240.set(f"{self.config['bLong240']:.1f}")
            w.bShort240.set(f"{self.config['bShort240']:.1f}")
            w.sl_pct.set(f"{self.config['sl_pct']:.2f}")
            w.tp_pct.set(f"{self.config['tp_pct']:.2f}")

        if not init:
            self.status_var.set(f"Preset angewendet: {preset_name}")

    def _save(self):
        logger.info("Saving coin strategy overrides")
        self.config.setdefault("coin_overrides", {})
        self.config.setdefault("coins", {})

        for ticker, w in self.rows.items():
            # persist enabled flag back to coins meta
            self.config["coins"].setdefault(ticker, {})
            self.config["coins"][ticker]["enabled"] = bool(w.enabled_var.get())

            # persist overrides
            self.config["coin_overrides"].setdefault(ticker, {})
            ov = self.config["coin_overrides"][ticker]

            ov["rsi_len"] = _safe_int(w.rsi_len.get(), int(self.config.get("rsi_len", 14)))
            ov["bLong60"] = _safe_float(w.bLong60.get(), float(self.config.get("bLong60", 40.0)))
            ov["bShort60"] = _safe_float(w.bShort60.get(), float(self.config.get("bShort60", 72.0)))
            ov["bLong240"] = _safe_float(w.bLong240.get(), float(self.config.get("bLong240", 37.0)))
            ov["bShort240"] = _safe_float(w.bShort240.get(), float(self.config.get("bShort240", 67.0)))
            ov["sl_pct"] = _safe_float(w.sl_pct.get(), float(self.config.get("sl_pct", 3.35)))
            ov["tp_pct"] = _safe_float(w.tp_pct.get(), float(self.config.get("tp_pct", 8.25)))

            # per-coin profile override (optional)
            pname = str(w.profile_var.get() or "Manuell").strip()
            if pname and pname != "Manuell":
                ov["profile"] = pname
            else:
                if "profile" in ov:
                    ov.pop("profile", None)

        if self.on_save_callback:
            try:
                self.on_save_callback()
            except Exception:
                pass


        if self.on_after_save:
            try:
                self.on_after_save()
            except Exception:
                pass

        self.status_var.set("Gespeichert.")

    def _open_profile_editor(self):
        # Editor for Aggressiv/Normal/Konservativ profile parameters (GUI-only)
        win = tk.Toplevel(self.win)
        win.title("Profile – Aggressiv / Normal / Konservativ")
        win.geometry("720x320")
        win.configure(bg="#0d1117")

        profs = (self.config.get("profiles", {}) or {})
        profile_names = ["Aggressiv", "Normal", "Konservativ", "OPTIMIZED 2026"]

        cols = ["Profil", "RSI Offset 60", "RSI Offset 240", "SL % (optional)", "TP % (optional)", "Max Pos", "Hebel"]
        for j, c in enumerate(cols):
            tk.Label(win, text=c, fg="#58a6ff", bg="#0d1117", font=("Segoe UI", 9, "bold")).grid(row=0, column=j, padx=6, pady=6, sticky="w")

        entries: Dict[str, Dict[str, tk.Entry]] = {}

        def mk(r, c, val, w=10):
            e = tk.Entry(win, width=w, bg="#161b22", fg="#c9d1d9", insertbackground="#c9d1d9", relief="solid", bd=1)
            e.grid(row=r, column=c, padx=6, pady=4, sticky="w")
            e.insert(0, "" if val is None else str(val))
            return e

        for i, pname in enumerate(profile_names, start=1):
            p = (profs.get(pname, {}) or {})
            tk.Label(win, text=pname, fg="#c9d1d9", bg="#0d1117", font=("Segoe UI", 9, "bold")).grid(row=i, column=0, padx=6, pady=4, sticky="w")

            entries[pname] = {
                "rsi_offset60": mk(i, 1, p.get("rsi_offset60", 0.0), 10),
                "rsi_offset240": mk(i, 2, p.get("rsi_offset240", 0.0), 10),
                "sl_pct": mk(i, 3, p.get("sl_pct", ""), 10),
                "tp_pct": mk(i, 4, p.get("tp_pct", ""), 10),
                "max_pos": mk(i, 5, p.get("max_pos", self.config.get("max_positions", 3)), 8),
                "leverage": mk(i, 6, p.get("leverage", self.config.get("leverage", 3)), 6),
            }

        btns = tk.Frame(win, bg="#0d1117")
        btns.grid(row=10, column=0, columnspan=7, sticky="e", padx=10, pady=10)

        def on_save_profiles():
            try:
                newp = dict(profs)
                for pname in profile_names:
                    cur = dict(newp.get(pname, {}) or {})
                    e = entries[pname]
                    cur["rsi_offset60"] = _safe_float(e["rsi_offset60"].get(), 0.0)
                    cur["rsi_offset240"] = _safe_float(e["rsi_offset240"].get(), 0.0)

                    sl_raw = str(e["sl_pct"].get()).strip()
                    tp_raw = str(e["tp_pct"].get()).strip()
                    if sl_raw == "":
                        cur.pop("sl_pct", None)
                    else:
                        cur["sl_pct"] = _safe_float(sl_raw, cur.get("sl_pct", 0.0))
                    if tp_raw == "":
                        cur.pop("tp_pct", None)
                    else:
                        cur["tp_pct"] = _safe_float(tp_raw, cur.get("tp_pct", 0.0))

                    cur["max_pos"] = _safe_int(e["max_pos"].get(), int(cur.get("max_pos", self.config.get("max_positions", 3))))
                    cur["leverage"] = _safe_int(e["leverage"].get(), int(cur.get("leverage", self.config.get("leverage", 3))))
                    newp[pname] = cur

                self.config["profiles"] = newp

                if self.on_save_callback:
                    try:
                        self.on_save_callback()
                    except Exception:
                        pass

                # refresh row fields if preset active
                try:
                    if hasattr(self, "preset_var") and self.preset_var.get():
                        self._apply_preset(self.preset_var.get())
                except Exception:
                    pass

                self.status_var.set("Profile gespeichert.")
                win.destroy()
            except Exception as ex:
                messagebox.showerror("Profil speichern", str(ex))

        tk.Button(btns, text="Abbrechen", command=win.destroy, bg="#21262d", fg="#c9d1d9", relief="flat").pack(side="right", padx=6)
        tk.Button(btns, text="Speichern", command=on_save_profiles, bg="#238636", fg="#ffffff", relief="flat").pack(side="right", padx=6)



    def _auto_optimize(self):
        # Background thread to avoid freezing UI
        def job():
            try:
                self.status_var.set("AUTOMATIC RSI UPDATE: läuft... (Read-Only, lade 1h Daten)")
                candidates = list(range(7, 29))  # 7..28
                horizon = int(self.config.get("auto_rsi_horizon", 6))  # 6h
                min_signals = int(self.config.get("auto_rsi_min_signals", 10))

                results: List[str] = []
                for ticker, w in self.rows.items():
                    # thresholds for optimization: use current 60m thresholds
                    long_thr = _safe_float(w.bLong60.get(), float(self.config.get("bLong60", 40.0)))
                    short_thr = _safe_float(w.bShort60.get(), float(self.config.get("bShort60", 72.0)))

                    closes = _fetch_klines_close(ticker, "1h", 500)
                    best_len, diag = _optimize_rsi_len(
                        closes=closes,
                        long_thr=long_thr,
                        short_thr=short_thr,
                        candidates=candidates,
                        horizon=horizon,
                        min_signals=min_signals,
                    )
                    # Read-only mode: do NOT write values into the UI fields.
                    results.append(f"{ticker}: RSI={best_len} (hit={diag['hit_rate']*100:.1f}%, sig={int(diag['signals'])})")

                self.win.after(0, lambda: self.status_var.set("AUTOMATIC RSI UPDATE: fertig. Bitte Save drücken."))
                self.win.after(0, lambda: messagebox.showinfo("AUTOMATIC RSI UPDATE (Read-Only)", "Fertig (nur Anzeige, keine Änderungen gespeichert):\n\n" + "\n".join(results)))

            except Exception as e:
                self.win.after(0, lambda: self.status_var.set("AUTOMATIC RSI UPDATE: Fehler."))
                self.win.after(0, lambda: messagebox.showerror("Auto-Optimize Fehler", str(e)))

        threading.Thread(target=job, daemon=True).start()
