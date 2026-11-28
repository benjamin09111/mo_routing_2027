"""MO-ACS: Ant Colony System refinement of Minimal-Overlap routing (MEJORA-3).

Port of the MATLAB functions (MEJORA-2.5-mo-milp/MO_MILP/routing/):
  build_candidate_paths.m  -> build_candidates
  run_mo_aco_routing.m     -> run_acs
with the configuration of config/config_mo_aco.m (ACSConfig defaults).

The port follows the MATLAB code statement by statement, including the order
of the random draws, so that with :class:`tschroute.rng.MatlabRandStream` and
the same seed the run is identical to MATLAB. Index conventions are 0-based.

Multi-gateway (MEJORA-4 versions of the same files): ``gateways`` may be a set
of nodes, excluded from overlaps and congestion costs, and every flow has its
own destination gateway (``destinations``). With one gateway both versions
are identical.

References: Dorigo & Gambardella (1997), Ant Colony System, IEEE TEVC 1(1),
Sec. III (parameters of Sec. III-D: beta = 2, q0 = 0.9, rho = xi = 0.1, 10 ants);
Dorigo, Maniezzo & Colorni (1996), Ant System, IEEE TSMC-B 26(1).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..graph import Graph
from ..metrics import _gateway_set
from .best_response import best_response_route


@dataclass(frozen=True)
class ACSConfig:
    cand_mu: tuple[float, ...] = (0.5, 1, 2, 4, 8, 16)  # congestion weights of candidate type (b)
    cand_random: int = 10  # randomized congestion-aware routes per flow
    cand_noise: float = 0.5  # multiplicative edge noise U(1, 1 + noise)
    max_candidates: int = 20  # cap of the initial set per flow (MO and SP always kept)
    max_extra_hops: int = 2  # hop budget: links <= links_SP + this
    num_ants: int = 10
    max_iter: int = 60
    stall_iter: int = 20
    alpha: float = 1.0
    beta: float = 2.0
    q0: float = 0.9
    rho: float = 0.1
    xi: float = 0.1
    hop_gamma: float = 1.0
    local_search: str = "all"  # 'all', 'iter_best' or 'none'
    ls_max_passes: int = 10
    best_response: bool = True


@dataclass
class Candidates:
    """Candidate routes of one flow."""

    paths: list[list[int]]
    M: np.ndarray  # K x N incidence (gateway excluded)
    hops: np.ndarray  # K
    source: int
    dest: int
    hop_cap: int

    def add(self, path: list[int], gw: set[int]) -> None:
        row = np.zeros((1, self.M.shape[1]))
        row[0, [v for v in path if v not in gw]] = 1
        self.paths.append(path)
        self.M = np.vstack([self.M, row])
        self.hops = np.append(self.hops, len(path) - 1)


@dataclass
class ACSResult:
    paths: list[list[int]]
    omega: int
    hops: int
    omega_mo: int
    iter_found: int
    iters_run: int
    omega_trace: list[int] = field(default_factory=list)
    num_candidates: list[int] = field(default_factory=list)


def _usage(paths, gw: set[int], N: int) -> np.ndarray:
    u = np.zeros(N)
    for p in paths:
        for v in p:
            if v not in gw:
                u[v] += 1
    return u


def _key(p) -> str:
    return ",".join(map(str, p))


def build_candidates(graph: Graph, sensors, gateways, sp_paths, mo_paths, path_pool,
                     cfg: ACSConfig, stream, adj: np.ndarray, destinations=None) -> list[Candidates]:
    gw = _gateway_set(gateways)
    gw_list = sorted(gw)
    if destinations is None:
        destinations = [gw_list[0]] * len(sensors)
    N = graph.num_nodes
    eu, ev = graph.edges[:, 0], graph.edges[:, 1]
    usage_mo = _usage(mo_paths, gw, N)
    usage_sp = _usage(sp_paths, gw, N)
    mu_max = max(cfg.cand_mu)
    cands = []
    for i, s in enumerate(sensors):
        dest = int(destinations[i])
        hop_cap = (len(sp_paths[i]) - 1) + cfg.max_extra_hops
        pool = [list(mo_paths[i]), list(sp_paths[i])] + [list(p) for p in path_pool[i]]
        bases = [usage_mo - _usage([mo_paths[i]], gw, N), usage_sp - _usage([sp_paths[i]], gw, N)]
        for b in bases:
            for mu in cfg.cand_mu:
                c = mu * b
                c[gw_list] = 0
                w = 1 + (c[eu] + c[ev]) / 2
                pool.append(graph.shortest_path(int(s), dest, w))
        for _ in range(cfg.cand_random):
            b = bases[1] if stream.rand() < 0.5 else bases[0]
            c = stream.rand() * mu_max * b
            c[gw_list] = 0
            noise = 1 + cfg.cand_noise * stream.rand(graph.num_edges)
            w = noise * (1 + (c[eu] + c[ev]) / 2)
            pool.append(graph.shortest_path(int(s), dest, w))
        br, _, _ = best_response_route(adj, bases[0], int(s), dest, hop_cap)
        if br is not None:
            pool.append(br)
        # Deduplicate, keeping the first occurrence (MO first, SP second).
        seen, uniq = set(), []
        for p in pool:
            k = _key(p)
            if k not in seen:
                seen.add(k)
                uniq.append(p)
        pool = uniq
        num_protected = 1 + (_key(pool[0]) != _key(sp_paths[i]))
        hops = [len(p) - 1 for p in pool]
        keep = [h <= hop_cap or k < num_protected for k, h in enumerate(hops)]
        pool = [p for p, k in zip(pool, keep) if k]
        hops = [h for h, k in zip(hops, keep) if k]
        if len(pool) > cfg.max_candidates:
            u_others = usage_mo - _usage([mo_paths[i]], gw, N)
            extra = list(range(num_protected, len(pool)))
            ov = [sum(u_others[v] for v in pool[e] if v not in gw) for e in extra]
            order = sorted(range(len(extra)), key=lambda t: (ov[t], hops[extra[t]]))  # stable, like sortrows
            chosen = list(range(num_protected)) + [extra[t] for t in order[: cfg.max_candidates - num_protected]]
            pool = [pool[k] for k in chosen]
            hops = [hops[k] for k in chosen]
        M = np.zeros((len(pool), N))
        for k, p in enumerate(pool):
            M[k, [v for v in p if v not in gw]] = 1
        cands.append(Candidates(pool, M, np.array(hops, dtype=float), int(s), dest, hop_cap))
    return cands


def _evaluate(a, cands, N):
    u = np.zeros(N)
    hops = 0.0
    for i, c in enumerate(a):
        u = u + cands[i].M[c]
        hops = hops + cands[i].hops[c]
    return float(np.sum(u * (u - 1)) / 2), hops


def _first_lexmin(primary, secondary) -> int:
    """Index of the lexicographic minimum, first on ties (MATLAB sortrows)."""
    return min(range(len(primary)), key=lambda k: (primary[k], secondary[k]))


def _local_search(a, cands, tau, tau0, N, cfg, adj, gw, stream):
    n = len(a)
    u = np.zeros(N)
    for i in range(n):
        u = u + cands[i].M[a[i]]
    for _ in range(cfg.ls_max_passes):
        improved = False
        for i in stream.randperm(n):
            ci = cands[i]
            u_others = u - ci.M[a[i]]
            ov = list(ci.M @ u_others)
            cur = a[i]
            c = _first_lexmin(ov, ci.hops)
            if cfg.best_response:
                p, cost, h = best_response_route(adj, u_others, ci.source, ci.dest, ci.hop_cap)
                if p is not None and (cost < ov[c] or (cost == ov[c] and h < ci.hops[c])):
                    ci.add(p, gw)
                    tau[i] = np.append(tau[i], tau0)
                    c = len(ci.paths) - 1
                    ov.append(cost)
            if ov[c] < ov[cur] or (ov[c] == ov[cur] and ci.hops[c] < ci.hops[cur]):
                a[i] = c
                improved = True
            u = u_others + ci.M[a[i]]
        if not improved:
            break
    return a


def _global_update(tau, a, rho, deposit):
    for i, c in enumerate(a):
        tau[i][c] = (1 - rho) * tau[i][c] + rho * deposit


def _roulette(score, stream) -> int:
    cum = np.cumsum(score)
    p = cum / cum[-1]
    r = stream.rand()
    hits = np.flatnonzero(r <= p)
    return int(hits[0]) if hits.size else len(score) - 1


def run_acs(cands: list[Candidates], gateways, cfg: ACSConfig, stream, adj: np.ndarray) -> ACSResult:
    gw = _gateway_set(gateways)
    n = len(cands)
    N = cands[0].M.shape[1]
    K = [len(c.paths) for c in cands]
    a_best = [0] * n  # MO = candidate 0 of every flow
    omega_best, hops_best = _evaluate(a_best, cands, N)
    omega_mo = omega_best
    iter_found = iters_run = 0
    trace = [omega_best]

    def finish():
        return ACSResult([cands[i].paths[a_best[i]] for i in range(n)], int(omega_best), int(hops_best),
                         int(omega_mo), iter_found, iters_run, [int(x) for x in trace], K)

    if omega_best == 0 or (all(k == 1 for k in K) and not cfg.best_response):
        return finish()
    tau0 = 1 / (n * (1 + omega_mo))
    tau = [np.full(k, tau0) for k in K]
    _global_update(tau, a_best, cfg.rho, 1 / (1 + omega_best))
    if cfg.max_iter == 0:  # ablation: local search on MO only
        a_best = _local_search(list(a_best), cands, tau, tau0, N, cfg, adj, gw, stream)
        omega_best, hops_best = _evaluate(a_best, cands, N)
        return finish()

    stall = 0
    for it in range(1, cfg.max_iter + 1):
        iter_a, iter_omega, iter_hops = [], [], []
        for _ in range(cfg.num_ants):
            a = [0] * n
            u = np.zeros(N)
            for i in stream.randperm(n):
                ci = cands[i]
                d_omega = ci.M @ u
                eta = (1 / (1 + d_omega)) * (ci.hops.min() / ci.hops) ** cfg.hop_gamma
                score = (tau[i] ** cfg.alpha) * (eta ** cfg.beta)
                if stream.rand() < cfg.q0:
                    best = np.flatnonzero(score == score.max())
                    c = int(best[stream.randi(best.size) - 1])
                else:
                    c = _roulette(score, stream)
                a[i] = c
                u = u + ci.M[c]
                tau[i][c] = (1 - cfg.xi) * tau[i][c] + cfg.xi * tau0
            if cfg.local_search == "all":
                a = _local_search(a, cands, tau, tau0, N, cfg, adj, gw, stream)
            om, hp = _evaluate(a, cands, N)
            iter_a.append(a)
            iter_omega.append(om)
            iter_hops.append(hp)
        ib = _first_lexmin(iter_omega, iter_hops)
        a_ib, omega_ib, hops_ib = iter_a[ib], iter_omega[ib], iter_hops[ib]
        if cfg.local_search == "iter_best":
            a_ib = _local_search(list(a_ib), cands, tau, tau0, N, cfg, adj, gw, stream)
            omega_ib, hops_ib = _evaluate(a_ib, cands, N)
        if omega_ib < omega_best or (omega_ib == omega_best and hops_ib < hops_best):
            a_best, omega_best, hops_best = list(a_ib), omega_ib, hops_ib
            iter_found = it
            stall = 0
        else:
            stall += 1
        _global_update(tau, a_best, cfg.rho, 1 / (1 + omega_best))
        trace.append(omega_best)
        iters_run = it
        if omega_best == 0 or stall >= cfg.stall_iter:
            break
    return finish()


def mo_acs_routing(graph: Graph, sensors, gateways, sp_paths, mo_result, cfg: ACSConfig, stream,
                   destinations=None) -> ACSResult:
    """Full MO-ACS pipeline: candidates from SP/MO/MO trajectory, then the colony."""
    adj = np.zeros((graph.num_nodes, graph.num_nodes), dtype=bool)
    adj[graph.edges[:, 0], graph.edges[:, 1]] = True
    adj[graph.edges[:, 1], graph.edges[:, 0]] = True
    cands = build_candidates(graph, sensors, gateways, sp_paths, mo_result.paths, mo_result.path_pool,
                             cfg, stream, adj, destinations)
    return run_acs(cands, gateways, cfg, stream, adj)
