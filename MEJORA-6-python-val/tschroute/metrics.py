"""Route metrics: node overlaps (Omega), overlap matrix and hops.

Gateways are excluded from overlaps, as in MATLAB compute_total_overlaps.
``gateways`` may be a single node or an iterable of nodes (multi-gateway).
"""

from __future__ import annotations

from collections.abc import Iterable

import numpy as np


def _gateway_set(gateways) -> set[int]:
    if isinstance(gateways, Iterable) and not isinstance(gateways, (str, bytes)):
        return {int(g) for g in gateways}
    return {int(gateways)}


def node_sets(paths, gateways) -> list[set[int]]:
    gw = _gateway_set(gateways)
    return [set(p) - gw for p in paths]


def overlap_matrix(paths, gateways) -> np.ndarray:
    """delta_ij = number of nodes shared by routes i and j (gateways excluded)."""
    sets = node_sets(paths, gateways)
    n = len(sets)
    delta = np.zeros((n, n), dtype=int)
    for i in range(n):
        for j in range(i + 1, n):
            delta[i, j] = delta[j, i] = len(sets[i] & sets[j])
    return delta


def total_overlaps(paths, gateways) -> int:
    """Omega = sum_{i<j} delta_ij."""
    sets = node_sets(paths, gateways)
    return sum(len(sets[i] & sets[j]) for i in range(len(sets)) for j in range(i + 1, len(sets)))


def total_hops(paths) -> int:
    return sum(len(p) - 1 for p in paths)


def conflict_matrix(paths, gateways, mode: str) -> np.ndarray:
    """Pairwise transmission-conflict factor Delta_ij (port of compute_conflict_matrix.m).

    mode:
      'worst3'   Delta = 3 * delta_ij (MEJORA-1..3, Saifullah et al.)
      'overlap1' Delta = delta_ij
      'precise'  Delta = sum over maximal shared segments q of min(Len_q, 3)
                 (ESL 2023 Eq. 4, after Xia et al. 2016); Len_q in nodes. A
                 shared segment is a maximal run of consecutive nodes of route
                 i that are all in route j and also consecutive in route j.
    """
    gw = _gateway_set(gateways)
    n = len(paths)
    delta = np.zeros((n, n))
    for i in range(n):
        pi = paths[i]
        for j in range(i + 1, n):
            pj = paths[j]
            pos_j = {v: t for t, v in enumerate(pj)}
            shared = [v in pos_j and v not in gw for v in pi]
            d = sum(shared)
            if d == 0:
                continue
            if mode == "worst3":
                v = 3 * d
            elif mode == "overlap1":
                v = d
            elif mode == "precise":
                v = 0
                run = 0
                for t, node in enumerate(pi):
                    if shared[t]:
                        if run > 0 and shared[t - 1] and abs(pos_j[node] - pos_j[pi[t - 1]]) == 1:
                            run += 1
                        else:
                            v += min(run, 3)
                            run = 1
                    else:
                        v += min(run, 3)
                        run = 0
                v += min(run, 3)
            else:
                raise ValueError(f"unknown delta mode: {mode}")
            delta[i, j] = delta[j, i] = v
    return delta


def average_hops(paths) -> float:
    """Mean number of links per route (compute_average_hops.m, unit 'links')."""
    return float(np.mean([len(p) - 1 for p in paths]))
