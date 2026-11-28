"""Interactive network figures (Plotly): topology, clusters, flows and routes.

Design choices
* Routes that share an edge are drawn side by side (perpendicular offset), so
  every route remains visible where they overlap.
* Nodes used by two or more routes (overlaps, gateways excluded) are red, and
  their size grows with the number of routes through them.
* Gateways are stars; sensors take the colour of their flow; arrows at the
  middle of each hop show the direction of the traffic (sensor -> gateway).
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import plotly.graph_objects as go

from . import theme


def _base_figure(height: int) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        height=height, showlegend=True, plot_bgcolor=theme.SURFACE, paper_bgcolor=theme.SURFACE,
        hovermode="closest", margin=dict(l=6, r=6, t=6, b=6), dragmode="pan",
        xaxis=dict(visible=False, scaleanchor="y", scaleratio=1, showgrid=False, zeroline=False, showline=False),
        yaxis=dict(visible=False, showgrid=False, zeroline=False, showline=False),
        legend=dict(orientation="v", x=1.0, xanchor="right", y=0.93, yanchor="top", font=dict(size=11),
                    bgcolor="rgba(255,255,255,0.94)", bordercolor=theme.BORDER, borderwidth=1,
                    itemsizing="constant", title=dict(text="Flows", font=dict(size=11, color=theme.MUTED))),
    )
    return fig


def _edge_trace(graph, pos, color=theme.EDGE, width=0.9, name="Enlaces", opacity=1.0):
    xs, ys = [], []
    for u, v in graph.edges:
        xs += [pos[u, 0], pos[v, 0], None]
        ys += [pos[u, 1], pos[v, 1], None]
    return go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=color, width=width), hoverinfo="skip",
                      name=name, opacity=opacity, showlegend=False)


def topology_figure(graph, pos, gateways=(), labels=None, sensors=(), flow_of=None, height=560,
                    show_ids=False) -> go.Figure:
    """Topology with optional clusters (labels), gateways and sensors."""
    fig = _base_figure(height)
    fig.add_trace(_edge_trace(graph, pos))
    deg = graph.degree()
    gw = set(gateways)
    sens = {s: i for i, s in enumerate(sensors)}
    k = int(labels.max()) if labels is not None else 1
    # plain nodes, grouped by cluster when k > 1
    groups = defaultdict(list)
    for v in range(graph.num_nodes):
        if v in gw or v in sens:
            continue
        groups[int(labels[v]) if (labels is not None and k > 1) else 0].append(v)
    for c, nodes in sorted(groups.items()):
        fill = theme.CLUSTER_COLORS[(c - 1) % 5] if c else theme.NODE_FILL
        line = theme.CLUSTER_EDGES[(c - 1) % 5] if c else theme.NODE_LINE
        fig.add_trace(go.Scatter(
            x=pos[nodes, 0], y=pos[nodes, 1], mode="markers+text" if show_ids else "markers",
            text=[str(v) for v in nodes], textposition="middle center", textfont=dict(size=8, color=theme.MUTED),
            marker=dict(size=11, color=fill, line=dict(color=line, width=1.4)),
            hovertext=[f"<b>Node {v}</b><br>degree {deg[v]}" + (f"<br>cluster {c}" if c else "") for v in nodes],
            hoverinfo="text", name=f"Cluster {c}" if c else "Nodes", showlegend=bool(c)))
    if sens:
        nodes = list(sens)
        fig.add_trace(go.Scatter(
            x=pos[nodes, 0], y=pos[nodes, 1], mode="markers",
            marker=dict(size=14, color=[theme.flow_color(sens[v]) for v in nodes],
                        line=dict(color=[theme.CLUSTER_EDGES[(int(labels[v]) - 1) % 5] if k > 1 else "#fff"
                                         for v in nodes], width=3 if k > 1 else 2)),
            hovertext=[f"<b>Sensor of flow F{sens[v] + 1}</b><br>node {v}" +
                       (f"<br>{flow_of[sens[v]]}" if flow_of else "") for v in nodes],
            hoverinfo="text", name="Sensors", showlegend=False))
    if gw:
        nodes = list(gateways)
        fig.add_trace(go.Scatter(
            x=pos[nodes, 0], y=pos[nodes, 1], mode="markers+text", text=[f"G{i + 1}" for i in range(len(nodes))],
            textposition="top center", textfont=dict(size=12, color=theme.PRIMARY, family=theme.FONT),
            marker=dict(symbol="square", size=17, color=theme.GATEWAY, line=dict(color="#FFFFFF", width=1.5)),
            hovertext=[f"<b>Gateway G{i + 1}</b><br>node {v} · degree {deg[v]}" for i, v in enumerate(nodes)],
            hoverinfo="text", name="Gateways", showlegend=False))
    fig.update_layout(legend_title_text="Clusters")
    return fig


def _offsets(routes, visible, span):
    """Perpendicular offset of each (flow, hop) so that routes sharing an edge sit side by side."""
    users = defaultdict(list)
    for i in visible:
        r = routes[i]
        for a, b in zip(r, r[1:]):
            users[(min(a, b), max(a, b))].append(i)
    gap = 0.011 * span
    off = {}
    for e, flows in users.items():
        c = len(flows)
        for idx, i in enumerate(flows):
            off[(i, e)] = (idx - (c - 1) / 2) * gap
    return off


def routes_figure(graph, pos, scen, result, visible=None, height=620, show_arrows=True,
                  show_ids=False, dim_others=False) -> go.Figure:
    """Routes of one algorithm over the topology, with overlaps highlighted."""
    routes = result.routes
    n = len(routes)
    visible = list(range(n)) if visible is None else list(visible)
    gw = set(scen.gateways)
    span = float(np.ptp(pos[:, 0]) + np.ptp(pos[:, 1])) / 2 or 1.0
    fig = _base_figure(height)
    fig.add_trace(_edge_trace(graph, pos, opacity=0.9))
    off = _offsets(routes, visible, span)

    # node usage among visible routes (gateways excluded)
    usage = defaultdict(list)
    for i in visible:
        for v in routes[i]:
            if v not in gw:
                usage[v].append(i)

    for i in visible:
        r = routes[i]
        col = theme.flow_color(i)
        xs, ys, mx, my, ang = [], [], [], [], []
        for a, b in zip(r, r[1:]):
            e = (min(a, b), max(a, b))
            d = pos[b] - pos[a]
            L = float(np.hypot(*d)) or 1.0
            nrm = np.array([-d[1], d[0]]) / L
            o = off.get((i, e), 0.0) * (1 if a < b else -1)
            pa, pb = pos[a] + nrm * o, pos[b] + nrm * o
            xs += [pa[0], pb[0], None]
            ys += [pa[1], pb[1], None]
            mid = pa + (pb - pa) * 0.55
            mx.append(mid[0])
            my.append(mid[1])
            ang.append(float(np.degrees(np.arctan2(d[0], d[1]))))
        h = len(r) - 1
        label = f"F{i + 1}: {r[0]} → {r[-1]} · {h} hop{'s' if h != 1 else ''} · T={scen.periods[i]}"
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=col, width=2.6),
                                 opacity=0.9, name=label, legendgroup=f"f{i}", hoverinfo="text",
                                 hovertext=f"<b>Flow F{i + 1}</b><br>{' → '.join(map(str, r))}"
                                           f"<br>{len(r) - 1} hops · period {scen.periods[i]}"))
        if show_arrows:
            fig.add_trace(go.Scatter(x=mx, y=my, mode="markers", legendgroup=f"f{i}", showlegend=False,
                                     marker=dict(symbol="triangle-up", size=8, angle=ang, color=col,
                                                 line=dict(color="#fff", width=0.8)),
                                     hoverinfo="skip"))

    # plain nodes
    in_use = set(usage) | gw
    plain = [v for v in range(graph.num_nodes) if v not in in_use]
    fig.add_trace(go.Scatter(x=pos[plain, 0], y=pos[plain, 1], mode="markers+text" if show_ids else "markers",
                             text=[str(v) for v in plain], textfont=dict(size=8, color=theme.MUTED),
                             marker=dict(size=8, color=theme.NODE_FILL, line=dict(color="#8A99A8", width=1)),
                             hovertext=[f"Node {v} (no route)" for v in plain], hoverinfo="text",
                             name="Unused nodes", showlegend=False, opacity=0.35 if dim_others else 1.0))
    # relay nodes used by one route
    sensors = {scen.sensors[i]: i for i in visible}
    single = [v for v, f in usage.items() if len(f) == 1 and v not in sensors]
    if single:
        fig.add_trace(go.Scatter(x=pos[single, 0], y=pos[single, 1], mode="markers",
                                 marker=dict(size=10, color="#FFFFFF",
                                             line=dict(color=[theme.flow_color(usage[v][0]) for v in single],
                                                       width=2.5)),
                                 hovertext=[f"<b>Node {v}</b><br>used by F{usage[v][0] + 1}" for v in single],
                                 hoverinfo="text", name="Single-route nodes", showlegend=False))
    # sensors
    snodes = [v for v in sensors if len(usage[v]) == 1]
    if snodes:
        fig.add_trace(go.Scatter(x=pos[snodes, 0], y=pos[snodes, 1], mode="markers",
                                 marker=dict(size=14, color=[theme.flow_color(sensors[v]) for v in snodes],
                                             symbol="circle", line=dict(color="#fff", width=2)),
                                 hovertext=[f"<b>Sensor F{sensors[v] + 1}</b><br>node {v}" for v in snodes],
                                 hoverinfo="text", name="Sensors (source)", showlegend=False))
    # shared nodes = overlaps
    shared = [v for v, f in usage.items() if len(f) >= 2]
    if shared:
        cnt = np.array([len(usage[v]) for v in shared])
        fig.add_trace(go.Scatter(
            x=pos[shared, 0], y=pos[shared, 1], mode="markers+text", text=[str(c) for c in cnt],
            textfont=dict(size=10, color="#fff", family=theme.FONT), textposition="middle center",
            marker=dict(size=14 + 4 * (cnt - 2), color=theme.SHARED, line=dict(color="#fff", width=2)),
            hovertext=[f"<b>Shared node {v}</b><br>{len(usage[v])} routes: "
                       + ", ".join(f"F{i + 1}" for i in usage[v])
                       + f"<br>adds {len(usage[v]) * (len(usage[v]) - 1) // 2} to Ω" for v in shared],
            hoverinfo="text", name="Shared nodes (overlaps)", showlegend=False))
    # gateways
    gws = list(scen.gateways)
    fig.add_trace(go.Scatter(x=pos[gws, 0], y=pos[gws, 1], mode="markers+text",
                             text=[f"G{i + 1}" for i in range(len(gws))], textposition="top center",
                             textfont=dict(size=12, color=theme.PRIMARY, family=theme.FONT),
                             marker=dict(symbol="square", size=18, color=theme.GATEWAY,
                                         line=dict(color="#FFFFFF", width=1.5)),
                             hovertext=[f"<b>Gateway G{i + 1}</b><br>node {v}" for i, v in enumerate(gws)],
                             hoverinfo="text", name="Gateways", showlegend=False))
    return fig
