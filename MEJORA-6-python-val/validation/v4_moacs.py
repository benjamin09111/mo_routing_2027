"""V4: MO-ACS (MEJORA-3) against MATLAB, with MATLAB's random stream.

MATLAB (export_instances_milp.m) runs MO-ACS with
    stream = RandStream('mt19937ar', 'Seed', trial + 1000 * lambda + 100000 * n)
shared by build_candidate_paths and run_mo_aco_routing. tschroute.rng
reproduces that stream, so the Python run can be compared per instance.

Acceptance criterion (fixed before running): 100% identical per instance for
Omega, hops and schedulability of MO-ACS, and demand within 1e-9. MATLAB
stored only these metrics for MO-ACS (not its routes).
Solver-independent checks: Omega_MO-ACS <= Omega_MO (never worse than MO)
and Omega_MO-ACS >= Omega_opt of the budget MILP (MEJORA-2.5 csv).

Usage (from MEJORA-6-python-val):
    python validation/v4_moacs.py --sample 30
    python validation/v4_moacs.py              # 1500 instances (parallel)
"""

from __future__ import annotations

import argparse
import csv
import os
import time
from concurrent.futures import ProcessPoolExecutor

from common import RESULTS, save_summary  # noqa: E402  (sets sys.path)
from load_matlab import MILP_CSV, load_single_gateway

from tschroute.graph import Graph
from tschroute.metrics import total_hops, total_overlaps
from tschroute.rng import MatlabRandStream
from tschroute.routing import minimal_overlap_routing, shortest_path_routing
from tschroute.routing.moacs import ACSConfig, mo_acs_routing
from tschroute.schedulability import demand, is_schedulable

W, M, H, DELAY, N_NODES = 2, 8, 128, 3, 66


def run_one(args):
    inst, omega_opt_budget = args
    graph = Graph(inst.num_nodes, inst.edges)
    sp = shortest_path_routing(graph, inst.sensors, inst.gateway)
    mo = minimal_overlap_routing(graph, sp, inst.sensors, inst.gateway, inst.lam / N_NODES, 100)
    stream = MatlabRandStream(inst.trial + 1000 * inst.lam + 100000 * inst.n)
    t0 = time.perf_counter()
    res = mo_acs_routing(graph, inst.sensors, inst.gateway, sp, mo, ACSConfig(), stream)
    elapsed = time.perf_counter() - t0
    d = demand(res.paths, inst.gateway, inst.periods, W, M, H, DELAY)
    om, hp = total_overlaps(res.paths, inst.gateway), total_hops(res.paths)
    r = inst.ref
    return {
        "lambda": inst.lam, "n": inst.n, "trial": inst.trial,
        "omega_py": om, "omega_matlab": int(r["omega_moaco"]),
        "hops_py": hp, "hops_matlab": int(r["hops_moaco"]),
        "sched_py": int(is_schedulable(d, H)), "sched_matlab": int(r["sched_moaco"]),
        "demand_py": d.total, "demand_matlab": r["demand_moaco"],
        "omega_mo": int(r["omega_mo"]), "omega_opt_budget": omega_opt_budget,
        "iters_run": res.iters_run, "time_py_s": round(elapsed + 0.0, 3),
        "time_matlab_s": round(r["time_moaco"] - r["time_mo"], 3),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=0)
    args = ap.parse_args()
    t0 = time.time()
    instances, meta = load_single_gateway()
    with open(MILP_CSV, encoding="utf-8") as fh:
        opt = {(int(r["lambda"]), int(r["n"]), int(r["trial"])): int(float(r["omega_opt"]))
               for r in csv.DictReader(fh) if r["variant"] == "budget"}
    if args.sample:
        instances = instances[:: max(1, len(instances) // args.sample)][: args.sample]
    jobs = [(i, opt[(i.lam, i.n, i.trial)]) for i in instances]
    with ProcessPoolExecutor(max_workers=max(1, (os.cpu_count() or 2) - 1)) as ex:
        rows = list(ex.map(run_one, jobs, chunksize=2))

    tag = f"_sample{args.sample}" if args.sample else ""
    with open(RESULTS / f"v4_moacs{tag}_per_instance.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    crit = {
        "omega_identical": sum(r["omega_py"] == r["omega_matlab"] for r in rows),
        "hops_identical": sum(r["hops_py"] == r["hops_matlab"] for r in rows),
        "sched_identical": sum(r["sched_py"] == r["sched_matlab"] for r in rows),
        "demand_identical_1e-9": sum(abs(r["demand_py"] - r["demand_matlab"]) <= 1e-9 for r in rows),
        "never_worse_than_mo": sum(r["omega_py"] <= r["omega_mo"] for r in rows),
        "not_below_milp_optimum": sum(r["omega_py"] >= r["omega_opt_budget"] for r in rows),
    }
    optimal = sum(r["omega_py"] == r["omega_opt_budget"] for r in rows)
    mismatches = [(r["lambda"], r["n"], r["trial"], r["omega_py"], r["omega_matlab"], r["hops_py"], r["hops_matlab"])
                  for r in rows if r["omega_py"] != r["omega_matlab"] or r["hops_py"] != r["hops_matlab"]]
    summary = {
        "phase": "V4" + (f" (sample {args.sample})" if args.sample else ""),
        "matlab_version": meta.matlab_version,
        "criterion": "Omega, hops, sched identical and demand within 1e-9, per instance",
        "rows": len(rows), "criterion_passed": crit,
        "optimal_vs_milp_budget": f"{optimal}/{len(rows)}",
        "mismatches_lambda_n_trial_omegaPy_omegaMl_hopsPy_hopsMl": mismatches,
        "mean_time_py_s": round(sum(r["time_py_s"] for r in rows) / len(rows), 3),
        "mean_time_matlab_s": round(sum(r["time_matlab_s"] for r in rows) / len(rows), 3),
        "verdict": "PASS" if all(v == len(rows) for v in crit.values()) else "FAIL",
        "elapsed_s": round(time.time() - t0, 1),
    }
    path = save_summary(f"v4_moacs{tag}", summary)
    for k, v in crit.items():
        print(f"{k:24s} {v}/{len(rows)}")
    print(f"MO-ACS optimal vs MILP (budget): {summary['optimal_vs_milp_budget']}; mismatches: {mismatches[:8]}")
    print(f"Mean MO-ACS time: Python {summary['mean_time_py_s']} s vs MATLAB {summary['mean_time_matlab_s']} s")
    print(f"Verdict: {summary['verdict']}  ({summary['elapsed_s']} s) -> {path}")


if __name__ == "__main__":
    main()
