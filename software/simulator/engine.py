"""One simulator run: topology -> gateways and flows -> routing -> schedulability.

The functions are pure (same inputs, same outputs), so the user interface can
cache them. All random draws use ``MatlabRandStream``: with the thesis seeds a
run reproduces the MATLAB instances exactly (validated in MEJORA-6).
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

import networkx as nx
import numpy as np

from tschroute.graph import Graph
from tschroute.metrics import average_hops, conflict_matrix, overlap_matrix, total_hops, total_overlaps
from tschroute.multigateway import assign_gateways, designate_gateways, mg_topology, njw_spectral_clustering
from tschroute.rng import MatlabRandStream
from tschroute.routing import minimal_overlap_routing, shortest_path_routing
from tschroute.routing.moacs import ACSConfig, mo_acs_routing
from tschroute.schedulability import conflict_demand, contention_demand, route_costs
from tschroute.topology import centrality_scores, random_topology

PERIOD_VALUES = (16, 32, 64, 128)
H = 128
ALGORITHMS = ("SP", "MO", "MO-ACS")
NGRES_LAMBDAS = (4, 8, 12)
MG_BASE = 4_000_000


# --------------------------------------------------------------------------- config
@dataclass(frozen=True)
class TopologyConfig:
    generator: str = "ngres"  # 'ngres' (sprand, lambda) | 'esl' (Bernoulli, d)
    source: str = "random"  # 'random' (seed) | 'thesis' (dataset of the thesis)
    N: int = 66
    lam: float = 8.0  # NG-RES average-degree parameter (density = lam / N)
    density: float = 0.1  # ESL edge probability
    seed: int = 1
    trial: int = 1  # thesis topology number (1-100)


@dataclass(frozen=True)
class FlowConfig:
    k: int = 1  # number of gateways
    centrality: str = "betweenness"
    assignment: str = "cluster"  # sensor -> gateway: 'cluster' | 'nearest'
    n: int = 14
    m: int = 8
    w: int = 2
    delta_mode: str = "worst3"  # 'worst3' (3 * delta, NG-RES) | 'precise' (ESL Eq. 4)
    seed: int = 1


@dataclass(frozen=True)
class RoutingConfig:
    algorithms: tuple[str, ...] = ALGORITHMS
    psi: float = 0.1
    k_max: int = 100
    max_extra_hops: int = 2
    num_ants: int = 10
    max_iter: int = 60
    q0: float = 0.9


# --------------------------------------------------------------------------- topology
def _thesis_ngres(lam: int, trial: int) -> Graph:
    """Topology `trial` of the NG-RES dataset (rng(123), lambda = 4, 8, 12 in sequence)."""
    stream = MatlabRandStream(123)
    for lam_i in NGRES_LAMBDAS:
        for t in range(1, 101):
            g = random_topology(66, lam_i / 66, stream)
            if lam_i == lam and t == trial:
                return g
    raise ValueError("thesis topologies exist for lambda in {4, 8, 12} and trial 1-100")


def build_topology(cfg: TopologyConfig) -> Graph:
    if cfg.generator == "ngres":
        if cfg.source == "thesis":
            return _thesis_ngres(int(cfg.lam), cfg.trial)
        return random_topology(cfg.N, cfg.lam / cfg.N, MatlabRandStream(cfg.seed))
    if cfg.generator == "esl":
        if cfg.source == "thesis":
            return mg_topology(75, 0.1, "triu", MatlabRandStream(MG_BASE + cfg.trial))
        return mg_topology(cfg.N, cfg.density, "triu", MatlabRandStream(cfg.seed))
    raise ValueError(f"unknown generator {cfg.generator}")


def layout(graph: Graph) -> np.ndarray:
    """Deterministic 2-D positions (Kamada-Kawai), shape (N, 2)."""
    g = nx.Graph()
    g.add_nodes_from(range(graph.num_nodes))
    g.add_edges_from(map(tuple, graph.edges.tolist()))
    pos = nx.kamada_kawai_layout(g)
    return np.array([pos[v] for v in range(graph.num_nodes)])


def topology_stats(graph: Graph) -> dict:
    g = nx.Graph()
    g.add_nodes_from(range(graph.num_nodes))
    g.add_edges_from(map(tuple, graph.edges.tolist()))
    deg = graph.degree()
    return {"nodes": graph.num_nodes, "edges": graph.num_edges, "mean_degree": float(deg.mean()),
            "max_degree": int(deg.max()), "connected": nx.is_connected(g),
            "diameter": nx.diameter(g) if nx.is_connected(g) else None}


# --------------------------------------------------------------------------- gateways and flows
@dataclass
class Scenario:
    labels: np.ndarray  # cluster of each node, 1..k
    gateways: list[int]
    sensors: list[int]
    destinations: list[int]
    periods: list[int]
    thesis_instance: bool  # True if sensors/periods reproduce a MATLAB instance


def build_scenario(graph: Graph, topo: TopologyConfig, flows: FlowConfig) -> Scenario:
    N, k, n = graph.num_nodes, flows.k, flows.n
    thesis = topo.source == "thesis"
    trial = topo.trial
    # --- clusters and gateways
    if k == 1:
        labels = np.ones(N, dtype=int)
        if flows.centrality == "random":
            gateways = [int(MatlabRandStream(flows.seed + 7).randi(N) - 1)]
        else:
            scores = centrality_scores(graph, flows.centrality)
            gateways = [int(np.flatnonzero(scores == scores.max())[0])]
    else:
        if thesis and topo.generator == "esl":
            s_lab = MatlabRandStream(MG_BASE + 300_000 + 10 * trial + k)
            s_gw = MatlabRandStream(MG_BASE + 400_000 + 10 * trial + k)
        else:
            s_lab = MatlabRandStream(flows.seed + 300_000 + k)
            s_gw = MatlabRandStream(flows.seed + 400_000 + k)
        labels = njw_spectral_clustering(graph, k, s_lab, 10)
        gateways = designate_gateways(graph, labels, flows.centrality, k, s_gw)
    # --- sensors and periods
    exact = False
    if thesis and topo.generator == "ngres" and k == 1 and n <= (N - 1) / 4:
        s = MatlabRandStream(trial + 1000 * int(topo.lam) + 100000 * n)
        potential = [v for v in range(N) if v not in gateways]
        sensors = [potential[j] for j in s.randperm_k(N - 1, n)]
        periods = [PERIOD_VALUES[i - 1] for i in s.randi(4, n)]
        exact = True
    else:
        if thesis and topo.generator == "esl":
            s_perm = MatlabRandStream(MG_BASE + 100_000 + 1000 * trial + n)
            s_per = MatlabRandStream(MG_BASE + 200_000 + 1000 * trial + n)
            exact = flows.assignment == "cluster"
        else:
            s_perm = MatlabRandStream(flows.seed + 100_000 + n)
            s_per = MatlabRandStream(flows.seed + 200_000 + n)
        perm = s_perm.randperm(N)
        sensors = [int(v) for v in perm if v not in gateways][:n]
        periods = [PERIOD_VALUES[i - 1] for i in s_per.randi(4, n)]
    destinations = assign_gateways(sensors, gateways, labels, flows.assignment, graph=graph)
    return Scenario(labels, gateways, sensors, destinations, periods, exact)


# --------------------------------------------------------------------------- routing
@dataclass
class AlgorithmResult:
    name: str
    routes: list[list[int]]
    omega: int
    hops: int
    avg_hops: float
    contention: float
    conflict: float
    schedulable: bool
    delta: np.ndarray  # conflict factor Delta_ij used by the test
    overlaps: np.ndarray  # shared nodes delta_ij
    time_s: float
    extra: dict = field(default_factory=dict)

    @property
    def demand(self) -> float:
        return self.contention + self.conflict


def _delta(routes, gateways, mode):
    return conflict_matrix(routes, gateways, mode)


def evaluate(name, routes, scen: Scenario, flows: FlowConfig, t: float, extra=None) -> AlgorithmResult:
    costs = route_costs(routes, flows.w)
    delta = _delta(routes, scen.gateways, flows.delta_mode)
    cont = contention_demand(costs, scen.periods, flows.m, H)
    conf = conflict_demand(delta, scen.periods, H)
    return AlgorithmResult(name, routes, total_overlaps(routes, scen.gateways), total_hops(routes),
                           average_hops(routes), cont, conf, cont + conf <= H, delta,
                           overlap_matrix(routes, scen.gateways), t, extra or {})


def acs_seed(topo: TopologyConfig, flows: FlowConfig) -> int:
    if topo.source == "thesis" and topo.generator == "ngres":
        return topo.trial + 1000 * int(topo.lam) + 100000 * flows.n
    if topo.source == "thesis" and topo.generator == "esl":
        return MG_BASE + 600_000 + 1000 * topo.trial + 100 * flows.k + flows.n
    return flows.seed + 600_000 + flows.n


def run_routing(graph: Graph, scen: Scenario, topo: TopologyConfig, flows: FlowConfig,
                routing: RoutingConfig) -> dict[str, AlgorithmResult]:
    out = {}
    t0 = time.perf_counter()
    sp = shortest_path_routing(graph, scen.sensors, scen.destinations)
    t_sp = time.perf_counter() - t0
    if "SP" in routing.algorithms:
        out["SP"] = evaluate("SP", sp, scen, flows, t_sp)
    if "MO" in routing.algorithms or "MO-ACS" in routing.algorithms:
        t0 = time.perf_counter()
        mo = minimal_overlap_routing(graph, sp, scen.sensors, scen.gateways, routing.psi, routing.k_max,
                                     destinations=scen.destinations)
        t_mo = time.perf_counter() - t0
        if "MO" in routing.algorithms:
            out["MO"] = evaluate("MO", mo.paths, scen, flows, t_mo,
                                 {"k_best": mo.k_best, "k_run": mo.k_run, "omega_trace": mo.omega_trace})
        if "MO-ACS" in routing.algorithms:
            cfg = ACSConfig(max_extra_hops=routing.max_extra_hops, num_ants=routing.num_ants,
                            max_iter=routing.max_iter, q0=routing.q0)
            t0 = time.perf_counter()
            res = mo_acs_routing(graph, scen.sensors, scen.gateways, sp, mo, cfg,
                                 MatlabRandStream(acs_seed(topo, flows)), destinations=scen.destinations)
            out["MO-ACS"] = evaluate("MO-ACS", res.paths, scen, flows, t_mo + time.perf_counter() - t0,
                                     {"iters_run": res.iters_run, "omega_trace": res.omega_trace,
                                      "num_candidates": res.num_candidates})
    return out


# --------------------------------------------------------------------------- demand per flow
def flow_contributions(result: AlgorithmResult, scen: Scenario, flows: FlowConfig):
    """Share of each flow in the demand at l = H (the window of the test).

    contention_i = jobs_i(H) * C_i / m, with jobs_i(H) = floor((H - T_i) / T_i) + 1
    conflict_i   = sum_{j != i} Delta_ij * max(ceil(H / T_i), ceil(H / T_j))
    Summing over i gives exactly the contention and conflict demand of the test.
    """
    import math

    costs = route_costs(result.routes, flows.w)
    T = scen.periods
    n = len(T)
    cont = [max(0, math.floor((H - t) / t) + 1) * c / flows.m for c, t in zip(costs, T)]
    conf = [sum(result.delta[i, j] * max(math.ceil(H / T[i]), math.ceil(H / T[j]))
                for j in range(n) if j != i and result.delta[i, j] > 0) for i in range(n)]
    return np.array(cont), np.array(conf)


def run_record(topo, flows, routing, scen: Scenario, results: dict) -> dict:
    """Serializable record of a run (to export and reproduce it)."""
    return {
        "software": "TSCH-EDF simulator (tschroute engine, MEJORA-6)",
        "topology": asdict(topo), "flows": asdict(flows), "routing": asdict(routing),
        "gateways": scen.gateways, "sensors": scen.sensors, "destinations": scen.destinations,
        "periods": scen.periods,
        "results": {k: {"routes": r.routes, "omega": r.omega, "hops": r.hops, "contention": r.contention,
                        "conflict": r.conflict, "demand": r.demand, "schedulable": bool(r.schedulable),
                        "time_s": r.time_s} for k, r in results.items()},
    }
