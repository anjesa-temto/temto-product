# -*- coding: utf-8 -*-
from __future__ import annotations

import logging
import os

from cryptovision_temto.version import VERSION
from logging.handlers import RotatingFileHandler
from typing import Optional


def setup_logging(
    log_file: str = "crypto_temto_ultimate.log",
    level: int = logging.INFO,
    also_console: bool = False,
) -> None:
    """
    Idempotent logging setup:
      - file handler (utf-8)
      - optional console handler
    """
    root = logging.getLogger()
    if root.handlers:
        return

    os.makedirs(os.path.dirname(log_file) or ".", exist_ok=True)

    fmt = logging.Formatter("%(asctime)s %(levelname)-6s %(name)s: %(message)s")

    try:
        fh = RotatingFileHandler(log_file, maxBytes=2_000_000, backupCount=5, encoding="utf-8")
    except PermissionError:
        # Fallback: use a unique log file (PID) if the default is locked or not writable.
        base, ext = os.path.splitext(log_file)
        alt = f"{base}_{os.getpid()}{ext or '.log'}"
        fh = RotatingFileHandler(alt, maxBytes=2_000_000, backupCount=5, encoding="utf-8")
    except OSError:
        base, ext = os.path.splitext(log_file)
        alt = f"{base}_{os.getpid()}{ext or '.log'}"
        fh = RotatingFileHandler(alt, maxBytes=2_000_000, backupCount=5, encoding="utf-8")
    fh.setLevel(level)
    fh.setFormatter(fmt)
    root.addHandler(fh)

    if also_console:
        ch = logging.StreamHandler()
        ch.setLevel(level)
        ch.setFormatter(fmt)
        root.addHandler(ch)

    root.setLevel(level)
    logging.info("Version: %s", VERSION)
    logging.info("Logging initialized")
