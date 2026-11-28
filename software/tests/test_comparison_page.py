"""Smoke test of the comparison page (module 5), both scenarios.

Run from software/:  .venv\Scripts\python tests\test_comparison_page.py
"""

from __future__ import annotations

from streamlit.testing.v1 import AppTest


def _page():
    import sys
    from pathlib import Path

    if str(Path.cwd()) not in sys.path:
        sys.path.insert(0, str(Path.cwd()))
    from views import comparison

    comparison.render()


def walk(scenario: str) -> None:
    at = AppTest.from_function(_page, default_timeout=180)
    at.run()
    assert not at.exception, at.exception
    at.session_state["cmp_scenario"] = scenario
    at.run()
    assert not at.exception, at.exception
    next(b for b in at.button if b.label == "Show results").click().run()
    assert not at.exception, at.exception
    assert at.session_state["cmp_shown"]


def test_all():
    for s in ("single", "multi"):
        walk(s)


if __name__ == "__main__":
    for s in ("single", "multi"):
        walk(s)
        print("OK ", s)
