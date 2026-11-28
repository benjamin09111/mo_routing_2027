# Stage 2: sensitivity of MO to the penalty factor ψ

The NG-RES paper fixes ψ = λ/N and notes that it "can be optimized to provide better (e.g., faster) solutions". This stage measures, for each ψ:

- **Quality:** overlaps Ω, reduction relative to SP, route length and EDF schedulability (m = 8).
- **Speed:** MO iterations until the best known solution of each topology is reached.

It uses the Stage 1 model unchanged; only output fields were added to the MO routine.

## How to run

In MATLAB, with the current folder set to `MEJORA-2-mo-phi/MO_PHI`:

```matlab
run('main/main_mo_phi_analysis.m')   % QUICK_TEST = true runs 5 topologies
```

The full run (100 topologies) takes about one hour and writes `MO_PHI/results_psi_analysis.mat`. To draw the figures, run from `MEJORA-2-mo-phi`:

```bash
python MO_PHI/plots/plot_psi_analysis.py MO_PHI/results_psi_analysis.mat IMAGENES-GRAFICOS
```

## Design

- **Scenarios:**
  - λ ∈ {4, 8, 12};
  - n ∈ {10, 14, 18, 22};
  - 100 topologies;
  - k_max = 100;
  - m = 8.
- **ψ grid:** 0.001, 0.003, 0.01, 0.02605, 4/66, 0.1, 8/66, 12/66, 0.3, 1, 3 and 10.
- **Pairing:** every ψ is evaluated on the same instances.
- **Speed metric (`k_target`):** the first iteration at which MO reaches the best Ω found by any ψ on that topology. If MO never reaches it, the run is censored at k_max = 100.

## Results (100 topologies, MATLAB R2026a)

- **Quality:**
  - Ω is nearly flat for ψ ∈ [0.026, 0.3]: those values differ by at most 0.2 overlaps.
  - Ω degrades for ψ ≤ 0.01 and for ψ ≥ 3.
- **Speed:**
  - The number of iterations has a U shape over ψ.
  - Averaged over the 12 scenarios: ψ = 0.1 takes 52.7 iterations, ψ = λ/N 53–60 and ψ = 0.001 79.5.
- **Choice:** ψ = 0.1 is used as the fixed value in Stage 4.

## Figures (`IMAGENES-GRAFICOS/`)

| File | Content |
| --- | --- |
| `fig1_overlap_reduction_vs_psi.png` | Overlap reduction relative to SP vs. ψ, with 95% CI |
| `fig2_iterations_vs_psi.png` | Iterations to the best known solution, and the share of topologies that reach it |
| `fig3_convergence_vs_iteration.png` | Ω vs. iteration for representative ψ values |
| `fig4_schedulability_vs_psi.png` | EDF schedulability (m = 8) vs. ψ |
