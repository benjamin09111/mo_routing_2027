## Multiple gateways (MEJORA-4)

With a single gateway, in saturated networks the conflicts exceed the hyperperiod **even at the minimum number of overlaps**: all traffic converges to one point. Distributing it among $k$ gateways helps, and choosing the gateway nodes by **centrality** already improves schedulability [6], [13].

### Gateway designation (ESL 2023 [13])

1. **Spectral clustering (Ng-Jordan-Weiss).** The network is split into $k$ groups using only its connectivity:
   - the $k$ smallest eigenvectors of the normalized Laplacian $L = I - D^{-1/2} A D^{-1/2}$ are computed;
   - each row is normalized;
   - the rows are grouped with k-means++ (10 restarts; the one with the lowest inertia is kept).
2. In each group, the **most central node** becomes a gateway. The centralities are degree, betweenness, closeness and eigenvector, computed on the subgraph of the group.
3. Each sensor sends to the **gateway of its own group**.

### Conflicts over shared segments (ESL Eq. 4)

In this model, the conflict factor between two routes counts **shared segments** (sequences of consecutive nodes common to both routes), not only shared nodes:

$$
\Delta_{ij}=\sum_{q}\min(\mathrm{Len}_q, 3)
$$

The idea is that slots can be reused after three hops. $\mathrm{Len}_q$ is measured in nodes; the paper does not state the unit, so this is a declared assumption of the thesis.

### Results (100 topologies, n up to 50)

| k | SP supports | MO supports | MO-ACS supports |
| --- | --- | --- | --- |
| 1 | ≈ 10 flows | ≈ 22 | ≈ 22 |
| 3 | ≈ 16 | ≈ 30 | ≈ 30 |
| 5 | ≈ 20 | ≈ 35 | ≈ 35 |

The table counts the flows with a schedulability ratio ≥ 95%, with gateways designated by degree.

- **Routing matters more than the choice of centrality.** Centralities differ by ≤ 0.02 in mean schedulability, whereas MO and MO-ACS add between +0.17 and +0.24.
- **One well-routed gateway performs like several poorly routed ones:** MO with 1 gateway (≈ 22 flows) performs like SP with 5 gateways (≈ 20).
- **MO-ACS adds little over MO on average,** but a lot in the transition region: for $k = 3$, $n = 35$ it goes from 0.56 to 0.72.

### Declared assumptions

Some decisions are not specified in the ESL paper and were calibrated against its Fig. 1(a): `triu` symmetrization, sending to the gateway of the sensor's own group, $w = 1$ and $\Delta$ over segments. With them, random designation reproduces the paper. Degree designation preserves the shape, the order of the curves and the gain as $k$ grows, but lies about 3 flows to the left.
