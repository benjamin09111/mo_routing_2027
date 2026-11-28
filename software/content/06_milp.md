## The exact optimum: integer programming (MILP)

To measure **how far MO could improve**, the exact minimum of $\Omega$ is computed with a **mixed-integer linear program**.

**Variables**
- $x_{i,a}\in\{0,1\}$: flow $i$ uses directed arc $a$.
- $u_v$: number of routes through node $v$.

**Constraints**
- Flow conservation: each flow leaves its sensor once and reaches its gateway once, and intermediate nodes have equal inflow and outflow.
- At most one incoming arc per node, which rules out cycles.
- Hop budget (*budget* version): $\sum_a x_{i,a} \le h_i^{SP} + 2$, the same budget as MO-ACS.

**Objective.** $\Omega=\sum_v u_v(u_v-1)/2$ is **convex over the integers**, so it is represented exactly by linear tangent cuts:

$$
w_v \;\ge\; k\,u_v - \frac{k(k+1)}{2}, \qquad k = 1,\dots,n-1
$$

The program minimizes $\sum_v w_v + \varepsilon\cdot\text{hops}$, with $\varepsilon$ small enough that a hop never outweighs an overlap. It is solved with **HiGHS**.

### Results (1350 instances, topologies 11–100)

- All instances were solved to optimality in less than 5 s.
- **MO attains the minimum in 63%** of the cases, and **12.2%** of its overlaps could be avoided.
- The gap grows with load and density: for $\lambda = 12$ it amounts to **43%** of the overlaps of MO, and with $n = 18$ MO is optimal in only 13% of the instances.
- The hop budget is almost never binding: both minima coincide in **99.2%** of the instances.

### Why not always use the MILP?

It requires an optimization solver, and its number of variables grows with the product of the numbers of flows and links. In networks of up to 200 nodes, its running time grows much faster than that of MO-ACS. The MILP is therefore the **reference**, and MO-ACS the practical method.
