"""Multi-gateway designation (MEJORA-4; ESL 2023 and WFCS 2021).

Ports of MEJORA-4-multigateway/MG/multigateway/*.m:
  generate_mg_topology.m     -> mg_topology
  njw_spectral_clustering.m  -> njw_spectral_clustering (own k-means++)
  designate_gateways.m       -> designate_gateways
  assign_gateways.m          -> assign_gateways
All random draws use a MatlabRandStream in MATLAB's order. Node ids are 0-based;
cluster labels are 1..k as in MATLAB.
"""

from __future__ import annotations

import numpy as np

from .graph import Graph
from .rng import MatlabRandStream
from .topology import centrality_scores

GATEWAY_METHODS = ("random", "degree", "betweenness", "closeness", "eigenvector")


def connected_bins(num_nodes: int, edges) -> np.ndarray:
    """MATLAB conncomp: component id 1, 2, ... in order of each component's lowest node."""
    adj = [[] for _ in range(num_nodes)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    bins = np.zeros(num_nodes, dtype=int)
    c = 0
    for s in range(num_nodes):
        if bins[s]:
            continue
        c += 1
        bins[s] = c
        stack = [s]
        while stack:
            u = stack.pop()
            for v in adj[u]:
                if not bins[v]:
                    bins[v] = c
                    stack.append(v)
    return bins


def mg_topology(num_nodes: int, density: float, mode: str, stream: MatlabRandStream) -> Graph:
    """Random topology of the ESL setup: Bernoulli(density) matrix, triu or OR symmetrization,
    then each extra component is linked to a random node of component 1."""
    # MATLAB rand(s, N, N) fills the matrix column by column.
    A = stream.rand(num_nodes * num_nodes).reshape((num_nodes, num_nodes), order="F") < density
    np.fill_diagonal(A, False)
    if mode == "triu":
        A = np.triu(A, 1)
        A = A | A.T
    elif mode == "or":
        A = A | A.T
    else:
        raise ValueError(f"unknown topology mode: {mode}")
    edges = {(int(u), int(v)) for u, v in zip(*np.nonzero(np.triu(A, 1)))}
    bins = connected_bins(num_nodes, edges)
    while bins.max() > 1:
        main_nodes = np.flatnonzero(bins == 1)
        for c in range(2, bins.max() + 1):
            comp = np.flatnonzero(bins == c)
            u = int(main_nodes[stream.randi(main_nodes.size) - 1])
            v = int(comp[stream.randi(comp.size) - 1])
            edges.add((min(u, v), max(u, v)))
        bins = connected_bins(num_nodes, edges)
    return Graph(num_nodes, np.array(sorted(edges), dtype=int).reshape(-1, 2))


def _pdist2_sq(X: np.ndarray, C: np.ndarray) -> np.ndarray:
    D = (X**2).sum(axis=1)[:, None] + (C**2).sum(axis=1)[None, :] - (2 * X) @ C.T
    return np.maximum(D, 0)


def _kmeans_pp(X: np.ndarray, k: int, stream: MatlabRandStream):
    N = X.shape[0]
    C = np.zeros((k, X.shape[1]))
    C[0] = X[stream.randi(N) - 1]
    for c in range(1, k):
        d2 = _pdist2_sq(X, C[:c]).min(axis=1)
        if d2.sum() <= 0:
            C[c] = X[stream.randi(N) - 1]
        else:
            p = np.cumsum(d2) / d2.sum()
            C[c] = X[int(np.flatnonzero(stream.rand() <= p)[0])]
    labels = np.zeros(N, dtype=int)
    for _ in range(200):
        D = _pdist2_sq(X, C)
        new_labels = D.argmin(axis=1) + 1
        dmin = D[np.arange(N), new_labels - 1]
        for c in range(1, k + 1):
            members = new_labels == c
            if members.any():
                C[c - 1] = X[members].mean(axis=0)
            else:  # re-seed an empty cluster with the farthest point
                far = int(np.argmax(dmin))
                C[c - 1] = X[far]
                new_labels[far] = c
                dmin[far] = 0
        if np.array_equal(new_labels, labels):
            break
        labels = new_labels
    D = _pdist2_sq(X, C)
    inertia = float(D[np.arange(N), labels - 1].sum())
    return labels, inertia


def spectral_embedding(graph: Graph, k: int) -> np.ndarray:
    """Rows of the k smallest eigenvectors of the normalized Laplacian, unit-normalized (NJW)."""
    N = graph.num_nodes
    A = np.zeros((N, N))
    A[graph.edges[:, 0], graph.edges[:, 1]] = 1
    A[graph.edges[:, 1], graph.edges[:, 0]] = 1
    deg = A.sum(axis=1)
    dm = 1 / np.sqrt(deg)
    L = (dm[:, None] * (np.diag(deg) - A)) * dm[None, :]
    L = (L + L.T) / 2
    vals, vecs = np.linalg.eigh(L)
    U = vecs[:, np.argsort(vals, kind="stable")[:k]]
    return U / np.maximum(np.sqrt((U**2).sum(axis=1)), np.finfo(float).eps)[:, None]


def njw_spectral_clustering(graph: Graph, k: int, stream: MatlabRandStream, num_restarts: int = 10) -> np.ndarray:
    """Cluster labels 1..k (Ng-Jordan-Weiss), best of num_restarts k-means++ runs."""
    if k == 1:
        return np.ones(graph.num_nodes, dtype=int)
    U = spectral_embedding(graph, k)
    best, labels = np.inf, np.ones(graph.num_nodes, dtype=int)
    for _ in range(num_restarts):
        lab, inertia = _kmeans_pp(U, k, stream)
        if inertia < best:
            best, labels = inertia, lab
    return labels


def designate_gateways(graph: Graph, labels: np.ndarray, method: str, k: int, stream: MatlabRandStream) -> list[int]:
    """One gateway per cluster: its most central node (centrality on the cluster subgraph),
    or k random nodes for method 'random'."""
    if method == "random":
        return [int(v) for v in stream.randperm_k(graph.num_nodes, k)]
    gateways = []
    for c in range(1, k + 1):
        nodes = np.flatnonzero(labels == c)
        if nodes.size == 1:
            gateways.append(int(nodes[0]))
            continue
        index = {int(v): t for t, v in enumerate(nodes)}
        sub_edges = [(index[u], index[v]) for u, v in graph.edges if u in index and v in index]
        sub = Graph(nodes.size, np.array(sub_edges, dtype=int).reshape(-1, 2))
        score = centrality_scores(sub, method)
        score[~np.isfinite(score)] = -np.inf
        gateways.append(int(nodes[int(np.argmax(score))]))
    return gateways


def assign_gateways(sensors, gateways, labels, mode: str = "cluster", graph: Graph | None = None,
                    stream: MatlabRandStream | None = None) -> list[int]:
    """Destination gateway of each sensor: its cluster's gateway (MEJORA-4 setting),
    the nearest gateway in hops, or a random gateway."""
    if mode == "cluster":
        return [int(gateways[labels[s] - 1]) for s in sensors]
    if mode == "nearest":
        out = []
        for s in sensors:
            d = [len(graph.shortest_path(int(s), int(g))) - 1 for g in gateways]
            out.append(int(gateways[int(np.argmin(d))]))
        return out
    if mode == "random":
        return [int(gateways[i - 1]) for i in stream.randi(len(gateways), len(sensors))]
    raise ValueError(f"unknown assignment mode: {mode}")
