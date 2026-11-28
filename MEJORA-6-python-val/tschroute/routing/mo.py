"""Minimal-Overlap (MO) routing, Gutierrez Gaitan et al., NG-RES 2021, Sec. 5.

Port of MATLAB routing/run_minimal_overlap_routing.m (MEJORA-1 onwards) with
penalty_rule = 'node_incident':

1. Phi^0 = hop-count shortest paths.
2. For k = 1..k_max: every pair (i, j) adds delta_ij * psi to the weight of
   every edge incident to a node shared by phi_i and phi_j (gateways
   excluded). Penalties accumulate over pairs and iterations. Phi^k is
   recomputed with Dijkstra on the new weights.
3. Return the Phi^k with minimal Omega (first reached); stop if Omega = 0.

The penalty is accumulated in the same order as MATLAB (pairs i < j, then
``weights = weights + penalty``) so that the floating-point edge weights, and
hence Dijkstra's tie-breaking, are identical.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..graph import Graph
from ..metrics import _gateway_set, total_overlaps


@dataclass
class MOResult:
    paths: list[list[int]]
    omega: int
    k_best: int  # iteration at which the best Omega was first reached (0 = SP)
    k_run: int  # iterations executed
    omega_trace: list[int]  # best-so-far Omega, entry 0 = Omega of SP
    path_pool: list[list[list[int]]] = field(default_factory=list)  # distinct routes per flow


def minimal_overlap_routing(
    graph: Graph,
    initial_paths: list[list[int]],
    sensors,
    gateways,
    psi: float,
    k_max: int = 100,
    destinations=None,
) -> MOResult:
    """Run MO from ``initial_paths``.

    gateways: gateway node(s), excluded from overlaps and penalties.
    destinations: per-flow destination; defaults to the single gateway.
    """
    gw = _gateway_set(gateways)
    if destinations is None:
        (g,) = gw
        destinations = [g] * len(sensors)
    n = len(sensors)
    u_end = graph.edges[:, 0]
    v_end = graph.edges[:, 1]
    weights = np.ones(graph.num_edges)

    phi = [list(p) for p in initial_paths]
    best_paths = phi
    best_omega = total_overlaps(phi, gw)
    k_best = 0
    k_run = 0
    trace = [best_omega] * (k_max + 1)
    pool = [[list(p)] for p in phi]
    if best_omega == 0:
        return MOResult(best_paths, best_omega, k_best, k_run, trace, pool)

    for k in range(1, k_max + 1):
        penalty = np.zeros(graph.num_edges)
        sets = [set(p) - gw for p in phi]
        for i in range(n):
            for j in range(i + 1, n):
                shared = sets[i] & sets[j]
                if not shared:
                    continue
                is_shared = np.zeros(graph.num_nodes, dtype=bool)
                is_shared[list(shared)] = True
                selected = is_shared[u_end] | is_shared[v_end]
                penalty[selected] = penalty[selected] + len(shared) * psi
        weights = weights + penalty
        new_paths = [graph.shortest_path(int(s), int(d), weights) for s, d in zip(sensors, destinations)]
        for i, p in enumerate(new_paths):
            if p not in pool[i]:
                pool[i].append(p)
        omega_k = total_overlaps(new_paths, gw)
        k_run = k
        if omega_k < best_omega:
            best_omega, best_paths, k_best = omega_k, new_paths, k
        for idx in range(k, k_max + 1):
            trace[idx] = best_omega
        phi = new_paths
        if omega_k == 0:
            break
    return MOResult(best_paths, best_omega, k_best, k_run, trace, pool)
