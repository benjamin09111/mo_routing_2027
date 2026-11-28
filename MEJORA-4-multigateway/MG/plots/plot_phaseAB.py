"""
Phase A/B figures of MEJORA-4-multigateway (SP routing), from the calibration file.

  figA1_sched_degree_vs_random.png   replica of ESL 2023 Fig. 1(a): schedulability vs n,
                                     degree vs random, k = 1, 3, 5 (paper 99% points marked)
  figB1_deviation_centralities.png   replica of ESL Fig. 1(d-f): deviation of BC, CC, EC
                                     w.r.t. degree, one panel per k (professor's point a)
  figA2_clusters_map.png             one topology: clusters and designated gateways (Fig. 1(c))

Usage (from MEJORA-4-multigateway):
    python MG/plots/plot_phaseAB.py MG/results_phaseA_calibration.mat IMAGENES-GRAFICOS [topo assign w delta]
Defaults: triu cluster 1 precise (calibrated model).
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import scipy.io as sio

plt.rcParams.update({
    "font.family": "serif", "font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
    "legend.fontsize": 8.5, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "axes.grid": True, "grid.linestyle": "--", "grid.alpha": 0.45, "figure.dpi": 150,
})
K_COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c"]
M_STYLE = {"betweenness": ("#d62728", "o", "BC"), "closeness": ("#9467bd", "s", "CC"),
           "eigenvector": ("#8c564b", "^", "EC")}


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "MG/results_phaseA_calibration.mat"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "IMAGENES-GRAFICOS"
    topo, assign, w, delta = (sys.argv[3:7] if len(sys.argv) >= 7 else ["triu", "cluster", "1", "precise"])
    os.makedirs(out_dir, exist_ok=True)
    c = sio.loadmat(path, squeeze_me=True, struct_as_record=False)["calib"]
    topo_modes = list(np.atleast_1d(c.topo_modes))
    assign_modes = list(np.atleast_1d(c.assign_modes))
    routing = np.atleast_2d(c.routing).astype(int) - 1
    r = [i for i, (t, a) in enumerate(routing) if topo_modes[t] == topo and assign_modes[a] == assign][0]
    variants = np.atleast_1d(c.variants)
    v = [i for i, x in enumerate(variants) if int(x.w) == int(w) and str(x.delta_mode) == delta][0]
    S = np.asarray(c.sched, dtype=float)[r, v]            # M x K x Nn
    cfg = c.cfg
    methods = list(np.atleast_1d(cfg.gw_methods))
    ks = np.atleast_1d(cfg.k_list).astype(int)
    n = np.atleast_1d(cfg.n_range).astype(int)
    T = int(c.num_topologies)
    tgt_deg = np.atleast_1d(cfg.target_n99.degree)
    tgt_rnd = np.atleast_1d(cfg.target_n99.random)
    i_deg, i_rnd = methods.index("degree"), methods.index("random")
    note = f"{T} topologies, N={int(cfg.N)}, d={float(cfg.density)}, m={int(cfg.m_fixed)}, SP routing"

    # --- A1: degree vs random
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for ki, k in enumerate(ks):
        col = K_COLORS[ki]
        ax.plot(n, S[i_deg, ki], "-", color=col, linewidth=2.2, label=f"Degree, $k={k}$")
        ax.plot(n, S[i_rnd, ki], "--", color=col, linewidth=1.2, label=f"Random, $k={k}$")
        ax.plot(tgt_deg[ki], 0.99, marker="*", color=col, ms=11, mec="black", ls="")
        ax.plot(tgt_rnd[ki], 0.99, marker="x", color=col, ms=8, mew=2, ls="")
    ax.plot([], [], "k*", ms=10, label="Paper: degree 99% point")
    ax.plot([], [], "kx", ms=8, mew=2, label="Paper: random 99% point")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("Schedulability ratio")
    ax.set_ylim(0, 1.05)
    ax.set_xlim(n.min(), n.max())
    ax.set_title(note, fontsize=8.5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    save(fig, out_dir, "figA1_sched_degree_vs_random.png")

    # --- B1: deviation of other centralities w.r.t. degree
    fig, axes = plt.subplots(1, len(ks), figsize=(11, 3.3), sharey=True)
    for ki, k in enumerate(ks):
        ax = axes[ki]
        for m, (col, mk, lab) in M_STYLE.items():
            d = S[methods.index(m), ki] - S[i_deg, ki]
            ax.plot(n, d, marker=mk, color=col, ms=3.5, linewidth=1.4, label=lab)
        ax.axhline(0, color="black", linewidth=0.8)
        ax.set_title(f"$k={k}$")
        ax.set_xlabel("Number of flows, $n$")
    axes[0].set_ylabel("Deviation w.r.t. degree\n(schedulability ratio)")
    axes[0].legend(frameon=True, framealpha=0.9, loc="lower left")
    fig.suptitle(note, fontsize=8.5, y=1.02)
    fig.tight_layout()
    save(fig, out_dir, "figB1_deviation_centralities.png")


def save(fig, out_dir, name):
    p = os.path.join(out_dir, name)
    fig.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {p}")


if __name__ == "__main__":
    main()
