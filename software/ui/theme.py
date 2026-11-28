"""Design tokens and global styles (single source of truth for the visual layer).

Direction: scientific research workbench (Gephi, OMNeT++, Cytoscape Web).
Neutral palette, one academic accent, no gradients, no decorative shadows,
small radii, IBM Plex Sans / IBM Plex Mono. Colour is used only to encode
information (flows, overlaps, algorithms, verdicts).
"""

from __future__ import annotations

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# --------------------------------------------------------------------------- tokens
PRIMARY = "#173B57"  # academic blue (accent, active states, gateways)
PRIMARY_SOFT = "#E8EEF3"
BG = "#F5F7F9"  # page background
SURFACE = "#FFFFFF"  # panels
BORDER = "#D5DDE5"
GRID = "#EBEFF3"
INK = "#1B2733"  # primary text
MUTED = "#5B6B7A"  # secondary text
FONT = "IBM Plex Sans, Segoe UI, system-ui, sans-serif"
MONO = "IBM Plex Mono, Consolas, monospace"
RADIUS = "3px"

OK = "#2E7D4F"
FAIL = "#B03A2E"
SHARED = "#C0392B"  # nodes shared by several routes (overlaps)
GATEWAY = PRIMARY
NODE_FILL = "#FFFFFF"
NODE_LINE = "#3C4F61"
EDGE = "#B9C3CD"
CONTENTION = "#8FB3CF"
CONFLICT = "#C9605A"

ALGO_COLORS = {"SP": "#7D8893", "MO": "#2F6E9E", "MO-ACS": "#C8641E", "MILP": "#1B2733"}
ALGO_LABELS = {"SP": "SP (shortest path)", "MO": "MO (minimal overlap)", "MO-ACS": "MO-ACS (ant colony system)"}

# Flow colours: colour-blind-safe qualitative set (Okabe-Ito, Tol), red excluded (reserved for overlaps).
FLOW_COLORS = [
    "#0072B2", "#E69F00", "#009E73", "#56B4E9", "#CC79A7", "#B8A100", "#332288", "#117733",
    "#882255", "#44AA99", "#AA4499", "#88CCEE", "#999933", "#6699CC", "#AA7744", "#4B5563",
    "#1D4ED8", "#047857", "#B45309", "#6D28D9", "#0E7490", "#65A30D", "#9D174D", "#57534E",
]
CLUSTER_COLORS = ["#C9DCEB", "#F2D3DC", "#CFE8D6", "#F3E3BE", "#DDD5EE"]
CLUSTER_EDGES = ["#2F6E9E", "#9D3A57", "#2E7D4F", "#A67318", "#5B4A8F"]


def flow_color(i: int) -> str:
    return FLOW_COLORS[i % len(FLOW_COLORS)]


# --------------------------------------------------------------------------- plotly
def _template() -> go.layout.Template:
    t = go.layout.Template()
    axis = dict(gridcolor=GRID, zerolinecolor=BORDER, linecolor=BORDER, ticks="outside", tickcolor=BORDER,
                title_font=dict(size=12, color=MUTED), tickfont=dict(size=11, color=MUTED), showline=True,
                mirror=False)
    t.layout = go.Layout(
        font=dict(family=FONT, size=12, color=INK),
        paper_bgcolor=SURFACE, plot_bgcolor=SURFACE,
        colorway=[ALGO_COLORS["SP"], ALGO_COLORS["MO"], ALGO_COLORS["MO-ACS"], ALGO_COLORS["MILP"]],
        margin=dict(l=56, r=16, t=40, b=48),
        title=dict(font=dict(size=13, color=INK), x=0, xanchor="left"),
        xaxis=axis, yaxis=axis,
        legend=dict(bgcolor="rgba(255,255,255,0.92)", bordercolor=BORDER, borderwidth=1, font=dict(size=11)),
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=BORDER, font=dict(family=FONT, color=INK, size=12)),
    )
    return t


pio.templates["workbench"] = _template()
pio.templates.default = "simple_white+workbench"

# Plotly toolbar: zoom, fit and vector export (SVG) of every figure, on real data.
PLOT_CONFIG = {
    "displaylogo": False,
    "scrollZoom": True,
    "displayModeBar": True,
    "modeBarButtons": [["zoomIn2d", "zoomOut2d", "autoScale2d", "pan2d", "toImage"]],
    "toImageButtonOptions": {"format": "svg", "filename": "tsch_figure", "scale": 1},
}


def plot_config(filename: str) -> dict:
    cfg = dict(PLOT_CONFIG)
    cfg["toImageButtonOptions"] = {"format": "svg", "filename": filename, "scale": 1}
    return cfg


