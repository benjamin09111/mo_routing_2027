"""Network topologies and gateway designation.

* ``gateway_by_centrality`` ports MATLAB topology/select_gateway.m: the node with
  the maximum centrality score, first index on ties.
* ``random_topology`` generates a new connected random graph with the same
  procedure as MATLAB generate_random_topology.m (sprand -> triu -> symmetric,
  then joins components). Python and MATLAB random streams differ, so this
  generator is validated in distribution, not instance by instance (phase V6).
"""

from __future__ import annotations

import networkx as nx
import numpy as np

from .graph import Graph

CENTRALITIES = ("betweenness", "degree", "closeness", "eigenvector")


def to_networkx(graph: Graph) -> nx.Graph:
    g = nx.Graph()
    g.add_nodes_from(range(graph.num_nodes))
    g.add_edges_from(map(tuple, graph.edges.tolist()))
    return g


def centrality_scores(graph: Graph, method: str = "betweenness") -> np.ndarray:
    """Centrality score of every node with MATLAB ``centrality`` definitions.

    * betweenness: unnormalized, each unordered pair counted once.
    * closeness: (A_i / (N - 1))^2 / C_i, A_i = nodes reachable from i,
      C_i = sum of their distances; 0 for isolated nodes (MATLAB doc; checked
      on a disconnected test graph).
    * eigenvector: per connected component, the principal eigenvector of the
      adjacency normalized to sum 1, scaled by component size / N (reproduces
      MATLAB on a disconnected test graph; equals the usual definition with
      sum-1 normalization when the graph is connected).
    """
    g = to_networkx(graph)
    N = graph.num_nodes
    method = method.lower()
    if method == "betweenness":
        d = nx.betweenness_centrality(g, normalized=False)
        return np.array([d[u] for u in range(N)], dtype=float)
    if method == "degree":
        return graph.degree().astype(float)
    if method == "closeness":
        out = np.zeros(N)
        for u in range(N):
            dist = nx.single_source_shortest_path_length(g, u)
            reach = len(dist) - 1
            total = sum(dist.values())
            if total > 0:
                out[u] = (reach / (N - 1)) ** 2 / total
        return out
    if method == "eigenvector":
        out = np.zeros(N)
        for comp in nx.connected_components(g):
            nodes = sorted(comp)
            if len(nodes) == 1:
                out[nodes[0]] = 1.0 / N
                continue
            A = nx.to_numpy_array(g, nodelist=nodes)
            vals, vecs = np.linalg.eigh(A)
            v = np.abs(vecs[:, np.argmax(vals)])
            out[nodes] = v / v.sum() * len(nodes) / N
        return out
    raise ValueError(f"unsupported centrality: {method}")


def gateway_by_centrality(graph: Graph, method: str = "betweenness") -> int:
    scores = centrality_scores(graph, method)
    scores[~np.isfinite(scores)] = -np.inf
    return int(np.flatnonzero(scores == scores.max())[0])


def random_topology(num_nodes: int, density: float, stream) -> Graph:
    """Port of MATLAB generate_random_topology.m (NG-RES dataset, MEJORA-1..3).

    sprand(N, N, density) -> spones -> triu(., 1) -> A + A', then every extra
    component is linked to a random node of component 1, until connected.
    ``stream`` is a :class:`tschroute.rng.MatlabRandStream`. sprand follows
    toolbox/matlab/sparfun/sprand.m (R2026a): nnz = round(N^2 * density) rows
    then columns drawn with randi, and one rand per distinct position (values
    discarded by spones, but they advance the stream).
    """
    from .multigateway import connected_bins  # local import avoids a cycle

    N = num_nodes
    nnz = int(round(N * N * min(density, 1)))
    rows = stream.randi(N, nnz) - 1 if nnz > 0 else np.zeros(0, dtype=int)
    cols = stream.randi(N, nnz) - 1 if nnz > 0 else np.zeros(0, dtype=int)
    positions = {(int(r), int(c)) for r, c in zip(rows, cols)}
    stream.rand(len(positions))  # sprand's random values (discarded by spones)
    edges = {(min(r, c), max(r, c)) for r, c in positions if r < c}
    bins = connected_bins(N, edges)
    while bins.max() > 1:
        main_nodes = np.flatnonzero(bins == 1)
        for c in range(2, bins.max() + 1):
            comp = np.flatnonzero(bins == c)
            u = int(main_nodes[stream.randi(main_nodes.size) - 1])
            v = int(comp[stream.randi(comp.size) - 1])
            edges.add((min(u, v), max(u, v)))
        bins = connected_bins(N, edges)
    return Graph(N, np.array(sorted(edges), dtype=int).reshape(-1, 2))
