"""TSCH slotframe view: (slot, channel offset) grid of one constructed EDF schedule."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import theme


def _discrete_colorscale(n: int):
    """Step colorscale so that z = i is drawn with the colour of flow i."""
    if n == 1:
        c = theme.flow_color(0)
        return [[0, c], [1, c]]
    scale = []
    for i in range(n):
        c = theme.flow_color(i)
        scale += [[i / n, c], [(i + 1) / n, c]]
    return scale


def slotframe_figure(schedule, n_flows: int, window: tuple[int, int], height: int | None = None) -> go.Figure:
    """Grid with slots on x and channel offsets on y; each occupied cell shows its flow and link."""
    H, m = schedule.H, schedule.m
    z = np.full((m, H), np.nan)
    text = np.full((m, H), "", dtype=object)
    hover = np.full((m, H), "", dtype=object)
    for c in schedule.cells:
        z[c.channel, c.slot] = c.flow
        tag = "R" if c.attempt > 1 else ""
        width = window[1] - window[0] + 1
        if width <= 16:
            text[c.channel, c.slot] = f"F{c.flow + 1}-h{c.hop}{tag}<br>{c.sender}→{c.receiver}"
        elif width <= 32:
            text[c.channel, c.slot] = f"F{c.flow + 1}-h{c.hop}{tag}"
        kind = "retransmission (reserved)" if c.attempt > 1 else "transmission"
        hover[c.channel, c.slot] = (f"<b>Slot {c.slot}, channel offset {c.channel}</b><br>Flow F{c.flow + 1}, job "
                                    f"{c.job + 1}<br>Link {c.sender} → {c.receiver} (hop {c.hop})<br>{kind}<br>"
                                    f"Absolute deadline: slot {c.deadline}")
    for ch in range(m):
        for t in range(H):
            if not hover[ch, t]:
                hover[ch, t] = f"Slot {t}, channel offset {ch}: idle"
    fig = go.Figure(go.Heatmap(
        z=z, x=list(range(H)), y=list(range(m)), text=text, texttemplate="%{text}",
        textfont=dict(size=10, family=theme.MONO, color="#FFFFFF"), hovertext=hover, hoverinfo="text",
        colorscale=_discrete_colorscale(n_flows), zmin=-0.5, zmax=n_flows - 0.5, showscale=False,
        xgap=1, ygap=1))
    # deadline boundaries of the hyperperiod sub-frames (multiples of the shortest period)
    fig.update_layout(
        height=height or max(220, 46 * m + 110), plot_bgcolor="#EEF2F5", margin=dict(l=70, r=16, t=16, b=46),
        xaxis=dict(title="Time slot (ASN mod H)", range=[window[0] - 0.5, window[1] + 0.5], dtick=1 if
                   window[1] - window[0] <= 40 else 8, showgrid=False, zeroline=False),
        yaxis=dict(title="Channel offset", dtick=1, autorange="reversed", showgrid=False, zeroline=False),
    )
    for b in range(16, H, 16):
        if window[0] <= b <= window[1] + 1:
            fig.add_vline(x=b - 0.5, line=dict(color=theme.MUTED, width=1, dash="dot"))
    return fig


def flow_table(schedule, routes) -> pd.DataFrame:
    rows = []
    for s in schedule.flows:
        rows.append({
            "Flow": f"F{s.flow + 1}", "Period T = D": s.period, "Hops": s.hops, "Cells per job": s.cells_per_job,
            "Jobs in H": s.jobs, "Delivered": s.delivered, "Deadline misses": s.misses,
            "Worst response (slots)": s.worst_response if s.worst_response is not None else "—",
            "Slack (slots)": (s.period - s.worst_response) if s.worst_response is not None else "—",
            "Route": " → ".join(map(str, routes[s.flow])),
        })
    return pd.DataFrame(rows)


def cells_csv(schedule) -> bytes:
    df = pd.DataFrame([c.__dict__ for c in schedule.cells])
    df["flow"] = df["flow"] + 1
    df["job"] = df["job"] + 1
    return df.to_csv(index=False).encode("utf-8")
