# Stage 1: replication of SP vs. MO (NG-RES 2021)

Replication of the shortest-path (SP) and minimal-overlap (MO) routing comparison of Gutiérrez Gaitán et al. (NG-RES 2021), with the EDF schedulability test for TSCH networks. Stages 2–4 build on this code.

## How to run

In MATLAB, with the current folder set to `MEJORA-1-mo-sp/MO_SP`:

```matlab
run('main/main_experiments_control.m')
```

The script writes `MO_SP/results_control.mat` and the six figures in `MO_SP/figures/`. The Python version of the figures is generated from `MEJORA-1-mo-sp`:

```bash
python MO_SP/plots/plot_paper_ngres_6plots.py MO_SP/results_control.mat IMAGENES-GRAFICOS
```

## Setup

- **Dataset:** 100 random topologies per density λ ∈ {4, 8, 12} (`MO_SP/dataset_topologies.dat`), fixed seeds, sensors and periods.
- **Gateway:** the node with the highest betweenness centrality.
- **Periods and test:** harmonic periods in {16, 32, 64, 128}, D = T, H = 128; the EDF test is evaluated at ℓ = H.
- **MO parameters:** ψ = λ/N, k_max = 100.

## Modelling decisions

Four decisions are configurable in `MO_SP/main/main_experiments_control.m` and `MO_SP/config/config_ngres.m`:

| # | Component | Choice | Rationale |
| --- | --- | --- | --- |
| 1 | MO penalty (`routing/run_minimal_overlap_routing.m`) | +δ·ψ on every edge incident to a shared node (gateway excluded), accumulated across iterations | Ω counts node overlaps. Penalising only the route edges lets Dijkstra re-enter the same node through a neighbouring edge. This rule reproduces Fig. 2 of the paper |
| 2 | SP (`routing/run_shortest_path_routing.m`) | Dijkstra with unit weights | Same solver as MO |
| 3 | Conflict delay (`metrics/compute_conflict_demand_window.m`) | Δ_ij = 3 × number of shared nodes | Worst case of Saifullah et al. (IEEE Trans. Computers), as referenced by the paper |
| 4 | Reported route length (`metrics/compute_average_hops.m`) | nodes (links + 1) | Matches the paper's Fig. 3; C_i = links × w is unchanged |

## Results (100 topologies, MATLAB R2026a)

The paper values are visual readings of its figures (±2% of the axis); n = 22 unless stated.

| Metric | Paper | This replication |
| --- | --- | --- |
| Ω SP, λ = 4 / 8 / 12 | ≈52 / 29 / 22.5 | 50.5 / 26.3 / 18.4 |
| Ω MO, λ = 4 / 8 / 12 | ≈27.5 / 9.5 / 6.5 | 27.6 / 9.7 / 5.6 |
| Route length SP, λ = 4 / 8 / 12 | ≈3.5 / 3.0 / 2.7 | 3.54 / 2.97 / 2.76 |
| Conflict demand MO, λ = 4 / 8 / 12 | ≈850 / 285 / 205 | 853 / 301 / 175 |
| Schedulability MO, λ = 12, m = 8, n = 18 | 0.31 | 0.70 |

The schedulability curves remain about one flow to the right of the paper's curves.

## Known differences

1. **Contention demand:** ours is about 1.4× the paper's value. The paper uses the ff-dbf_ch bound of its reference [6]. We could not obtain that bound's exact formulation, so it was not reconstructed.
2. **SP overlaps for λ = 8 and 12:** they stay 10–18% below the paper. The real mean degree of the topologies (3.86 / 7.43 / 10.81) is slightly below λ, because of duplicate entries in `sprand`.

## Outputs

- `MO_SP/results_control.mat`: aggregated results.
- `IMAGENES-GRAFICOS/` ("figures"): overlaps, route length, conflict demand, contention demand and schedulability versus the number of flows.
