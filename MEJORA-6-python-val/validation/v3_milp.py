"""V3: exact MILP of MEJORA-2.5 integrated into the package.

The MILP was already written in Python (MEJORA-2.5), so V3 checks two things.

(1) Regression against the MEJORA-2.5 output (instances_milp_final_milp.csv),
    criterion fixed before running: 100% identical per instance and variant
    for omega_opt and hops_opt. The optimal Omega and, given the lexicographic
    objective, the optimal total hops are unique values. sched_opt and
    demand_opt depend on WHICH optimal routes the solver returns (alternative
    optima can exist), so they are reported but not part of the criterion.
(2) Solver-independent validity (must hold in 100% of instances):
    * status optimal; every route is a simple path sensor -> gateway on G;
    * budget variant: every route within its hop cap;
    * Omega_opt <= Omega of every feasible MATLAB solution: SP and MO (free
      and budget, both within the cap by construction) and MO-ACS (budget);
    * Omega_opt(free) <= Omega_opt(budget).

Usage (from MEJORA-6-python-val):
    python validation/v3_milp.py              # 1500 instances x 2 variants (~5 min, parallel)
    python validation/v3_milp.py --sample 30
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
from tschroute.routing.milp import min_overlap_milp
from tschroute.schedulability import demand, is_schedulable

W, M, H, DELAY = 2, 8, 128, 3


def valid_route(graph: Graph, p: list[int], s: int, g: int) -> bool:
    if p[0] != s or p[-1] != g or len(set(p)) != len(p):
        return False
    return all(b in graph.neighbors(a) for a, b in zip(p, p[1:]))


def run_one(args):
    inst, ref_rows = args
    graph = Graph(inst.num_nodes, inst.edges)
    out = []
    omega_opt = {}
    for variant, caps in (("budget", inst.hop_cap), ("free", None)):
        res = min_overlap_milp(graph, inst.sensors, inst.gateway, caps)
        ref = ref_rows[variant]
        om = total_overlaps(res.paths, inst.gateway)
        hp = total_hops(res.paths)
        d = demand(res.paths, inst.gateway, inst.periods, W, M, H, DELAY)
        omega_opt[variant] = om
        routes_ok = all(valid_route(graph, p, s, inst.gateway) for p, s in zip(res.paths, inst.sensors))
        caps_ok = caps is None or all(len(p) - 1 <= c for p, c in zip(res.paths, caps))
        bound_ok = om <= inst.ref["omega_sp"] and om <= inst.ref["omega_mo"]
        if variant == "budget":
            bound_ok = bound_ok and om <= inst.ref["omega_moaco"]
        out.append({
            "lambda": inst.lam, "n": inst.n, "trial": inst.trial, "variant": variant,
            "omega_opt": om, "omega_opt_ref": int(float(ref["omega_opt"])),
            "hops_opt": hp, "hops_opt_ref": int(float(ref["hops_opt"])),
            "sched_opt": int(is_schedulable(d, H)), "sched_opt_ref": int(float(ref["sched_opt"])),
            "demand_opt": d.total, "demand_opt_ref": float(ref["demand_opt"]),
            "status_optimal": res.status == 0, "routes_valid": routes_ok, "within_cap": caps_ok,
            "le_matlab_feasible": bound_ok, "time_s": round(res.time_s, 3),
        })
    for row in out:
        row["free_le_budget"] = omega_opt["free"] <= omega_opt["budget"]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=0)
    args = ap.parse_args()
    t0 = time.time()
    instances, meta = load_single_gateway()
    with open(MILP_CSV, encoding="utf-8") as fh:
        ref = {}
        for r in csv.DictReader(fh):
            ref.setdefault((int(r["lambda"]), int(r["n"]), int(r["trial"])), {})[r["variant"]] = r
    if args.sample:
        instances = instances[:: max(1, len(instances) // args.sample)][: args.sample]
    jobs = [(i, ref[(i.lam, i.n, i.trial)]) for i in instances]
    workers = max(1, (os.cpu_count() or 2) - 1)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        rows = [r for chunk in ex.map(run_one, jobs, chunksize=2) for r in chunk]

    tag = f"_sample{args.sample}" if args.sample else ""
    with open(RESULTS / f"v3_milp{tag}_per_instance.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)

    crit = {
        "omega_opt_identical": sum(r["omega_opt"] == r["omega_opt_ref"] for r in rows),
        "hops_opt_identical": sum(r["hops_opt"] == r["hops_opt_ref"] for r in rows),
        "status_optimal": sum(r["status_optimal"] for r in rows),
        "routes_valid": sum(r["routes_valid"] for r in rows),
        "within_cap": sum(r["within_cap"] for r in rows),
        "le_matlab_feasible": sum(r["le_matlab_feasible"] for r in rows),
        "free_le_budget": sum(r["free_le_budget"] for r in rows),
    }
    info = {
        "sched_opt_identical": sum(r["sched_opt"] == r["sched_opt_ref"] for r in rows),
        "demand_opt_identical_1e-9": sum(abs(r["demand_opt"] - r["demand_opt_ref"]) <= 1e-9 for r in rows),
    }
    summary = {
        "phase": "V3" + (f" (sample {args.sample})" if args.sample else ""),
        "reference": "MEJORA-2.5-mo-milp/MO_MILP/instances_milp_final_milp.csv",
        "criterion": "omega_opt and hops_opt identical; validity checks in 100% of rows",
        "rows": len(rows), "criterion_passed": crit, "informative": info,
        "total_solver_time_s": round(sum(r["time_s"] for r in rows), 1),
        "verdict": "PASS" if all(v == len(rows) for v in crit.values()) else "FAIL",
        "elapsed_s": round(time.time() - t0, 1),
    }
    path = save_summary(f"v3_milp{tag}", summary)
    for k, v in {**crit, **info}.items():
        print(f"{k:28s} {v}/{len(rows)}")
    print(f"Verdict: {summary['verdict']}  ({summary['elapsed_s']} s) -> {path}")


if __name__ == "__main__":
    main()
