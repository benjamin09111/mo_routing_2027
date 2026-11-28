"""V2b: paired Python - MATLAB differences of MO per scenario (lambda, n).

Diagnostic run after V2 failed its pre-registered criterion (100% identical
routes). It quantifies whether the differences are systematic or tie noise.
Reads results/v2_mo_per_instance.csv (written by v2_mo.py).

For each (lambda, n): mean Omega, hops and schedulability ratio of each
language, and the mean paired difference Python - MATLAB with a 95% t-interval.

Usage (from MEJORA-6-python-val):  python validation/v2_mo_equivalence.py
"""

from __future__ import annotations

import csv
from collections import defaultdict

import numpy as np
from scipy import stats

from common import RESULTS, save_summary


def ci95(diff: np.ndarray) -> tuple[float, float, float]:
    m = float(diff.mean())
    if diff.size < 2 or diff.std(ddof=1) == 0:
        return m, m, m
    h = float(stats.t.ppf(0.975, diff.size - 1) * diff.std(ddof=1) / np.sqrt(diff.size))
    return m, m - h, m + h


def main() -> None:
    with open(RESULTS / "v2_mo_per_instance.csv", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    groups = defaultdict(list)
    for r in rows:
        groups[(int(r["lambda"]), int(r["n"]))].append(r)

    table = []
    print(f"{'lam':>3} {'n':>3} | {'Omega py':>8} {'MATLAB':>7} {'diff [95% CI]':>22} | "
          f"{'sched py':>8} {'MATLAB':>7} {'diff [95% CI]':>22} | identical")
    for (lam, n), g in sorted(groups.items()):
        row = {"lambda": lam, "n": n, "instances": len(g),
               "identical_routes": sum(r["mo_routes"] == "True" for r in g)}
        for metric in ("omega", "hops", "sched"):
            py = np.array([float(r[f"{metric}_py"]) for r in g])
            ml = np.array([float(r[f"{metric}_matlab"]) for r in g])
            m, lo, hi = ci95(py - ml)
            row.update({f"{metric}_py": py.mean(), f"{metric}_matlab": ml.mean(),
                        f"{metric}_diff": m, f"{metric}_ci": [lo, hi],
                        f"{metric}_ci_contains_0": lo <= 0 <= hi})
        table.append(row)
        print(f"{lam:3d} {n:3d} | {row['omega_py']:8.2f} {row['omega_matlab']:7.2f} "
              f"{row['omega_diff']:+6.2f} [{row['omega_ci'][0]:+.2f},{row['omega_ci'][1]:+.2f}] | "
              f"{row['sched_py']:8.2f} {row['sched_matlab']:7.2f} "
              f"{row['sched_diff']:+6.2f} [{row['sched_ci'][0]:+.2f},{row['sched_ci'][1]:+.2f}] | "
              f"{row['identical_routes']}/{len(g)}")

    py = np.array([float(r["omega_py"]) for r in rows])
    ml = np.array([float(r["omega_matlab"]) for r in rows])
    sp_py = np.array([float(r["sched_py"]) for r in rows])
    sp_ml = np.array([float(r["sched_matlab"]) for r in rows])
    overall = {
        "omega_diff_ci": ci95(py - ml),
        "omega_relative_diff": float((py.sum() - ml.sum()) / ml.sum()),
        "sched_diff_ci": ci95(sp_py - sp_ml),
        "omega_py_better": int((py < ml).sum()), "omega_equal": int((py == ml).sum()),
        "omega_matlab_better": int((py > ml).sum()),
        "wilcoxon_omega_p": float(stats.wilcoxon(py, ml, zero_method="wilcox").pvalue),
        "scenarios_omega_ci_contains_0": sum(r["omega_ci_contains_0"] for r in table),
        "scenarios_sched_ci_contains_0": sum(r["sched_ci_contains_0"] for r in table),
        "scenarios": len(table),
    }
    print("\nOverall:", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in overall.items()})
    save_summary("v2_mo_equivalence", {"phase": "V2b (diagnostic)", "per_scenario": table, "overall": overall})


if __name__ == "__main__":
    main()
