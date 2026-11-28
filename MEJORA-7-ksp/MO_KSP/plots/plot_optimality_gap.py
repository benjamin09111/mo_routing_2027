"""
fig10_optimality_gap.png: overlaps of SP, MO and MO+ACO relative to the exact
optimum (MILP) on the same instances and hop budget, per lambda and n.

Usage (from MEJORA-3-mo-aco):
    python MO_ACO/plots/plot_optimality_gap.py MO_ACO/instances_pilot_milp.csv IMAGENES-GRAFICOS
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({
    "font.family": "serif", "font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
    "legend.fontsize": 8.5, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "axes.grid": True, "grid.linestyle": "--", "grid.alpha": 0.45, "figure.dpi": 150,
})


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "MO_ACO/instances_pilot_milp.csv"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "IMAGENES-GRAFICOS"
    os.makedirs(out_dir, exist_ok=True)
    d = pd.read_csv(path)
    assert (d.status == 0).all(), "some MILP instances were not solved to optimality"
    lambdas = sorted(d["lambda"].unique())
    fig, axes = plt.subplots(1, len(lambdas), figsize=(11, 3.4), sharey=False)
    for ax, lam in zip(axes, lambdas):
        sub = d[d["lambda"] == lam].assign(mo_ex=lambda x: x.omega_mo - x.omega_opt,
                                            ac_ex=lambda x: x.omega_moaco - x.omega_opt)
        g = sub.groupby("n")
        ns = np.array(sorted(sub.n.unique()))
        w = 0.38
        mo_ex = g.mo_ex.mean().values
        ac_ex = g.ac_ex.mean().values
        x = np.arange(ns.size)
        ax.bar(x - w / 2, mo_ex, w, color="#4c72b0", label="MO")
        ax.bar(x + w / 2, ac_ex, w, color="#dd8452", label="MO+ACO")
        for xi, (mo, n) in enumerate(zip(mo_ex, ns)):
            pct = 100 * (d[(d["lambda"] == lam) & (d.n == n)].omega_mo == d[(d["lambda"] == lam) & (d.n == n)].omega_opt).mean()
            ax.text(xi - w / 2, mo + 0.05, f"{pct:.0f}%", ha="center", va="bottom", fontsize=7.5)
        ax.set_xticks(x)
        ax.set_xticklabels([str(n) for n in ns])
        ax.set_xlabel("Number of flows, $n$")
        ax.set_title(f"$\\lambda={lam}$")
        ax.set_ylim(0, max(mo_ex.max(), 0.1) * 1.25)
    axes[0].set_ylabel("Overlaps above the optimum\n(mean, $\\Omega-\\Omega^{*}$)")
    axes[0].legend(frameon=True, framealpha=0.9, loc="upper left")
    T = d.groupby(["lambda", "n"]).size().min()
    fig.suptitle(f"Distance to the exact optimum (MILP), {T} topologies per point; "
                 f"labels: % of instances where MO is optimal (MO+ACO: "
                 f"{100 * (d.omega_moaco == d.omega_opt).mean():.0f}%)", fontsize=9.5, y=1.02)
    fig.tight_layout()
    out = os.path.join(out_dir, "fig10_optimality_gap.png")
    fig.savefig(out, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {out}")


if __name__ == "__main__":
    main()
