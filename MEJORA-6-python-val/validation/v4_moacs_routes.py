"""V4b: MO-ACS route-level check against MATLAB on a sample.

Input: results/matlab_moacs_routes.mat from matlab/export_moacs_routes.m
(41 instances, every 37th of the 1500, run with the original MEJORA-2.5
functions and the same seed). Criterion: 100% identical routes, number of
candidates per flow (initial and final, i.e. after the local search added best
responses) and number of colony iterations. This checks the internal state of
the run, not only its final metrics.

Usage (from MEJORA-6-python-val):
    matlab -batch "addpath('matlab'); export_moacs_routes(1:37:1500, 'results/matlab_moacs_routes.mat')"
    python validation/v4_moacs_routes.py
"""

from __future__ import annotations

import numpy as np
import scipy.io as sio

from common import RESULTS, save_summary  # noqa: E402  (sets sys.path)
from load_matlab import _routes, load_single_gateway

from tschroute.graph import Graph
from tschroute.rng import MatlabRandStream
from tschroute.routing import minimal_overlap_routing, shortest_path_routing
from tschroute.routing.moacs import ACSConfig, build_candidates, run_acs


def main() -> None:
    instances, _ = load_single_gateway()
    mat = sio.loadmat(RESULTS / "matlab_moacs_routes.mat", squeeze_me=True, struct_as_record=False)
    checks = {"routes": 0, "candidates_initial": 0, "candidates_final": 0, "iterations": 0}
    bad = []
    recs = np.atleast_1d(mat["routes"])
    for r in recs:
        inst = instances[int(r.idx) - 1]
        g = Graph(inst.num_nodes, inst.edges)
        sp = shortest_path_routing(g, inst.sensors, inst.gateway)
        mo = minimal_overlap_routing(g, sp, inst.sensors, inst.gateway, inst.lam / 66, 100)
        stream = MatlabRandStream(inst.trial + 1000 * inst.lam + 100000 * inst.n)
        adj = np.zeros((g.num_nodes, g.num_nodes), dtype=bool)
        adj[g.edges[:, 0], g.edges[:, 1]] = adj[g.edges[:, 1], g.edges[:, 0]] = True
        cands = build_candidates(g, inst.sensors, inst.gateway, sp, mo.paths, mo.path_pool, ACSConfig(), stream, adj)
        res = run_acs(cands, inst.gateway, ACSConfig(), stream, adj)
        ok = {
            "routes": res.paths == _routes(r.paths),
            "candidates_initial": res.num_candidates == [int(x) for x in np.atleast_1d(r.num_candidates)],
            "candidates_final": [len(c.paths) for c in cands] == [int(x) for x in np.atleast_1d(r.num_candidates_final)],
            "iterations": res.iters_run == int(r.iters_run),
        }
        for k, v in ok.items():
            checks[k] += bool(v)
        if not all(ok.values()):
            bad.append((inst.lam, inst.n, inst.trial, {k: v for k, v in ok.items() if not v}))
    n = len(recs)
    summary = {"phase": "V4b", "matlab_version": str(mat["meta"].matlab_version), "instances": n,
               "passed": checks, "mismatches": bad,
               "verdict": "PASS" if all(v == n for v in checks.values()) else "FAIL"}
    save_summary("v4_moacs_routes", summary)
    for k, v in checks.items():
        print(f"{k:20s} {v}/{n}")
    print("mismatches:", bad[:5])
    print("Verdict:", summary["verdict"])


if __name__ == "__main__":
    main()
