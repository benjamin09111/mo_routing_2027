"""Charts of the comparison module (precomputed results)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import theme

DASH = {"SP": "solid", "MO": "solid", "MO-ACS": "solid", "MILP": "dash"}


def _rgba(hex_color: str, alpha: float) -> str:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def metric_vs_n(agg: pd.DataFrame, facet: str, facet_label, algorithms: list[str], y_title: str,
                height: int = 400, y_range=None) -> go.Figure:
    """One panel per facet value; mean with 95% CI band for every algorithm."""
    facets = sorted(agg[facet].unique())
    fig = make_subplots(rows=1, cols=len(facets), shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=[facet_label(f) for f in facets])
    for c, f in enumerate(facets, start=1):
        for a in algorithms:
            g = agg[(agg[facet] == f) & (agg.algorithm == a)].sort_values("n")
            if g.empty:
                continue
            col = theme.ALGO_COLORS[a]
            fig.add_scatter(x=list(g.n) + list(g.n[::-1]), y=list(g.hi) + list(g.lo[::-1]), fill="toself", mode="lines",
                            fillcolor=_rgba(col, 0.13), line=dict(width=0), hoverinfo="skip",
                            showlegend=False, legendgroup=a, row=1, col=c)
            fig.add_scatter(x=g.n, y=g["mean"], mode="lines+markers", name=a, legendgroup=a,
                            showlegend=(c == 1), line=dict(color=col, width=2.6, dash=DASH.get(a, "solid")),
                            marker=dict(size=6, symbol="diamond" if a == "MILP" else "circle"),
                            customdata=g[["lo", "hi", "count"]],
                            hovertemplate=f"<b>{a}</b> · n=%{{x}}<br>mean %{{y:.3f}}"
                                          "<br>95% CI [%{customdata[0]:.3f}, %{customdata[1]:.3f}]"
                                          "<br>%{customdata[2]} networks<extra></extra>",
                            row=1, col=c)
        fig.update_xaxes(title_text="Number of flows n", row=1, col=c)
    fig.update_yaxes(title_text=y_title, row=1, col=1)
    if y_range:
        fig.update_yaxes(range=y_range)
    fig.update_layout(height=height, legend=dict(orientation="h", y=1.2, x=1, xanchor="right"), margin=dict(t=80),
                      hovermode="closest")
    return fig


def paired_diff(diff: pd.DataFrame, facet: str, facet_label, a: str, b: str, y_title: str,
                height: int = 360) -> go.Figure:
    facets = sorted(diff[facet].unique())
    fig = make_subplots(rows=1, cols=len(facets), shared_yaxes=True, horizontal_spacing=0.04,
                        subplot_titles=[facet_label(f) for f in facets])
    for c, f in enumerate(facets, start=1):
        g = diff[diff[facet] == f].sort_values("n")
        colors = [(theme.ALGO_COLORS[a] if m > 0 else theme.ALGO_COLORS[b]) if s else "#CBD5E1"
                  for m, s in zip(g["mean"], g.significant)]
        fig.add_bar(x=g.n, y=g["mean"], marker_color=colors, showlegend=False,
                    error_y=dict(type="data", symmetric=False, array=g.hi - g["mean"],
                                 arrayminus=g["mean"] - g.lo, color=theme.INK, thickness=1.2, width=3),
                    customdata=g[["lo", "hi"]],
                    hovertemplate="n=%{x}: %{y:+.3f}<br>95% CI [%{customdata[0]:+.3f}, %{customdata[1]:+.3f}]"
                                  "<extra></extra>", row=1, col=c)
        fig.add_hline(y=0, line=dict(color=theme.INK, width=1), row=1, col=c)
        fig.update_xaxes(title_text="Number of flows n", row=1, col=c)
    fig.update_yaxes(title_text=f"{y_title}: {a} − {b}", row=1, col=1)
    fig.update_layout(height=height, margin=dict(t=50))
    return fig
