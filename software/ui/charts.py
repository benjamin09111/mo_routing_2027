"""Analysis charts (Plotly) for one simulator run."""

from __future__ import annotations

from collections import Counter

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import theme

H = 128


def demand_bars(results: dict, height=360) -> go.Figure:
    """Stacked contention + conflict demand per algorithm against the limit H."""
    names = list(results)
    cont = [results[a].contention for a in names]
    conf = [results[a].conflict for a in names]
    fig = go.Figure()
    fig.add_bar(y=names, x=cont, orientation="h", name="Contention (channels)", marker_color=theme.CONTENTION,
                hovertemplate="%{y}: contention %{x:.1f} slots<extra></extra>")
    fig.add_bar(y=names, x=conf, orientation="h", name="Conflicts (shared nodes)", marker_color=theme.CONFLICT,
                hovertemplate="%{y}: conflicts %{x:.1f} slots<extra></extra>")
    totals = [c + f for c, f in zip(cont, conf)]
    for a, t in zip(names, totals):
        ok = t <= H
        fig.add_annotation(x=t, y=a, text=f"  {t:.0f} ({'meets' if ok else 'fails'})", showarrow=False,
                           xanchor="left",
                           font=dict(color=theme.OK if ok else theme.FAIL, size=13))
    fig.add_vline(x=H, line=dict(color=theme.INK, width=2, dash="dash"))
    fig.add_annotation(x=H, y=1.08, yref="paper", text=f"limit H = {H} slots", showarrow=False,
                       font=dict(size=12, color=theme.INK))
    fig.update_layout(barmode="stack", height=height, xaxis_title="Demand over the hyperperiod (slots)",
                      legend=dict(orientation="h", y=-0.25, x=0), margin=dict(t=40),
                      xaxis_range=[0, max(max(totals) * 1.18, H * 1.12)])
    fig.update_yaxes(autorange="reversed")
    return fig


def flow_demand(cont, conf, periods, height=380) -> go.Figure:
    """Contention and conflict demand contributed by each flow at l = H."""
    labels = [f"F{i + 1}<br><sub>T={t}</sub>" for i, t in enumerate(periods)]
    fig = go.Figure()
    fig.add_bar(x=labels, y=cont, name="Contention demand", marker_color=theme.CONTENTION,
                hovertemplate="%{x}: contention %{y:.1f} slots<extra></extra>")
    fig.add_bar(x=labels, y=conf, name="Conflict demand", marker_color=theme.CONFLICT,
                hovertemplate="%{x}: conflicts %{y:.1f} slots<extra></extra>")
    fig.update_layout(barmode="stack", height=height, yaxis_title="Demand contributed at ℓ = H (slots)",
                      legend=dict(orientation="h", y=1.08, x=0), margin=dict(t=40))
    return fig


def conflict_heatmap(result, title="", height=420) -> go.Figure:
    """Pairwise Delta_ij (conflict factor) between flows."""
    d = result.delta
    n = d.shape[0]
    labels = [f"F{i + 1}" for i in range(n)]
    zmax = max(float(d.max()), 1.0)
    fig = go.Figure(go.Heatmap(
        z=d, x=labels, y=labels, colorscale=[[0, "#FFFFFF"], [0.0001, "#F4DCDA"], [1, theme.SHARED]],
        zmin=0, zmax=zmax, colorbar=dict(title="Δᵢⱼ", thickness=12),
        hovertemplate="%{y} × %{x}: Δ = %{z}<extra></extra>", xgap=1, ygap=1))
    if d.max() == 0:
        title = title or "No conflicts: no pair of routes shares a node"
    fig.update_layout(height=height, title=title, yaxis=dict(autorange="reversed", scaleanchor="x"),
                      plot_bgcolor=theme.SURFACE, margin=dict(l=48, r=20, t=40, b=40))
    return fig


