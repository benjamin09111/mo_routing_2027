## EDF schedulability: do all flows meet their deadlines?

Under **EDF** (*Earliest Deadline First*), in every slot the packet whose deadline expires first is transmitted first. A network is **schedulable** if, in the worst case, the **demand** for work in an interval does not exceed the available slots. The $m$ channels play the role of processors in a multiprocessor analysis [8].

### Component 1: channel contention

The work that must be served within the interval: jobs that arrive **and expire** in it. It is based on the demand-bound function (DBF) [9]:

$$
\mathrm{Cont}(\ell)=\frac{1}{m}\sum_{i} \max\!\left(0,\left\lfloor \frac{\ell-D_i}{T_i}\right\rfloor+1\right) C_i
$$

It is divided by $m$ because the $m$ channels share the transmissions.

### Component 2: transmission conflicts

If two routes share a node, their transmissions at that node cannot take place simultaneously. Each shared node can delay a flow by up to three slots [4]:

$$
\mathrm{Conf}(\ell)=\sum_{i\neq j} \Delta_{ij}\,\max\!\left(\left\lceil \frac{\ell}{T_i}\right\rceil,\left\lceil \frac{\ell}{T_j}\right\rceil\right),
\qquad \Delta_{ij} = 3\,\delta_{ij}
$$

Here $\delta_{ij}=|\phi_i\cap\phi_j|$ is the number of nodes shared by routes $i$ and $j$, **excluding the gateway**. The conflict term is **not divided by $m$**: adding channels does not reduce it. In the ESL model, $\Delta_{ij}$ is computed over shared segments (see *Multiple gateways*).

### The test

$$
\boxed{\;\mathrm{Cont}(H)+\mathrm{Conf}(H)\le H\;}
$$

Evaluating the test at the hyperperiod $\ell = H$ suffices: with harmonic periods and implicit deadlines, the *forced-forward* bound coincides with the DBF at that point [10]. The test is **sufficient**: if it holds, every deadline is guaranteed under the model.

### Why an overlap between frequent flows weighs so much

A flow of period 16 is activated $128/16 = 8$ times in the hyperperiod; a flow of period 128, only once. A node shared by two flows of period 16 adds $3 \cdot 8 = 24$ conflict slots per ordered pair, eight times more than a node shared by two flows of period 128.

Try the calculator below. In the simulator, the **Demand per flow** tab shows the contribution of each flow.
