"""
Trade-off and cost figures for MO+ACO (MEJORA-3).

  fig7_tradeoff_hop_budget.png  (needs the pilot file, which has the hop-budget sweep)
      Change vs MO of overlaps, route length and schedulability (m=8) as a function
      of the hop budget (extra links allowed over SP), per lambda.
  fig8_tradeoff_overlaps_vs_hops.png  (pilot file)
      Overlaps vs route length: SP, MO and MO+ACO for each hop budget, per lambda and n.
  fig9_cpu_time_vs_n.png  (any results file)
      Routing CPU time of MO and MO+ACO vs n.

Usage (from MEJORA-3-mo-aco):
    python MO_ACO/plots/plot_moaco_tradeoff.py MO_ACO/results_moaco_pilot.mat IMAGENES-GRAFICOS
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import scipy.io as sio

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "legend.fontsize": 8,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "axes.grid": True,
    "grid.linestyle": "--",
    "grid.alpha": 0.45,
    "figure.dpi": 150,
})
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c"]


def budget_label(s):
    return "no cap" if np.isinf(s) else f"+{int(s)}"


def main():
    mat_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join("MO_ACO", "results_moaco_pilot.mat")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "IMAGENES-GRAFICOS"
    os.makedirs(out_dir, exist_ok=True)
    mat = sio.loadmat(mat_path, struct_as_record=False, squeeze_me=True)
    raw, cfg = mat["raw"], mat["cfg"]
    lambdas = np.atleast_1d(cfg.lambdas).astype(int)
    n_range = np.atleast_1d(cfg.n_range).astype(int)
    m_list = np.atleast_1d(raw.m_list).astype(int)
    im8 = int(np.where(m_list == int(cfg.m_fixed))[0][0])
    A = lambda name: np.asarray(getattr(raw, name), dtype=float)

    slacks = np.atleast_1d(np.asarray(raw.slack_sweep, dtype=float))
    if slacks.size > 0:
        om_mo, hp_mo = A("omega_mo"), A("hops_mo")
        sc_mo = A("sched_mo")[..., im8]
        om_s, hp_s = A("sweep_omega"), A("sweep_hops")   # L x Nn x T x S
        sc_s = A("sweep_sched")[..., im8]                 # L x Nn x T x S
        x = np.arange(slacks.size)

        # --- fig7: relative change vs MO, aggregated over all n and topologies
        fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
        for li, lam in enumerate(lambdas):
            c = COLORS[li]
            d_om = 100 * (om_s[li].sum(axis=(0, 1)) / om_mo[li].sum() - 1)
            d_hp = 100 * (hp_s[li].mean(axis=(0, 1)) / hp_mo[li].mean() - 1)
            d_sc = sc_s[li].mean(axis=(0, 1)) - sc_mo[li].mean()
            for ax, y in zip(axes, [d_om, d_hp, 100 * d_sc]):
                ax.plot(x, y, marker="o", color=c, linewidth=1.8, label=f"$\\lambda={lam}$")
        titles = ["Overlaps vs MO (%)", "Route length vs MO (%)", "Schedulability vs MO (pp, $m=8$)"]
        for ax, t in zip(axes, titles):
            ax.set_title(t)
            ax.axhline(0, color="black", linewidth=0.8)
            ax.set_xticks(x)
            ax.set_xticklabels([budget_label(s) for s in slacks])
            ax.set_xlabel("Hop budget (extra links over SP)")
        axes[0].legend(frameon=True, framealpha=0.9)
        fig.tight_layout()
        path = os.path.join(out_dir, "fig7_tradeoff_hop_budget.png")
        fig.savefig(path, dpi=300, bbox_inches="tight")
        plt.close(fig)
        print(f"Saved: {path}")

        # --- fig8: overlaps vs route length, per lambda (panels) and n (curves)
        show_n = [n for n in (10, 14, 18, 22) if n in n_range]
        fig, axes = plt.subplots(1, len(lambdas), figsize=(11, 3.6))
        cmap = plt.get_cmap("viridis", len(show_n) + 1)
        for li, lam in enumerate(lambdas):
            ax = axes[li]
            for k, n in enumerate(show_n):
                ni = int(np.where(n_range == n)[0][0])
                c = cmap(k)
                ax.plot(A("hops_sp")[li, ni].mean(), A("omega_sp")[li, ni].mean(), "o",
                        mfc="white", mec=c, ms=6)
                ax.plot(hp_mo[li, ni].mean(), om_mo[li, ni].mean(), "s", color=c, ms=6)
                ax.plot(hp_s[li, ni].mean(axis=0), om_s[li, ni].mean(axis=0), "-^", color=c,
                        ms=4, linewidth=1.4, label=f"$n={n}$")
            ax.set_title(f"$\\lambda={lam}$")
            ax.set_xlabel("Average routes length")
            ax.set_ylim(bottom=0)
        axes[0].set_ylabel("Average number of overlaps")
        handles = [plt.Line2D([], [], marker="o", mfc="white", mec="gray", ls="", label="SP"),
                   plt.Line2D([], [], marker="s", color="gray", ls="", label="MO"),
                   plt.Line2D([], [], marker="^", color="gray", label="MO+ACO (hop budget +0 ... no cap)")]
        handles += [plt.Line2D([], [], color=cmap(k), label=f"$n={n}$") for k, n in enumerate(show_n)]
        fig.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False,
                   bbox_to_anchor=(0.5, -0.06))
        fig.tight_layout(rect=(0, 0.06, 1, 1))
        path = os.path.join(out_dir, "fig8_tradeoff_overlaps_vs_hops.png")
        fig.savefig(path, dpi=300, bbox_inches="tight")
        plt.close(fig)
        print(f"Saved: {path}")

    # --- fig9: CPU time
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for li, lam in enumerate(lambdas):
        c = COLORS[li]
        ax.plot(n_range, 1000 * A("time_mo")[li].mean(axis=1), "-s", color=c, ms=4.5,
                label=f"$\\lambda={lam}$ MO")
        ax.plot(n_range, 1000 * A("time_moaco")[li].mean(axis=1), ":^", color=c, ms=4.5,
                linewidth=2.0, label=f"$\\lambda={lam}$ MO+ACO")
    ax.set_yscale("log")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("Routing CPU time per instance (ms)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    path = os.path.join(out_dir, "fig9_cpu_time_vs_n.png")
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()
