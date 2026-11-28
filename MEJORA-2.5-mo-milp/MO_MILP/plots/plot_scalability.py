"""
MEJORA-2.5-mo-milp: scalability figure and summary tables.

  IMAGENES-GRAFICOS/fig4_scalability.png   median CPU time of the exact MILP and of
                                           MO-ACS vs number of flows, per network size
  TABLAS/scalability_summary.csv           per (N, n): MILP/MO-ACS times, optimality,
                                           MO-ACS == MILP, mean overlaps
  TABLAS/gap_summary.csv                   per (lambda, n), topologies 11-100: mean overlaps
                                           of SP/MO/MO-ACS/minimum, % optimal, schedulability
                                           of SP/MO/MO-ACS/minimum (ceiling)

Usage (from MEJORA-2.5-mo-milp):
    python MO_MILP/plots/plot_scalability.py
"""

import os

import matplotlib.pyplot as plt
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCAL = os.path.join(HERE, "MO_MILP", "instances_scal_final_milp.csv")
MAIN = os.path.join(HERE, "MO_MILP", "instances_milp_final_milp.csv")
IMG = os.path.join(HERE, "IMAGENES-GRAFICOS")
TAB = os.path.join(HERE, "TABLAS")
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c"]

plt.rcParams.update({
    "font.family": "serif", "font.size": 10, "axes.labelsize": 10, "legend.fontsize": 8.5,
    "axes.grid": True, "grid.linestyle": "--", "grid.alpha": 0.45, "figure.dpi": 150,
})


def main():
    os.makedirs(IMG, exist_ok=True)
    os.makedirs(TAB, exist_ok=True)

    # --- scalability
    d = pd.read_csv(SCAL)
    fig, ax = plt.subplots(figsize=(6.5, 4.0))
    for k, N in enumerate(sorted(d.N.unique())):
        q = d[d.N == N].groupby("n")
        ax.plot(q.time_s.median().index, q.time_s.median().values, "-o", color=COLORS[k],
                label=f"MILP (HiGHS), N={N}")
        ax.plot(q.time_moaco.median().index, q.time_moaco.median().values, ":^", color=COLORS[k],
                label=f"MO-ACS, N={N}")
        to = d[(d.N == N) & (d.status != 0)]
        if len(to):
            ax.plot(to.n, to.time_s, "x", color=COLORS[k], ms=8, mew=1.5)
    ax.set_yscale("log")
    ax.set_xlabel("Number of flows, $n$")
    ax.set_ylabel("CPU time per instance (s)")
    ax.set_xticks(sorted(d.n.unique()))
    ax.set_title("lambda=8, 5 topologies per point (median); x = MILP not proven optimal in 120 s",
                 fontsize=8.5)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    p = os.path.join(IMG, "fig4_scalability.png")
    fig.savefig(p, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Saved:", p)

    rows = []
    for (N, n), q in d.groupby(["N", "n"]):
        rows.append({
            "N": N, "n": n, "instances": len(q),
            "milp_time_median_s": round(q.time_s.median(), 2), "milp_time_max_s": round(q.time_s.max(), 2),
            "milp_proven_optimal": int((q.status == 0).sum()),
            "moaco_time_median_s": round(q.time_moaco.median(), 2),
            "mo_time_median_s": round(q.time_mo.median(), 2),
            "moaco_equals_milp": int((q.omega_moaco == q.omega_opt).sum()),
            "omega_sp_mean": round(q.omega_sp.mean(), 2), "omega_mo_mean": round(q.omega_mo.mean(), 2),
            "omega_moaco_mean": round(q.omega_moaco.mean(), 2), "omega_milp_mean": round(q.omega_opt.mean(), 2),
        })
    p = os.path.join(TAB, "scalability_summary.csv")
    pd.DataFrame(rows).to_csv(p, index=False)
    print("Saved:", p)

    # --- main MILP study (topologies 11-100, hop budget)
    m = pd.read_csv(MAIN)
    b = m[(m.variant == "budget") & (m.trial > 10)]
    f = m[(m.variant == "free") & (m.trial > 10)][["lambda", "n", "trial", "omega_opt"]]
    b = b.merge(f, on=["lambda", "n", "trial"], suffixes=("", "_free"))
    rows = []
    for (lam, n), q in b.groupby(["lambda", "n"]):
        rows.append({
            "lambda": lam, "n": n, "instances": len(q),
            "omega_sp": round(q.omega_sp.mean(), 2), "omega_mo": round(q.omega_mo.mean(), 2),
            "omega_moaco": round(q.omega_moaco.mean(), 2), "omega_min": round(q.omega_opt.mean(), 2),
            "mo_optimal_pct": round(100 * (q.omega_mo == q.omega_opt).mean(), 1),
            "moaco_optimal_pct": round(100 * (q.omega_moaco == q.omega_opt).mean(), 1),
            "budget_equals_free_pct": round(100 * (q.omega_opt == q.omega_opt_free).mean(), 1),
            "sched_sp": round(q.sched_sp.mean(), 3), "sched_mo": round(q.sched_mo.mean(), 3),
            "sched_moaco": round(q.sched_moaco.mean(), 3), "sched_min_ceiling": round(q.sched_opt.mean(), 3),
            "milp_time_max_s": round(q.time_s.max(), 2),
        })
    p = os.path.join(TAB, "gap_summary.csv")
    pd.DataFrame(rows).to_csv(p, index=False)
    print("Saved:", p)


if __name__ == "__main__":
    main()
