"""
Exact minimum of the total node overlaps Omega for exported instances (MILP,
HiGHS via scipy.optimize.milp), to measure how far MO and MO+ACO are from the
optimum under the same hop budget.

Model (per instance; flows i = 1..n, sensor s_i, gateway g, hop cap c_i):
  x[i,a] in {0,1} for each directed arc a = (u -> v) of the undirected graph.
  Flow conservation: out(v) - in(v) = 1 (v = s_i), -1 (v = g), 0 otherwise.
  in_i(v) <= 1 for every node, no arc enters s_i, no arc leaves g.
  sum_a x[i,a] <= c_i (hop budget, same as MO+ACO; MO route length included).
  u(v) = number of flows using v = sum_i in_i(v) + #{i : s_i = v}   (v != g)
  Omega = sum_v u(v)(u(v)-1)/2, linearized exactly with the tangent cuts of the
  convex function f(u) = u(u-1)/2 at integers: w_v >= k u_v - k(k+1)/2, k = 1..n-1.
  minimize sum_v w_v.
Disconnected cycles can only add usage (cost >= 0), so the optimum equals the
minimum over simple routes.

Usage (from MEJORA-3-mo-aco):
    python MO_ACO/plots/milp_optimal_overlaps.py MO_ACO/instances_pilot.mat [time_limit_s]
Writes <input>_milp.csv next to the input.
"""

import csv
import os
import sys
import time

import numpy as np
import scipy.io as sio
import scipy.sparse as sp
from scipy.optimize import Bounds, LinearConstraint, milp


def solve_instance(edges, gateway, sensors, hop_cap, time_limit):
    edges = np.asarray(edges, dtype=int).reshape(-1, 2) - 1   # 0-based
    g = int(gateway) - 1
    sensors = np.atleast_1d(np.asarray(sensors, dtype=int)) - 1
    hop_cap = np.atleast_1d(np.asarray(hop_cap, dtype=float))
    n = sensors.size
    N = int(max(edges.max(), g) + 1)
    arcs = np.vstack([edges, edges[:, ::-1]])
    A = arcs.shape[0]
    nx = n * A
    nodes = [v for v in range(N) if v != g]
    vidx = {v: k for k, v in enumerate(nodes)}
    nw = len(nodes)
    nvar = nx + nw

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
    for i in range(n):
        s = sensors[i]
        base = i * A
        # forbid arcs entering s_i or leaving g
        for a in range(A):
            if arcs[a, 1] == s or arcs[a, 0] == g:
                ub_x[base + a] = 0
        out_arcs = [[] for _ in range(N)]
        in_arcs = [[] for _ in range(N)]
        for a in range(A):
            out_arcs[arcs[a, 0]].append(base + a)
            in_arcs[arcs[a, 1]].append(base + a)
        for v in range(N):
            rhs = 1 if v == s else (-1 if v == g else 0)
            add([(c, 1.0) for c in out_arcs[v]] + [(c, -1.0) for c in in_arcs[v]], rhs, rhs)
            if v != s and v != g:
                add([(c, 1.0) for c in in_arcs[v]], -np.inf, 1)
        add([(base + a, 1.0) for a in range(A)], -np.inf, hop_cap[i])

    # usage and tangent cuts
    const = np.zeros(N)
    for s in sensors:
        const[s] += 1
    in_all = [[] for _ in range(N)]
    for i in range(n):
        for a in range(A):
            in_all[arcs[a, 1]].append(i * A + a)
    for v in nodes:
        wcol = nx + vidx[v]
        for k in range(1, n):
            # w_v - k * sum_in x >= k * const_v - k(k+1)/2
            add([(wcol, 1.0)] + [(c, -float(k)) for c in in_all[v]],
                k * const[v] - k * (k + 1) / 2, np.inf)

    Amat = sp.csr_matrix((vals, (rows, cols)), shape=(r, nvar))
    cost = np.concatenate([np.zeros(nx), np.ones(nw)])
    integrality = np.concatenate([np.ones(nx), np.zeros(nw)])
    bounds = Bounds(np.zeros(nvar), np.concatenate([ub_x, np.full(nw, np.inf)]))
    t0 = time.time()
    res = milp(cost, constraints=LinearConstraint(Amat, lo, hi), integrality=integrality,
               bounds=bounds, options={"time_limit": time_limit, "disp": False})
    elapsed = time.time() - t0
    opt = float(np.round(res.fun)) if res.x is not None else np.nan
    bound = getattr(res, "mip_dual_bound", np.nan)
    return opt, float(bound) if bound is not None else np.nan, res.status, elapsed


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "MO_ACO/instances_pilot.mat"
    time_limit = float(sys.argv[2]) if len(sys.argv) > 2 else 120.0
    inst = np.atleast_1d(sio.loadmat(path, squeeze_me=True, struct_as_record=False)["inst"])
    out_csv = os.path.splitext(path)[0] + "_milp.csv"
    fields = ["lambda", "n", "trial", "omega_sp", "omega_mo", "omega_moaco", "omega_opt",
              "dual_bound", "status", "time_s"]
    with open(out_csv, "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(fields)
        for k, I in enumerate(inst):
            opt, bound, status, el = solve_instance(I.edges, I.gateway, I.sensors, I.hop_cap, time_limit)
            row = [int(I.__dict__["lambda"]), int(I.n), int(I.trial), int(I.omega_sp), int(I.omega_mo),
                   int(I.omega_moaco), opt, bound, status, round(el, 2)]
            wr.writerow(row)
            fh.flush()
            flag = "" if status == 0 else "  (time limit: best found, not proven)"
            print(f"[{k + 1}/{len(inst)}] lambda={row[0]} n={row[1]} t={row[2]} | SP={row[3]} MO={row[4]} "
                  f"MO+ACO={row[5]} OPT={opt:.0f} bound={bound:.1f} ({el:.1f}s){flag}", flush=True)
            assert np.isnan(opt) or opt <= row[5] + 1e-6 or status != 0, "MILP worse than a feasible solution"
    print(f"Saved: {out_csv}")


if __name__ == "__main__":
    main()
