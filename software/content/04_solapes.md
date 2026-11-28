## Overlaps $\Omega$: what routing controls

The goal of routing is to select **one route per flow** that minimizes the **total number of overlaps**:

$$
\Omega=\sum_{i<j}\delta_{ij}
$$

Ties are broken by the **total number of hops**.

An equivalent form, used by the integer program, counts per node. If $u_v$ is the number of routes through node $v$ (gateways excluded), each pair of those routes contributes one overlap:

$$
\Omega=\sum_{v} \binom{u_v}{2} = \sum_v \frac{u_v\,(u_v-1)}{2}
$$

This is why, in the simulator, a red node labelled «3» adds $3 \cdot 2 / 2 = 3$ to $\Omega$.

### Why minimize $\Omega$ rather than schedulability directly?

- $\Omega$ is **the part of the demand that routing controls**: conflicts grow with overlaps.
- Schedulability is **binary** for each instance: a network either meets or fails the test. It cannot tell which of two failing solutions is closer to passing; $\Omega$ can.

Minimizing $\Omega$ **approximates schedulability well**, but it is **not equivalent** to maximizing it, because overlaps between frequent flows weigh more. This explains why, in one scenario, MO-ACS exceeds the ceiling of the minimum number of overlaps ($\lambda = 8$, $n = 18$: 0.20 versus 0.17).
