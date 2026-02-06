# -*- coding: utf-8 -*-
"""
Startup self-test for TEMTO (imports + basic environment checks).
Keep it fast and side-effect free.
"""
from __future__ import annotations

import importlib
import logging
import os
import sys
from typing import List, Tuple

logger = logging.getLogger("cryptovision.selftest")

DEFAULT_IMPORTS = [
    "cryptovision_temto.gui.windows",
    "cryptovision_temto.gui.chart",
    "cryptovision_temto.gui.theme",
    "cryptovision_temto.core.config",
    "cryptovision_temto.core.strategy_matrix",
    "cryptovision_temto.marketdata.binance_rest",
    "cryptovision_temto.marketdata.binance_ws",
]


def run_selftest(extra_imports: List[str] | None = None) -> Tuple[bool, List[str]]:
    """
    Returns (ok, errors).
    """
    errors: List[str] = []

    # Basic python sanity
    if sys.version_info < (3, 10):
        errors.append(f"Python >= 3.10 required, got {sys.version.split()[0]}")

    mods = list(DEFAULT_IMPORTS)
    if extra_imports:
        mods.extend([m for m in extra_imports if m and m not in mods])

    for mod in mods:
        try:
            importlib.import_module(mod)
        except Exception as e:
            errors.append(f"Import failed: {mod}: {e!r}")

    return (len(errors) == 0), errors


def log_selftest_result(ok: bool, errors: List[str]) -> None:
    if ok:
        logger.info("SELFTEST OK")
        return
    logger.error("SELFTEST FAILED (%d error(s))", len(errors))
    for e in errors:
        logger.error("SELFTEST: %s", e)
