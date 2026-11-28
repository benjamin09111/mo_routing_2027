# TSCH Routing Simulator

An interactive, reproducible simulator for routing and EDF schedulability analysis in industrial wireless networks based on TSCH (Time-Slotted Channel Hopping), as used by WirelessHART and 6TiSCH.

It implements and compares three routing algorithms on the same network:
- **SP**, shortest path (baseline);
- **MO**, minimal-overlap routing (Gutiérrez Gaitán et al., NG-RES 2021);
- **MO-ACS**, an Ant Colony System refinement of MO.

Every algorithm is evaluated with an EDF schedulability test: channel contention plus transmission conflicts, at the hyperperiod.

## Features

- **Simulator** (live computation), a four-step workflow:
  1. **Topology:** NG-RES (`sprand`, λ) or ESL (Bernoulli, d) generator, from a seed or from the thesis dataset.
  2. **Routing:** SP, MO (ψ, k_max) and MO-ACS (hop budget, colony parameters).
  3. **Gateways and flows:** k = 1–5 gateways (centrality, plus spectral clustering for k > 1), n flows, m channels, w slots per hop, conflict model.
  4. **Execution and analysis:**
     - results table per algorithm;
     - route visualization with overlaps highlighted;
     - demand vs H, demand per flow, conflict matrix, node load, convergence and per-flow table;
     - **TSCH schedule:** a slotframe (time slot × channel offset) built by simulating global EDF over one hyperperiod, with half-duplex nodes, w cells per hop and per-flow response times. It is illustrative; the thesis results rely on the analytic test, which is sufficient (pessimistic);
     - export of the configuration and results (JSON), results and schedule cells (CSV) and every figure (SVG).
- **Comparison** (precomputed): the thesis results over 100 topologies, with 95% confidence intervals, paired differences and the exact optimum (MILP) as reference. Values come from the original MATLAB outputs and are never recomputed.
- **Methodology:** the network and flow model, the schedulability test, the algorithms, the validation and the references, with formulas.

## Validated engine

Live computations use the `tschroute` engine ([`../MEJORA-6-python-val`](../MEJORA-6-python-val/)), a Python port of the MATLAB implementation of the research stages. It was validated bit for bit against the MATLAB outputs:

| Component | Instances compared | Result |
| --- | --- | --- |
| SP, gateway, Ω, demand and EDF test | 1500 | 100% identical |
| MO | 21,000 routes | 100% identical |
| Exact optimum (MILP) | 3000 | 100% identical |
| MO-ACS (including MATLAB's random stream) | 1500 | 100% identical |
| Multi-gateway generation | 100 topologies | 100% identical |
| NG-RES topology generator | 300 topologies | 100% identical |

The validation scripts, the MATLAB reference data and the details of each check are in [`../MEJORA-6-python-val`](../MEJORA-6-python-val/).

## Installation

Requirements: Python 3.11 or later. From this folder (`software/`):

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # Windows
# .venv/bin/python -m pip install -r requirements.txt       # Linux / macOS
```

`requirements.txt` pins NumPy, SciPy and NetworkX to the versions used for the validation. The engine is loaded directly from `../MEJORA-6-python-val`, so no extra installation is needed.

## Usage

```bash
.venv/Scripts/streamlit run app.py        # Windows
# .venv/bin/streamlit run app.py          # Linux / macOS
```

The application opens at `http://localhost:8501`.

### Reproducing a thesis instance

In *Simulator → Topology*:
1. Choose «Thesis network» (NG-RES λ ∈ {4, 8, 12}, topology 1–100; or ESL, topology 1–100).
2. Keep the default gateways and flows (n ≤ 16 for NG-RES).

The run is then identical to the MATLAB instance, and the *Gateways & Flows* step reports «Identical to MATLAB».

## Repository structure

```
app.py                       entry point: top bar and navigation
views/                       pages (overview, simulator, comparison, methodology)
simulator/engine.py          one run: topology -> gateways and flows -> routing -> test (no UI)
simulator/tsch.py            constructive EDF slotframe (illustrative TSCH schedule)
simulator/offline.py         precomputed results: filters, means with 95% CI, paired differences
../MEJORA-6-python-val/      validated computation engine tschroute (SP, MO, MO-ACS, MILP, multi-gateway, test)
ui/theme.py                  design tokens (colours, IBM Plex fonts, CSS, Plotly template)
ui/                          network views, charts and layout components
content/                     methodology texts (Markdown + LaTeX)
data/offline/                precomputed MATLAB results + metadata.json (sources, versions, checks)
data/build_offline_data.py   provenance: how the tables were built from the MATLAB outputs
tests/                       smoke tests of every page and invariants of the TSCH schedule
.streamlit/config.toml       theme
```

## Precomputed data

`data/offline/` holds the thesis results as Parquet tables, together with `metadata.json`, which records their sources, MATLAB version and consistency checks. The tables were generated with `data/build_offline_data.py`. That script only **copies** values from the MATLAB outputs; before writing anything, it checks that two independent MATLAB runs agree on the 4500 shared instances, and that the MILP optimum is never above MO-ACS. Its inputs are the result files of the stage folders of this repository (`../MEJORA-2.5-mo-milp`, `../MEJORA-3-mo-aco`, `../MEJORA-4-multigateway`).

## Tests

```bash
.venv/Scripts/python tests/test_simulator_page.py
.venv/Scripts/python tests/test_comparison_page.py
.venv/Scripts/python tests/test_information_page.py
.venv/Scripts/python tests/test_tsch.py
```

## Code metadata

See the [repository README](../README.md#code-metadata).

## License

MIT License. See [`../Licence.txt`](../Licence.txt).

## Contact

Benjamín Morales, Universidad Diego Portales: benjamin.morales3@mail.udp.cl
