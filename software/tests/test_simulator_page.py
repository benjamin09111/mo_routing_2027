"""Smoke tests of the simulator page: every wizard step renders and a run completes.

Covers both generators (NG-RES, ESL) and both sources (new random network,
thesis network). Run from software/:
    .venv\\Scripts\\python tests\\test_simulator_page.py
"""

from __future__ import annotations

from streamlit.testing.v1 import AppTest


def _page():
    import sys
    from pathlib import Path

    root = Path.cwd()  # the test is run from software/
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from views import simulator

    simulator.render()


ESL_SETTING = {"N": 75, "m": 16, "w": 1, "delta_mode": "precise", "k": 3, "centrality": "degree", "n": 20,
               "psi": 0.1}


def walk(generator: str, source: str) -> None:
    at = AppTest.from_function(_page, default_timeout=180)
    at.run()
    assert not at.exception, at.exception
    params = at.session_state["params"]
    if generator == "esl":
        params["generator"] = "esl"
        at.session_state["w_generator"] = "esl"
        for k, v in ESL_SETTING.items():
            params[k] = v
            at.session_state[f"w_{k}"] = v
    params["source"] = source
    at.session_state["w_source"] = source
    at.run()
    assert not at.exception, at.exception
    for step in (2, 3, 4):
        at.session_state["step"] = step
        at.run()
        assert not at.exception, (step, at.exception)
    next(b for b in at.button if b.label == "Run").click().run()
    assert not at.exception, at.exception
    assert at.session_state["last_key"] is not None


def test_all():
    for gen, src in (("ngres", "random"), ("ngres", "thesis"), ("esl", "thesis"), ("esl", "random")):
        walk(gen, src)


if __name__ == "__main__":
    for gen, src in (("ngres", "random"), ("ngres", "thesis"), ("esl", "thesis"), ("esl", "random")):
        walk(gen, src)
        print(f"OK  {gen:5s} {src}")
