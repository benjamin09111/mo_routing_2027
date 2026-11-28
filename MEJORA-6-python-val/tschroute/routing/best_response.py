"""Exact best response of one flow: hop-constrained Bellman-Ford.

Port of MATLAB routing/best_response_route.m. Finds the route source -> gateway
with at most hop_cap links that minimizes (sum of node_cost over its nodes,
then number of links). With node_cost(v) = number of OTHER flows using v, the
cost is exactly the number of overlaps the route adds to Omega.

Tie-breaking follows MATLAB: ``min(B, [], 1)`` returns the first (lowest-id)
predecessor among equal costs, and the best level h is updated only on a
strict improvement.
"""

from __future__ import annotations

import numpy as np


def best_response_route(adj: np.ndarray, node_cost: np.ndarray, source: int, gateway: int, hop_cap: int):
    """Return (path, cost, hops); path is None if the gateway is unreachable.

    adj: N x N boolean symmetric adjacency matrix.
    """
    N = adj.shape[0]
    cost_v = np.asarray(node_cost, dtype=float).copy()
    cost_v[gateway] = 0.0
    hop_cap = int(min(hop_cap, N - 1))
    dist = np.full(N, np.inf)
    dist[source] = cost_v[source]
    parent = np.zeros((N, hop_cap), dtype=int)
    best_cost = np.inf
    best_h = 0
    for h in range(hop_cap):
        B = np.where(adj, dist[:, None], np.inf)  # B[u, v] = dist[u] if (u, v) is an edge
        prev_arg = np.argmin(B, axis=0)  # first index on ties, like MATLAB min
        prev_min = B[prev_arg, np.arange(N)]
        dist = prev_min + cost_v
        parent[:, h] = prev_arg
        if dist[gateway] < best_cost:
            best_cost = dist[gateway]
            best_h = h + 1
        if best_cost == cost_v[source]:
            break
    if np.isinf(best_cost):
        return None, np.inf, np.inf
    path = [0] * (best_h + 1)
    path[-1] = gateway
    v = gateway
    for h in range(best_h - 1, -1, -1):
        v = int(parent[v, h])
        path[h] = v
    if len(set(path)) < len(path):
        path = _simplify_walk(path)
    return path, float(best_cost), len(path) - 1


def _simplify_walk(walk: list[int]) -> list[int]:
    """Cut every cycle of a walk: when a node repeats, drop the loop in between."""
    p = [walk[0]]
    for v in walk[1:]:
        if v in p:
            p = p[: p.index(v) + 1]
        else:
            p.append(v)
    return p
