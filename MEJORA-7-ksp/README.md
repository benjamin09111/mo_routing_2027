# Stage 7: K-SP routing against MO and MO-ACS

This stage asks whether a K-shortest-paths routing improves on MO, and whether it reaches MO-ACS with a simpler method. K-SP generates the K shortest loopless routes of each flow and then picks one route per flow with few overlaps.

The protocol, instances and metrics are those of Stages 1–3. SP, MO and MO-ACS are re-run in the same experiment, and their results are identical, instance by instance, to the stored results of Stage 3.

## Algorithm

K-SP pursues the same objective as MO and MO-ACS: minimise Ω (overlaps between routes), with ties broken by the number of hops. It is deterministic and works in three steps.

1. **Candidates.** For each flow, the K shortest loopless routes in hops (Yen, 1971) are generated, keeping only routes with at most SP + 2 links. This is the same hop budget as MO-ACS and the MILP. The SP route is always the first candidate.
2. **Greedy selection.** Flows are taken in index order, and each takes the candidate that adds the fewest overlaps to the routes already chosen.
3. **Local search.** Each flow switches to its least-overlapping candidate whenever that strictly improves (Ω, hops). This repeats until nothing improves.

Unlike MO-ACS, K-SP does not start from MO, so it does not guarantee Ω ≤ Ω_MO on every network.

`MO_KSP/tests/test_yen.m` checks the Yen implementation against exhaustive enumeration (`allpaths`) on 150 random graphs. It passes on all of them.

**References.**
- J. Y. Yen, "Finding the K Shortest Loopless Paths in a Network", *Management Science* 17(11):712–716, 1971, doi:10.1287/mnsc.17.11.712.
- Yu et al., arXiv:2312.12687, Sec. 5.3.1 (summary of Yen's algorithm).

## Calibration (topologies 1–10)

Variants were selected by the lowest total Ω, the objective of all three methods. The grid covered:

- K ∈ {2, …, 256};
- two greedy orders (index order and longest first);
- greedy selection with and without local search.

Findings:

- **Local search is essential.** Without it, K-SP is worse than MO for every K.
- **Ω stops improving at K = 128.**
- **Chosen configuration:** K = 128, index order, local search, hop budget SP + 2.

## Results (topologies 11–100, 2970 instances)

| Method | Ω / Ω_MO | Schedulability (m = 8) | Instances at the exact minimum (MILP) | Mean CPU time |
| --- | --- | --- | --- | --- |
| MO | 1.000 | 0.645 | 62.8% | 551 ms |
| MO-ACS | 0.876 | 0.683 | 99.6% | 978 ms |
| **K-SP** | **0.931** | **0.672** | **80.3%** | **456 ms** |

Paired differences, as mean with 95% CI:

| Comparison | Ω | Schedulability (m = 8) |
| --- | --- | --- |
| K-SP − MO | −0.287 [−0.323, −0.250] | +0.028 [+0.020, +0.035] |
| K-SP − MO-ACS | +0.226 [+0.204, +0.247] | −0.010 [−0.017, −0.004] |

- **Against MO.** K-SP beats MO on average, but the gain depends on density:
  - for λ = 4 it equals MO in Ω (ratio 1.002);
  - for λ = 12 it reduces Ω by 46%.
  - It is worse than MO on 9.2% of the instances.
- **Against MO-ACS.** K-SP does not reach it: it is better in 1 of 2970 instances, equal in 84% and worse in 16%. This supports the need for the ant colony.
- **CPU time.** K-SP is 4× faster than MO for λ = 4, but slower than MO for λ = 12, where many routes fit in the hop budget.

## Status

This stage is research only. K-SP was not ported to Python, extended to several gateways or added to the simulator. It shows that a simpler candidate-plus-local-search method beats MO but not MO-ACS. MO-ACS is the method developed in full: validated in Python, extended to multiple gateways and included in the software.

## How to run

MATLAB, from `MEJORA-7-ksp/MO_KSP`:

```matlab
addpath(genpath(pwd)); test_yen
setenv('KSP_MODE', 'final'); run('main/main_ksp.m')   % modes: smoke, calibration, calibration2, final (~20 min)
```

Python, from `MEJORA-7-ksp`:

```bash
python MO_KSP/plots/analyze_ksp.py MO_KSP/results_ksp_final.mat TABLAS
python MO_KSP/plots/plot_ksp_6plots.py MO_KSP/results_ksp_final.mat IMAGENES-GRAFICOS
python MO_KSP/plots/plot_ksp_calibration.py MO_KSP/results_ksp_calibration.mat MO_KSP/results_ksp_calibration2.mat IMAGENES-GRAFICOS/calibracion_topologias_1-10
python MO_KSP/plots/plot_ksp_cpu_gap.py MO_KSP/results_ksp_final.mat IMAGENES-GRAFICOS
```

## Files

| Path | Content |
| --- | --- |
| `MO_KSP/routing/yen_k_shortest_paths.m`, `build_ksp_candidates.m`, `run_ksp_routing.m` | K-SP |
| `MO_KSP/config/config_ksp.m` | Calibrated parameters |
| `MO_KSP/experiments/run_single_trial_ksp.m`, `run_experiment_suite_ksp.m` | SP, MO, MO-ACS and K-SP on the same instance |
| `MO_KSP/main/main_ksp.m` | Smoke, calibration and final runs |
| `MO_KSP/results_ksp_*.mat` | Raw results |
| `TABLAS/` (tables) | Method summary, paired differences, gap to the MILP |
| `IMAGENES-GRAFICOS/` (figures) | The six canonical figures with four methods, CPU time (`fig9`), share of instances at the exact minimum (`fig10`) and the calibration figure |
| Rest of `MO_KSP/` | Unchanged copy of the Stage 3 code |