# --------------------------------------------------------------------------- CSS
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');
:root {{ --primary:{PRIMARY}; --bg:{BG}; --surface:{SURFACE}; --border:{BORDER}; --ink:{INK}; --muted:{MUTED}; }}
html, body, .stApp, [class*="css"], .stMarkdown, button, input, textarea, select, label {{
  font-family: {FONT} !important;
}}
code, .mono {{ font-family: {MONO} !important; }}
.stApp {{ background: {BG}; }}
header[data-testid="stHeader"] {{ display: none; }}
.block-container, [data-testid="stMainBlockContainer"] {{ padding-top: 0 !important; padding-bottom: 2.5rem;
  max-width: 1480px; }}
[data-testid="stAppViewContainer"] > section, [data-testid="stMain"] {{ padding-top: 0 !important; }}
h1, h2, h3, h4, h5 {{ color: {INK}; letter-spacing: -0.005em; font-weight: 600; }}
* {{ box-shadow: none !important; }}

/* top bar (full-bleed) */
html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMain"] {{ overflow-x: hidden !important; }}
.st-key-topbar {{ background: {PRIMARY}; width: 100vw !important; max-width: 100vw !important;
  position: relative; left: 50%; transform: translateX(-50%); margin-bottom: 18px;
  padding: 0 max(24px, calc((100vw - 1480px) / 2 + 5rem)) !important; min-height: 54px;
  flex-direction: row !important; flex-wrap: nowrap !important; align-items: center !important;
  gap: 6px !important; border-bottom: 1px solid #0F2A3F; }}
.st-key-topbar > div {{ width: auto !important; flex: 0 0 auto !important; }}
.st-key-topbar .brand {{ color: #FFFFFF; font-weight: 600; font-size: 1.12rem; margin-right: 30px;
  border-left: 3px solid #FFFFFF; padding-left: 10px; white-space: nowrap; display:inline-block; }}
.st-key-topbar .stMarkdown p {{ margin: 0; }}
.st-key-topbar a[data-testid="stPageLink-NavLink"] {{ background: transparent; border-radius: {RADIUS};
  padding: 6px 14px; white-space: nowrap; }}
.st-key-topbar a[data-testid="stPageLink-NavLink"] p, .st-key-topbar a[data-testid="stPageLink-NavLink"] span {{
  color: #D6E1EA !important; font-size: .95rem; white-space: nowrap; }}
.st-key-topbar a[data-testid="stPageLink-NavLink"]:hover {{ background: rgba(255,255,255,.08); }}
.st-key-topbar a[data-testid="stPageLink-NavLink"][aria-current="page"] {{ background: #2D5878; }}
.st-key-topbar a[data-testid="stPageLink-NavLink"][aria-current="page"] p,
.st-key-topbar a[data-testid="stPageLink-NavLink"][aria-current="page"] span {{ color: #FFFFFF !important;
  font-weight: 600; }}

/* page header */
[data-testid="stMain"] [data-testid="stVerticalBlock"] {{ gap: .55rem; }}
.pagehead {{ display:flex; align-items:baseline; gap:14px; margin: 0 0 6px 0; flex-wrap: wrap; }}
.pagehead h1 {{ font-size: 1.5rem; margin: 0; font-weight: 600; }}
.pagehead .sep {{ width:1px; height: 26px; background: {MUTED}; align-self: center; }}
.pagehead .sub {{ font-size: 1rem; color: {MUTED}; }}

/* panels */
div[data-testid="stVerticalBlockBorderWrapper"] {{ background: {SURFACE}; border-radius: {RADIUS} !important;
  border-color: {BORDER} !important; }}
.panel-title {{ font-size: 1.05rem; font-weight: 600; color: {INK}; margin: 0 0 6px 0; }}

/* step tabs */
.st-key-steps button {{ border-radius: {RADIUS} !important; border: 1px solid {BORDER} !important;
  background: {SURFACE} !important; min-height: 38px; padding: 0 12px !important; }}
.st-key-steps button > div {{ width: 100%; justify-content: flex-start !important; }}
.st-key-steps button p {{ font-size: 1.02rem !important; color: {INK}; text-align: left; }}
.st-key-steps button code {{ font-family: {MONO} !important; background: {PRIMARY_SOFT}; color: {INK};
  padding: 2px 8px; border-radius: 2px; margin-right: 10px; font-size: .9rem; }}
.st-key-steps button[kind="primary"] {{ border: 2px solid {PRIMARY} !important; }}
.st-key-steps button[kind="primary"] p {{ color: {PRIMARY} !important; font-weight: 600; }}
.st-key-steps button[kind="primary"] code {{ background: {PRIMARY}; color: #FFFFFF; }}
[class*="st-key-next_"] button p {{ white-space: nowrap; }}
.st-key-steps button:disabled {{ cursor: default !important; background: #EEF1F4 !important; border-color: {BORDER} !important; opacity: 1 !important; }}
.st-key-steps button:disabled p {{ color: #A3AEB8 !important; }}
.st-key-steps button:disabled code {{ background: #DDE3E9; color: #A3AEB8; }}

/* stats strip */
.strip {{ display:grid; background:{SURFACE}; border:1px solid {BORDER}; border-radius:{RADIUS};
  padding: 6px 0; margin-bottom: 6px; }}
.strip .cell {{ padding: 2px 22px; border-right: 1px solid {BORDER}; }}
.strip .cell:last-child {{ border-right: none; }}
.strip .v {{ font-size: 1.45rem; font-weight: 600; color: {INK}; line-height: 1.2; }}
.strip .l {{ font-size: .86rem; color: {MUTED}; }}

/* legend / metadata footer of figures */
.figfoot {{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;
  border-top: 1px solid {BORDER}; padding: 10px 4px 2px 4px; font-size: .86rem; color: {INK}; }}
.figfoot .lg {{ display:flex; gap:16px; flex-wrap:wrap; align-items:center; }}
.figfoot .lg b, .figfoot .ex b {{ font-weight: 600; margin-right: 4px; }}
.figfoot .it {{ display:flex; align-items:center; gap:6px; }}
.sym {{ display:inline-block; width:12px; height:12px; border:1.5px solid {NODE_LINE}; border-radius:50%; background:#fff; }}
.sym.sq {{ border-radius:1px; background:{GATEWAY}; border-color:{GATEWAY}; }}
.sym.red {{ background:{SHARED}; border-color:{SHARED}; }}
.sym.fill {{ background:{FLOW_COLORS[0]}; border-color:#fff; outline:1px solid {BORDER}; }}
.sym.line {{ width:22px; height:0; border:none; border-top:1.5px solid {EDGE}; border-radius:0; }}
.sym.route {{ width:22px; height:0; border:none; border-top:3px solid {FLOW_COLORS[0]}; border-radius:0; }}
.chip {{ font-family:{MONO}; font-size:.82rem; background:{BG}; border:1px solid {BORDER}; padding:2px 8px;
  border-radius:{RADIUS}; margin-left:6px; white-space:nowrap; }}

/* notes */
.note {{ background:{PRIMARY_SOFT}; border-left:3px solid {PRIMARY}; padding:6px 12px; font-size:.86rem; border-radius:{RADIUS};
  color:{INK}; font-size:.9rem; }}
.note b {{ font-weight:600; }}
.warn {{ background:#FBF4E6; border-left:3px solid #A67318; padding:10px 14px; border-radius:{RADIUS};
  color:#4A3A12; font-size:.9rem; }}

/* result table (execution) */
table.res {{ width:100%; border-collapse:collapse; background:{SURFACE}; border:1px solid {BORDER};
  font-size:.92rem; }}
table.res th {{ text-align:left; font-weight:600; color:{MUTED}; font-size:.8rem; padding:8px 12px;
  border-bottom:1px solid {BORDER}; background:{BG}; }}
table.res td {{ padding:9px 12px; border-bottom:1px solid {GRID}; }}
table.res td.num {{ font-family:{MONO}; text-align:right; }}
table.res .sw {{ display:inline-block; width:10px; height:10px; margin-right:8px; vertical-align:middle; }}
.v-ok {{ color:{OK}; font-weight:600; }}
.v-fail {{ color:{FAIL}; font-weight:600; }}
.dbar {{ position:relative; height:8px; background:{GRID}; min-width:140px; }}
.dbar span {{ position:absolute; top:0; bottom:0; }}
.dbar i {{ position:absolute; top:-3px; bottom:-3px; width:1.5px; background:{INK}; }}

/* metadata panel */
.meta {{ display:grid; grid-template-columns: repeat(3, 1fr); gap:6px 28px;
  font-size:.86rem; }}
.meta div {{ border-bottom:1px dotted {BORDER}; padding:4px 0; display:flex; justify-content:space-between; gap:12px; }}
.meta span {{ color:{MUTED}; }}
.meta code {{ font-size:.82rem; color:{INK}; background:none; padding:0; }}

/* long-form text (methodology) */
.stMarkdown h2 {{ font-size: 1.5rem; margin-top: .2rem; }}
.stMarkdown h3 {{ font-size: 1.15rem; }}
.stMarkdown blockquote {{ border-left: 3px solid {BORDER}; color: {MUTED}; }}

/* widgets */
.stButton button, .stDownloadButton button {{ border-radius:{RADIUS} !important; }}
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div {{ border-radius:{RADIUS} !important; }}
button[data-baseweb="tab"] p {{ font-size:.93rem; }}
div[data-testid="stMetric"] {{ background:{SURFACE}; border:1px solid {BORDER}; border-radius:{RADIUS};
  padding:8px 12px; }}
</style>
"""


def apply() -> None:
    # A style-only st.html block goes to the event container and takes no layout space.
    st.html(CSS)
