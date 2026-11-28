# Stage 6: Python engine (`tschroute`) and its validation against MATLAB

`tschroute` is a Python port of Stages 1–4. It is the computation engine of the simulator in `../software`. This folder holds the engine and the scripts that compare it with the MATLAB outputs of Stages 1–4.

## Structure

```
tschroute/            engine (imported by the software)
  graph.py            graph + Dijkstra with MATLAB's tie-breaking rule
  metrics.py          Ω, overlap matrix, hops
  schedulability.py   contention, conflicts and the EDF test at ℓ = H
  topology.py         centralities, gateway, NG-RES random generator
  rng.py              random stream identical to MATLAB's RandStream('mt19937ar')
  multigateway.py     ESL topology, NJW spectral clustering, gateway designation and assignment
  routing/            sp.py, mo.py, milp.py, best_response.py, moacs.py
validation/           one script per phase; reads the MATLAB outputs of Stages 1–4
matlab/               MATLAB scripts that export traces and reference data
results/              outputs: CSV per instance + JSON summary with software versions
```

## Environment

| Software | Version |
| --- | --- |
| Python | 3.13.7 |
| NumPy | 2.3.2 |
| SciPy | 1.16.1 (HiGHS included) |
| NetworkX | 3.5 |
| scikit-learn | used only by `v5_mg_generation.py` |
| MATLAB (reference) | R2026a Update 5 |

Each `results/*_summary.json` records the exact versions. To install the engine, run from the repository root:

```bash
python -m pip install -e MEJORA-6-python-val
```

## How to run

Run from `MEJORA-6-python-val`:

```
python validation/v1_sp_test.py          # ~10 s
python validation/v2_mo.py               # ~1 min (parallel)
python validation/v2_tie_rule.py         # ~1 min; uses results/matlab_mo_trace.mat
python validation/v3_milp.py             # ~16 min (parallel); --sample 30 takes ~20 s
python validation/v4_moacs.py            # ~7 min (parallel); --sample 30 takes ~1 min
python validation/v4_moacs_routes.py     # uses results/matlab_moacs_routes.mat
python validation/v5_mg_generation.py    # ~2 min; uses results/matlab_mg_instances.mat
python validation/v5_mg_routing.py --trials 1-100   # ~2.3 h; --trials 1 takes ~1.5 min
python validation/v6_generators.py       # ~1 min
```

The single-gateway reference is `../MEJORA-2.5-mo-milp/MO_MILP/instances_milp_final.mat`. It holds 1500 instances (λ ∈ {4, 8, 12}, n ∈ {6, 10, 14, 18, 22}, topologies 1–100), each with its graph, gateway, sensors, periods, SP and MO routes and the metrics of SP, MO and MO-ACS.

Each acceptance criterion was fixed before the corresponding run.

## Results

| Phase | Component | Result |
| --- | --- | --- |
| V1 | Gateway, SP, Ω, hops, demand, EDF test | 100% identical (1500 instances, 21,000 SP routes) |
| V2 | MO | 100% identical (21,000 routes), after identifying MATLAB's tie-breaking rule |
| V3 | MILP | 100% (3000 problems: optimal Ω and hops identical) |
| V4 | MO-ACS | 100% identical (1500 instances; routes and internal state in 41 instances) |
| V5a | Multi-gateway generation | 100% identical (100 topologies, clusters, gateways, sensors, periods) |
| V5b | Multi-gateway routing | 100% identical on topology 1 (684 cases); the full run (100 topologies) is pending |
| V6 | Single-gateway generators | Topologies 300/300 and periods 1500/1500 identical; sensors identical for n ≤ 16 |

### V2: MATLAB's tie-breaking rule

The first port, which replaced a predecessor only on strict improvement, reproduced SP exactly but MO only in 892 of 1500 instances.

MO is sensitive to ties. With ψ = λ/66 many routes have exactly the same cost in floating point, and a different choice in one iteration propagates to the following ones.

**Diagnosis.**
- `matlab/trace_mo.m` logged the weights and routes of every iteration in four failing instances.
- The Python weights were bit-identical to MATLAB's up to the first divergence.
- Every divergence was an exact tie resolved differently.

**Identification.** Candidate rules were evaluated on the 6400 traced Dijkstra calls:

| Rule | Traced calls | SP instances |
| --- | --- | --- |
| Strict improvement only | 6318 / 6400 | 1500 / 1500 |
| `<=` with extraction by descending id | 6362 / 6400 | 1500 / 1500 |
| Search from the gateway | 6237 / 6400 | 600 / 1500 |
| **Exact tie → predecessor with the lower id** | **6400 / 6400** | **1500 / 1500** |

**Rule implemented in `tschroute/graph.py`:** the predecessor of a node is replaced if the new distance is strictly smaller, or if it is exactly equal and the new predecessor has a lower id.

### V4: MATLAB's random stream

MO-ACS is randomised. MATLAB seeds it with `RandStream('mt19937ar', 'Seed', trial + 1000·λ + 100000·n)`, which is the same MT19937 generator as NumPy's `RandomState`. The following equivalences were identified:

- `rand` is bit-identical to `random_sample`;
- `randperm(s, n)` equals argsort of n draws;
- `randi(s, k)` equals `ceil(rand·k)` and consumes one draw even when k = 1.

The port then follows the MATLAB statement order, including the tie-breaking of `min` and `sortrows`.

### V5a and V6: further MATLAB details

- **`randperm(s, N, k)` with k ≤ N/4:** a partial Fisher-Yates that fills the hole with the last element.
- **`rand(s, N, N)`:** fills the matrix in column-major order.
- **`conncomp`:** numbers components by their lowest node.
- **Closeness on disconnected graphs:** (reachable/(N − 1))² / sum of distances.
- **Eigenvector centrality on disconnected graphs:** computed per component and scaled by size/N.
- **`sprand`:** replicated from its source; it draws the rows, then the columns, then one value per unique position.

**Limitation.** For N/4 < k < N, MATLAB's `randperm(s, N, k)` uses another algorithm. It consumes exactly 2k draws, but it was not identified. For that case the engine raises `NotImplementedError` rather than silently differing from MATLAB.

This limitation does not affect V1–V4, which use the sensors stored by MATLAB, nor Stage 4, where k ≤ 5 of N = 75. It does not affect the simulator either, since new networks do not need to match MATLAB.
