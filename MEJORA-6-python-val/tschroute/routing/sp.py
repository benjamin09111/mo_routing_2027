"""Hop-count shortest-path (SP) routing, baseline of NG-RES 2021.

Port of MATLAB routing/run_shortest_path_routing.m with sp_method = 'dijkstra'.
"""

from __future__ import annotations

from ..graph import Graph


def shortest_path_routing(graph: Graph, sensors, destinations) -> list[list[int]]:
    """One hop-count shortest route per sensor.

    destinations: a single gateway (int) or one destination per sensor.
    """
    if isinstance(destinations, int):
        destinations = [destinations] * len(sensors)
    return [graph.shortest_path(int(s), int(d)) for s, d in zip(sensors, destinations)]
