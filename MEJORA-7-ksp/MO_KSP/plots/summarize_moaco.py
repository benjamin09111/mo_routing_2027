"""
Paired statistics MO+ACO vs MO (same instances): mean difference with 95% CI
(t interval), relative change and % of instances where MO+ACO is strictly better.

Usage (from MEJORA-3-mo-aco):
    python MO_ACO/plots/summarize_moaco.py MO_ACO/results_moaco_final.mat
"""

import sys

import numpy as np
import scipy.io as sio
from scipy import stats


def ci(d):
    d = np.asarray(d, dtype=float).ravel()
    m = d.mean()
    if d.size < 2 or d.std(ddof=1) == 0:
        return m, m, m
    h = stats.t.ppf(0.975, d.size - 1) * d.std(ddof=1) / np.sqrt(d.size)
    return m, m - h, m + h


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "MO_ACO/results_moaco_final.mat"
    mat = sio.loadmat(path, struct_as_record=False, squeeze_me=True)
    raw, cfg = mat["raw"], mat["cfg"]
    A = lambda name: np.asarray(getattr(raw, name), dtype=float)
    lambdas = np.atleast_1d(cfg.lambdas).astype(int)
    n_range = np.atleast_1d(cfg.n_range).astype(int)
    m_list = np.atleast_1d(raw.m_list).astype(int)
    im8 = int(np.where(m_list == int(cfg.m_fixed))[0][0])
    T = A("omega_mo").shape[2]
    print(f"{path}: {T} topologies per (lambda, n); trials {np.atleast_1d(raw.trial_ids)[[0, -1]]}")

    om_sp, om_mo, om_ac = A("omega_sp"), A("omega_mo"), A("omega_moaco")
    hp_mo, hp_ac = A("hops_mo"), A("hops_moaco")
    cf_mo, cf_ac = A("conflict_mo"), A("conflict_moaco")
    sc_mo, sc_ac = A("sched_mo")[..., im8], A("sched_moaco")[..., im8]
    t_mo, t_ac = A("time_mo"), A("time_moaco")

    hdr = (f"{'lam':>3} {'n':>3} | {'Om SP':>6} {'Om MO':>6} {'Om ACO':>6} {'dOm [95% CI]':>22} {'red%':>6} "
           f"{'win%':>5} | {'dHops':>6} | {'dConf%':>6} | {'sch MO':>6} {'sch ACO':>7} {'dSch [95% CI]':>21} | {'t x':>5}")
    print(hdr)
    print("-" * len(hdr))
    for li, lam in enumerate(lambdas):
        for ni, n in enumerate(n_range):
            d = om_ac[li, ni] - om_mo[li, ni]
            m, lo, hi = ci(d)
            red = 100 * (1 - om_ac[li, ni].sum() / om_mo[li, ni].sum()) if om_mo[li, ni].sum() > 0 else 0.0
            win = 100 * np.mean(d < 0)
            dh = (hp_ac[li, ni] - hp_mo[li, ni]).mean()
            dcf = 100 * (cf_ac[li, ni].mean() / cf_mo[li, ni].mean() - 1) if cf_mo[li, ni].mean() > 0 else 0.0
            sm, slo, shi = ci(sc_ac[li, ni] - sc_mo[li, ni])
            tx = t_ac[li, ni].mean() / t_mo[li, ni].mean()
            print(f"{lam:>3} {n:>3} | {om_sp[li, ni].mean():6.2f} {om_mo[li, ni].mean():6.2f} {om_ac[li, ni].mean():6.2f} "
                  f"{m:+6.2f} [{lo:+6.2f},{hi:+6.2f}] {red:6.1f} {win:5.0f} | {dh:+6.3f} | {dcf:+6.1f} | "
                  f"{sc_mo[li, ni].mean():6.2f} {sc_ac[li, ni].mean():7.2f} {sm:+5.2f} [{slo:+5.2f},{shi:+5.2f}] | {tx:5.1f}")
        print("-" * len(hdr))

    red_all = 100 * (1 - om_ac.sum() / om_mo.sum())
    print(f"Overall: overlaps -{red_all:.1f}% vs MO | hops {(hp_ac - hp_mo).mean():+.3f} "
          f"({100 * ((hp_ac.mean() / hp_mo.mean()) - 1):+.2f}%) | sched(m=8) {(sc_ac - sc_mo).mean():+.3f} | "
          f"MO+ACO strictly better in {100 * np.mean(om_ac < om_mo):.0f}% of instances | "
          f"CPU x{t_ac.mean() / t_mo.mean():.1f}")


if __name__ == "__main__":
    main()
