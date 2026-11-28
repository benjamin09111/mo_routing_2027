"""Layout building blocks (HTML via st.markdown and styled Streamlit widgets)."""

from __future__ import annotations

from html import escape

import streamlit as st

from . import theme

H = 128
APP_NAME = "TSCH Routing Simulator"


def topbar(pages: list) -> None:
    """Compact top navigation bar (keeps the session: st.page_link, not raw links)."""
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        st.markdown(f'<span class="brand">{APP_NAME}</span>', unsafe_allow_html=True)
        for p in pages:
            st.page_link(p)


def page_header(title: str, subtitle: str = "") -> None:
    sub = f'<span class="sep"></span><span class="sub">{subtitle}</span>' if subtitle else ""
    st.markdown(f'<div class="pagehead"><h1>{title}</h1>{sub}</div>', unsafe_allow_html=True)


def step_tabs(steps: list[str], current: int, on_select, reachable: int | None = None) -> None:
    """Numbered experiment tabs. Steps after `reachable` are disabled (the wizard advances in order)."""
    reachable = len(steps) if reachable is None else reachable
    with st.container(key="steps"):
        cols = st.columns(len(steps))
        for i, (c, s) in enumerate(zip(cols, steps), start=1):
            c.button(f"`{i}` {s}", key=f"step_tab_{i}", width="stretch", disabled=i > reachable,
                     type="primary" if i == current else "secondary", on_click=on_select, args=(i,))


def stats_strip(items: list[tuple[str, str]]) -> None:
    cells = "".join(f'<div class="cell"><div class="v">{escape(v)}</div><div class="l">{escape(lbl)}</div></div>'
                    for lbl, v in items)
    st.markdown(f'<div class="strip" style="grid-template-columns:repeat({len(items)},1fr)">{cells}</div>',
                unsafe_allow_html=True)


def panel_title(text: str) -> None:
    st.markdown(f'<div class="panel-title">{text}</div>', unsafe_allow_html=True)


def note(text: str, kind: str = "note") -> None:
    st.markdown(f'<div class="{kind}">{text}</div>', unsafe_allow_html=True)


def figure_footer(legend: list[tuple[str, str]], experiment: list[tuple[str, str]]) -> None:
    """Legend (symbol class, label) and experiment parameters (name, value) under a figure."""
    lg = "".join(f'<span class="it"><span class="sym {cls}"></span>{escape(lbl)}</span>' for cls, lbl in legend)
    ex = "".join(f'<span class="chip">{escape(k)} = {escape(v)}</span>' for k, v in experiment)
    st.markdown(f'<div class="figfoot"><div class="lg"><b>Legend:</b>{lg}</div>'
                f'<div class="ex"><b>Experiment:</b>{ex}</div></div>', unsafe_allow_html=True)


def results_table(results: dict) -> None:
    """One row per algorithm: Omega, hops, demand split, verdict, time."""
    rows = []
    for name, r in results.items():
        scale = 1.6 * H
        cont = min(r.contention, scale) / scale * 100
        conf = min(r.conflict, scale - min(r.contention, scale)) / scale * 100
        lim = H / scale * 100
        shared = _shared_nodes(r.routes)
        verdict = ('<span class="v-ok">Schedulable</span>' if r.schedulable
                   else '<span class="v-fail">Not schedulable</span>')
        rows.append(
            f'<tr><td><span class="sw" style="background:{theme.ALGO_COLORS[name]}"></span>'
            f'{theme.ALGO_LABELS[name]}</td>'
            f'<td class="num">{shared}</td><td class="num">{r.omega}</td><td class="num">{r.hops}</td><td class="num">{r.avg_hops:.2f}</td>'
            f'<td class="num">{r.contention:.1f}</td><td class="num">{r.conflict:.1f}</td>'
            f'<td class="num">{r.demand:.1f}</td>'
            f'<td><div class="dbar"><span style="left:0;width:{cont:.1f}%;background:{theme.CONTENTION}"></span>'
            f'<span style="left:{cont:.1f}%;width:{conf:.1f}%;background:{theme.CONFLICT}"></span>'
            f'<i style="left:{lim:.1f}%"></i></div></td>'
            f'<td>{verdict}</td><td class="num">{r.time_s:.2f}</td></tr>')
    st.markdown(
        '<table class="res"><thead><tr><th>Algorithm</th><th>Shared nodes</th><th>Overlaps Ω (route pairs)</th><th>Hops</th><th>Hops/route</th>'
        '<th>Contention demand (slots)</th><th>Conflict demand (slots)</th><th>Total demand (slots)</th><th>Demand / H</th>'
        '<th>EDF test</th><th>Time (s)</th></tr></thead><tbody>' + "".join(rows) + "</tbody></table>",
        unsafe_allow_html=True)


def _shared_nodes(routes) -> int:
    """Nodes used by two or more routes (gateways, the route ends, excluded), as marked in the route view."""
    gateways = {rt[-1] for rt in routes if rt}
    count: dict[int, int] = {}
    for rt in routes:
        for v in set(rt):
            if v not in gateways:
                count[v] = count.get(v, 0) + 1
    return sum(1 for c in count.values() if c >= 2)


def metadata_panel(items: list[tuple[str, str]]) -> None:
    cells = "".join(f'<div><span>{escape(k)}</span><code>{escape(v)}</code></div>' for k, v in items)
    st.markdown(f'<div class="meta">{cells}</div>', unsafe_allow_html=True)


ROUTE_LEGEND = [("", "Node"), ("line", "Wireless link (edge)"), ("sq", "Gateway"), ("route", "Flow route"),
                ("fill", "Sensor (source)"), ("red", "Shared node (overlap)")]
TOPO_LEGEND = [("", "Node"), ("line", "Wireless link (edge)")]
