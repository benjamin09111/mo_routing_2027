"""EDF schedulability test of the single-gateway model (MEJORA-1 to MEJORA-3).

Same arithmetic as the MATLAB functions compute_schedulability_status,
compute_edf_dbf_window and compute_conflict_demand_window, with
conflict_pair_mode = 'paper_double' (ordered pairs i != j).

    Cont(l) = (1/m) * sum_i max(0, floor((l - D_i) / T_i) + 1) * C_i
    Conf(l) = sum_{i != j} Delta_ij * max(ceil(l / T_i), ceil(l / T_j))
    Delta_ij = delay_per_overlap * |phi_i ∩ phi_j \\ gateways|
    schedulable  <=>  Cont(H) + Conf(H) <= H
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .metrics import conflict_matrix, overlap_matrix


@dataclass(frozen=True)
class DemandResult:
    contention: float
    conflict: float

    @property
    def total(self) -> float:
        return self.contention + self.conflict


def route_costs(paths: list[list[int]], w: int) -> list[int]:
    """C_i = hops_i * w (w slots per hop)."""
    return [(len(p) - 1) * w for p in paths]


def contention_demand(costs, periods, m: int, ell: int, deadlines=None) -> float:
    """EDF demand-bound function at window ell, divided by m channels."""
    deadlines = periods if deadlines is None else deadlines
    total = 0
    for c, d, t in zip(costs, deadlines, periods):
        if ell >= d:
            total += max(0, math.floor((ell - d) / t) + 1) * c
    return total / m


def conflict_demand(delta: np.ndarray, periods, ell: int) -> float:
    """Transmission-conflict demand over ordered pairs i != j."""
    n = len(periods)
    total = 0.0
    for i in range(n):
        for j in range(n):
            if i != j and delta[i, j] > 0:
                total += delta[i, j] * max(math.ceil(ell / periods[i]), math.ceil(ell / periods[j]))
    return total


def demand(paths, gateways, periods, w: int, m: int, H: int, delay_per_overlap: float = 3,
           delta_mode: str | None = None) -> DemandResult:
    """Contention and conflict demand at the hyperperiod H.

    delta_mode None: Delta = delay_per_overlap * delta_ij (MEJORA-1..3 model).
    delta_mode 'precise' / 'worst3' / 'overlap1': metrics.conflict_matrix (MEJORA-4).
    """
    costs = route_costs(paths, w)
    if delta_mode:
        delta = conflict_matrix(paths, gateways, delta_mode)
    else:
        delta = delay_per_overlap * overlap_matrix(paths, gateways)
    return DemandResult(contention_demand(costs, periods, m, H), conflict_demand(delta, periods, H))


def is_schedulable(result: DemandResult, H: int) -> bool:
    return result.total <= H
