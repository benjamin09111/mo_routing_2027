"""
Calibration of K-SP (topologies 1-10): total Omega relative to MO and EDF
schedulability (m = 8) as a function of K, for both greedy orders, with and
without local search. MO and MO-ACS are shown as horizontal references.

Usage (from MEJORA-7-ksp):
    python MO_KSP/plots/plot_ksp_calibration.py MO_KSP/results_ksp_calibration.mat \
        MO_KSP/results_ksp_calibration2.mat IMAGENES-GRAFICOS/calibracion_topologias_1-10
"""

import os
import re
import sys

import matplotlib.pyplot as plt
import numpy as np
import scipy.io as sio

plt.rcParams.update({"font.family": "serif", "font.size": 10, "axes.grid": True, "grid.linestyle": "--",
                     "grid.alpha": 0.45, "legend.fontsize": 8})


def load(path):
    raw = sio.loadmat(path, struct_as_record=False, squeeze_me=True)["raw"]
    im8 = list(np.atleast_1d(raw.m_list)).index(8)
    out = {}
    for t in raw.methods:
        out[t] = (getattr(raw, f"omega_{t}").sum(), getattr(raw, f"sched_{t}")[..., im8].mean())
    return out


def main():
    paths = sys.argv[1:-1]
    out_dir = sys.argv[-1]
    os.makedirs(out_dir, exist_ok=True)
    data = {}
    for p in paths:
        data.update(load(p))
    omega_mo, sched_mo = data["mo"]
    omega_acs, sched_acs = data["moaco"]
    series = {}
    for t, (om, sc) in data.items():
        m = re.fullmatch(r"k(\d+)_(index|long)_(greedy|ls)", t)
        if m:
            series.setdefault((m.group(2), m.group(3)), {})[int(m.group(1))] = (om / omega_mo, sc)
    styles = {("index", "ls"): ("-", "o", "#1f77b4"), ("long", "ls"): ("-", "s", "#d62728"),
              ("index", "greedy"): ("--", "o", "#7fa7cc"), ("long", "greedy"): ("--", "s", "#e89a9a")}
    names = {"index": "index order", "long": "longest first", "ls": "greedy + local search", "greedy": "greedy only"}
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    for key, pts in sorted(series.items()):
        ks = sorted(pts)
        ls, mk, c = styles[key]
        label = f"K-SP, {names[key[0]]}, {names[key[1]]}"
        axes[0].plot(ks, [pts[k][0] for k in ks], ls, marker=mk, color=c, label=label)
        axes[1].plot(ks, [pts[k][1] for k in ks], ls, marker=mk, color=c, label=label)
    for ax, ymo, yacs in [(axes[0], 1.0, omega_acs / omega_mo), (axes[1], sched_mo, sched_acs)]:
        ax.axhline(ymo, color="#444444", lw=1.2, label="MO")
        ax.axhline(yacs, color="#2ca02c", lw=1.2, ls=":", label="MO-ACS")
        ax.set_xscale("log", base=2)
        ax.set_xlabel("Candidate routes per flow, $K$")
    axes[0].set_ylabel("Total overlaps $\\Omega$ / $\\Omega_{MO}$")
    axes[1].set_ylabel("Schedulability ratio ($m=8$)")
    axes[0].legend(loc="upper center", bbox_to_anchor=(1.1, -0.18), ncol=3, frameon=False)
    path = os.path.join(out_dir, "fig_calibration_K.png")
    fig.savefig(path, dpi=300, bbox_inches="tight")
    print(f"Saved: {path}")


if __name__ == "__main__":
    main()
