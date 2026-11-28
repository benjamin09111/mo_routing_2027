"""V2a: identify MATLAB's Dijkstra tie-breaking rule from traced MO runs.

Input: results/matlab_mo_trace.mat, written by matlab/trace_mo.m. It holds,
for 4 instances where an early Python port diverged (lambda/n/trial =
4/14/1, 4/14/26, 8/14/26, 12/22/1), MATLAB's edge weights and routes at
every MO iteration (100 iterations x n flows = 6400 Dijkstra calls).

Each candidate rule is run with MATLAB's exact weights, so the comparison is
call by call and does not depend on MO's trajectory. A rule is accepted only
if it reproduces all traced calls AND all 1500 x n SP routes.

Rules (search from the sensor unless stated; heap ordered by distance, then id):
  strict          replace predecessor only if nd < dist
  le_desc         replace if nd <= dist, heap ties popped by descending id
  from_gateway    search from the gateway, strict
  lowest_pred_id  replace if nd < dist, or nd == dist and u < pred[v]   (MATLAB)

Regenerate the trace (MATLAB, ~20 s, from MEJORA-6-python-val):
  matlab -batch "addpath('matlab'); trace_mo([201 226 726 1401], 'results/matlab_mo_trace.mat')"
Then:  python validation/v2_tie_rule.py
"""

from __future__ import annotations

import heapq

import numpy as np
import scipy.io as sio

from common import RESULTS, save_summary  # noqa: E402  (sets sys.path)
from load_matlab import load_single_gateway

from tschroute.graph import Graph


def dijkstra(graph: Graph, s: int, t: int, w: np.ndarray, rule: str) -> list[int]:
    a, b = (t, s) if rule == "from_gateway" else (s, t)
    key = (lambda v: -v) if rule == "le_desc" else (lambda v: v)
    dist = {a: 0.0}
    pred = {a: None}
    done = set()
    heap = [(0.0, key(a), a)]
    while heap:
        du, _, u = heapq.heappop(heap)
        if u in done:
            continue
        done.add(u)
        if u == b:
            break
        for v, e in graph.adjacency[u]:
            if v in done:
                continue
            nd = du + w[e]
            old = dist.get(v, float("inf"))
            if rule == "le_desc":
                better = nd <= old
            elif rule == "lowest_pred_id":
                better = nd < old or (nd == old and u < pred[v])
            else:
                better = nd < old
            if better:
                dist[v] = nd
                pred[v] = u
                heapq.heappush(heap, (nd, key(v), v))
    path = [b]
    while pred[path[-1]] is not None:
        path.append(pred[path[-1]])
    path = path[::-1]
    return path[::-1] if rule == "from_gateway" else path


def main() -> None:
    instances, _ = load_single_gateway()
    mat = sio.loadmat(RESULTS / "matlab_mo_trace.mat", squeeze_me=True, struct_as_record=False)
    calls = []
    for tr in np.atleast_1d(mat["traces"]):
        inst = instances[int(tr.idx) - 1]
        graph = Graph(inst.num_nodes, inst.edges)
        W, P = np.atleast_2d(tr.W), np.atleast_2d(tr.P)
        assert bool(tr.faithful), "traced MATLAB copy does not reproduce the stored MO routes"
        for k in range(int(tr.k_run)):
            for f in range(inst.n):
                ref = [int(v) - 1 for v in np.atleast_1d(P[k, f])]
                calls.append((graph, inst.sensors[f], inst.gateway, W[k], ref))

    results = {}
    for rule in ("strict", "le_desc", "from_gateway", "lowest_pred_id"):
        traced = sum(dijkstra(g, s, t, w, rule) == ref for g, s, t, w, ref in calls)
        sp = 0
        for inst in instances:
            g = Graph(inst.num_nodes, inst.edges)
            ones = np.ones(g.num_edges)
            sp += [dijkstra(g, s, inst.gateway, ones, rule) for s in inst.sensors] == inst.sp_paths
        results[rule] = {"traced_calls": f"{traced}/{len(calls)}", "sp_instances": f"{sp}/{len(instances)}",
                         "accepted": traced == len(calls) and sp == len(instances)}
        print(f"{rule:15s} traced {traced}/{len(calls)}  SP {sp}/{len(instances)}")
    save_summary("v2_tie_rule", {"phase": "V2a", "matlab_trace": str(mat["meta"].matlab_version),
                                 "rules": results})


if __name__ == "__main__":
    main()
