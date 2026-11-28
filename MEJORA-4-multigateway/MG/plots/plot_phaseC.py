"""
Phase C figures of MEJORA-4-multigateway (SP vs MO vs MO+ACO, multiple gateways).

  figC1_deviation_routing_degree.png  professor's point (b): deviation of the
        schedulability ratio of degree+MO and degree+MO+ACO w.r.t. degree+SP, per k.
  figC2_deviation_best_centrality.png professor's point (c): deviation of
        [best centrality + MO] and [best centrality + MO+ACO] w.r.t. degree+SP, per k.
        "Best" centrality per k = highest mean schedulability (over n) under MO+ACO
        [selected on the same data: declared].
  figC3_sched_vs_n.png                 schedulability vs n, degree, SP/MO/MO+ACO, per k.
  figC4_overlaps_hops_vs_n.png         overlaps and route length vs n (degree), per k.
Also prints a paired table (MO+ACO - SP, MO - SP) with 95% CI.

Usage (from MEJORA-4-multigateway):
    python MG/plots/plot_phaseC.py MG/results_mg_routing_final.mat IMAGENES-GRAFICOS
"""

import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import scipy.io as sio
from scipy import stats

plt.rcParams.update({
    "font.family": "serif", "font.size": 10, "axes.titlesize": 11, "axes.labelsize": 10,
    "legend.fontsize": 8.5, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "axes.grid": True, "grid.linestyle": "--", "grid.alpha": 0.45, "figure.dpi": 150,
})
R_STYLE = [("SP", "--", "o", "#7f7f7f"), ("MO", "-", "s", "#1f77b4"), ("MO+ACO", ":", "^", "#d62728")]
K_COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c"]


def ci_band(d):
    """mean and 95% t half-width over the last axis."""
    m = d.mean(axis=-1)
    T = d.shape[-1]
    sd = d.std(axis=-1, ddof=1)
    h = stats.t.ppf(0.975, T - 1) * sd / np.sqrt(T)
    return m, h


