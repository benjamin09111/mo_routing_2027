"""Methodology page (module 6): theory, step by step, with formulas."""

from __future__ import annotations

import math
from pathlib import Path

import streamlit as st

from ui import components, theme

CONTENT = Path(__file__).resolve().parents[1] / "content"
SECTIONS = [
    ("01_problema", "1 · The problem"),
    ("02_modelo", "2 · Network and flows"),
    ("03_planificabilidad", "3 · EDF schedulability"),
    ("04_solapes", "4 · Overlaps Ω"),
    ("05_sp_mo", "5 · SP, MO y ψ"),
    ("06_milp", "6 · Exact optimum (MILP)"),
    ("07_moacs", "7 · MO-ACS"),
    ("08_multigateway", "8 · Multiple gateways"),
    ("09_validacion", "9 · Python–MATLAB validation"),
    ("10_limitaciones", "10 · Limitations"),
    ("11_referencias", "References"),
]


@st.cache_data(show_spinner=False)
def _text(name: str) -> str:
    return (CONTENT / f"{name}.md").read_text(encoding="utf-8")


def _conflict_calculator():
    with st.container(border=True):
        components.panel_title("Calculator: cost of an overlap over the hyperperiod")
        c1, c2, c3, c4 = st.columns(4)
        Ti = c1.select_slider("Period Tᵢ", [16, 32, 64, 128], value=16, key="calc_ti")
        Tj = c2.select_slider("Period Tⱼ", [16, 32, 64, 128], value=32, key="calc_tj")
        d = c3.slider("Shared nodes δᵢⱼ", 0, 6, 1, key="calc_d")
        H = 128
        term = 3 * d * max(math.ceil(H / Ti), math.ceil(H / Tj))
        total = 2 * term  # ordered pairs (i, j) and (j, i)
        c4.metric("Conflict demand at H", f"{total} slots", help="Sum over the ordered pairs (i, j) and (j, i).")
        st.latex(rf"2\cdot 3\,\delta_{{ij}}\,\max\!\left(\lceil {H}/{Ti}\rceil,\lceil {H}/{Tj}\rceil\right)"
                 rf"= 2\cdot 3\cdot {d}\cdot {max(math.ceil(H / Ti), math.ceil(H / Tj))} = {total}")
        pct = total / H * 100
        st.progress(min(total / H, 1.0), text=f"{pct:.0f}% of the hyperperiod H = {H} slots")


def _go(section: str) -> None:
    st.session_state.info_section = section


def render():
    components.page_header("Methodology", "Model, formulas and computation procedures")
    left, right = st.columns([0.24, 0.76], gap="large")
    with left:
        with st.container(border=True):
            sec = st.radio("Contents", [s for s, _ in SECTIONS], format_func=dict(SECTIONS).get,
                           key="info_section", label_visibility="collapsed")
        st.caption("Draft for review by the author. Figures come from the thesis paper and the README files of "
                   "all research stages; references come from its verified bibliography.")
    with right:
        st.markdown(_text(sec))
        if sec == "03_planificabilidad":
            _conflict_calculator()
        idx = [s for s, _ in SECTIONS].index(sec)
        st.write("")
        b1, _, b2 = st.columns([0.3, 0.4, 0.3])
        if idx > 0:
            b1.button(f"Previous: {SECTIONS[idx - 1][1]}", width="stretch", key="info_prev",
                      on_click=_go, args=(SECTIONS[idx - 1][0],))
        if idx < len(SECTIONS) - 1:
            b2.button(f"Next: {SECTIONS[idx + 1][1]}", width="stretch", key="info_next",
                      on_click=_go, args=(SECTIONS[idx + 1][0],))
