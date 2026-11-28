"""Shared helpers for the validation scripts: output folders and reporting."""

from __future__ import annotations

import json
import platform
import sys
from datetime import datetime
from pathlib import Path

import networkx
import numpy
import scipy

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
FIGURES = ROOT / "IMAGENES-GRAFICOS"

# Make the package importable when a script is run directly.
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def environment() -> dict:
    return {
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "networkx": networkx.__version__,
        "platform": platform.platform(),
        "date": datetime.now().isoformat(timespec="seconds"),
    }


def _to_builtin(obj):
    """JSON fallback for NumPy scalars and arrays."""
    if isinstance(obj, numpy.generic):
        return obj.item()
    if isinstance(obj, numpy.ndarray):
        return obj.tolist()
    raise TypeError(f"not JSON serializable: {type(obj).__name__}")


def save_summary(name: str, summary: dict) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    path = RESULTS / f"{name}_summary.json"
    summary = {"environment": environment(), **summary}
    path.write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=_to_builtin), encoding="utf-8")
    return path