def save(fig, out_dir, name):
    p = os.path.join(out_dir, name)
    fig.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {p}")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "MG/results_mg_routing_final.mat"
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "IMAGENES-GRAFICOS"
    os.makedirs(out_dir, exist_ok=True)
    mat = sio.loadmat(path, squeeze_me=True, struct_as_record=False)
    cfg, raw = mat["cfg"], mat["raw"]
    methods = list(np.atleast_1d(cfg.route_gw_methods))
    ks = np.atleast_1d(cfg.k_list).astype(int)
    n = np.atleast_1d(cfg.n_range).astype(int)
    S = np.asarray(raw.sched, float)       # R x M x K x Nn x T
    O = np.asarray(raw.omega, float)
    Hh = np.asarray(raw.hops, float)
    Tm = np.asarray(raw.time, float)
    T = S.shape[-1]
    i_deg = methods.index("degree")
    note = f"{T} topologies, N={int(cfg.N)}, d={float(cfg.density)}, m={int(cfg.m_fixed)}"

    # --- C1: (b) degree + MO / MO+ACO vs degree + SP
    fig, axes = plt.subplots(1, len(ks), figsize=(11, 3.3), sharey=True)
    for ki, k in enumerate(ks):
        ax = axes[ki]
        for r in (1, 2):
            lab, ls, mk, col = R_STYLE[r]
            m, h = ci_band(S[r, i_deg, ki] - S[0, i_deg, ki])
            ax.plot(n, m, ls, marker=mk, color=col, ms=3.5, lw=1.6, label=f"Degree + {lab}")
            ax.fill_between(n, m - h, m + h, color=col, alpha=0.15, lw=0)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(f"$k={k}$")
        ax.set_xlabel("Number of flows, $n$")
    axes[0].set_ylabel("Deviation w.r.t. Degree + SP\n(schedulability ratio)")
    axes[0].legend(loc="upper left", frameon=True, framealpha=0.9)
    fig.suptitle(note + "; bands: 95% CI (paired)", fontsize=8.5, y=1.02)
    fig.tight_layout()
    save(fig, out_dir, "figC1_deviation_routing_degree.png")

    # --- C2: (c) best centrality + MO / MO+ACO vs degree + SP
    best = [int(np.argmax(S[2, :, ki].mean(axis=(1, 2)))) for ki in range(len(ks))]
    fig, axes = plt.subplots(1, len(ks), figsize=(11, 3.3), sharey=True)
    for ki, k in enumerate(ks):
        ax = axes[ki]
        b = best[ki]
        for r in (1, 2):
            lab, ls, mk, col = R_STYLE[r]
            m, h = ci_band(S[r, b, ki] - S[0, i_deg, ki])
            ax.plot(n, m, ls, marker=mk, color=col, ms=3.5, lw=1.6,
                    label=f"{methods[b].capitalize()} + {lab}")
            ax.fill_between(n, m - h, m + h, color=col, alpha=0.15, lw=0)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(f"$k={k}$ (best: {methods[b]})")
        ax.set_xlabel("Number of flows, $n$")
        ax.legend(loc="upper left", frameon=True, framealpha=0.9, fontsize=7.5)
    axes[0].set_ylabel("Deviation w.r.t. Degree + SP\n(schedulability ratio)")
    fig.suptitle(note + "; best centrality per k = highest mean schedulability under MO+ACO",
                 fontsize=8.5, y=1.02)
    fig.tight_layout()
    save(fig, out_dir, "figC2_deviation_best_centrality.png")

    # --- C5: deviation of other centralities w.r.t. degree, under MO+ACO (analog of B1)
    cstyle = {"betweenness": ("#d62728", "o", "BC"), "closeness": ("#9467bd", "s", "CC"),
              "eigenvector": ("#8c564b", "^", "EC")}
    fig, axes = plt.subplots(1, len(ks), figsize=(11, 3.3), sharey=True)
    for ki, k in enumerate(ks):
        ax = axes[ki]
        for m_name, (col, mk, lab) in cstyle.items():
            d = (S[2, methods.index(m_name), ki] - S[2, i_deg, ki]).mean(axis=-1)
            ax.plot(n, d, marker=mk, color=col, ms=3.5, lw=1.4, label=lab)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(f"$k={k}$, MO+ACO routing")
        ax.set_xlabel("Number of flows, $n$")
    axes[0].set_ylabel("Deviation w.r.t. degree\n(schedulability ratio)")
    axes[0].legend(frameon=True, framealpha=0.9, loc="lower left")
    fig.suptitle(note, fontsize=8.5, y=1.02)
    fig.tight_layout()
    save(fig, out_dir, "figC5_deviation_centralities_moaco.png")

    # --- C3: schedulability vs n (degree)
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for ki, k in enumerate(ks):
        col = K_COLORS[ki]
        for r, (lab, ls, mk, _) in enumerate(R_STYLE):
            ax.plot(n, S[r, i_deg, ki].mean(axis=-1), ls, marker=mk, color=col, ms=4,
                    mfc="white" if r == 0 else col, lw=1.6, label=f"$k={k}$ {lab}")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel(f"Schedulability ratio ($m={int(cfg.m_fixed)}$)")
    ax.set_ylim(0, 1.05)
    ax.set_title("Degree centrality gateways; " + note, fontsize=8.5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    save(fig, out_dir, "figC3_sched_vs_n.png")

    # --- C4: overlaps and hops (degree)
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6))
    for ki, k in enumerate(ks):
        col = K_COLORS[ki]
        for r, (lab, ls, mk, _) in enumerate(R_STYLE):
            kw = dict(color=col, marker=mk, ms=3.5, lw=1.5, mfc="white" if r == 0 else col)
            axes[0].plot(n, O[r, i_deg, ki].mean(axis=-1), ls, label=f"$k={k}$ {lab}", **kw)
            axes[1].plot(n, Hh[r, i_deg, ki].mean(axis=-1), ls, **kw)
    axes[0].set_ylabel("Average number of overlaps")
    axes[1].set_ylabel("Average routes length (links)")
    for ax in axes:
        ax.set_xlabel("Number of flows, $n$")
        ax.set_ylim(bottom=0)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, -0.12))
    fig.suptitle("Degree centrality gateways; " + note, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, out_dir, "figC4_overlaps_hops_vs_n.png")

    # --- paired summary table (degree)
    print(f"\nPaired differences vs SP (degree), mean over n and topologies [95% CI over topologies]")
    for ki, k in enumerate(ks):
        for r in (1, 2):
            d = (S[r, i_deg, ki] - S[0, i_deg, ki]).mean(axis=0)      # per topology, mean over n
            m, h = d.mean(), stats.t.ppf(0.975, T - 1) * d.std(ddof=1) / np.sqrt(T)
            red = 100 * (1 - O[r, i_deg, ki].sum() / O[0, i_deg, ki].sum())
            dh = 100 * (Hh[r, i_deg, ki].mean() / Hh[0, i_deg, ki].mean() - 1)
            tx = Tm[r, i_deg, ki].mean() / max(Tm[0, i_deg, ki].mean(), 1e-12)
            print(f"  k={k} {R_STYLE[r][0]:7s}: sched {m:+.3f} [{m - h:+.3f},{m + h:+.3f}] | "
                  f"overlaps -{red:.1f}% | hops {dh:+.1f}% | time x{tx:.0f} vs SP")
    for ki, k in enumerate(ks):
        means = S[2, :, ki].mean(axis=(1, 2))
        print(f"  k={k}: mean sched under MO+ACO by centrality: " +
              ", ".join(f"{m}={v:.3f}" for m, v in zip(methods, means)))


if __name__ == "__main__":
    main()
