from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


def _import_run_gui():
    """Import scripts/run_gui.py as a module even though 'scripts' is not a package."""
    repo_root = Path(__file__).resolve().parents[3]  # .../<repo>/src/cryptovision_temto/gui/app.py
    run_gui_path = repo_root / "scripts" / "run_gui.py"
    if not run_gui_path.exists():
        raise ModuleNotFoundError(f"run_gui.py not found at: {run_gui_path}")

    spec = importlib.util.spec_from_file_location("_temto_run_gui", str(run_gui_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Could not load module spec for: {run_gui_path}")

    mod = importlib.util.module_from_spec(spec)

    # Ensure repo root is on sys.path for any imports used by run_gui.py
    repo_root_str = str(repo_root)
    if repo_root_str not in sys.path:
        sys.path.insert(0, repo_root_str)

    spec.loader.exec_module(mod)  # type: ignore[attr-defined]
    return mod


def main():
    mod = _import_run_gui()
    app_cls = getattr(mod, "CryptoVisionApp", None)
    if app_cls is None:
        raise ImportError("CryptoVisionApp not found in scripts/run_gui.py")

    app = app_cls()

    run_fn = getattr(app, "run", None)
    if callable(run_fn):
        run_fn()
        return

    root = getattr(app, "root", None)
    if root is not None and hasattr(root, "mainloop"):
        root.mainloop()
        return

    raise AttributeError("CryptoVisionApp has neither run() nor root.mainloop()")


if __name__ == "__main__":
    main()
