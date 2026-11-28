"""V5b: multi-gateway routing (MEJORA-4 phase C) against MATLAB.

Reference: MEJORA-4-multigateway/MG/results_mg_routing_final.mat, array
raw.<metric>[routing, method, k, n, trial] for routing in (SP, MO, MO+ACO),
method in (degree, betweenness, closeness, eigenvector), k in (1, 3, 5),
n in (2:2:30, 35:5:50) and topologies 1-100. Metrics: sched, omega, hops
(mean links), conflict and contention (Delta 'precise', w = 1, m = 16, H = 128).

Python regenerates each instance (validated in V5a) and runs SP, MO
(psi = 0.1, k_max = 100, destination per flow) and MO-ACS with the seeds of
run_topology_routing_mg.m. Criterion (fixed before running): 100% identical
per case for sched, omega and hops; conflict and contention within 1e-9.

Usage (from MEJORA-6-python-val):
    python validation/v5_mg_routing.py --trials 1 --methods degree --n 10 30 50   # pilot
    python validation/v5_mg_routing.py --trials 1-10                              # subset
    python validation/v5_mg_routing.py --trials 1-100                             # full (hours)
"""

from __future__ import annotations

import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import scipy.io as sio

from common import RESULTS, save_summary  # noqa: E402  (sets sys.path)

from tschroute.metrics import average_hops, total_overlaps
from tschroute.multigateway import assign_gateways, designate_gateways, mg_topology, njw_spectral_clustering
from tschroute.rng import MatlabRandStream
from tschroute.routing import minimal_overlap_routing, shortest_path_routing
from tschroute.routing.moacs import ACSConfig, mo_acs_routing
from tschroute.schedulability import demand, is_schedulable

REF = Path(__file__).resolve().parents[2] / "MEJORA-4-multigateway" / "MG" / "results_mg_routing_final.mat"
N, DENSITY, BASE, K_LIST = 75, 0.1, 4_000_000, (1, 3, 5)
METHODS = ("degree", "betweenness", "closeness", "eigenvector")
N_RANGE = tuple(list(range(2, 31, 2)) + [35, 40, 45, 50])
PERIODS = np.array([16, 32, 64, 128])
W, M, H, PSI, K_MAX = 1, 16, 128, 0.1, 100

_cache: dict = {}


def topology_data(trial: int):
    """Graph, labels and gateways of one topology (cached per worker process)."""
    if trial not in _cache:
        g = mg_topology(N, DENSITY, "triu", MatlabRandStream(BASE + trial))
        labels = {k: njw_spectral_clustering(g, k, MatlabRandStream(BASE + 300_000 + 10 * trial + k), 10)
                  for k in K_LIST}
        gws = {(k, m): designate_gateways(g, labels[k], m, k, MatlabRandStream(BASE + 400_000 + 10 * trial + k))
               for k in K_LIST for m in METHODS}
        _cache.clear()
        _cache[trial] = (g, labels, gws)
    return _cache[trial]


def run_case(job):
    trial, method, k, n = job
    g, labels, gws_all = topology_data(trial)
    gws = gws_all[(k, method)]
    perm = MatlabRandStream(BASE + 100_000 + 1000 * trial + n).randperm(N)
    T = PERIODS[MatlabRandStream(BASE + 200_000 + 1000 * trial + n).randi(4, n) - 1]
    sensors = [int(v) for v in perm if v not in gws][:n]
    dest = assign_gateways(sensors, gws, labels[k], "cluster")
    sp = shortest_path_routing(g, sensors, dest)
    mo = minimal_overlap_routing(g, sp, sensors, gws, PSI, K_MAX, destinations=dest)
    stream = MatlabRandStream(BASE + 600_000 + 1000 * trial + 100 * k + n)
    aco = mo_acs_routing(g, sensors, gws, sp, mo, ACSConfig(), stream, destinations=dest)
    out = []
    for r, paths in enumerate((sp, mo.paths, aco.paths)):
        d = demand(paths, gws, list(T), W, M, H, delta_mode="precise")
        out.append({"sched": int(is_schedulable(d, H)), "omega": total_overlaps(paths, gws),
                    "hops": average_hops(paths), "conflict": d.conflict, "contention": d.contention})
    return job, out


def parse_trials(text: str) -> list[int]:
    a, _, b = text.partition("-")
    return list(range(int(a), int(b or a) + 1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", default="1")
    ap.add_argument("--methods", nargs="*", default=list(METHODS))
    ap.add_argument("--k", nargs="*", type=int, default=list(K_LIST))
    ap.add_argument("--n", nargs="*", type=int, default=list(N_RANGE))
    args = ap.parse_args()
    t0 = time.time()
    raw = sio.loadmat(REF, squeeze_me=True, struct_as_record=False)["raw"]
    ref = {f: np.asarray(getattr(raw, f), dtype=float) for f in ("sched", "omega", "hops", "conflict", "contention")}
    trials = parse_trials(args.trials)
    # heaviest cases first for better load balancing; grouped by trial for the cache
    jobs = [(t, m, k, n) for t in trials for k in args.k for m in args.methods for n in sorted(args.n, reverse=True)]
    rows = []
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as ex:
        for (t, m, k, n), out in ex.map(run_case, jobs, chunksize=4):
            idx = (METHODS.index(m), K_LIST.index(k), N_RANGE.index(n), t - 1)
            for r, name in enumerate(("SP", "MO", "MO-ACS")):
                row = {"trial": t, "method": m, "k": k, "n": n, "routing": name}
                for f in ref:
                    py, ml = out[r][f], float(ref[f][(r, *idx)])
                    row[f"{f}_py"], row[f"{f}_matlab"] = py, ml
                    row[f"{f}_ok"] = abs(py - ml) <= 1e-9
                rows.append(row)
    tag = f"_t{args.trials}" + ("" if len(args.methods) == 4 else "_" + "-".join(args.methods)) + \
          ("" if tuple(args.n) == N_RANGE else "_npilot")
    with open(RESULTS / f"v5_mg_routing{tag}_per_case.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    passed = {f: sum(r[f"{f}_ok"] for r in rows) for f in ref}
    by_routing = {name: {f: sum(r[f"{f}_ok"] for r in rows if r["routing"] == name) for f in ref}
                  for name in ("SP", "MO", "MO-ACS")}
    bad = [(r["trial"], r["method"], r["k"], r["n"], r["routing"]) for r in rows
           if not all(r[f"{f}_ok"] for f in ref)]
    summary = {"phase": "V5b", "trials": args.trials, "methods": args.methods, "k": args.k, "n": args.n,
               "rows": len(rows), "passed": passed, "passed_by_routing": by_routing,
               "mismatches_trial_method_k_n_routing": bad,
               "verdict": "PASS" if not bad else "FAIL", "elapsed_s": round(time.time() - t0, 1)}
    save_summary(f"v5_mg_routing{tag}", summary)
    for f, v in passed.items():
        print(f"{f:12s} {v}/{len(rows)}")
    print("by routing:", by_routing)
    print("mismatches:", bad[:10])
    print(f"Verdict: {summary['verdict']}  ({summary['elapsed_s']} s)")


if __name__ == "__main__":
    main()
