## MO-ACS: Ant Colony System refinement

MO changes all routes simultaneously, guided by a global penalty, and **does not combine routes from different iterations**. MO-ACS searches directly for the **best combination**, selecting one route per flow from a small set of **candidates**.

### Why Ant Colony System?

ACS [11] builds solutions **step by step**, guided by accumulated experience [12]: this matches the selection of routes flow by flow, given those already chosen. In addition, it:
- explicitly balances **exploitation** of what is known and **exploration** of alternatives;
- accommodates a **local search**;
- can be **seeded with MO**, so it never worsens it.

### 1. Candidate routes per flow

All candidates have at most **2 extra hops** over the SP route:
- the MO and SP routes;
- the routes MO visited during its iterations;
- routes that avoid the nodes used by the other flows;
- the **best response**: the route with the fewest overlaps with respect to the other routes, computed exactly with a hop-constrained Bellman-Ford algorithm.

### 2. The colony

Each ant visits the flows in random order and scores candidate $c$ of flow $i$ as $\tau_{ic}\,\eta_{ic}^{\beta}$, with $\beta = 2$:

$$
\eta_{ic}=\frac{1}{1+\Delta\Omega_{ic}}\cdot\frac{h_i^{\min}}{h_{ic}}
$$

$\Delta\Omega_{ic}$ is the number of overlaps the candidate adds to the routes already chosen, and $\tau$ is the **pheromone**, which stores the experience of the colony.

- With probability $q_0 = 0.9$ the highest-scoring candidate is chosen; otherwise a candidate is drawn with probability proportional to its score.
- **Local evaporation:** each choice reduces the pheromone of the selected candidate, to promote diversification.
- **Global update:** at the end of each cycle, only the best solution found so far reinforces its pheromone.

### 3. Local search

**One flow at a time** is moved to its candidate with the fewest overlaps, including its best response, as long as $\Omega$ decreases. New best responses are added to the candidate set.

**Parameters:** those recommended for ACS by Dorigo and Gambardella (1997, p. 56): 10 ants, $\beta=2$, $q_0=0.9$ and evaporation $0.1$. Tuning showed no sensitivity to them. The colony stops when $\Omega=0$ or after 20 cycles without improvement.

### Results (topologies 11–100)

- MO-ACS reduces overlaps by **12.4%** with respect to MO and attains the **exact minimum in 99.6%** of the instances.
- Route length remains virtually unchanged (−0.3%).
- **Schedulability rises by up to 33 percentage points** where MO operates at its limit: for $\lambda = 12$, $n = 20$ it goes from 0.33 to 0.67.
- It takes 1.8 times as long as MO, on the order of seconds per instance, which is acceptable for a computation performed at network design time.

An ablation study shows that most of the gain comes from the **candidate routes and the local search**. The colony contributes in the hardest cases.
