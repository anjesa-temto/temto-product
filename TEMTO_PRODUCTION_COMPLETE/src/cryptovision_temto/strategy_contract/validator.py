from __future__ import annotations
import json
from typing import Any, Dict

REQUIRED_TOP = {"schema_version","strategy_id","exchange","market","signal_model","execution","position","params","invariants"}

def validate_spec(spec: Dict[str, Any]) -> None:
    missing = REQUIRED_TOP - set(spec.keys())
    if missing:
        raise ValueError(f"Missing keys: {sorted(missing)}")
    if spec["market"] != "spot":
        raise ValueError("This contract v1 is Spot-only.")
    if spec["position"].get("side_mode") != "LONG_ONLY":
        raise ValueError("Contract v1 requires LONG_ONLY.")
    if spec["execution"].get("order_type") not in ("MARKET","MARKETABLE_LIMIT"):
        raise ValueError("Unsupported order_type for v1.")

def load_spec(path: str) -> Dict[str, Any]:
    with open(path,"r",encoding="utf-8") as f:
        spec = json.load(f)
    validate_spec(spec)
    return spec
