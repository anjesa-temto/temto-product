# -*- coding: utf-8 -*-
"""Temto Desktop GUI theme (Design Tokens).

This module is the single source of truth for GUI branding:
colors, typography hints and ttk widget styling.

If you want to change the "look" of Temto, change values here – not
scattered across the UI code.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import tkinter as tk
from tkinter import ttk


# -----------------------------
# Design Tokens (Brand)
# -----------------------------
# NOTE: Replace these values with the exact Temto brand colors from your
# PDF/CI. The defaults below are a premium dark-fintech palette.

THEME: dict[str, Any] = {
    # Surfaces
    "UI_BG": "#0B0F14",        # app background
    "PANEL_BG": "#0F1623",     # cards/panels/table bg
    "PANEL_BG_2": "#121C2C",   # slightly brighter surface

    # Text
    "TEXT": "#EAF2FF",
    "MUTED": "#8EA0B8",

    # Brand accents
    "PRIMARY": "#5AF0B5",      # Temto accent (CTA)
    "BLUE": "#58A6FF",
    "YELLOW": "#FFD166",
    "PURPLE": "#B26CFF",

    # Trading semantics
    "GREEN": "#29D17D",
    "RED": "#FF5C5C",

    # Misc
    "BORDER": "#233044",
    "GRID_ALPHA": 0.14,

    # Treeview tags
    "TAG_LONG_FG": "#A8FFD9",
    "TAG_LONG_BG": "#0E2B22",
    "TAG_SHORT_FG": "#FFD0D0",
    "TAG_SHORT_BG": "#2B1111",
    "TAG_EXIT_FG": "#FFE7A3",
    "TAG_EXIT_BG": "#2B2411",
    "TAG_NEUTRAL_FG": "#AAB4C3",
    "TAG_ERROR_FG": "#FF9A9A",
    "TAG_ERROR_BG": "#2B0F13",
}


def theme_assets_dir() -> Path:
    return Path(__file__).resolve().parent / "assets"


def load_logo_image(root: tk.Misc, filename: str = "temto_logo.png") -> tk.PhotoImage | None:
    """Loads a logo from gui/assets.

    - Returns None if file doesn't exist.
    - Keeps PhotoImage compatible (PNG/GIF). For SVG use a conversion step.
    """
    path = theme_assets_dir() / filename
    if not path.exists():
        return None
    try:
        return tk.PhotoImage(master=root, file=str(path))
    except Exception:
        return None


def apply_ttk_theme(root: tk.Tk | tk.Toplevel, theme: dict[str, Any] | None = None) -> ttk.Style:
    """Apply a consistent ttk theme to the given root/toplevel."""
    th = theme or THEME
    root.configure(bg=th["UI_BG"])

    style = ttk.Style()
    # 'clam' is predictable across platforms
    try:
        style.theme_use("clam")
    except Exception:
        pass

    # Global defaults
    style.configure(".", background=th["UI_BG"], foreground=th["TEXT"])
    style.configure("TFrame", background=th["UI_BG"])
    style.configure("TLabel", background=th["UI_BG"], foreground=th["TEXT"])
    style.configure("TLabelframe", background=th["UI_BG"], foreground=th["TEXT"], bordercolor=th["BORDER"])
    style.configure("TLabelframe.Label", background=th["UI_BG"], foreground=th["TEXT"])

    # Buttons (CTA uses PRIMARY)
    style.configure(
        "TButton",
        padding=(10, 6),
        background=th["PANEL_BG_2"],
        foreground=th["TEXT"],
        bordercolor=th["BORDER"],
        focusthickness=1,
        focuscolor=th["BORDER"],
    )
    style.map(
        "TButton",
        background=[("active", th["PANEL_BG"]), ("pressed", th["PANEL_BG_2"])],
    )

    style.configure(
        "Temto.Primary.TButton",
        background=th["PRIMARY"],
        foreground="#0B0F14",
        bordercolor=th["PRIMARY"],
    )
    style.map(
        "Temto.Primary.TButton",
        background=[("active", th["PRIMARY"]), ("pressed", th["PRIMARY"])],
    )

    # Inputs
    style.configure("TEntry", fieldbackground=th["PANEL_BG"], foreground=th["TEXT"], bordercolor=th["BORDER"])
    style.configure(
        "TCombobox",
        fieldbackground=th["PANEL_BG"],
        foreground=th["TEXT"],
        bordercolor=th["BORDER"],
        arrowsize=14,
    )
    style.map("TCombobox", fieldbackground=[("readonly", th["PANEL_BG"])])

    # Treeview
    style.configure(
        "Treeview",
        background=th["PANEL_BG"],
        foreground=th["TEXT"],
        fieldbackground=th["PANEL_BG"],
        bordercolor=th["BORDER"],
    )
    style.configure(
        "Treeview.Heading",
        background=th["PANEL_BG_2"],
        foreground=th["BLUE"],
        relief="flat",
    )
    style.map("Treeview", background=[("selected", th["BLUE"])])

    return style


def apply_canvas_theme(canvas: tk.Canvas, theme: dict[str, Any] | None = None) -> None:
    th = theme or THEME
    try:
        canvas.configure(bg=th["UI_BG"], highlightthickness=0)
    except Exception:
        pass
