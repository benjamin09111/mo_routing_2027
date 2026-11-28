"""TSCH Routing Simulator: entry point.

Run (from software/):  .venv\\Scripts\\streamlit run app.py
"""

from __future__ import annotations

import streamlit as st

from ui import components, theme
from views import comparison, home, information, simulator

st.set_page_config(page_title="TSCH Routing Simulator", layout="wide", initial_sidebar_state="collapsed")

pages = [
    st.Page(home.render, title="Overview", default=True),
    st.Page(simulator.render, title="Simulator", url_path="simulator"),
    st.Page(comparison.render, title="Comparison", url_path="comparison"),
    st.Page(information.render, title="Methodology", url_path="methodology"),
]
current = st.navigation(pages, position="hidden")
theme.apply()
components.topbar(pages)
current.run()