def node_load(result, gateways, top=18, height=360) -> go.Figure:
    """Number of routes through each node (gateways excluded); >= 2 means overlap."""
    cnt = Counter(v for r in result.routes for v in r if v not in set(gateways))
    items = sorted(cnt.items(), key=lambda t: (-t[1], t[0]))[:top]
    nodes = [f"n{v}" for v, _ in items]
    vals = [c for _, c in items]
    fig = go.Figure(go.Bar(x=nodes, y=vals, marker_color=[theme.SHARED if c >= 2 else "#B9C3CD" for c in vals],
                           hovertemplate="%{x}: %{y} routes<extra></extra>"))
    fig.add_hline(y=1.5, line=dict(color=theme.MUTED, dash="dot", width=1),
                  annotation_text="≥ 2 routes = overlap", annotation_position="top left")
    title = "" if any(c >= 2 for c in vals) else "No shared node: every node is used by at most one route"
    fig.update_layout(height=height, title=title, yaxis_title="Routes through the node", xaxis_title="Node",
                      yaxis=dict(dtick=1, range=[0, max(max(vals, default=1), 2) + 0.5]), margin=dict(t=40))
    return fig


def convergence(results: dict, height=340) -> go.Figure:
    """Best-so-far Omega of MO (per iteration) and MO-ACS (per colony iteration)."""
    fig = make_subplots(rows=1, cols=2, subplot_titles=("MO: best Ω per iteration", "MO-ACS: best Ω per colony cycle"))
    if "MO" in results and "omega_trace" in results["MO"].extra:
        tr = results["MO"].extra["omega_trace"]
        k_run = results["MO"].extra.get("k_run", len(tr) - 1)
        fig.add_scatter(x=list(range(k_run + 1)), y=tr[: k_run + 1], mode="lines", row=1, col=1,
                        line=dict(color=theme.ALGO_COLORS["MO"], width=2.5, shape="hv"), name="MO")
    if "MO-ACS" in results and "omega_trace" in results["MO-ACS"].extra:
        tr = results["MO-ACS"].extra["omega_trace"]
        fig.add_scatter(x=list(range(len(tr))), y=tr, mode="lines+markers", row=1, col=2,
                        line=dict(color=theme.ALGO_COLORS["MO-ACS"], width=2.5, shape="hv"), name="MO-ACS")
    fig.update_xaxes(title_text="iteration k", row=1, col=1)
    fig.update_xaxes(title_text="colony cycle", row=1, col=2, dtick=1 if len(
        results.get("MO-ACS").extra.get("omega_trace", []) if "MO-ACS" in results else []) <= 12 else None)
    fig.update_yaxes(title_text="Ω", rangemode="tozero")
    fig.update_layout(height=height, showlegend=False, margin=dict(t=50))
    return fig


def metrics_bars(results: dict, height=300) -> go.Figure:
    """Omega, total hops and demand per algorithm, side by side."""
    names = list(results)
    fig = make_subplots(rows=1, cols=3, subplot_titles=("Overlaps Ω", "Total hops", "Demand / H"))
    cols = [theme.ALGO_COLORS[a] for a in names]
    fig.add_bar(x=names, y=[results[a].omega for a in names], marker_color=cols, row=1, col=1,
                text=[results[a].omega for a in names], textposition="outside")
    fig.add_bar(x=names, y=[results[a].hops for a in names], marker_color=cols, row=1, col=2,
                text=[results[a].hops for a in names], textposition="outside")
    ratio = [results[a].demand / H for a in names]
    fig.add_bar(x=names, y=ratio, marker_color=cols, row=1, col=3, text=[f"{r:.2f}" for r in ratio],
                textposition="outside")
    fig.add_hline(y=1, line=dict(color=theme.INK, dash="dash", width=1.5), row=1, col=3)
    fig.update_layout(height=height, showlegend=False, margin=dict(t=46))
    fig.update_yaxes(rangemode="tozero")
    for c in (1, 2, 3):
        fig.update_yaxes(range=[0, None], row=1, col=c)
    return fig
