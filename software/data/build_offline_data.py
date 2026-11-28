"""Convert the MATLAB results of the thesis into the tables of the comparison module.

Nothing is recomputed: values are copied from the .mat / .csv files of
MEJORA-1..4 (read-only). The script also cross-checks the sources against each
other and stops if they disagree, so the module can only show consistent data.

Sources
  single gateway  MEJORA-3-mo-aco/MO_ACO/results_moaco_all100.mat  (SP, MO, MO-ACS;
                  lambda 4/8/12, n 2..22, topologies 1-100, m in {2,4,8,12,16})
  exact optimum   MEJORA-2.5-mo-milp/MO_MILP/instances_milp_final_milp.csv  (n 6..22 step 4)
  multi-gateway   MEJORA-4-multigateway/MG/results_mg_routing_final.mat  (k 1/3/5, 4 centralities)
Cross-check     MEJORA-2.5 instances_milp_final.mat (same instances, run separately in MATLAB)

Usage (from software/):  .venv\\Scripts\\python data\\build_offline_data.py
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.io as sio

REPO = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "offline"
SRC_SINGLE = REPO / "MEJORA-3-mo-aco" / "MO_ACO" / "results_moaco_all100.mat"
SRC_MILP = REPO / "MEJORA-2.5-mo-milp" / "MO_MILP" / "instances_milp_final_milp.csv"
SRC_INST = REPO / "MEJORA-2.5-mo-milp" / "MO_MILP" / "instances_milp_final.mat"
SRC_MG = REPO / "MEJORA-4-multigateway" / "MG" / "results_mg_routing_final.mat"
ALGOS = {"sp": "SP", "mo": "MO", "moaco": "MO-ACS"}
H = 128


def load(path):
    return sio.loadmat(path, squeeze_me=True, struct_as_record=False)


def single_gateway() -> pd.DataFrame:
    d = load(SRC_SINGLE)
    raw, res = d["raw"], d["results"]
    lambdas, n_range = [int(x) for x in res.lambdas], [int(x) for x in res.n_range]
    trials, m_list = [int(x) for x in raw.trial_ids], [int(x) for x in raw.m_list]
    rows = []
    for key, name in ALGOS.items():
        om, hp, cf = (np.asarray(getattr(raw, f"{f}_{key}")) for f in ("omega", "hops", "conflict"))
        ct, sc = np.asarray(getattr(raw, f"contention_{key}")), np.asarray(getattr(raw, f"sched_{key}"))
        for li, lam in enumerate(lambdas):
            for ni, n in enumerate(n_range):
                for ti, t in enumerate(trials):
                    for mi, m in enumerate(m_list):
                        rows.append((lam, n, t, m, name, om[li, ni, ti], hp[li, ni, ti], cf[li, ni, ti],
                                     ct[li, ni, ti, mi], int(sc[li, ni, ti, mi])))
    df = pd.DataFrame(rows, columns=["lambda", "n", "trial", "m", "algorithm", "omega", "hops", "conflict",
                                     "contention", "sched"])
    df["demand"] = df["conflict"] + df["contention"]
    return df


def milp() -> pd.DataFrame:
    df = pd.read_csv(SRC_MILP)
    out = df[["lambda", "n", "trial", "variant", "omega_opt", "hops_opt", "sched_opt", "demand_opt"]].copy()
    out.columns = ["lambda", "n", "trial", "variant", "omega", "hops_total", "sched", "demand"]
    out["m"] = 8
    out["hops"] = out["hops_total"] / out["n"]
    return out


def multigateway() -> tuple[pd.DataFrame, dict]:
    d = load(SRC_MG)
    raw, cfg, meta = d["raw"], d["cfg"], d["meta"]
    methods = [str(x) for x in np.atleast_1d(cfg.route_gw_methods)]
    k_list = [int(x) for x in cfg.k_list]
    n_range = [2 * i for i in range(1, 16)] + [35, 40, 45, 50]
    trials = [int(x) for x in raw.trial_ids]
    names = ["SP", "MO", "MO-ACS"]
    arr = {f: np.asarray(getattr(raw, f)) for f in ("sched", "omega", "hops", "conflict", "contention")}
    assert arr["sched"].shape == (3, len(methods), len(k_list), len(n_range), len(trials)), arr["sched"].shape
    rows = []
    for r, name in enumerate(names):
        for mi, meth in enumerate(methods):
            for ki, k in enumerate(k_list):
                for ni, n in enumerate(n_range):
                    for ti, t in enumerate(trials):
                        rows.append((meth, k, n, t, name) + tuple(float(arr[f][r, mi, ki, ni, ti])
                                                                 for f in ("omega", "hops", "conflict",
                                                                           "contention", "sched")))
    df = pd.DataFrame(rows, columns=["centrality", "k", "n", "trial", "algorithm", "omega", "hops", "conflict",
                                     "contention", "sched"])
    df["sched"] = df["sched"].astype(int)
    df["demand"] = df["conflict"] + df["contention"]
    info = {"matlab_version": str(meta.matlab_version), "date": str(meta.date), "m": 16, "w": 1,
            "delta": "precise (ESL Eq. 4)", "psi": float(cfg.psi_mg), "N": 75, "density": 0.1}
    return df, info


def cross_check(single: pd.DataFrame, opt: pd.DataFrame) -> dict:
    """MEJORA-3 (all100) vs MEJORA-2.5 instances (same seeds, separate MATLAB run), m = 8."""
    inst = np.atleast_1d(load(SRC_INST)["inst"])
    s8 = single[single.m == 8].set_index(["lambda", "n", "trial", "algorithm"])
    checked = mismatches = 0
    for I in inst:
        lam, n, t = int(I.__dict__["lambda"]), int(I.n), int(I.trial)
        for key, name in ALGOS.items():
            row = s8.loc[(lam, n, t, name)]
            ok = (row.omega == float(getattr(I, f"omega_{key}")) and
                  int(row.sched) == int(getattr(I, f"sched_{key}")) and
                  abs(row.demand - float(getattr(I, f"demand_{key}"))) <= 1e-9)
            checked += 1
            mismatches += not ok
    # the MILP optimum can never be above a feasible MATLAB solution
    o = opt[opt.variant == "budget"].set_index(["lambda", "n", "trial"])
    above = sum(o.loc[(lam, n, t)].omega > s8.loc[(lam, n, t, "MO-ACS")].omega + 1e-9
                for (lam, n, t) in o.index)
    return {"instances_checked": checked, "mismatches": mismatches, "milp_above_moaco": int(above)}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    single = single_gateway()
    opt = milp()
    mg, mg_info = multigateway()
    checks = cross_check(single, opt)
    assert checks["mismatches"] == 0 and checks["milp_above_moaco"] == 0, checks
    single.to_parquet(OUT / "single_gateway.parquet", index=False)
    opt.to_parquet(OUT / "milp.parquet", index=False)
    mg.to_parquet(OUT / "multigateway.parquet", index=False)
    inst_meta = load(SRC_INST)["meta"]
    meta = {
        "built": datetime.now().isoformat(timespec="seconds"),
        "single_gateway": {"source": str(SRC_SINGLE.relative_to(REPO)), "rows": len(single),
                           "matlab_version": str(inst_meta.matlab_version), "N": 66, "w": 2,
                           "delta": "3·δ (worst case)", "psi": "λ/N", "tuning_topologies": "1-10"},
        "milp": {"source": str(SRC_MILP.relative_to(REPO)), "rows": len(opt), "solver": "HiGHS (scipy)",
                 "n_values": sorted(opt.n.unique().tolist())},
        "multigateway": {"source": str(SRC_MG.relative_to(REPO)), "rows": len(mg), **mg_info},
        "cross_check": checks,
    }
    (OUT / "metadata.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(meta, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
