"""Read-only loader of the MATLAB reference results (ground truth).

Single gateway: MEJORA-2.5-mo-milp/MO_MILP/instances_milp_final.mat holds 1500
instances (lambda in {4, 8, 12}, n in {6, 10, 14, 18, 22}, topologies 1-100)
generated with the MEJORA-1 / MEJORA-3 code: graph, gateway, sensors, periods,
SP and MO routes, and Omega / hops / demand / schedulability of SP, MO and MO-ACS.

All node ids are converted from MATLAB 1-based to Python 0-based.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import scipy.io as sio

REPO = Path(__file__).resolve().parents[2]
SINGLE_GW_MAT = REPO / "MEJORA-2.5-mo-milp" / "MO_MILP" / "instances_milp_final.mat"
MILP_CSV = REPO / "MEJORA-2.5-mo-milp" / "MO_MILP" / "instances_milp_final_milp.csv"


def _ints(x) -> list[int]:
    return [int(v) for v in np.atleast_1d(x)]


def _routes(obj) -> list[list[int]]:
    arr = np.atleast_1d(obj)
    if arr.dtype != object:  # a single route squeezed to a vector
        return [[v - 1 for v in _ints(arr)]]
    return [[v - 1 for v in _ints(p)] for p in arr]


@dataclass
class Instance:
    lam: int
    n: int
    trial: int
    num_nodes: int
    edges: np.ndarray  # 0-based (E, 2)
    gateway: int
    sensors: list[int]
    periods: list[int]
    hop_cap: list[int]
    sp_paths: list[list[int]]
    mo_paths: list[list[int]]
    ref: dict  # MATLAB metrics: omega_/hops_/sched_/demand_ for sp, mo, moaco


@dataclass
class Meta:
    m: int
    w: int
    H: int
    delay_per_overlap: float
    max_extra_hops: int
    matlab_version: str
    date: str


def load_single_gateway(path: Path = SINGLE_GW_MAT, num_nodes: int = 66) -> tuple[list[Instance], Meta]:
    mat = sio.loadmat(path, squeeze_me=True, struct_as_record=False)
    m = mat["meta"]
    meta = Meta(int(m.m), int(m.w), int(m.H), float(m.delay_per_overlap), int(m.max_extra_hops),
                str(m.matlab_version), str(m.date))
    out = []
    for I in np.atleast_1d(mat["inst"]):
        ref = {}
        for tag in ("sp", "mo", "moaco"):
            for metric in ("omega", "hops", "sched", "demand"):
                ref[f"{metric}_{tag}"] = float(getattr(I, f"{metric}_{tag}"))
        ref["time_mo"] = float(I.time_mo)
        ref["time_moaco"] = float(I.time_moaco)
        out.append(Instance(
            lam=int(I.__dict__["lambda"]), n=int(I.n), trial=int(I.trial), num_nodes=num_nodes,
            edges=np.asarray(I.edges, dtype=int).reshape(-1, 2) - 1, gateway=int(I.gateway) - 1,
            sensors=[s - 1 for s in _ints(I.sensors)], periods=_ints(I.periods), hop_cap=_ints(I.hop_cap),
            sp_paths=_routes(I.sp_paths), mo_paths=_routes(I.mo_paths), ref=ref))
    return out, meta
