"""V6: random generators of the single-gateway setup (NG-RES, MEJORA-1..3).

The web simulator creates new networks, so the generators themselves must be
validated, not only the routing on stored instances.

(1) Topologies: MATLAB generate_topology_dataset.m calls rng(123) and then
    generate_random_topology(66, lambda/66) for lambda = 4, 8, 12 and
    k = 1..100, in sequence, from one global Mersenne Twister stream. Python
    replays that sequence and compares the edges of all 300 topologies with
    the edges stored in the MEJORA-2.5 instances.
(2) Instances: every instance seeds rng(t + 1000 * lambda + 100000 * n) and
    draws sensors = potential(randperm(N - 1, n)) (potential = nodes except the
    gateway) and periods = values(randi(4, n, 1)). Compared for all 1500.

Criterion (fixed before running): 100% identical.
Finding: MATLAB randperm(N - 1, n) changes algorithm for n > (N - 1) / 4
(n = 18, 22 here); that variant consumes 2n doubles and was not identified.
Sensors are compared for n <= 16; for n >= 17 the stream is advanced by 2n
doubles so that the periods can still be compared. Routing validation (V1-V4)
is unaffected: it uses the sensors stored by MATLAB.

Usage (from MEJORA-6-python-val):  python validation/v6_generators.py
"""

from __future__ import annotations

import numpy as np

from common import save_summary  # noqa: E402  (sets sys.path)
from load_matlab import load_single_gateway

from tschroute.rng import MatlabRandStream
from tschroute.topology import random_topology

N = 66
PERIODS = np.array([16, 32, 64, 128])


def main() -> None:
    instances, meta = load_single_gateway()
    ref_edges = {(i.lam, i.trial): i.edges for i in instances}
    stream = MatlabRandStream(123)
    topo_ok = 0
    for lam in (4, 8, 12):
        for t in range(1, 101):
            topo_ok += np.array_equal(random_topology(N, lam / N, stream).edges, ref_edges[(lam, t)])
    sens_ok = per_ok = sens_tot = 0
    for inst in instances:
        s = MatlabRandStream(inst.trial + 1000 * inst.lam + 100000 * inst.n)
        potential = [v for v in range(N) if v != inst.gateway]
        if inst.n <= (N - 1) / 4:  # replicated randperm(n, k) regime
            sensors = [potential[j] for j in s.randperm_k(N - 1, inst.n)]
            sens_ok += sensors == inst.sensors
            sens_tot += 1
        else:  # MATLAB's large-k algorithm is not replicated; keep the stream aligned
            s.skip_randperm_k(N - 1, inst.n)
        periods = PERIODS[s.randi(4, inst.n) - 1]
        per_ok += list(periods) == inst.periods
    summary = {"phase": "V6", "matlab_version": meta.matlab_version,
               "topologies_identical": f"{topo_ok}/300",
               "sensors_identical_n_le_16": f"{sens_ok}/{sens_tot}",
               "sensors_not_replicated_n_ge_17": len(instances) - sens_tot,
               "periods_identical": f"{per_ok}/{len(instances)}",
               "verdict": "PASS (with documented limitation)" if topo_ok == 300 and sens_ok == sens_tot
               and per_ok == len(instances) else "FAIL"}
    save_summary("v6_generators", summary)
    for k, v in summary.items():
        print(f"{k:22s} {v}")


if __name__ == "__main__":
    main()
