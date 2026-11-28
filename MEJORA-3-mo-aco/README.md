# Stage 3: MO-ACS, minimal-overlap routing refined with an Ant Colony System

MO-ACS (named MO+ACO in this MATLAB code) starts from the MO solution of Stage 1 and lowers the number of overlaps Ω with an Ant Colony System. The test `MO_ACO/tests/test_reproduces_mejora1.m` checks that SP and MO give the same results as in Stage 1.

## Method

| Principle | Source | Use in the routing |
| --- | --- | --- |
| Ants build solutions with P ∝ τ^α·η^β | Ant System (Dorigo, Maniezzo and Colorni, 1996) | Each ant picks one candidate route per flow, in random order. η rewards routes that add few overlaps |
| Pseudo-random proportional rule | ACS (Dorigo and Gambardella, 1997) | q₀ = 0.9 |
| Global update with the best solution only | ACS | ρ = 0.1 |
| Local update | ACS | ξ = 0.1 |
| Initial pheromone τ₀ from a heuristic solution | ACS | τ₀ = 1/(n(1 + Ω_MO)) |
| Local search | ACS | 1-flip descent, plus an exact best-response route (layered Bellman-Ford) that adds new candidates |

The other parameters are β = 2 and 10 ants, the values of Dorigo and Gambardella (1997, Sec. III-D). The candidate routes of each flow are the MO route, the SP route, routes visited by MO, a congestion-weighted Dijkstra route, randomised variants and the best-response route, all within a hop budget of SP + 2 links.

Because the MO route is always a candidate, Ω(MO-ACS) ≤ Ω(MO) on every instance; an `assert` checks this on every trial.

## Protocol

- **Calibration (pilot):** topologies 1–10, used for the ablation, the MILP comparison and the hop-budget sweep.
- **Evaluation:** topologies 11–100, which the calibration never saw.

## How to run

In MATLAB, with the current folder set to `MEJORA-3-mo-aco/MO_ACO`:

```matlab
run('main/main_mo_aco.m')                 % MODE = 'final': topologies 11-100
addpath(genpath(pwd)); test_best_response; test_reproduces_mejora1
```

To draw the figures and the paired summary, run from `MEJORA-3-mo-aco`:

```bash
python MO_ACO/plots/plot_moaco_6plots.py MO_ACO/results_moaco_final.mat IMAGENES-GRAFICOS
python MO_ACO/plots/plot_moaco_tradeoff.py MO_ACO/results_moaco_final.mat IMAGENES-GRAFICOS
python MO_ACO/plots/summarize_moaco.py MO_ACO/results_moaco_final.mat
```

## Results (topologies 11–100, 990 instances, MATLAB R2026a)

- **Overlaps:** −12.4% relative to MO. MO-ACS is strictly better in 30% of the instances and ties in the rest.
- **Route length:** −0.3%.
- **CPU time:** 1.8× that of MO.
- **Schedulability (m = 8):** +3.8 percentage points on average. Where MO is in its transition region, the paired difference with its 95% CI is:

| Scenario | MO | MO-ACS | Difference [95% CI] |
| --- | --- | --- | --- |
| λ = 12, n = 18 | 0.72 | 0.97 | +0.24 [+0.15, +0.33] |
| λ = 12, n = 20 | 0.33 | 0.67 | +0.33 [+0.23, +0.44] |
| λ = 12, n = 22 | 0.04 | 0.24 | +0.20 [+0.12, +0.28] |
| λ = 8, n = 16 | 0.36 | 0.49 | +0.13 [+0.06, +0.20] |

## Files

| Path | Content |
| --- | --- |
| `MO_ACO/results_moaco_final.mat` | Final evaluation (topologies 11–100) |
| `MO_ACO/results_moaco_pilot.mat`, `results_ablation_pilot.mat` | Pilot and ablation (topologies 1–10) |
| `MO_ACO/results_moaco_all100.mat` | Pilot and final runs merged (`plots/merge_pilot_final.py`) |
| `IMAGENES-GRAFICOS/` ("figures") | Final figures; `piloto_topologias_1-10/` holds the pilot and `todas_100_topologias/` all 100 topologies |
