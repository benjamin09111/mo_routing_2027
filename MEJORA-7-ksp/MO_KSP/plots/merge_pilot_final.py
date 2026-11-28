"""
Merge the pilot (topologies 1-10) and the final run (topologies 11-100) into one
100-topology results file, for figures directly comparable with MEJORA-1.
Valid only if both runs used the same method configuration (checked below; the
hop-budget sweep of the pilot is ignored). Seeds depend only on (trial, lambda, n),
so topologies 1-10 give the same result in either run.

Usage (from MEJORA-3-mo-aco):
    python MO_ACO/plots/merge_pilot_final.py MO_ACO/results_moaco_pilot.mat MO_ACO/results_moaco_final.mat MO_ACO/results_moaco_all100.mat
"""

import sys

import numpy as np
import scipy.io as sio

METHODS = ["sp", "mo", "moaco"]
PER_INSTANCE = ["omega", "hops", "conflict", "time", "contention", "sched"]
DIAG = ["aco_improved", "aco_iter_found", "aco_iters_run", "aco_mean_candidates", "aco_mean_candidates_final"]


def aco_params(cfg):
    a = cfg.aco
    return {f: np.asarray(getattr(a, f)).tolist() for f in a._fieldnames if f != "slack_sweep"}


def main():
    p_path, f_path, out = sys.argv[1:4]
    P = sio.loadmat(p_path, squeeze_me=True, struct_as_record=False)
    F = sio.loadmat(f_path, squeeze_me=True, struct_as_record=False)
    assert aco_params(P["cfg"]) == aco_params(F["cfg"]), "ACO configuration differs between runs"
    for f in ["k_max", "mo_penalty_rule", "sp_method", "conflict_delay_per_overlap", "route_length_unit", "m_fixed"]:
        assert np.array_equal(np.asarray(getattr(P["cfg"], f)), np.asarray(getattr(F["cfg"], f))), f
    rp, rf = P["raw"], F["raw"]
    assert np.array_equal(rp.m_list, rf.m_list)
    ids = np.concatenate([np.atleast_1d(rp.trial_ids), np.atleast_1d(rf.trial_ids)])
    assert np.array_equal(np.sort(ids), np.arange(1, 101)), "trials must cover 1..100 exactly once"

    raw = {"trial_ids": ids, "m_list": rf.m_list, "slack_sweep": np.array([])}
    for t in METHODS:
        for k in PER_INSTANCE:
            name = f"{k}_{t}"
            raw[name] = np.concatenate([np.asarray(getattr(rp, name), float), np.asarray(getattr(rf, name), float)], axis=2)
    for k in DIAG:
        raw[k] = np.concatenate([np.asarray(getattr(rp, k), float), np.asarray(getattr(rf, k), float)], axis=2)

    cfg = F["cfg"]
    lambdas = np.atleast_1d(cfg.lambdas)
    m_list = np.atleast_1d(rf.m_list)
    li_cont = int(np.where(lambdas == cfg.lambda_fixed_for_contention)[0][0])
    li_sched = int(np.where(lambdas == cfg.lambda_fixed_sched)[0][0])
    im = {int(m): i for i, m in enumerate(m_list)}
    m_cont = np.atleast_1d(cfg.m_contention_values)
    m_sched = np.atleast_1d(cfg.m_sched_values)

    results = {"lambdas": lambdas, "n_range": cfg.n_range, "N": cfg.N, "num_tests": ids.size, "m_values": m_cont}
    sched = {"lambdas": lambdas, "n_range": cfg.n_range, "N": cfg.N, "num_tests": ids.size,
             "m_fixed": cfg.m_fixed, "m_values": m_sched, "lambda_fixed": cfg.lambda_fixed_sched}
    for t in METHODS:
        results[f"mean_overlaps_{t}"] = raw[f"omega_{t}"].mean(axis=2)
        results[f"mean_hops_{t}"] = raw[f"hops_{t}"].mean(axis=2)
        results[f"mean_conflict_{t}"] = raw[f"conflict_{t}"].mean(axis=2)
        results[f"mean_time_{t}"] = raw[f"time_{t}"].mean(axis=2)
        results[f"mean_contention_{t}"] = np.vstack(
            [raw[f"contention_{t}"][li_cont, :, :, im[int(m)]].mean(axis=1) for m in m_cont])
        sched[f"ratio_density_{t}"] = raw[f"sched_{t}"][:, :, :, im[int(cfg.m_fixed)]].mean(axis=2)
        sched[f"ratio_channels_{t}"] = np.vstack(
            [raw[f"sched_{t}"][li_sched, :, :, im[int(m)]].mean(axis=1) for m in m_sched])

    meta = {"mode": "all100 (pilot 1-10 + final 11-100)", "sources": [p_path, f_path]}
    sio.savemat(out, {"cfg": cfg, "results": results, "sched": sched, "raw": raw, "meta": meta})
    print(f"Saved: {out} ({ids.size} topologies)")


if __name__ == "__main__":
    main()
