"""
The 6 canonical NG-RES 2021 figures with three methods: SP, MO (corrected,
MEJORA-1) and MO+ACO (MEJORA-3). Same style as MEJORA-1 (white background,
serif, 300 DPI) so the figures can be compared side by side.

Usage (from MEJORA-3-mo-aco):
    python MO_ACO/plots/plot_moaco_6plots.py MO_ACO/results_moaco_final.mat IMAGENES-GRAFICOS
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
# method -> (label, line style, marker, filled marker)
METHODS = [
    ("sp", "SP", "--", "o", False),
    ("mo", "MO", "-", "s", True),
    ("moaco", "MO+ACO", ":", "^", True),
]


def plot_family(ax, x, data, group_labels):
    """data[method] is a (groups x len(x)) array; one color per group."""
    for g, glabel in enumerate(group_labels):
        c = COLORS[g % len(COLORS)]
        for key, mlabel, ls, mk, filled in METHODS:
            ax.plot(x, np.atleast_2d(data[key])[g, :], linestyle=ls, marker=mk, color=c,
                    linewidth=1.8 if key != "moaco" else 2.0,
                    markerfacecolor=c if filled else "white", markersize=4.5,
                    label=f"{glabel} {mlabel}")


def finish(fig, ax, out_dir, name, ylabel, ylim=None):
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel(ylabel)
    if ylim is None:
        ax.set_ylim(bottom=0)
    else:
        ax.set_ylim(ylim)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    path = os.path.join(out_dir, name)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path}")


def main():
    mat_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join("MO_ACO", "results_moaco_final.mat")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "IMAGENES-GRAFICOS"
    os.makedirs(out_dir, exist_ok=True)

    mat = sio.loadmat(mat_path, struct_as_record=False, squeeze_me=True)
    res, sched = mat["results"], mat["sched"]
    n_range = np.atleast_1d(res.n_range)
    lam_labels = [f"$\\lambda={int(l)}$" for l in np.atleast_1d(res.lambdas)]
    mcont_labels = [f"$m={int(m)}$" for m in np.atleast_1d(res.m_values)]
    msched_labels = [f"$m={int(m)}$" for m in np.atleast_1d(sched.m_values)]
    print(f"Loaded {mat_path}: {int(res.num_tests)} topologies per lambda")

    def get(obj, prefix):
        return {k: np.asarray(getattr(obj, f"{prefix}_{k}"), dtype=float) for k, *_ in METHODS}

    specs = [
        (res, "mean_overlaps", lam_labels, "fig1_overlaps_vs_n.png", "Average number of overlaps", None),
        (res, "mean_hops", lam_labels, "fig2_hops_vs_n.png", "Average routes length", None),
        (res, "mean_conflict", lam_labels, "fig3_conflict_demand_vs_n.png",
         "Average worst-case conflict demand", None),
        (res, "mean_contention", mcont_labels, "fig4_contention_demand_vs_n.png",
         "Average worst-case contention demand ($\\lambda=4$)", None),
        (sched, "ratio_density", lam_labels, "fig5_sched_density_vs_n.png",
         "Schedulability ratio ($m=8$)", [0, 1.05]),
        (sched, "ratio_channels", msched_labels, "fig6_sched_channels_vs_n.png",
         "Schedulability ratio ($\\lambda=4$)", [0, 1.05]),
    ]
    for obj, prefix, labels, name, ylabel, ylim in specs:
        fig, ax = plt.subplots(figsize=(6.5, 4.0))
        plot_family(ax, n_range, get(obj, prefix), labels)
        ax.set_xlim([n_range.min(), n_range.max()])
        finish(fig, ax, out_dir, name, ylabel, ylim)


if __name__ == "__main__":
    main()
