"""
MEJORA-2.5-mo-milp, step 2: exact minimum of the total node overlaps Omega (MILP)
for every exported instance, and EDF schedulability of the optimal routes.

Two optima per instance:
  budget : routes limited to the same hop cap as MO-ACS (SP + 2, never below MO)
  free   : no hop cap (absolute minimum of Omega)
Objective (lexicographic): minimize Omega, then total hops (Omega + eps * hops,
eps = 1 / (1 + max total hops), so hops never trade against one overlap).

MILP model (flows i, directed arcs a of G):
  x[i,a] binary; flow conservation from sensor s_i to gateway g; in-degree <= 1;
  no arc enters s_i nor leaves g; sum_a x[i,a] <= cap_i (budget only).
  u_v = number of routes using node v (v != g); Omega = sum_v u_v (u_v - 1) / 2,
  convex in integers, represented exactly by tangent cuts
  w_v >= k u_v - k (k + 1) / 2 for k = 1..n-1.
Solver: HiGHS (scipy.optimize.milp).

The schedulability test (single window l = H, contention DBF/m + conflicts with
Delta_ij = 3 * shared nodes over ordered pairs) is re-implemented here and checked
against the MATLAB values of SP and MO on every instance.

Usage (from MEJORA-2.5-mo-milp):
    python MO_MILP/milp/solve_milp.py MO_MILP/instances_milp_final.mat [time_limit_s] [budget,free]
Writes <input>_milp.csv (one row per instance and per optimum).
"""

import csv
import math
import os
import sys
import time

import numpy as np
import scipy.io as sio
import scipy.sparse as sp
from scipy.optimize import Bounds, LinearConstraint, milp


# ---------------------------------------------------------------------------
# Schedulability test (same as MEJORA-1 metrics/compute_schedulability_status.m)
# ---------------------------------------------------------------------------
def demand(paths, gateway, periods, w, m, H, delay):
    n = len(paths)
    C = [(len(p) - 1) * w for p in paths]
    cont = sum(max(0, math.floor((H - T) / T) + 1) * c for c, T in zip(C, periods)) / m
    sets = [set(p) - {gateway} for p in paths]
    conf = 0.0
    for i in range(n):
        for j in range(n):
            if i != j:
                d = len(sets[i] & sets[j])
                if d:
                    conf += delay * d * max(math.ceil(H / periods[i]), math.ceil(H / periods[j]))
    return cont + conf


def omega(paths, gateway):
    sets = [set(p) - {gateway} for p in paths]
    return sum(len(sets[i] & sets[j]) for i in range(len(sets)) for j in range(i + 1, len(sets)))


# ---------------------------------------------------------------------------
# MILP
# ---------------------------------------------------------------------------
def solve(edges, gateway, sensors, caps, time_limit):
    """Returns (paths as 1-based node lists, status, solve time). caps: None = free."""
    edges = np.asarray(edges, dtype=int).reshape(-1, 2) - 1
    g = int(gateway) - 1
    sensors = np.atleast_1d(np.asarray(sensors, dtype=int)) - 1
    n = sensors.size
    N = int(max(edges.max(), g) + 1)
    arcs = np.vstack([edges, edges[:, ::-1]])
    A = arcs.shape[0]
    nx = n * A
    nodes = [v for v in range(N) if v != g]
    vidx = {v: k for k, v in enumerate(nodes)}
    nw = len(nodes)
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

    ub_x = np.ones(nx)
    out_by_node = [[] for _ in range(N)]
    in_by_node = [[] for _ in range(N)]
    for a in range(A):
        out_by_node[arcs[a, 0]].append(a)
        in_by_node[arcs[a, 1]].append(a)
    for i in range(n):
        s = sensors[i]
        base = i * A
        for a in range(A):
            if arcs[a, 1] == s or arcs[a, 0] == g:
                ub_x[base + a] = 0
        for v in range(N):
            rhs = 1 if v == s else (-1 if v == g else 0)
            add([(base + a, 1.0) for a in out_by_node[v]] + [(base + a, -1.0) for a in in_by_node[v]], rhs, rhs)
            if v != s and v != g:
                add([(base + a, 1.0) for a in in_by_node[v]], -np.inf, 1)
        if caps is not None:
            add([(base + a, 1.0) for a in range(A)], -np.inf, float(caps[i]))
    const = np.zeros(N)
    for s in sensors:
        const[s] += 1
    for v in nodes:
        wcol = nx + vidx[v]
        ins = [i * A + a for i in range(n) for a in in_by_node[v]]
        for k in range(1, n):
            add([(wcol, 1.0)] + [(c, -float(k)) for c in ins], k * const[v] - k * (k + 1) / 2, np.inf)

    nvar = nx + nw
    Amat = sp.csr_matrix((vals, (rows, cols)), shape=(r, nvar))
    eps = 1.0 / (1.0 + nx)                      # hops never outweigh one overlap
    cost = np.concatenate([np.full(nx, eps), np.ones(nw)])
    integrality = np.concatenate([np.ones(nx), np.zeros(nw)])
    bounds = Bounds(np.zeros(nvar), np.concatenate([ub_x, np.full(nw, np.inf)]))
    t0 = time.time()
    res = milp(cost, constraints=LinearConstraint(Amat, lo, hi), integrality=integrality,
               bounds=bounds, options={"time_limit": time_limit, "disp": False})
    el = time.time() - t0
    bound = getattr(res, "mip_dual_bound", None)
    bound = float(bound) if bound is not None else float("nan")
    if res.x is None:
        return None, res.status, el, bound
    x = np.round(res.x[:nx]).astype(int)
    paths = []
    for i in range(n):
        succ = {int(arcs[a, 0]): int(arcs[a, 1]) for a in range(A) if x[i * A + a] == 1}
        p = [int(sensors[i])]
        while p[-1] != g:
            p.append(succ[p[-1]])
            if len(p) > N + 1:
                raise RuntimeError("route extraction failed")
        paths.append([v + 1 for v in p])
    return paths, res.status, el, bound


