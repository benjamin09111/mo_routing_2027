"""Application logic of the simulator (no user-interface code).

Everything is computed with the validated engine ``tschroute``. The engine lives in the
repository folder ``MEJORA-6-python-val``; if it is not installed as a package, it is
loaded from there, so the application runs without an editable install (e.g. on
Streamlit Community Cloud).
"""

import importlib.util
import sys
from pathlib import Path

if importlib.util.find_spec("tschroute") is None:
    _ENGINE = Path(__file__).resolve().parents[2] / "MEJORA-6-python-val"
    if (_ENGINE / "tschroute").is_dir():
        sys.path.insert(0, str(_ENGINE))
