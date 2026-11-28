"""
MEJORA-2.5-mo-milp figures: how far MO is from the exact minimum of overlaps
(MILP) and how much MO-ACS (MEJORA-3) recovers.

  fig1_overlaps_vs_optimum.png      mean Omega vs n per lambda: SP, MO, MO-ACS, minimum
  fig2_gap_to_optimum.png           overlaps above the minimum (MO and MO-ACS), with the
                                    % of instances where MO reaches it
  fig3_schedulability_ceiling.png   schedulability vs n: SP, MO, MO-ACS and the routes of
                                    the minimum (ceiling reachable by minimizing overlaps)
Prints a summary table and the budget-vs-free comparison.

Usage (from MEJORA-2.5-mo-milp):
    python MO_MILP/plots/plot_milp_gap.py MO_MILP/instances_milp_final_milp.csv IMAGENES-GRAFICOS [eval|all]
'eval' (default) uses topologies 11-100 only, because MO-ACS was tuned on 1-10.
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
STYLE = {"sp": ("SP", "--", "o", "#7f7f7f"), "mo": ("MO", "-", "s", "#1f77b4"),
         "moaco": ("MO-ACS", ":", "^", "#d62728"), "opt": ("Minimum (MILP)", "-", "*", "#2ca02c")}


def save(fig, out_dir, name):
    p = os.path.join(out_dir, name)
    fig.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {p}")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "MO_MILP/instances_milp_final_milp.csv"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "IMAGENES-GRAFICOS"
    subset = sys.argv[3] if len(sys.argv) > 3 else "eval"
    os.makedirs(out_dir, exist_ok=True)
    d = pd.read_csv(path)
    if subset == "eval":
        d = d[d.trial > 10]
    bad = d[d.status != 0]
    if len(bad):
        print(f"WARNING: {len(bad)} MILP solves not proven optimal (time limit); they are excluded")
        d = d[d.status == 0]
    b = d[d.variant == "budget"].copy()
    f = d[d.variant == "free"].copy()
    lambdas = sorted(b["lambda"].unique())
    T = b.groupby(["lambda", "n"]).size().min()
    note = f"{T} topologies per point ({'topologies 11-100' if subset == 'eval' else 'all topologies'})"

    # --- budget vs free
    m = b.merge(f[["lambda", "n", "trial", "omega_opt", "hops_opt"]], on=["lambda", "n", "trial"],
                suffixes=("", "_free"))
    same = (m.omega_opt == m.omega_opt_free).mean()
    print(f"Minimum with hop budget == minimum without cap in {100 * same:.1f}% of instances "
          f"(mean difference {(m.omega_opt - m.omega_opt_free).mean():.3f} overlaps)")

    # --- fig1: overlaps vs n
    fig, axes = plt.subplots(1, len(lambdas), figsize=(11, 3.4))
    for ax, lam in zip(axes, lambdas):
        g = b[b["lambda"] == lam].groupby("n").mean(numeric_only=True)
        for key in ("sp", "mo", "moaco", "opt"):
            lab, ls, mk, col = STYLE[key]
            ax.plot(g.index, g[f"omega_{key}"], ls, marker=mk, color=col, ms=5 if key != "opt" else 8,
                    lw=1.6, label=lab, mfc="white" if key == "sp" else col)
        ax.set_title(f"$\\lambda={lam}$")
        ax.set_xlabel("Number of flows, $n$")
        ax.set_ylim(bottom=0)
    axes[0].set_ylabel("Average number of overlaps")
    axes[0].legend(frameon=True, framealpha=0.9, loc="upper left")
    fig.suptitle(note, fontsize=8.5, y=1.02)
    fig.tight_layout()
    save(fig, out_dir, "fig1_overlaps_vs_optimum.png")

    # --- fig2: gap to the minimum
    fig, axes = plt.subplots(1, len(lambdas), figsize=(11, 3.4))
    for ax, lam in zip(axes, lambdas):
        s = b[b["lambda"] == lam].assign(gmo=lambda x: x.omega_mo - x.omega_opt,
                                         gac=lambda x: x.omega_moaco - x.omega_opt)
        g = s.groupby("n")
        ns = np.array(sorted(s.n.unique()))
        x = np.arange(ns.size)
        wbar = 0.38
        gmo, gac = g.gmo.mean().values, g.gac.mean().values
        ax.bar(x - wbar / 2, gmo, wbar, color=STYLE["mo"][3], label="MO")
        ax.bar(x + wbar / 2, gac, wbar, color=STYLE["moaco"][3], label="MO-ACS")
        pct = g.apply(lambda q: 100 * (q.omega_mo == q.omega_opt).mean(), include_groups=False).values
        for xi, (v, p) in enumerate(zip(gmo, pct)):
            ax.text(xi - wbar / 2, v, f"{p:.0f}%", ha="center", va="bottom", fontsize=7.5)
        ax.set_xticks(x)
        ax.set_xticklabels([str(v) for v in ns])
        ax.set_title(f"$\\lambda={lam}$")
        ax.set_xlabel("Number of flows, $n$")
        ax.set_ylim(0, max(gmo.max(), 0.1) * 1.3)
    axes[0].set_ylabel("Overlaps above the minimum\n(mean, $\\Omega-\\Omega^{*}$)")
    axes[0].legend(frameon=True, framealpha=0.9, loc="upper left")
    fig.suptitle(note + "; labels: % of instances where MO reaches the minimum", fontsize=8.5, y=1.02)
    fig.tight_layout()
    save(fig, out_dir, "fig2_gap_to_optimum.png")

    # --- fig3: schedulability ceiling
    fig, axes = plt.subplots(1, len(lambdas), figsize=(11, 3.4), sharey=True)
    for ax, lam in zip(axes, lambdas):
        g = b[b["lambda"] == lam].groupby("n").mean(numeric_only=True)
        for key in ("sp", "mo", "moaco", "opt"):
            lab, ls, mk, col = STYLE[key]
            ax.plot(g.index, g[f"sched_{key}"], ls, marker=mk, color=col, ms=5 if key != "opt" else 8,
                    lw=1.6, label=lab, mfc="white" if key == "sp" else col)
        ax.set_title(f"$\\lambda={lam}$")
        ax.set_xlabel("Number of flows, $n$")
        ax.set_ylim(0, 1.05)
    axes[0].set_ylabel("Schedulability ratio ($m=8$)")
    axes[0].legend(frameon=True, framealpha=0.9, loc="lower left")
    fig.suptitle(note + "; 'Minimum' = routes of the exact minimum of overlaps", fontsize=8.5, y=1.02)
    fig.tight_layout()
    save(fig, out_dir, "fig3_schedulability_ceiling.png")

    # --- summary
    print(f"\n{note}")
    print(f"{'lam':>3} {'n':>3} | {'Om SP':>6} {'Om MO':>6} {'Om ACS':>6} {'Om min':>6} | "
          f"{'MO opt%':>7} {'ACS opt%':>8} | {'sch MO':>6} {'sch ACS':>7} {'sch min':>7}")
    for (lam, n), q in b.groupby(["lambda", "n"]):
        print(f"{lam:>3} {n:>3} | {q.omega_sp.mean():6.2f} {q.omega_mo.mean():6.2f} {q.omega_moaco.mean():6.2f} "
              f"{q.omega_opt.mean():6.2f} | {100 * (q.omega_mo == q.omega_opt).mean():7.0f} "
              f"{100 * (q.omega_moaco == q.omega_opt).mean():8.0f} | {q.sched_mo.mean():6.2f} "
              f"{q.sched_moaco.mean():7.2f} {q.sched_opt.mean():7.2f}")
    exc_mo = 100 * (b.omega_mo - b.omega_opt).sum() / b.omega_mo.sum()
    print(f"\nMO overlaps above the minimum: {exc_mo:.1f}% of MO's overlaps | MO optimal in "
          f"{100 * (b.omega_mo == b.omega_opt).mean():.1f}% | MO-ACS optimal in "
          f"{100 * (b.omega_moaco == b.omega_opt).mean():.1f}% | MILP max time {b.time_s.max():.1f}s")


if __name__ == "__main__":
    main()
