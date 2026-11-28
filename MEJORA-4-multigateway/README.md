# Stage 4: multi-gateway designation with SP, MO and MO-ACS

This stage extends the work to several gateways, following Gutiérrez Gaitán et al.:

- **WFCS 2021 (one gateway):** the gateway is the most central node (degree, betweenness, closeness or eigenvector centrality), compared against a random choice.
- **ESL 2023 (k gateways):** NJW spectral clustering splits the network into k clusters, and the most central node of each cluster becomes a gateway.

Each flow is routed to the gateway of its sensor's cluster. All methods share the same instances: topology, clusters, sensors and periods.

## Configuration (`MG/config/config_mg.m`)

| Parameter | Value |
| --- | --- |
| N, edge probability d | 75, 0.1 |
| k | {1, 3, 5} |
| n | 2–30 in steps of 2, then 35–50 in steps of 5 |
| Periods | 2^[4, 7], D = T, H = 128 |
| m, ℓ | 16, H |
| Conflict delay | ESL Eq. 4 (`precise`), w = 1 slot per hop |
| MO | ψ = 0.1 (from Stage 2) |
| MO-ACS | Stage 3 parameters, not re-tuned |
| Topologies | 100 (the paper uses 1000) |

The paper does not state the topology construction, the sensor-to-gateway assignment, w or the Δ model. These were calibrated in phase A on 100 topologies. The selected combination is `triu`, `cluster`, w = 1 and `precise` (`MG/results_phaseA_calibration.mat`).

## How to run

In MATLAB, with the current folder set to `MEJORA-4-multigateway/MG`:

```matlab
addpath(genpath(pwd)); test_multigateway_units
run('main/main_phaseA_calibration.m')   % phase A/B: replication of the ESL figures (SP)
run('main/main_mg_routing.m')           % phase C: SP vs. MO vs. MO-ACS, about 5 h
```

To draw the figures, run from `MEJORA-4-multigateway`:

```bash
python MG/plots/plot_phaseAB.py MG/results_phaseA_calibration.mat IMAGENES-GRAFICOS
python MG/plots/plot_phaseC.py MG/results_mg_routing_final.mat IMAGENES-GRAFICOS
```

## Results

**Phase A, replication of ESL Fig. 1(a).** The table gives the largest n with schedulability ≥ 99%:

| | degree, k = 1 / 3 / 5 | random, k = 1 / 3 / 5 |
| --- | --- | --- |
| Paper | 11 / 17 / 21 | 5 / 5 / 6 |
| This replication | 8 / 13 / 18 | 5 / 6 / 8 |

- **Random gateways:** the replication matches the paper.
- **Degree gateways:** the replication matches the shape and the ordering of the curves, about 3 flows to the left of the paper.
- **Other centralities:** betweenness, closeness and eigenvector stay within ±0.05–0.10 of degree.

**Phase C, routing (topologies 1–100, gateways by degree).** The table gives the largest n with schedulability ≥ 95%:

| k | SP | MO | MO-ACS |
| --- | --- | --- | --- |
| 1 | ≈10 | ≈22 | ≈22 |
| 3 | ≈16 | ≈30 | ≈30 |
| 5 | ≈20 | ≈35 | ≈35 |

- **Capacity:** MO and MO-ACS support 1.7–2.2× more flows than SP, with routes 3–7% longer.
- **MO-ACS versus MO:**
  - On average the gain is small (+0.005 to +0.012).
  - In transition regions it is clear: for k = 3, n = 35, schedulability rises from 0.56 to 0.72.
- **Routing versus centrality:** the choice of centrality matters much less than the routing algorithm.

## Files

| Path | Content |
| --- | --- |
| `MG/multigateway/` | Topology generator, NJW clustering (with its own k-means++), gateway designation and assignment |
| `MG/results_phaseA_calibration.mat` | Phase A/B calibration (100 topologies) |
| `MG/results_mg_routing_final.mat` | Phase C (100 topologies, n up to 50) |
| `MG/results_mg_routing_pilot.mat` | Phase C pilot (topologies 1–10) |
| `IMAGENES-GRAFICOS/` ("figures") | `figA1`, `figB1`, `figC1`–`figC5`; the pilot figures are in `piloto_topologias_1-10/` |