def to_list(x):
    return [int(v) for v in np.atleast_1d(x)]


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "MO_MILP/instances_milp_final.mat"
    time_limit = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
    variants = sys.argv[3].split(",") if len(sys.argv) > 3 else ["budget", "free"]
    mat = sio.loadmat(path, squeeze_me=True, struct_as_record=False)
    inst = np.atleast_1d(mat["inst"])
    meta = mat["meta"]
    w, m, H, delay = int(meta.w), int(meta.m), int(meta.H), float(meta.delay_per_overlap)
    out_csv = os.path.splitext(path)[0] + "_milp.csv"
    fields = ["N", "lambda", "n", "trial", "variant", "omega_sp", "omega_mo", "omega_moaco", "omega_opt",
              "hops_sp", "hops_mo", "hops_moaco", "hops_opt", "sched_sp", "sched_mo", "sched_moaco",
              "sched_opt", "demand_mo", "demand_opt", "status", "time_s", "time_mo", "time_moaco", "dual_bound"]
    mismatches = 0
    t_all = time.time()
    with open(out_csv, "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(fields)
        for k, I in enumerate(inst):
            gw = int(I.gateway)
            T = to_list(I.periods)
            # check: the Python test reproduces the MATLAB results for SP and MO
            for tag, P in (("sp", I.sp_paths), ("mo", I.mo_paths)):
                plist = [to_list(p) for p in np.atleast_1d(P)] if np.ndim(P) else [to_list(P)]
                ok = demand(plist, gw, T, w, m, H, delay) <= H
                if int(ok) != int(getattr(I, "sched_" + tag)) or omega(plist, gw) != int(getattr(I, "omega_" + tag)):
                    mismatches += 1
            for variant, caps in (("budget", to_list(I.hop_cap)), ("free", None)):
                if variant not in variants:
                    continue
                paths, status, el, bound = solve(I.edges, gw, I.sensors, caps, time_limit)
                if paths is None:
                    om = hp = sch = dem = float("nan")
                else:
                    om = omega(paths, gw)
                    hp = sum(len(p) - 1 for p in paths)
                    dem = demand(paths, gw, T, w, m, H, delay)
                    sch = int(dem <= H)
                wr.writerow([int(getattr(I, "N", 66)), int(I.__dict__["lambda"]), int(I.n), int(I.trial), variant,
                             int(I.omega_sp), int(I.omega_mo), I.omega_moaco, om,
                             int(I.hops_sp), int(I.hops_mo), I.hops_moaco, hp,
                             int(I.sched_sp), int(I.sched_mo), I.sched_moaco, sch,
                             float(I.demand_mo), dem, status, round(el, 3),
                             float(I.time_mo), float(I.time_moaco), bound])
                if variant == "budget" and status == 0 and paths is not None and not np.isnan(I.omega_moaco):
                    assert om <= I.omega_moaco + 1e-9, "MILP above a feasible MO-ACS solution"
            fh.flush()
            if (k + 1) % 25 == 0 or k + 1 == len(inst) or len(inst) <= 60:
                print(f"[{k + 1}/{len(inst)}] {time.time() - t_all:.0f}s elapsed", flush=True)
    print(f"Saved: {out_csv}")
    print(f"Python test vs MATLAB mismatches (SP/MO): {mismatches}")


if __name__ == "__main__":
    main()
