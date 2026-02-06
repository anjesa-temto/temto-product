# -*- coding: utf-8 -*-
"""
Settings façade for TEMTO v5.

Goal:
- Single place to read/write config values
- Backwards compatible with existing code that still uses plain dict config
- Fail-soft: never crash GUI on bad config; clamp/normalize happens in core.config.validate_config

This module is intentionally lightweight and has no GUI imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional

from .config import load_config, save_config


@dataclass
class Settings:
    """
    Wrapper around the persisted config dict.

    `data` is the canonical dict that existing code uses.
    Use `get()` / `set()` to centralize access for v5 and future refactors.
    """
    data: Dict[str, Any]

    @classmethod
    def load(cls) -> "Settings":
        cfg = load_config()
        return cls(cfg)

    def save(self) -> None:
        save_config(self.data)

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self.data[key] = value

    def pop(self, key: str, default: Any = None) -> Any:
        return self.data.pop(key, default)

    def ensure_dict(self, key: str) -> Dict[str, Any]:
        v = self.data.get(key)
        if not isinstance(v, dict):
            v = {}
            self.data[key] = v
        return v

    def ensure_list(self, key: str) -> list:
        v = self.data.get(key)
        if not isinstance(v, list):
            v = []
            self.data[key] = v
        return v

