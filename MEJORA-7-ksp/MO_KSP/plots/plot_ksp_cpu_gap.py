"""
Two extra figures of MEJORA-7-ksp (final run, topologies 11-100):
  fig9_cpu_time_vs_n.png      mean routing CPU time of MO, MO-ACS and K-SP vs n, per lambda
                              (same figure as fig9 of MEJORA-3, with K-SP added)
  fig10_optimality_vs_n.png   share of instances at the exact minimum of Omega (MILP of
                              MEJORA-2.5, hop budget SP + 2) for MO, K-SP and MO-ACS

Usage (from MEJORA-7-ksp):
    python MO_KSP/plots/plot_ksp_cpu_gap.py MO_KSP/results_ksp_final.mat IMAGENES-GRAFICOS
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.io as sio

plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.grid": True, "grid.linestyle": "--",
                     "grid.alpha": 0.45, "legend.fontsize": 8})
HERE = os.path.dirname(os.path.abspath(__file__))
MILP_CSV = os.path.join(HERE, "..", "..", "..", "MEJORA-2.5-mo-milp", "MO_MILP", "instances_milp_final_milp.csv")
STYLE = {"mo": ("MO", "-", "s", "#1f77b4"), "moaco": ("MO-ACS", ":", "^", "#2ca02c"),
         "ksp": ("K-SP", "-.", "D", "#d62728")}


def main():
    mat_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join("MO_KSP", "results_ksp_final.mat")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "IMAGENES-GRAFICOS"
    os.makedirs(out_dir, exist_ok=True)
    mat = sio.loadmat(mat_path, struct_as_record=False, squeeze_me=True)
    raw, cfg = mat["raw"], mat["cfg"]
    lambdas = np.atleast_1d(cfg.lambdas).astype(int)
    n_range = np.atleast_1d(cfg.n_range).astype(int)
    trials = np.atleast_1d(raw.trial_ids).astype(int)

    # --- CPU time
    fig, axes = plt.subplots(1, len(lambdas), figsize=(11, 3.6), sharey=True)
    for li, lam in enumerate(lambdas):
        ax = axes[li]
        for key, (label, ls, mk, c) in STYLE.items():
            ax.plot(n_range, 1000 * getattr(raw, f"time_{key}")[li].mean(axis=1), ls, marker=mk, color=c,
                    label=label, markersize=4)
        ax.set_title(f"$\\lambda={lam}$")
        ax.set_xlabel("Number of flows, $n$")
    axes[0].set_ylabel("Mean routing CPU time [ms]")
    axes[0].legend(frameon=False)
    path = os.path.join(out_dir, "fig9_cpu_time_vs_n.png")
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path}")

    # --- share of instances at the exact minimum
    milp = pd.read_csv(MILP_CSV)
    milp = milp[(milp.variant == "budget") & milp.trial.isin(trials)]
    fig, axes = plt.subplots(1, len(lambdas), figsize=(11, 3.6), sharey=True)
    for li, lam in enumerate(lambdas):
        ax = axes[li]
        sub = milp[milp["lambda"] == lam]
        ns = sorted(sub.n.unique())
        for key, (label, ls, mk, c) in STYLE.items():
            pct = []
            for n in ns:
                ni = list(n_range).index(n)
                opt = sub[sub.n == n].set_index("trial").omega_opt
                vals = getattr(raw, f"omega_{key}")[li, ni, :]
                got = pd.Series(vals, index=trials).loc[opt.index]
                pct.append(100 * np.mean(got.values == opt.values))
            ax.plot(ns, pct, ls, marker=mk, color=c, label=label, markersize=4)
        ax.set_title(f"$\\lambda={lam}$")
        ax.set_xlabel("Number of flows, $n$")
        ax.set_ylim(0, 105)
    axes[0].set_ylabel("Instances at the exact minimum of $\\Omega$ [%]")
    axes[0].legend(frameon=False, loc="lower left")
    path = os.path.join(out_dir, "fig10_optimality_vs_n.png")
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()
