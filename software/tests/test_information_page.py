"""Smoke test of the information page (module 6): every section renders.

Run from software/:  .venv\Scripts\python tests\test_information_page.py
"""

from __future__ import annotations

from streamlit.testing.v1 import AppTest


def _page():
    import sys
    from pathlib import Path

    if str(Path.cwd()) not in sys.path:
        sys.path.insert(0, str(Path.cwd()))
    from views import information

    information.render()


def test_all():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path.cwd()))
    from views.information import SECTIONS

    at = AppTest.from_function(_page, default_timeout=120)
    at.run()
    assert not at.exception, at.exception
    for key, _ in SECTIONS:
        at.session_state["info_section"] = key
        at.run()
        assert not at.exception, (key, at.exception)
    at.session_state["info_section"] = SECTIONS[0][0]
    at.run()
    next(b for b in at.button if b.label.startswith("Next")).click().run()
    assert not at.exception, at.exception
    assert at.session_state["info_section"] == SECTIONS[1][0]
    assert not at.exception, at.exception


if __name__ == "__main__":
    test_all()
    print("OK  information: all sections")
