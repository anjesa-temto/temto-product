from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import csv
import re
from typing import Dict, Optional


@dataclass(frozen=True)
class RsiThresholds:
    long_60: int
    long_240: int
    short_60: int
    short_240: int


@dataclass(frozen=True)
class TpSl:
    sl_pct: float
    tp_pct: float


@dataclass(frozen=True)
class CoinSettings:
    symbol: str
    rsi: RsiThresholds
    # SL/TP may be stored as a range in the CSV; we resolve to a concrete number via policy
    sl_min: float
    sl_max: float
    tp_min: float
    tp_max: float

    def resolve_tp_sl(self, policy: str = "mid") -> TpSl:
        """
        policy:
          - "min": use tighter SL (min) and smaller TP (min)  -> conservative risk, conservative target
          - "mid": midpoint of ranges (recommended default)
          - "max": wider SL (max) and larger TP (max)
        """
        policy = (policy or "mid").lower().strip()
        if policy == "min":
            return TpSl(sl_pct=self.sl_min, tp_pct=self.tp_min)
        if policy == "max":
            return TpSl(sl_pct=self.sl_max, tp_pct=self.tp_max)
        # midpoint
        return TpSl(
            sl_pct=(self.sl_min + self.sl_max) / 2.0,
            tp_pct=(self.tp_min + self.tp_max) / 2.0,
        )


def _parse_range(s: str) -> tuple[float, float]:
    """
    Accepts:
      "3.15" -> (3.15, 3.15)
      "2.5–3.3" or "2.5-3.3" -> (2.5, 3.3)
    """
    if s is None:
        raise ValueError("Empty range string")
    s = str(s).strip().replace(",", ".")
    s = s.replace("–", "-").replace("—", "-")
    # remove spaces
    s = re.sub(r"\s+", "", s)
    if "-" in s:
        a, b = s.split("-", 1)
        return float(a), float(b)
    return float(s), float(s)


class CoinSettingsStore:
    """
    Loads per-coin RSI thresholds + SL/TP ranges from config/coin_settings.csv.
    """
    def __init__(self, csv_path: str | Path):
        self.csv_path = Path(csv_path)
        self._by_symbol: Dict[str, CoinSettings] = {}

    def load(self) -> None:
        if not self.csv_path.exists():
            raise FileNotFoundError(f"Coin settings CSV not found: {self.csv_path}")

        with self.csv_path.open("r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            required = {
                "Coin", "Long 60min", "Long 240min", "Short 60min", "Short 240min",
                "Beste SL (%)", "Beste TP (%)"
            }
            missing = required - set(reader.fieldnames or [])
            if missing:
                raise ValueError(f"Missing columns in {self.csv_path}: {sorted(missing)}")

            for row in reader:
                sym = (row["Coin"] or "").strip().upper()
                sl_min, sl_max = _parse_range(row["Beste SL (%)"])
                tp_min, tp_max = _parse_range(row["Beste TP (%)"])

                settings = CoinSettings(
                    symbol=sym,
                    rsi=RsiThresholds(
                        long_60=int(row["Long 60min"]),
                        long_240=int(row["Long 240min"]),
                        short_60=int(row["Short 60min"]),
                        short_240=int(row["Short 240min"]),
                    ),
                    sl_min=sl_min, sl_max=sl_max,
                    tp_min=tp_min, tp_max=tp_max,
                )
                self._by_symbol[sym] = settings

    def get(self, symbol: str) -> Optional[CoinSettings]:
        return self._by_symbol.get((symbol or "").strip().upper())
