"""Exact minimum of the total node overlaps Omega (MILP), MEJORA-2.5.

Port of MEJORA-2.5-mo-milp/MO_MILP/milp/solve_milp.py (function ``solve``)
without changes to the formulation; only 0-based ids and a Graph input.

Model (flows i, directed arcs a of G):
  x[i,a] binary; flow conservation from sensor s_i to its destination g_i;
  in-degree <= 1 at every intermediate node; no arc enters s_i nor leaves g_i;
  sum_a x[i,a] <= cap_i (hop budget, optional).
  u_v = number of routes through node v (gateways excluded);
  Omega = sum_v u_v (u_v - 1) / 2 is convex over the integers and is modelled
  exactly with tangent cuts  w_v >= k u_v - k (k + 1) / 2,  k = 1..n-1.
Objective (lexicographic): Omega + eps * hops, eps = 1 / (1 + n * |arcs|),
so hops never trade against a single overlap.
Solver: HiGHS through scipy.optimize.milp.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import scipy.sparse as sp
from scipy.optimize import Bounds, LinearConstraint, milp

from ..graph import Graph
from ..metrics import _gateway_set


@dataclass
class MILPResult:
    paths: list[list[int]] | None
    status: int  # 0 = optimal (scipy.optimize.milp)
    time_s: float
    dual_bound: float
    objective: float


def min_overlap_milp(graph: Graph, sensors, gateways, hop_caps=None, destinations=None,
                     time_limit: float = 300.0) -> MILPResult:
    """Routes of minimum Omega (ties broken by total hops).

    hop_caps: per-flow maximum number of links (None = no cap).
    destinations: per-flow destination; defaults to the single gateway.
    """
    gw = _gateway_set(gateways)
    sensors = [int(s) for s in sensors]
    n = len(sensors)
    if destinations is None:
        (g,) = gw
        destinations = [g] * n
    N = graph.num_nodes
    arcs = np.vstack([graph.edges, graph.edges[:, ::-1]])
    A = arcs.shape[0]
    nx_ = n * A
    nodes = [v for v in range(N) if v not in gw]
    vidx = {v: k for k, v in enumerate(nodes)}
    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0

    def add(entries, lb, ub):
        nonlocal r
        for c, v in entries:
            rows.append(r)
            cols.append(c)
            vals.append(v)
        lo.append(lb)
        hi.append(ub)
        r += 1

    ub_x = np.ones(nx_)
    out_by_node = [[] for _ in range(N)]
    in_by_node = [[] for _ in range(N)]
    for a in range(A):
        out_by_node[arcs[a, 0]].append(a)
        in_by_node[arcs[a, 1]].append(a)
    for i in range(n):
        s, g = sensors[i], int(destinations[i])
        base = i * A
        for a in range(A):
            if arcs[a, 1] == s or arcs[a, 0] == g:
                ub_x[base + a] = 0
        for v in range(N):
            rhs = 1 if v == s else (-1 if v == g else 0)
            add([(base + a, 1.0) for a in out_by_node[v]] + [(base + a, -1.0) for a in in_by_node[v]], rhs, rhs)
            if v != s and v != g:
                add([(base + a, 1.0) for a in in_by_node[v]], -np.inf, 1)
        if hop_caps is not None:
            add([(base + a, 1.0) for a in range(A)], -np.inf, float(hop_caps[i]))
    const = np.zeros(N)
    for s in sensors:
        const[s] += 1  # the sensor itself is on its route but has no incoming arc
    for v in nodes:
        wcol = nx_ + vidx[v]
        ins = [i * A + a for i in range(n) for a in in_by_node[v]]
        for k in range(1, n):
            add([(wcol, 1.0)] + [(c, -float(k)) for c in ins], k * const[v] - k * (k + 1) / 2, np.inf)

    nvar = nx_ + len(nodes)
    Amat = sp.csr_matrix((vals, (rows, cols)), shape=(r, nvar))
    eps = 1.0 / (1.0 + nx_)
    cost = np.concatenate([np.full(nx_, eps), np.ones(len(nodes))])
    integrality = np.concatenate([np.ones(nx_), np.zeros(len(nodes))])
    bounds = Bounds(np.zeros(nvar), np.concatenate([ub_x, np.full(len(nodes), np.inf)]))
    t0 = time.perf_counter()
    res = milp(cost, constraints=LinearConstraint(Amat, lo, hi), integrality=integrality,
               bounds=bounds, options={"time_limit": time_limit, "disp": False})
    elapsed = time.perf_counter() - t0
    bound = getattr(res, "mip_dual_bound", None)
    bound = float(bound) if bound is not None else float("nan")
    if res.x is None:
        return MILPResult(None, res.status, elapsed, bound, float("nan"))
    x = np.round(res.x[:nx_]).astype(int)
    paths = []
    for i in range(n):
        succ = {int(arcs[a, 0]): int(arcs[a, 1]) for a in range(A) if x[i * A + a] == 1}
        p = [sensors[i]]
        while p[-1] != int(destinations[i]):
            p.append(succ[p[-1]])
            if len(p) > N + 1:
                raise RuntimeError("route extraction failed")
        paths.append(p)
    return MILPResult(paths, res.status, elapsed, bound, float(res.fun))
