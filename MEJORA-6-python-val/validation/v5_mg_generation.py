"""V5a: multi-gateway instance generation (MEJORA-4) against MATLAB.

Input: results/matlab_mg_instances.mat (matlab/export_mg_instances.m): for the
100 topologies of MEJORA-4, MATLAB's edges, NJW labels (k = 1, 3, 5), gateways
for the 5 designation methods, and for the degree gateways the sensors,
destinations and periods for every n.

Python regenerates everything from the same seeds (base = 4e6, as in
run_topology_routing_mg.m). Criterion (fixed before running): 100% identical.
Labels are also compared as partitions (adjusted Rand index = 1), because an
eigen-solver difference could permute cluster ids without changing clusters.

Usage (from MEJORA-6-python-val):
    matlab -batch "addpath('matlab'); export_mg_instances(1:100, 'results/matlab_mg_instances.mat')"
    python validation/v5_mg_generation.py
"""

from __future__ import annotations

import numpy as np
import scipy.io as sio
from sklearn.metrics import adjusted_rand_score

from common import RESULTS, save_summary  # noqa: E402  (sets sys.path)

from tschroute.multigateway import assign_gateways, designate_gateways, mg_topology, njw_spectral_clustering
from tschroute.rng import MatlabRandStream

N, DENSITY, BASE, K_LIST = 75, 0.1, 4_000_000, (1, 3, 5)
PERIODS = np.array([16, 32, 64, 128])


def generate(trial: int, n_range, methods):
    g = mg_topology(N, DENSITY, "triu", MatlabRandStream(BASE + trial))
    labels, gateways = {}, {}
    for k in K_LIST:
        labels[k] = njw_spectral_clustering(g, k, MatlabRandStream(BASE + 300_000 + 10 * trial + k), 10)
        for m in methods:
            gateways[(k, m)] = designate_gateways(g, labels[k], m, k,
                                                  MatlabRandStream(BASE + 400_000 + 10 * trial + k))
    sensors, dest, periods = {}, {}, {}
    for n in n_range:
        perm = MatlabRandStream(BASE + 100_000 + 1000 * trial + n).randperm(N)
        periods[n] = PERIODS[MatlabRandStream(BASE + 200_000 + 1000 * trial + n).randi(4, n) - 1]
        for k in K_LIST:
            gws = gateways[(k, "degree")]
            order = [int(v) for v in perm if v not in gws]
            sensors[(k, n)] = order[:n]
            dest[(k, n)] = assign_gateways(order[:n], gws, labels[k], "cluster")
    return g, labels, gateways, sensors, dest, periods


def main() -> None:
    mat = sio.loadmat(RESULTS / "matlab_mg_instances.mat", squeeze_me=True, struct_as_record=False)
    meta = mat["meta"]
    methods = [str(m) for m in np.atleast_1d(meta.methods)]
    n_range = [int(n) for n in np.atleast_1d(meta.n_range)]
    counts = {"edges": 0, "labels_exact": 0, "labels_same_partition": 0, "gateways": 0,
              "sensors": 0, "dest": 0, "periods": 0}
    totals = dict.fromkeys(counts, 0)
    diffs = []
    for r in np.atleast_1d(mat["inst"]):
        trial = int(r.trial)
        g, labels, gateways, sensors, dest, periods = generate(trial, n_range, methods)
        ok = np.array_equal(g.edges, np.asarray(r.edges, dtype=int) - 1)
        counts["edges"] += ok
        totals["edges"] += 1
        L = np.asarray(r.labels, dtype=int).reshape(N, -1)
        G = np.atleast_2d(np.asarray(r.gateways, dtype=object))
        for ki, k in enumerate(K_LIST):
            exact = np.array_equal(labels[k], L[:, ki])
            part = adjusted_rand_score(labels[k], L[:, ki]) == 1.0
            counts["labels_exact"] += exact
            counts["labels_same_partition"] += part
            totals["labels_exact"] += 1
            totals["labels_same_partition"] += 1
            if not exact:
                diffs.append((trial, k, "labels", "same partition" if part else "different partition"))
            for mi, m in enumerate(methods):
                ref = [int(v) - 1 for v in np.atleast_1d(G[ki, mi])]
                same = sorted(gateways[(k, m)]) == sorted(ref)
                counts["gateways"] += same
                totals["gateways"] += 1
                if not same:
                    diffs.append((trial, k, m, gateways[(k, m)], ref))
            S = np.atleast_2d(np.asarray(r.sensors, dtype=object))
            D = np.atleast_2d(np.asarray(r.dest, dtype=object))
            for ni, n in enumerate(n_range):
                counts["sensors"] += sensors[(k, n)] == [int(v) - 1 for v in np.atleast_1d(S[ki, ni])]
                counts["dest"] += dest[(k, n)] == [int(v) - 1 for v in np.atleast_1d(D[ki, ni])]
                totals["sensors"] += 1
                totals["dest"] += 1
        P = np.atleast_1d(np.asarray(r.periods, dtype=object))
        for ni, n in enumerate(n_range):
            counts["periods"] += list(periods[n]) == [int(v) for v in np.atleast_1d(P[ni])]
            totals["periods"] += 1
    summary = {"phase": "V5a", "matlab_version": str(meta.matlab_version), "passed": counts, "totals": totals,
               "differences": diffs,
               "verdict": "PASS" if all(counts[k] == totals[k] for k in counts if k != "labels_exact") else "FAIL"}
    save_summary("v5_mg_generation", summary)
    for k in counts:
        print(f"{k:24s} {counts[k]}/{totals[k]}")
    print("differences:", diffs[:10])
    print("Verdict:", summary["verdict"])


if __name__ == "__main__":
    main()
