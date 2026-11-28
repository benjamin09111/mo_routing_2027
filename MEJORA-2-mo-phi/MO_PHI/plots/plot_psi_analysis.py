"""
Key figures for MEJORA-2-mo-phi: sensitivity of MO to the penalty factor psi.

Usage (from the MEJORA-2-mo-phi folder):
    python MO_PHI/plots/plot_psi_analysis.py MO_PHI/results_psi_analysis.mat IMAGENES-GRAFICOS

Figures (white background, serif font, 300 DPI, same style as MEJORA-1-mo-sp):
    fig1_overlap_reduction_vs_psi.png  quality: % overlap reduction vs SP, per lambda
    fig2_iterations_vs_psi.png         speed: iterations to reach the best-known solution
    fig3_convergence_vs_iteration.png  how MO converges for small / paper / large psi
    fig4_schedulability_vs_psi.png     EDF schedulability ratio vs psi (m channels)
Shaded bands are 95% confidence intervals of the mean over topologies.
"""

import os
import sys

import numpy as np
import scipy.io as sio
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams.update({
    "font.family": "serif",
    "font.size": 10,
    "axes.titlesize": 10.5,
    "axes.labelsize": 10,
    "legend.fontsize": 8.5,
    "xtick.labelsize": 8.5,
    "ytick.labelsize": 8.5,
    "axes.grid": True,
    "grid.linestyle": "--",
    "grid.alpha": 0.45,
    "figure.dpi": 150,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})

COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c"]
PSI_STAR_COLOR = "#7f7f7f"


def load_results(path):
    mat = sio.loadmat(path, struct_as_record=False, squeeze_me=False)
    res = mat["res"][0, 0]

    def get(name):
        return np.asarray(getattr(res, name))

    out = {name: get(name) for name in res._fieldnames if name not in ("cfg",)}
    for key in ("psi_grid", "lambdas", "n_list", "psi_auto"):
        out[key] = out[key].ravel().astype(float)
    for key in ("m", "num_tests", "k_max", "psi_star_old"):
        out[key] = float(out[key].ravel()[0])
    return out


def mean_ci(x, axis=0):
    """Mean and 95% CI half-width along axis."""
    x = np.asarray(x, dtype=float)
    k = x.shape[axis]
    mean = x.mean(axis=axis)
    if k < 2:
        return mean, np.zeros_like(mean)
    half = 1.96 * x.std(axis=axis, ddof=1) / np.sqrt(k)
    return mean, half


def mark_reference_psis(ax, r, show_label=True):
    ax.axvline(r["psi_star_old"], color=PSI_STAR_COLOR, linestyle=":", linewidth=1.4,
               label=r"$\psi^*=0.0261$ (2-mo-phi)" if show_label else None)


def save(fig, out_dir, name):
    path = os.path.join(out_dir, name)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path}")


def pick_n_indices(r, wanted):
    n_list = list(r["n_list"].astype(int))
    return [n_list.index(n) for n in wanted if n in n_list]


