"""V2: Minimal-Overlap routing of MEJORA-1 (psi = lambda / N, k_max = 100).

Acceptance criterion (fixed before running): 100% identical per instance.
  * MO routes == MATLAB mo_paths (every flow)
  * Omega and hops of MO == MATLAB

Usage (from MEJORA-6-python-val):
    python validation/v2_mo.py            # all 1500 instances
    python validation/v2_mo.py --sample 60  # quick check (every k-th instance)
"""

from __future__ import annotations

import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor

from common import RESULTS, save_summary  # noqa: E402  (sets sys.path)
from load_matlab import load_single_gateway

from tschroute.graph import Graph
from tschroute.metrics import total_hops, total_overlaps
from tschroute.routing import minimal_overlap_routing, shortest_path_routing
from tschroute.schedulability import demand, is_schedulable

N_NODES = 66
K_MAX = 100


def run_one(inst):
    graph = Graph(inst.num_nodes, inst.edges)
    sp = shortest_path_routing(graph, inst.sensors, inst.gateway)
    t0 = time.perf_counter()
    res = minimal_overlap_routing(graph, sp, inst.sensors, inst.gateway, inst.lam / N_NODES, K_MAX)
    elapsed = time.perf_counter() - t0
    d = demand(res.paths, inst.gateway, inst.periods, 2, 8, 128, 3)
    return {
        "lambda": inst.lam, "n": inst.n, "trial": inst.trial,
        "mo_routes": res.paths == inst.mo_paths,
        "mo_flows_identical": sum(a == b for a, b in zip(res.paths, inst.mo_paths)),
        "omega_mo": total_overlaps(res.paths, inst.gateway) == inst.ref["omega_mo"],
        "hops_mo": total_hops(res.paths) == inst.ref["hops_mo"],
        "omega_py": res.omega, "omega_matlab": int(inst.ref["omega_mo"]),
        "hops_py": total_hops(res.paths), "hops_matlab": int(inst.ref["hops_mo"]),
        "sched_py": int(is_schedulable(d, 128)), "sched_matlab": int(inst.ref["sched_mo"]),
        "demand_py": d.total, "demand_matlab": inst.ref["demand_mo"],
        "time_py_s": round(elapsed, 4), "time_matlab_s": round(inst.ref["time_mo"], 4),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=0, help="validate only this many instances (spread evenly)")
    args = ap.parse_args()
    t0 = time.time()
    instances, meta = load_single_gateway()
    if args.sample:
        step = max(1, len(instances) // args.sample)
        instances = instances[::step][: args.sample]
    workers = max(1, (os.cpu_count() or 2) - 1)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        rows = list(ex.map(run_one, instances, chunksize=4))

    tag = f"_sample{args.sample}" if args.sample else ""
    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / f"v2_mo{tag}_per_instance.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)

    checks = ("mo_routes", "omega_mo", "hops_mo")
    passed = {k: sum(bool(r[k]) for r in rows) for k in checks}
    mismatches = [(r["lambda"], r["n"], r["trial"], r["omega_py"], r["omega_matlab"]) for r in rows if not r["mo_routes"]]
    summary = {
        "phase": "V2" + (f" (sample {args.sample})" if args.sample else ""),
        "matlab_version": meta.matlab_version,
        "criterion": "100% identical MO routes per instance",
        "instances": len(rows),
        "passed": passed,
        "mo_flows_identical": f"{sum(r['mo_flows_identical'] for r in rows)}/{sum(r['n'] for r in rows)}",
        "mismatches_lambda_n_trial_omegaPy_omegaMatlab": mismatches,
        "mean_time_py_s": round(sum(r["time_py_s"] for r in rows) / len(rows), 4),
        "mean_time_matlab_s": round(sum(r["time_matlab_s"] for r in rows) / len(rows), 4),
        "verdict": "PASS" if all(passed[k] == len(rows) for k in checks) else "FAIL",
        "elapsed_s": round(time.time() - t0, 1),
    }
    path = save_summary(f"v2_mo{tag}", summary)
    for k in checks:
        print(f"{k:10s} {passed[k]}/{len(rows)}")
    print(f"MO flows identical: {summary['mo_flows_identical']}; mismatches: {mismatches[:10]}")
    print(f"Mean MO time: Python {summary['mean_time_py_s']} s vs MATLAB {summary['mean_time_matlab_s']} s")
    print(f"Verdict: {summary['verdict']}  ({summary['elapsed_s']} s) -> {path}")


if __name__ == "__main__":
    main()
