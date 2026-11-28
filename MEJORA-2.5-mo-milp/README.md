# Stage 2.5: exact minimum overlap (MILP)

This stage computes, for every instance, the minimum possible number of overlaps Ω with an exact mixed-integer linear program. It answers two questions:

1. How far MO is from the optimum.
2. How much of that gap MO-ACS (Stage 3) closes.

It also gives the schedulability ceiling: the optimal routes are passed through the same EDF test.

## Model

- **Variables:** one binary variable per flow and directed arc.
- **Constraints:**
  - flow conservation from each sensor to the gateway;
  - in-degree ≤ 1;
  - optionally, a hop budget.
- **Objective:** Ω = Σ_v u_v(u_v − 1)/2, where u_v is the number of routes through node v. It is linearised exactly with tangent cuts.
- **Lexicographic objective:** Ω first, then the number of hops.
- **Variants:**
  - `budget`: the same hop budget as MO-ACS (SP + 2, and never below MO's route);
  - `free`: no hop limit.
- **Solver:** HiGHS, through SciPy.

## How to run

1. **Export the instances in MATLAB.** With the current folder set to `MEJORA-2.5-mo-milp/MO_MILP`:
   ```matlab
   run('main/main_export_milp.m')   % 1500 instances, about 10 min
   ```
2. **Solve the MILPs.** From `MEJORA-2.5-mo-milp` (3000 MILPs, about 30 min):
   ```bash
   python MO_MILP/milp/solve_milp.py MO_MILP/instances_milp_final.mat
   ```
3. **Draw the figures and tables:**
   ```bash
   python MO_MILP/plots/plot_milp_gap.py MO_MILP/instances_milp_final_milp.csv IMAGENES-GRAFICOS
   python MO_MILP/plots/plot_scalability.py
   ```

`solve_milp.py` also recomputes the schedulability test in Python and compares it with MATLAB for SP and MO on every instance. The number of differences was 0.

## Results

The full run solved 1500 instances (topologies 1–100, λ ∈ {4, 8, 12}, n ∈ {6, 10, 14, 18, 22}), all to optimality. The reported set is topologies 11–100, because MO-ACS was calibrated on topologies 1–10.

- **MO** reaches the minimum in 62.8% of the instances. It has 12.2% more overlaps than the minimum, and 43.2% more for λ = 12.
- **MO-ACS** reaches the minimum in 99.6% of the instances. The remaining ones are one overlap away.
- **Hop budget:** the budgeted minimum equals the free minimum in 99.2% of the instances.
- **Scalability:** for N = 66 the MILP takes a median of 1.3 s and MO-ACS 5.7 s. Up to N = 200 the MILP grows 77×, against 7× for MO-ACS, and at N = 200, n = 60 it did not prove optimality within 120 s in 2 of 5 instances.

## Files

| Path | Content |
| --- | --- |
| `MO_MILP/instances_milp_final.mat` | 1500 exported instances: graph, sensors, periods, SP/MO/MO-ACS results |
| `MO_MILP/instances_milp_final_milp.csv` | Exact minimum and its schedulability, one row per instance and variant |
| `MO_MILP/instances_scal_final.*` | Scalability study (40 instances, N up to 200) |
| `MO_MILP/*_test*` | Quick test runs (not reported) |
| `TABLAS/` ("tables") | `gap_summary.csv`, `scalability_summary.csv` |
| `IMAGENES-GRAFICOS/` ("figures") | Overlaps vs. optimum, gap to the optimum, schedulability ceiling, scalability |
