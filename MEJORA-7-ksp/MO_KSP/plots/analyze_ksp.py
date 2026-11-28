"""
Statistical summary of MEJORA-7-ksp (final run, topologies 11-100).

  - paired differences K-SP - MO and K-SP - MO-ACS (mean, 95% CI by t, win/tie/loss)
    per (lambda, n) and overall, for Omega, hops, conflict demand and EDF
    schedulability at m = 8;
  - gap to the exact minimum of Omega (MILP, MEJORA-2.5, variant 'budget' =
    same hop budget SP + 2) on the shared instances (n in {6, 10, 14, 18, 22});
  - CPU time of every method.

Writes CSV tables to TABLAS/ and prints a summary.
Usage (from MEJORA-7-ksp):
    python MO_KSP/plots/analyze_ksp.py MO_KSP/results_ksp_final.mat TABLAS
"""

import os
import sys

import numpy as np
import pandas as pd
import scipy.io as sio
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
MILP_CSV = os.path.join(HERE, "..", "..", "..", "MEJORA-2.5-mo-milp", "MO_MILP", "instances_milp_final_milp.csv")
METHODS = ["sp", "mo", "moaco", "ksp"]
LABELS = {"sp": "SP", "mo": "MO", "moaco": "MO-ACS", "ksp": "K-SP"}


def ci95(x):
    x = np.asarray(x, dtype=float)
    m = x.mean()
    if len(x) < 2 or np.allclose(x, x[0]):
        return m, m, m
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return m, m - h, m + h


def main():
    mat_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join("MO_KSP", "results_ksp_final.mat")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "TABLAS"
    os.makedirs(out_dir, exist_ok=True)
    mat = sio.loadmat(mat_path, struct_as_record=False, squeeze_me=True)
    raw, cfg = mat["raw"], mat["cfg"]
    lambdas = np.atleast_1d(cfg.lambdas).astype(int)
    n_range = np.atleast_1d(cfg.n_range).astype(int)
    trials = np.atleast_1d(raw.trial_ids).astype(int)
    im8 = list(np.atleast_1d(raw.m_list)).index(8)

    # long table: one row per instance and method
    rows = []
    for li, lam in enumerate(lambdas):
        for ni, n in enumerate(n_range):
            for ti, t in enumerate(trials):
                for mth in METHODS:
                    rows.append({
                        "lambda": lam, "n": n, "trial": t, "method": mth,
                        "omega": getattr(raw, f"omega_{mth}")[li, ni, ti],
                        "hops": getattr(raw, f"hops_{mth}")[li, ni, ti],
                        "conflict": getattr(raw, f"conflict_{mth}")[li, ni, ti],
                        "sched": getattr(raw, f"sched_{mth}")[li, ni, ti, im8],
                        "time_ms": 1000 * getattr(raw, f"time_{mth}")[li, ni, ti],
                    })
    df = pd.DataFrame(rows)
    wide = df.pivot_table(index=["lambda", "n", "trial"], columns="method",
                          values=["omega", "hops", "conflict", "sched", "time_ms"])

    # --- overall summary per method
    summ = df.groupby("method").agg(omega=("omega", "mean"), hops=("hops", "mean"),
                                    conflict=("conflict", "mean"), sched_m8=("sched", "mean"),
                                    time_ms_mean=("time_ms", "mean"),
                                    time_ms_median=("time_ms", "median")).reindex(METHODS)
    summ["omega_vs_mo"] = summ["omega"] / summ.loc["mo", "omega"]
    summ.to_csv(os.path.join(out_dir, "summary_methods.csv"))

    # --- paired differences
    diff_rows = []
    for ref in ["mo", "moaco"]:
        for metric in ["omega", "hops", "conflict", "sched"]:
            d_all = wide[(metric, "ksp")] - wide[(metric, ref)]
            for (lam, n), d in list(d_all.groupby(level=[0, 1])) + [(("all", "all"), d_all)]:
                m, lo, hi = ci95(d.values)
                diff_rows.append({"reference": LABELS[ref], "metric": metric, "lambda": lam, "n": n,
                                  "mean_diff": m, "ci_lo": lo, "ci_hi": hi,
                                  "ksp_better_pct": 100 * np.mean(d < 0) if metric != "sched" else 100 * np.mean(d > 0),
                                  "tie_pct": 100 * np.mean(d == 0),
                                  "ksp_worse_pct": 100 * np.mean(d > 0) if metric != "sched" else 100 * np.mean(d < 0),
                                  "instances": len(d)})
    diffs = pd.DataFrame(diff_rows)
    diffs.to_csv(os.path.join(out_dir, "paired_differences.csv"), index=False)

    # --- MILP gap (shared instances)
    milp = pd.read_csv(MILP_CSV)
    milp = milp[(milp.variant == "budget") & milp.trial.isin(trials)]
    om = wide["omega"].reset_index()
    j = om.merge(milp[["lambda", "n", "trial", "omega_opt", "omega_mo", "omega_moaco"]],
                 on=["lambda", "n", "trial"], suffixes=("", "_csv"))
    assert (j["mo"] == j["omega_mo"]).all() and (j["moaco"] == j["omega_moaco"]).all(), \
        "MO / MO-ACS differ from the MILP export"
    assert (j["ksp"] >= j["omega_opt"]).all(), "K-SP below the exact minimum"
    gap_rows = []
    for (lam, n), g in list(j.groupby(["lambda", "n"])) + [(("all", "all"), j)]:
        r = {"lambda": lam, "n": n, "instances": len(g), "omega_opt": g.omega_opt.mean()}
        for mth in ["sp", "mo", "moaco", "ksp"]:
            r[f"omega_{mth}"] = g[mth].mean()
            r[f"optimal_pct_{mth}"] = 100 * np.mean(g[mth] == g.omega_opt)
            r[f"excess_pct_{mth}"] = 100 * (g[mth].sum() - g.omega_opt.sum()) / max(g.omega_opt.sum(), 1e-12)
        gap_rows.append(r)
    gap = pd.DataFrame(gap_rows)
    gap.to_csv(os.path.join(out_dir, "milp_gap.csv"), index=False)

    # --- print
    pd.set_option("display.width", 200)
    print(f"Loaded {mat_path}: topologies {trials[0]}-{trials[-1]}, {len(wide)} instances")
    print("\nPer method (all lambda, n):")
    print(summ.round(3).to_string())
    print("\nPaired differences K-SP - reference (all instances):")
    print(diffs[diffs["lambda"] == "all"].round(3).to_string(index=False))
    print("\nGap to the exact minimum (MILP budget, shared instances):")
    print(gap[gap["lambda"] == "all"].round(2).to_string(index=False))
    print("\nSchedulability (m = 8) K-SP - MO, scenarios with significant difference:")
    s = diffs[(diffs.reference == "MO") & (diffs.metric == "sched") & (diffs["lambda"] != "all")]
    print(s[(s.ci_lo > 0) | (s.ci_hi < 0)].round(3).to_string(index=False))
    print("\nSchedulability (m = 8) K-SP - MO-ACS, scenarios with significant difference:")
    s = diffs[(diffs.reference == "MO-ACS") & (diffs.metric == "sched") & (diffs["lambda"] != "all")]
    print(s[(s.ci_lo > 0) | (s.ci_hi < 0)].round(3).to_string(index=False))
    print(f"\nTables written to {out_dir}/")


if __name__ == "__main__":
    main()
