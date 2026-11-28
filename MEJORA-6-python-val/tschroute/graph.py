"""Undirected network graph and the shortest-path solver shared by SP and MO.

The Dijkstra implementation reproduces the tie-breaking of MATLAB
``shortestpath(G, s, t, 'Method', 'positive')``: the search starts at the
sensor, and a node's predecessor is replaced when the tentative distance is
strictly smaller OR exactly equal (same double) with a smaller predecessor id.
In other words, among equal-cost paths MATLAB keeps the lowest-id predecessor,
regardless of the order in which nodes are settled.

Evidence (MEJORA-6, phase V2, see README.md): with MATLAB's own
edge weights at every MO iteration (matlab/trace_mo.m), this rule reproduces
6400/6400 traced Dijkstra calls and 21000/21000 SP routes. The plain
"strict improvement only" rule reproduces SP but only 6318/6400 traced calls,
which made the MO trajectories diverge after a few iterations.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Graph:
    """Undirected graph with nodes 0..num_nodes-1 and a fixed edge order."""

    num_nodes: int
    edges: np.ndarray  # shape (E, 2), int, u < v, lexicographic order
    adjacency: list[list[tuple[int, int]]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        edges = np.asarray(self.edges, dtype=int).reshape(-1, 2)
        edges = np.sort(edges, axis=1)
        order = np.lexsort((edges[:, 1], edges[:, 0]))
        self.edges = edges[order]
        self.adjacency = [[] for _ in range(self.num_nodes)]
        for e, (u, v) in enumerate(self.edges):
            self.adjacency[u].append((int(v), e))
            self.adjacency[v].append((int(u), e))

    @property
    def num_edges(self) -> int:
        return int(self.edges.shape[0])

    def neighbors(self, u: int) -> list[int]:
        return [v for v, _ in self.adjacency[u]]

    def degree(self) -> np.ndarray:
        return np.array([len(a) for a in self.adjacency], dtype=int)

    def is_connected(self) -> bool:
        if self.num_nodes == 0:
            return True
        seen = {0}
        stack = [0]
        while stack:
            u = stack.pop()
            for v, _ in self.adjacency[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        return len(seen) == self.num_nodes

    def shortest_path(self, source: int, target: int, weights: np.ndarray | None = None) -> list[int]:
        """Weighted shortest path source -> target (unit weights if None)."""
        w = np.ones(self.num_edges) if weights is None else weights
        dist = {source: 0.0}
        pred: dict[int, int | None] = {source: None}
        done: set[int] = set()
        heap = [(0.0, source)]
        while heap:
            du, u = heapq.heappop(heap)
            if u in done:
                continue
            done.add(u)
            if u == target:
                break
            for v, e in self.adjacency[u]:
                if v in done:
                    continue
                nd = du + w[e]
                old = dist.get(v, float("inf"))
                if nd < old or (nd == old and u < pred[v]):
                    dist[v] = nd
                    pred[v] = u
                    heapq.heappush(heap, (nd, v))
        if target not in pred:
            raise ValueError(f"node {target} is not reachable from {source}")
        path = [target]
        while pred[path[-1]] is not None:
            path.append(pred[path[-1]])
        return path[::-1]
