## SP and MO: from shortest paths to minimal overlap

### SP: shortest path

Every flow takes the route with the **fewest hops** to its gateway (Dijkstra with unit weights). It is fast and yields short routes, but it **ignores the other flows**: they all converge through the same nodes near the gateway.

### MO: minimal-overlap routing [7]

MO starts from SP and improves the routes **iteratively**:

1. $\Phi^0$ = SP routes; all edges have weight 1.
2. At each iteration $k = 1, \dots, k_{\max}$:
   - every pair of routes $(i, j)$ adds $\psi\,\delta_{ij}$ to the weight of **every edge incident to their shared nodes**;
   - penalties **accumulate** over pairs and iterations;
   - all routes are recomputed with Dijkstra on the new weights.
3. The solution with the lowest $\Omega$ found is returned; MO stops early if $\Omega = 0$.

Every edge incident to a shared node is penalized, not only the edges in use, because overlaps occur at **nodes**: otherwise a route could re-enter the same node through a different edge.

### The penalty factor $\psi$ (MEJORA-2)

The original work sets $\psi=\lambda/N$, equal to the network density, so that denser networks use a larger step. Sweeping twelve values between 0.001 and 10:

- **Quality is almost insensitive to $\psi$**: between 0.026 and 0.3, the final number of overlaps differs by less than 0.2 on average.
- **Speed follows a U-shaped curve**: $\psi = 0.1$ needs 52.7 iterations on average, compared with about 80 for $\psi = 0.001$ or $\psi = 10$.

Conclusion: $\psi$ is a **speed parameter**, and a fixed value close to 0.1 is a good general choice. That quality does not depend on $\psi$ indicates that what limits MO is its **greedy search**, not the tuning of its step.

### An implementation detail: ties

With $\psi=\lambda/N$, many routes have **identical cost**, and the winner of a tie changes the trajectory of MO in later iterations. The validation (MEJORA-6) identified MATLAB's rule: on an exact tie, the predecessor with the **lowest node id** wins. The engine of this simulator uses that rule, which is why it reproduces MATLAB bit for bit.
