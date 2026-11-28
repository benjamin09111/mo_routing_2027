"""
Script de generacion de las 6 figuras canonicas de la replica NG-RES 2021 (SP vs MO).
Lee mo_sp_pt1/results_control.mat y renderiza las figuras en calidad de publicacion
(Paper Quality, 300 DPI, fuente serif estilo LaTeX) siguiendo AGENTS.md.
"""

import os
import scipy.io as sio
import numpy as np
import matplotlib.pyplot as plt

# Global style configuration (AGENTS.md)
plt.rcParams.update({
    "font.family":      "serif",
    "font.size":        10,
    "axes.titlesize":   11,
    "axes.labelsize":   10,
    "legend.fontsize":  8.5,
    "xtick.labelsize":  8.5,
    "ytick.labelsize":  8.5,
    "axes.grid":        True,
    "grid.linestyle":   "--",
    "grid.alpha":       0.45,
    "figure.dpi":       150,
})

def main():
    import sys
    repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        mat_path = sys.argv[1]
    else:
        candidates = [
            os.path.join(os.getcwd(), "RESULTS.mat"),
            os.path.join(os.getcwd(), "results_control.mat"),
            os.path.join(os.getcwd(), "MO_SP", "results_control.mat"),
            os.path.join(repo_root, "mo_sp_pt1", "results_control.mat"),
            os.path.join(repo_root, "results_control.mat"),
            os.path.join(repo_root, "RESULTADOS.mat"),
        ]
        mat_path = None
        for c in candidates:
            if os.path.exists(c):
                mat_path = c
                break

    if not mat_path or not os.path.exists(mat_path):
        print(f"Error: no valid .mat file found.")
        return

    print(f"Loading data from: {mat_path}")
    mat = sio.loadmat(mat_path, struct_as_record=False, squeeze_me=True)
    res = mat["results"]
    sched = mat["sched"]

    if len(sys.argv) > 2:
        out_dir = sys.argv[2]
    else:
        mat_dir = os.path.dirname(os.path.abspath(mat_path))
        if os.path.exists(os.path.join(mat_dir, "IMAGENES-GRAFICOS")):
            out_dir = os.path.join(mat_dir, "IMAGENES-GRAFICOS")
        elif os.path.exists(os.path.join(os.getcwd(), "IMAGENES-GRAFICOS")):
            out_dir = os.path.join(os.getcwd(), "IMAGENES-GRAFICOS")
        else:
            out_dir = os.path.join(repo_root, "mo_sp_pt1", "figures")
    os.makedirs(out_dir, exist_ok=True)

    n_range = res.n_range
    lambdas = res.lambdas
    m_contention = res.m_values
    m_sched = sched.m_values

    colors_lambda = ["#1f77b4", "#ff7f0e", "#2ca02c"]

    # =========================================================================
    # Figura 1: Average number of overlaps vs. n
    # =========================================================================
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for i, lam in enumerate(lambdas):
        c = colors_lambda[i % len(colors_lambda)]
        ax.plot(n_range, res.mean_overlaps_sp[i, :], linestyle="--", marker="o",
                color=c, linewidth=1.8, markerfacecolor="white", markersize=4.5,
                label=f"$\\lambda={lam}$ SP")
        ax.plot(n_range, res.mean_overlaps_mo[i, :], linestyle="-", marker="s",
                color=c, linewidth=1.8, markerfacecolor=c, markersize=4.5,
                label=f"$\\lambda={lam}$ MO")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("Average number of overlaps")
    ax.set_xlim([min(n_range), max(n_range)])
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", frameon=True, framealpha=0.9)
    fig1_path = os.path.join(out_dir, "fig1_overlaps_vs_n.png")
    fig.savefig(fig1_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {fig1_path}")

    # =========================================================================
    # Figura 2: Average routes length (hops) vs. n
    # =========================================================================
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for i, lam in enumerate(lambdas):
        c = colors_lambda[i % len(colors_lambda)]
        ax.plot(n_range, res.mean_hops_sp[i, :], linestyle="--", marker="o",
                color=c, linewidth=1.8, markerfacecolor="white", markersize=4.5,
                label=f"$\\lambda={lam}$ SP")
        ax.plot(n_range, res.mean_hops_mo[i, :], linestyle="-", marker="s",
                color=c, linewidth=1.8, markerfacecolor=c, markersize=4.5,
                label=f"$\\lambda={lam}$ MO")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("Average routes length")
    ax.set_xlim([min(n_range), max(n_range)])
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", frameon=True, framealpha=0.9)
    fig2_path = os.path.join(out_dir, "fig2_hops_vs_n.png")
    fig.savefig(fig2_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {fig2_path}")

    # =========================================================================
    # Figura 3: Average worst-case conflict demand vs. n
    # =========================================================================
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for i, lam in enumerate(lambdas):
        c = colors_lambda[i % len(colors_lambda)]
        ax.plot(n_range, res.mean_conflict_sp[i, :], linestyle="--", marker="o",
                color=c, linewidth=1.8, markerfacecolor="white", markersize=4.5,
                label=f"$\\lambda={lam}$ SP")
        ax.plot(n_range, res.mean_conflict_mo[i, :], linestyle="-", marker="s",
                color=c, linewidth=1.8, markerfacecolor=c, markersize=4.5,
                label=f"$\\lambda={lam}$ MO")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("Average worst-case conflict demand")
    ax.set_xlim([min(n_range), max(n_range)])
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", frameon=True, framealpha=0.9)
    fig3_path = os.path.join(out_dir, "fig3_conflict_demand_vs_n.png")
    fig.savefig(fig3_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {fig3_path}")

    # =========================================================================
    # Figura 4: Average worst-case contention demand vs. n
    # =========================================================================
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    colors_m = ["#1f77b4", "#ff7f0e", "#2ca02c"]
    for i, m_val in enumerate(m_contention):
        c = colors_m[i % len(colors_m)]
        ax.plot(n_range, res.mean_contention_sp[i, :], linestyle="--", marker="o",
                color=c, linewidth=1.8, markerfacecolor="white", markersize=4.5,
                label=f"$m={m_val}$ SP")
        ax.plot(n_range, res.mean_contention_mo[i, :], linestyle="-", marker="s",
                color=c, linewidth=1.8, markerfacecolor=c, markersize=4.5,
                label=f"$m={m_val}$ MO")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("Average worst-case contention demand")
    ax.set_xlim([min(n_range), max(n_range)])
    ax.set_ylim(bottom=0)
    ax.legend(loc="upper left", frameon=True, framealpha=0.9)
    fig4_path = os.path.join(out_dir, "fig4_contention_demand_vs_n.png")
    fig.savefig(fig4_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {fig4_path}")

    # =========================================================================
    # Figura 5: Schedulability ratio vs. n (varying density: lambda=4,8,12, m=8)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for i, lam in enumerate(sched.lambdas):
        c = colors_lambda[i % len(colors_lambda)]
        ax.plot(sched.n_range, sched.ratio_density_sp[i, :], linestyle="--", marker="o",
                color=c, linewidth=1.8, markerfacecolor="white", markersize=4.5,
                label=f"$\\lambda={lam}$ SP")
        ax.plot(sched.n_range, sched.ratio_density_mo[i, :], linestyle="-", marker="s",
                color=c, linewidth=1.8, markerfacecolor=c, markersize=4.5,
                label=f"$\\lambda={lam}$ MO")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("Schedulability ratio")
    ax.set_xlim([min(sched.n_range), max(sched.n_range)])
    ax.set_ylim([0, 1.05])
    ax.legend(loc="lower left", frameon=True, framealpha=0.9)
    fig5_path = os.path.join(out_dir, "fig5_sched_density_vs_n.png")
    fig.savefig(fig5_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {fig5_path}")

    # =========================================================================
    # Figura 6: Schedulability ratio vs. n (varying channels: m=2,8,16, lambda=4)
    # =========================================================================
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for i, m_val in enumerate(m_sched):
        c = colors_m[i % len(colors_m)]
        ax.plot(sched.n_range, sched.ratio_channels_sp[i, :], linestyle="--", marker="o",
                color=c, linewidth=1.8, markerfacecolor="white", markersize=4.5,
                label=f"$m={m_val}$ SP")
        ax.plot(sched.n_range, sched.ratio_channels_mo[i, :], linestyle="-", marker="s",
                color=c, linewidth=1.8, markerfacecolor=c, markersize=4.5,
                label=f"$m={m_val}$ MO")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("Schedulability ratio")
    ax.set_xlim([min(sched.n_range), max(sched.n_range)])
    ax.set_ylim([0, 1.05])
    ax.legend(loc="lower left", frameon=True, framealpha=0.9)
    fig6_path = os.path.join(out_dir, "fig6_sched_channels_vs_n.png")
    fig.savefig(fig6_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {fig6_path}")

    print("The 6 canonical figures were generated.")

if __name__ == "__main__":
    main()
