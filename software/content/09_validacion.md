## Validation: does Python compute the same as MATLAB? (MEJORA-6)

All the thesis results were computed in MATLAB. This simulator runs in Python, so before using it we had to show that the `tschroute` engine **reproduces the MATLAB results**. The acceptance criteria were fixed **before** running each phase.

| Phase | What was validated | Result |
| --- | --- | --- |
| V1 | Gateway, SP routes, $\Omega$, hops, demand and EDF test | **100%** identical (1500 instances; 21,000 routes) |
| V2 | MO | **100%** (21,000 flows), after identifying MATLAB's tie-breaking rule |
| V3 | MILP | **100%** (3000 optima) |
| V4 | MO-ACS, including its internal state | **100%** (1500 instances; routes and candidates in 41) |
| V5 | Multi-gateway generation (topologies, clusters, gateways, sensors) | **100%** (100 topologies) |
| V6 | Random generators (thesis topologies) | **300/300** identical topologies |

### What did not work the first time

**MO matched in only 59% of the instances.**
- A MATLAB trace, iteration by iteration, showed that the weights were bit-identical, and that every difference was an **exact tie** between two routes of equal cost.
- Four tie-breaking rules were tested against 6400 Dijkstra calls from the trace. Only one reproduces all 6400: **on a tie, the predecessor with the lowest id wins**.
- Lesson: MO is sensitive to the tie-breaking rule. Another valid Dijkstra implementation yields different routes with the same average quality.

**MO-ACS uses random numbers.**
- MATLAB's generator (Mersenne Twister) was replicated: `rand`, `randperm`, `randi` and `sprand`, the latter from its source code.
- With it, the colony takes exactly the same decisions as in MATLAB.

### Known limitation

MATLAB's `randperm(n, k)` switches algorithm when $k > n/4$, and that variant was not identified. It affects neither the routing nor this simulator. It only prevents regenerating, from the seed, the sensors of the single-gateway instances with $n \ge 17$.

### What it means for this simulator

- **Simulator:** every network is computed with the validated engine. With «Thesis network», it reproduces the MATLAB instances.
- **Comparison:** it shows the **original** MATLAB results, without recomputing them.
