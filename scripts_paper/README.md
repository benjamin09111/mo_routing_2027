# Paper figures

These scripts draw the figures of the paper from the results stored in the stage folders. No experiment is re-run.

| File | Content |
| --- | --- |
| `make_paper_figures.py` | Draws every figure at the IEEE two-column size and prints the numbers quoted in the text |
| `export_example_instance.m` | Exports the SP, MO and MO-ACS routes of one instance (λ = 8, n = 14, topology 81) for the illustrative figure |
| `example_instance.mat` | Output of `export_example_instance.m` |

## How to run

From the repository root, with `requirements-research.txt` installed:

```bash
PAPER_LANG=en python scripts_paper/make_paper_figures.py      # PowerShell: $env:PAPER_LANG="en"; python scripts_paper/make_paper_figures.py
```

`PAPER_LANG=en` writes the figures to `figuras_paper_en/`. Without it, the Spanish versions are written to `figuras_paper/`. Both versions come from the same data and layout; only the text is translated.

To regenerate `example_instance.mat` in MATLAB, also from the repository root:

```matlab
addpath(genpath('MEJORA-3-mo-aco/MO_ACO'));
export_example_instance(8, 14, 81, 'scripts_paper/example_instance.mat')
```

## Data sources

| Figure | Source |
| --- | --- |
| `fig_6clave.png` | `MEJORA-3-mo-aco/MO_ACO/results_moaco_final.mat` (topologies 11–100) |
| `fig_psi.png` | `MEJORA-2-mo-phi/MO_PHI/results_psi_analysis.mat` |
| `fig_milp.png` | `MEJORA-2.5-mo-milp/MO_MILP/instances_milp_final_milp.csv` (topologies 11–100) |
| `fig_tradeoff.png` | `MEJORA-3-mo-aco/MO_ACO/results_moaco_pilot.mat` (topologies 1–10) |
| `fig_ejemplo.png` | `scripts_paper/example_instance.mat` |
| `fig_demanda.png` | `MEJORA-3-mo-aco/MO_ACO/results_moaco_final.mat` |
| `fig_escalabilidad.png` | `MEJORA-2.5-mo-milp/MO_MILP/instances_scal_final_milp.csv` |
