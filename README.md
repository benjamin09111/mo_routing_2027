# Minimal-overlap routing for EDF-schedulable TSCH networks

This repository holds the code, data and software of a study on routing for industrial wireless networks based on TSCH (Time-Slotted Channel Hopping), as used by WirelessHART and 6TiSCH. In these networks, routes that share nodes create transmission conflicts that make flows miss their deadlines. The study compares three routing algorithms under an EDF (earliest deadline first) schedulability test:

- **SP:** shortest path, the baseline.
- **MO:** minimal-overlap routing (Gutiérrez Gaitán et al., NG-RES 2021).
- **MO-ACS:** MO refined with an Ant Colony System, the method proposed here.

A fourth algorithm, **K-SP** (Yen's K shortest paths with greedy selection and local search), was also evaluated as a simpler alternative (Stage 7). It beats MO but not MO-ACS, so it was not developed further.

The repository has three parts:

1. **Research stages:** the MATLAB implementation and the results that back the paper and thesis.
2. **`tschroute`:** a Python port of that implementation, validated bit for bit against the MATLAB outputs.
3. **TSCH Routing Simulator:** an interactive application built on `tschroute`.

## Repository structure

| Folder | Content | Language |
| --- | --- | --- |
| [`software/`](software/) | **TSCH Routing Simulator** (Streamlit): build a network, route it with SP / MO / MO-ACS, test EDF schedulability, inspect the TSCH schedule, and compare against the precomputed thesis results | Python |
| [`MEJORA-1-mo-sp/`](MEJORA-1-mo-sp/) | Stage 1: replication of SP vs. MO (NG-RES 2021) | MATLAB |
| [`MEJORA-2-mo-phi/`](MEJORA-2-mo-phi/) | Stage 2: sensitivity of MO to the penalty factor ψ | MATLAB |
| [`MEJORA-2.5-mo-milp/`](MEJORA-2.5-mo-milp/) | Stage 2.5: exact minimum overlap (MILP, HiGHS) | MATLAB + Python |
| [`MEJORA-3-mo-aco/`](MEJORA-3-mo-aco/) | Stage 3: MO-ACS | MATLAB |
| [`MEJORA-4-multigateway/`](MEJORA-4-multigateway/) | Stage 4: multi-gateway designation (centrality + spectral clustering) with SP, MO and MO-ACS | MATLAB |
| [`MEJORA-6-python-val/`](MEJORA-6-python-val/) | Stage 6: the `tschroute` engine and its validation against Stages 1–4 | Python |
| [`MEJORA-7-ksp/`](MEJORA-7-ksp/) | Stage 7: K-SP routing (Yen's K shortest paths + local search) against MO and MO-ACS; research only | MATLAB |
| [`scripts_paper/`](scripts_paper/) | Script that draws the paper figures from the stage results | Python |
| [`figuras_paper_en/`](figuras_paper_en/) | Paper figures (English) | PNG |

Each stage folder has its own `README.md` with the method, how to run it, its results and its files.

Some folder names are in Spanish:
- `MEJORA` means improvement (one research stage per folder);
- `IMAGENES-GRAFICOS` means figures;
- `TABLAS` means tables;
- `figuras_paper_en` means paper figures in English.

They were kept because the scripts refer to these paths.

## Quick start: the simulator

Requires Python 3.11 or later.

```bash
cd software
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # Windows
# .venv/bin/python -m pip install -r requirements.txt       # Linux / macOS
.venv/Scripts/streamlit run app.py
```

The application opens at `http://localhost:8501`. See [`software/README.md`](software/README.md) for the features, the tests and the structure of the application.

## Reproducing the results

**MATLAB stages (1–4 and 7).** The stages were run with MATLAB R2026a. Each one starts from its `main/` script, as described in its README.
- Without the Parallel Computing Toolbox, `parfor` loops run serially.
- The stage results are stored next to the code (`*.mat`, `*.csv`), so every figure can be redrawn without running MATLAB again.

**Python scripts** (plots, MILP, validation). Install the pinned research environment from the repository root:

```bash
python -m pip install -r requirements-research.txt
python -m pip install -e MEJORA-6-python-val
```

To regenerate the paper figures in `figuras_paper_en/`, run from the repository root:

```bash
PAPER_LANG=en python scripts_paper/make_paper_figures.py      # PowerShell: $env:PAPER_LANG="en"; python ...
```

## Validation of the Python engine

`tschroute` reproduces the MATLAB results exactly. Achieving this required identifying MATLAB's tie-breaking rule in `shortestpath` and replicating its random stream. The details and the remaining limitations are in [`MEJORA-6-python-val/README.md`](MEJORA-6-python-val/README.md).

| Component | Instances compared | Result |
| --- | --- | --- |
| SP, gateway, Ω, demand and EDF test | 1500 | 100% identical |
| MO | 21,000 routes | 100% identical |
| Exact optimum (MILP) | 3000 | 100% identical |
| MO-ACS (including MATLAB's random stream) | 1500 | 100% identical |
| Multi-gateway generation | 100 topologies | 100% identical |
| NG-RES topology generator | 300 topologies | 100% identical |

## Code metadata

| Nr | Code metadata description | Metadata |
| --- | --- | --- |
| C1 | Current code version | v0.2.0 |
| C2 | Permanent link to code/repository used for this code version | https://github.com/benjamin09111/mo_routing_2027 |
| C3 | Legal code license | MIT License |
| C4 | Code versioning system used | git |
| C5 | Software code languages, tools and services used | Python (Streamlit, Plotly, NumPy, SciPy/HiGHS, NetworkX, pandas); MATLAB R2026a for the reference implementation |
| C6 | Compilation requirements, operating environments and dependencies | Python ≥ 3.11 (tested on Windows 10 with Python 3.13); dependencies pinned in `software/requirements.txt` |
| C7 | If available, link to developer documentation/manual | https://github.com/benjamin09111/mo_routing_2027#readme |
| C8 | Support email for questions | benjamin.morales3@mail.udp.cl |

## Citation

Citation metadata are in [`CITATION.cff`](CITATION.cff); GitHub shows them under "Cite this repository".

## License

MIT License. See [`Licence.txt`](Licence.txt). All the code was written for this study from the descriptions in the cited papers; no third-party code is included.

## Contact

Benjamín Morales, Universidad Diego Portales: benjamin.morales3@mail.udp.cl
