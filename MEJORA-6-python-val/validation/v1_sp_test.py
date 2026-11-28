"""V1: base model of MEJORA-1 (gateway, SP routes, Omega, hops, demand, test).

Acceptance criterion (fixed before running): 100% identical per instance.
  * gateway by betweenness  == MATLAB gateway          (300 topologies)
  * SP routes               == MATLAB sp_paths          (every flow)
  * Omega, hops, sched      == MATLAB, exactly          (SP and MO routes)
  * demand                  == MATLAB, |diff| <= 1e-9   (SP and MO routes)
The MO routes used here are MATLAB's; MO itself is validated in V2.

Usage (from MEJORA-6-python-val):  python validation/v1_sp_test.py
"""

from __future__ import annotations

import csv
import time

from common import RESULTS, save_summary  # noqa: E402  (sets sys.path)
from load_matlab import SINGLE_GW_MAT, load_single_gateway

from tschroute.graph import Graph
from tschroute.metrics import total_hops, total_overlaps
from tschroute.routing import shortest_path_routing
from tschroute.schedulability import demand, is_schedulable
from tschroute.topology import gateway_by_centrality

TOL = 1e-9


def check_metrics(paths, inst, meta, tag):
    d = demand(paths, inst.gateway, inst.periods, meta.w, meta.m, meta.H, meta.delay_per_overlap)
    r = inst.ref
    return {
        f"omega_{tag}": total_overlaps(paths, inst.gateway) == r[f"omega_{tag}"],
        f"hops_{tag}": total_hops(paths) == r[f"hops_{tag}"],
        f"sched_{tag}": int(is_schedulable(d, meta.H)) == r[f"sched_{tag}"],
        f"demand_{tag}": abs(d.total - r[f"demand_{tag}"]) <= TOL,
    }


def main() -> None:
    t0 = time.time()
    instances, meta = load_single_gateway()
    gateway_checked: dict[tuple[int, int], bool] = {}
    rows = []
    for inst in instances:
        graph = Graph(inst.num_nodes, inst.edges)
        key = (inst.lam, inst.trial)
        if key not in gateway_checked:
            gateway_checked[key] = gateway_by_centrality(graph, "betweenness") == inst.gateway
        sp = shortest_path_routing(graph, inst.sensors, inst.gateway)
        row = {"lambda": inst.lam, "n": inst.n, "trial": inst.trial,
               "gateway": gateway_checked[key],
               "sp_routes": sp == inst.sp_paths,
               "sp_flows_identical": sum(a == b for a, b in zip(sp, inst.sp_paths))}
        row.update(check_metrics(sp, inst, meta, "sp"))
        row.update(check_metrics(inst.mo_paths, inst, meta, "mo"))
        rows.append(row)

    RESULTS.mkdir(parents=True, exist_ok=True)
    with open(RESULTS / "v1_sp_test_per_instance.csv", "w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)

    checks = [k for k in rows[0] if k not in ("lambda", "n", "trial", "sp_flows_identical")]
    passed = {k: sum(bool(r[k]) for r in rows) for k in checks}
    passed["gateway"] = sum(gateway_checked.values())
    totals = {k: len(rows) for k in checks}
    totals["gateway"] = len(gateway_checked)
    total_flows = sum(r["n"] for r in rows)
    summary = {
        "phase": "V1",
        "reference": str(SINGLE_GW_MAT.relative_to(SINGLE_GW_MAT.parents[2])),
        "matlab_version": meta.matlab_version,
        "criterion": "100% identical per instance (demand |diff| <= 1e-9)",
        "instances": len(rows),
        "passed": passed,
        "totals": totals,
        "sp_flows_identical": f"{sum(r['sp_flows_identical'] for r in rows)}/{total_flows}",
        "verdict": "PASS" if all(passed[k] == totals[k] for k in checks) else "FAIL",
        "elapsed_s": round(time.time() - t0, 1),
    }
    path = save_summary("v1_sp_test", summary)
    for k in checks:
        print(f"{k:14s} {passed[k]}/{totals[k]}")
    print(f"SP flows identical: {summary['sp_flows_identical']}")
    print(f"Verdict: {summary['verdict']}  ({summary['elapsed_s']} s) -> {path}")


if __name__ == "__main__":
    main()
