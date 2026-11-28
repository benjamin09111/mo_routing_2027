## Network and flow model

### The network

The network is an **undirected graph** $G=(V,E)$:
- nodes are the wireless devices;
- an edge joins two nodes that can communicate directly;
- links are assumed to be **lossless**.

| | NG-RES (single gateway) [7] | ESL (multiple gateways) [13] |
| --- | --- | --- |
| Nodes | $N = 66$ | $N = 75$ |
| Generation | sparse random matrix of density $\lambda/N$ (`sprand`), symmetrized and made connected | every pair of nodes linked with probability $d = 0.1$, symmetrized and made connected |
| Parameter | $\lambda \in \{4, 8, 12\}$ controls the mean degree | $d$ |
| Gateway | the node with the highest **betweenness** centrality [6] | $k$ gateways: spectral clustering + centrality |

If the random matrix leaves isolated components, random links to the main component are added until the network is **connected**.

### The flows

$n$ distinct **sensors** are chosen at random. Each generates a periodic flow $\tau_i=(C_i, D_i, T_i)$ that travels along a route $\phi_i$ of $h_i$ hops to its gateway:

- **Period** $T_i \in \{16, 32, 64, 128\}$ slots, drawn at random. The periods are **harmonic** (each divides the next), as is common in industrial networks.
- **Implicit deadline** $D_i = T_i$: a message must arrive before the next one is generated.
- **Cost** $C_i = w \cdot h_i$ slots, with $w$ slots per hop. In NG-RES, $w = 2$: one attempt and one retransmission, each slot including its acknowledgment [8]. In ESL, $w = 1$.
- **Hyperperiod** $H = \mathrm{lcm}(T_i) = 128$ slots: the whole transmission pattern repeats every $H$ slots.

### Reproducibility

Random **seeds** depend only on the topology, on $\lambda$ (or $k$) and on $n$. All methods therefore solve **exactly the same instances**, which enables **paired** comparisons.

With «Thesis network», the simulator regenerates the thesis topologies bit for bit, thanks to the generator validated against MATLAB (see Validation).