def fig1_quality(r, out_dir):
    psi = r["psi_grid"]
    n_idx = pick_n_indices(r, [14, 22]) or [len(r["n_list"]) - 1]
    fig, axes = plt.subplots(1, len(n_idx), figsize=(6.5 * len(n_idx) / 1.35, 3.8), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, ni in zip(axes, n_idx):
        for li, lam in enumerate(r["lambdas"]):
            om = r["omega"][li, ni]                    # T x P
            sp = r["omega_sp"][li, ni][:, None]        # T x 1
            valid = sp[:, 0] > 0
            red = 100.0 * (1.0 - om[valid] / sp[valid])
            m, h = mean_ci(red, axis=0)
            c = COLORS[li % 3]
            ax.plot(psi, m, "-o", color=c, linewidth=1.8, markersize=4,
                    markerfacecolor="white", label=rf"$\lambda={int(lam)}$")
            ax.fill_between(psi, m - h, m + h, color=c, alpha=0.15, linewidth=0)
            ia = int(np.argmin(np.abs(psi - r["psi_auto"][li])))
            ax.plot(psi[ia], m[ia], marker="*", markersize=13, color=c,
                    markeredgecolor="black", markeredgewidth=0.6, zorder=5)
        mark_reference_psis(ax, r, show_label=(ax is axes[0]))
        ax.set_xscale("log")
        ax.set_xlabel(r"Penalty factor $\psi$")
        ax.set_title(rf"$n={int(r['n_list'][ni])}$ flows")
    axes[0].set_ylabel("Overlap reduction vs. SP (%)")
    star = plt.Line2D([], [], marker="*", color="gray", markeredgecolor="black",
                      linestyle="none", markersize=11, label=r"$\psi_{auto}=\lambda/N$ (paper)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles + [star], labels + [star.get_label()], loc="lower center",
               ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.06))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, out_dir, "fig1_overlap_reduction_vs_psi.png")


def fig2_speed(r, out_dir):
    psi = r["psi_grid"]
    n_idx = pick_n_indices(r, [14, 22]) or [len(r["n_list"]) - 1]
    fig, axes = plt.subplots(2, len(n_idx), figsize=(6.5 * len(n_idx) / 1.35, 5.4),
                             sharex=True, gridspec_kw={"height_ratios": [2.2, 1]})
    axes = np.array(axes).reshape(2, -1)
    for col, ni in enumerate(n_idx):
        ax_k, ax_r = axes[0, col], axes[1, col]
        for li, lam in enumerate(r["lambdas"]):
            c = COLORS[li % 3]
            m, h = mean_ci(r["k_target"][li, ni], axis=0)
            reach = 100.0 * r["reached"][li, ni].mean(axis=0)
            ax_k.plot(psi, m, "-o", color=c, linewidth=1.8, markersize=4,
                      markerfacecolor="white", label=rf"$\lambda={int(lam)}$")
            ax_k.fill_between(psi, m - h, m + h, color=c, alpha=0.15, linewidth=0)
            ia = int(np.argmin(np.abs(psi - r["psi_auto"][li])))
            ax_k.plot(psi[ia], m[ia], marker="*", markersize=13, color=c,
                      markeredgecolor="black", markeredgewidth=0.6, zorder=5)
            ax_r.plot(psi, reach, "-s", color=c, linewidth=1.5, markersize=3.5)
        for ax in (ax_k, ax_r):
            mark_reference_psis(ax, r, show_label=(ax is axes[0, 0]))
            ax.set_xscale("log")
        ax_k.set_title(rf"$n={int(r['n_list'][ni])}$ flows")
        ax_r.set_xlabel(r"Penalty factor $\psi$")
        ax_r.set_ylim(0, 105)
    axes[0, 0].set_ylabel("Iterations to best-known\nsolution (lower = faster)")
    axes[1, 0].set_ylabel("Instances that\nreach it (%)")
    axes[0, 0].legend(loc="upper center", frameon=True, framealpha=0.9)
    fig.tight_layout()
    save(fig, out_dir, "fig2_iterations_vs_psi.png")


