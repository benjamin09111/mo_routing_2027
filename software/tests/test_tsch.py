"""Invariants of the constructive TSCH schedule (simulator/tsch.py).

Run from software/:  .venv\\Scripts\\python tests\\test_tsch.py
"""

from __future__ import annotations

import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from simulator.engine import (FlowConfig, RoutingConfig, TopologyConfig, build_scenario,  # noqa: E402
                              build_topology, run_routing)
from simulator.tsch import build_schedule  # noqa: E402


def check(routes, periods, gateways, w, m, H=128, gw_hd=False) -> int:
    s = build_schedule(routes, periods, gateways, w, m, H, gw_hd)
    gw = set(gateways)
    per_slot = defaultdict(list)
    per_job = defaultdict(list)
    for c in s.cells:
        per_slot[c.slot].append(c)
        per_job[(c.flow, c.job)].append(c)
    for t, cs in per_slot.items():
        assert len(cs) <= m, "more transmissions than channels"
        assert len({c.channel for c in cs}) == len(cs), "channel offset used twice"
        nodes = [x for c in cs for x in (c.sender, c.receiver) if gw_hd or x not in gw]
        assert len(nodes) == len(set(nodes)), f"half-duplex violated at slot {t}"
    for (f, k), cs in per_job.items():
        slots = [c.slot for c in cs]
        assert slots == sorted(slots) and len(set(slots)) == len(slots), "job used two cells in one slot"
        T = periods[f]
        assert all(k * T <= c.slot < (k + 1) * T for c in cs), "cell outside [release, deadline)"
        expected = [(h, a) for h in range(1, len(routes[f])) for a in range(1, w + 1)]
        assert [(c.hop, c.attempt) for c in cs] == expected[:len(cs)], "hops out of order"
        for c in cs:
            assert (c.sender, c.receiver) == (routes[f][c.hop - 1], routes[f][c.hop]), "wrong link"
    for st in s.flows:
        assert st.delivered + st.misses == st.jobs, "delivered + misses != jobs"
        delivered_jobs = [k for k in range(st.jobs) if len(per_job[(st.flow, k)]) == st.cells_per_job]
        assert len(delivered_jobs) == st.delivered, "delivered count mismatch"
    return s.total_misses


def test_invariants():
    cases = 0
    for gen, src, k, n in (("ngres", "thesis", 1, 14), ("ngres", "random", 1, 20), ("esl", "thesis", 3, 30),
                           ("esl", "random", 2, 12)):
        for trial in (1, 2, 3):
            topo = TopologyConfig(gen, src, 66 if gen == "ngres" else 75, 8, 0.1, trial, trial)
            flows = FlowConfig(k, "betweenness" if gen == "ngres" else "degree", "cluster", n,
                               8 if gen == "ngres" else 16, 2 if gen == "ngres" else 1,
                               "worst3" if gen == "ngres" else "precise", trial)
            g = build_topology(topo)
            scen = build_scenario(g, topo, flows)
            res = run_routing(g, scen, topo, flows, RoutingConfig(psi=0.1))
            for r in res.values():
                for m in (1, 2, flows.m):
                    for hd in (False, True):
                        check(r.routes, scen.periods, scen.gateways, flows.w, m, gw_hd=hd)
                        cases += 1
    # sanity: disjoint routes with enough channels -> no misses
    assert check([[1, 2, 0], [3, 4, 0]], [16, 32], [0], 2, 4) == 0
    return cases


if __name__ == "__main__":
    print(f"OK  tsch invariants: {test_invariants()} schedules checked")