def fig3_convergence(r, out_dir):
    psi = r["psi_grid"]
    ni = (pick_n_indices(r, [22]) or [len(r["n_list"]) - 1])[0]
    k = np.arange(r["trace_mean"].shape[-1])
    fig, axes = plt.subplots(1, len(r["lambdas"]), figsize=(11, 3.5))
    axes = np.atleast_1d(axes)
    for li, (ax, lam) in enumerate(zip(axes, r["lambdas"])):
        choices = [
            (float(psi.min()), "very small", "#9467bd", ":"),
            (r["psi_star_old"], r"$\psi^*=0.0261$", PSI_STAR_COLOR, "-."),
            (r["psi_auto"][li], r"$\psi_{auto}$ (paper)", COLORS[li % 3], "-"),
            (1.0, "large", "#d62728", "--"),
        ]
        for value, label, color, style in choices:
            ip = int(np.argmin(np.abs(psi - value)))
            ax.plot(k, r["trace_mean"][li, ni, ip], linestyle=style, color=color, linewidth=1.8)
        sp = r["omega_sp"][li, ni].mean()
        ax.axhline(sp, color="black", linewidth=0.9, alpha=0.5)
        ax.text(k[-1], sp, "SP", ha="right", va="bottom", fontsize=8)
        ax.set_xscale("symlog", linthresh=1)
        ax.set_xlim(0, k[-1])
        ax.set_ylim(bottom=0)
        ax.set_title(rf"$\lambda={int(lam)}$, $n={int(r['n_list'][ni])}$")
        ax.set_xlabel("MO iteration $k$")
    axes[0].set_ylabel(r"Best overlaps so far, $\bar{\Omega}$")
    styles = [("#9467bd", ":", r"very small $\psi$ (0.001)"),
              (PSI_STAR_COLOR, "-.", r"$\psi^*=0.0261$ (2-mo-phi)"),
              ("black", "-", r"$\psi_{auto}=\lambda/N$ (paper, color of panel)"),
              ("#d62728", "--", r"large $\psi$ (1)")]
    handles = [plt.Line2D([], [], color=c, linestyle=s, linewidth=1.8, label=l) for c, s, l in styles]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    save(fig, out_dir, "fig3_convergence_vs_iteration.png")


def fig4_schedulability(r, out_dir):
    psi = r["psi_grid"]
    n_list = list(r["n_list"].astype(int))
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for li, lam in enumerate(r["lambdas"]):
        sp_ratio = r["sched_sp"][li].mean(axis=-1)                  # per n
        mo_auto = r["sched"][li].mean(axis=1)                        # n x P
        ia = int(np.argmin(np.abs(psi - r["psi_auto"][li])))
        # most informative n: MO(psi_auto) ratio closest to 0.5
        ni = int(np.argmin(np.abs(mo_auto[:, ia] - 0.5)))
        c = COLORS[li % 3]
        y = mo_auto[ni]
        ax.plot(psi, y, "-o", color=c, linewidth=1.8, markersize=4, markerfacecolor="white",
                label=rf"$\lambda={int(lam)}$, $n={n_list[ni]}$ MO")
        ax.axhline(sp_ratio[ni], color=c, linestyle="--", linewidth=1.2, alpha=0.8,
                   label=rf"$\lambda={int(lam)}$, $n={n_list[ni]}$ SP")
        ax.plot(psi[ia], y[ia], marker="*", markersize=13, color=c,
                markeredgecolor="black", markeredgewidth=0.6, zorder=5)
    mark_reference_psis(ax, r)
    ax.set_xscale("log")
    ax.set_ylim(0, 1.05)
    ax.set_xlabel(r"Penalty factor $\psi$")
    ax.set_ylabel(f"Schedulability ratio (m = {int(r['m'])})")
    ax.legend(loc="lower left", frameon=True, framealpha=0.9, fontsize=7.5, ncol=2)
    fig.tight_layout()
    save(fig, out_dir, "fig4_schedulability_vs_psi.png")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    mat_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, "..", "results_psi_analysis.mat")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(here, "..", "..", "IMAGENES-GRAFICOS")
    if not os.path.exists(mat_path):
        sys.exit(f"Results file not found: {mat_path}")
    os.makedirs(out_dir, exist_ok=True)
    r = load_results(mat_path)
    print(f"Loaded {mat_path}: {int(r['num_tests'])} topologies, psi grid = {r['psi_grid']}")
    fig1_quality(r, out_dir)
    fig2_speed(r, out_dir)
    fig3_convergence(r, out_dir)
    fig4_schedulability(r, out_dir)


if __name__ == "__main__":
    main()
