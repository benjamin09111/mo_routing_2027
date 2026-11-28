"""
Figures of the LatinIoT paper, sized for the IEEE two-column layout
(column = 3.5 in, text width = 7.16 in) so that fonts stay readable in print.

  figuras_paper/fig_6clave.png     (a)-(f): overlaps, route length, conflict demand,
                                   contention demand, schedulability vs density,
                                   schedulability vs channels; SP, MO, MO-ACS
                                   (MEJORA-3 final run, topologies 11-100)
  figuras_paper/fig_psi.png        MO iterations to the best-known solution vs psi
                                   (MEJORA-2, 100 topologies)
  figuras_paper/fig_milp.png       top: overlaps above the exact minimum (MO, MO-ACS);
                                   bottom: schedulability of SP, MO, MO-ACS and of the
                                   exact-minimum routes (MEJORA-2.5, topologies 11-100)
  figuras_paper/fig_tradeoff.png   overlap reduction and schedulability gain vs MO as a
                                   function of the hop budget (MEJORA-3 pilot, topologies 1-10)
Also prints the numbers quoted in the text.

Usage (from the repository root):  python scripts_paper/make_paper_figures.py
"""

import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy.io as sio
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Language of the figure text: PAPER_LANG=es (default, figuras_paper/) or
# PAPER_LANG=en (figuras_paper_en/, used by main.english.tex). The figures are
# drawn in Spanish and translated text-by-text at save time, so both versions
# always come from the same data and layout.
LANG = os.environ.get("PAPER_LANG", "es")
OUT = os.path.join(ROOT, "figuras_paper" if LANG == "es" else "figuras_paper_en")
TRANSLATION = [  # substring replacements, applied in order (longest/specific first)
    ("(a) Solapes", "(a) Overlaps"),
    ("(b) Largo de ruta (nodos)", "(b) Route length (nodes)"),
    ("(c) Demanda por conflictos (slots)", "(c) Conflict demand (slots)"),
    ("(d) Demanda de contención", "(d) Contention demand"),
    ("(e) Planificabilidad", "(e) Schedulability ratio"),
    ("(f) Planificabilidad", "(f) Schedulability ratio"),
    ("Número de flujos", "Number of flows"),
    ("Iteraciones hasta\nla mejor solución", "Iterations to the\nbest-known solution"),
    ("solapes sobre el mínimo", "overlaps above the minimum"),
    ("Mínimo exacto", "Exact minimum"),
    ("planificabilidad (m=8)", "schedulability (m=8)"),
    ("Reducción de ", "Reduction in "),
    ("Ganancia de planif. vs MO (pp)", "Schedulability gain vs MO (pp)"),
    ("Saltos extra permitidos", "Extra hops allowed"),
    ("no planificable", "unschedulable"),
    ("planificable", "schedulable"),
    ("límite", "limit"),
    ("demanda=", "demand="),
    ("Nodo compartido (solape)", "Shared node (overlap)"),
    ("Demanda / ", "Demand / "),
    ("Cont. (todos)", "Contention (all)"),
    ("Conf. ", "Conflict "),
    ("Tiempo de cómputo (s)", "Computation time (s)"),
]
EXACT = {"Razón": "Ratio", "Ruta": "Route", "Sensor": "Sensor node"}


def translate_figure(fig):
    """Translate every text object of the figure (titles, labels, legends) to English."""
    import matplotlib.text as mtext
    for t in fig.findobj(mtext.Text):
        s = t.get_text()
        if not s:
            continue
        if s in EXACT:
            t.set_text(EXACT[s])
            continue
        for a, b in TRANSLATION:
            s = s.replace(a, b)
        t.set_text(s)
plt.rcParams.update({
    "font.family": "serif", "font.size": 7.5, "axes.titlesize": 7.5, "axes.labelsize": 7.5,
    "legend.fontsize": 6.8, "xtick.labelsize": 6.8, "ytick.labelsize": 6.8,
    "axes.grid": True, "grid.linestyle": "--", "grid.alpha": 0.4, "lines.linewidth": 1.2,
    "lines.markersize": 3.2, "figure.dpi": 150, "axes.linewidth": 0.6,
})
GROUP_COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c"]
METHOD = {"sp": ("SP", "--", "o", False), "mo": ("MO", "-", "s", True), "moaco": ("MO-ACS", ":", "^", True)}


def save(fig, name):
    if LANG == "en":
        translate_figure(fig)
    p = os.path.join(OUT, name)
    fig.savefig(p, dpi=300, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)
    print("Saved:", p)


def fig_6clave():
    mat = sio.loadmat(os.path.join(ROOT, "MEJORA-3-mo-aco/MO_ACO/results_moaco_final.mat"),
                      squeeze_me=True, struct_as_record=False)
    res, sch = mat["results"], mat["sched"]
    n = np.atleast_1d(res.n_range).astype(int)
    lam = [f"$\\lambda$={int(v)}" for v in np.atleast_1d(res.lambdas)]
    mc = [f"m={int(v)}" for v in np.atleast_1d(res.m_values)]
    ms = [f"m={int(v)}" for v in np.atleast_1d(sch.m_values)]
    panels = [
        (res, "mean_overlaps", lam, "(a) Solapes $\\Omega$"),
        (res, "mean_hops", lam, "(b) Largo de ruta (nodos)"),
        (res, "mean_conflict", lam, "(c) Demanda por conflictos (slots)"),
        (res, "mean_contention", mc, "(d) Demanda de contención, $\\lambda$=4"),
        (sch, "ratio_density", lam, "(e) Planificabilidad, m=8"),
        (sch, "ratio_channels", ms, "(f) Planificabilidad, $\\lambda$=4"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(7.16, 3.9))
    for ax, (obj, pre, groups, title) in zip(axes.ravel(), panels):
        for g, glab in enumerate(groups):
            col = GROUP_COLORS[g]
            for key, (mlab, ls, mk, filled) in METHOD.items():
                y = np.atleast_2d(np.asarray(getattr(obj, f"{pre}_{key}"), float))[g]
                ax.plot(n, y, ls, marker=mk, color=col, mfc=col if filled else "white",
                        lw=1.4 if key == "moaco" else 1.1)
        ax.set_title(title)
        ax.set_xlim(n.min(), n.max())
        ax.set_xticks([2, 6, 10, 14, 18, 22])
        if pre.startswith("ratio"):
            ax.set_ylim(0, 1.03)
        else:
            ax.set_ylim(bottom=0)
        # colour legend for the varying parameter
        if pre in ("mean_overlaps", "mean_contention", "ratio_channels"):
            h = [plt.Line2D([], [], color=GROUP_COLORS[g], lw=2, label=lb) for g, lb in enumerate(groups)]
            ax.legend(handles=h, loc="upper left" if pre != "ratio_channels" else "lower left",
                      frameon=True, framealpha=0.85, handlelength=1.2, borderpad=0.3, labelspacing=0.2)
    for ax in axes[1]:
        ax.set_xlabel("Número de flujos, $n$")
    hm = [plt.Line2D([], [], color="black", ls=ls, marker=mk, mfc="black" if f else "white", label=lb)
          for lb, ls, mk, f in METHOD.values()]
    fig.legend(handles=hm, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.035))
    fig.tight_layout(rect=(0, 0.03, 1, 1), h_pad=0.6, w_pad=0.8)
    save(fig, "fig_6clave.png")

    # numbers for the text
    im = list(np.atleast_1d(sch.m_values)).index(8)
    i8 = list(n).index(8)
    print("Intro (lambda=4, n=8): sched by channels m=2/8/16 -> SP",
          np.round(np.asarray(sch.ratio_channels_sp, float)[:, i8], 2),
          "MO", np.round(np.asarray(sch.ratio_channels_mo, float)[:, i8], 2),
          "MO-ACS", np.round(np.asarray(sch.ratio_channels_moaco, float)[:, i8], 2))
    for g, l in enumerate(np.atleast_1d(res.lambdas)):
        print(f"lambda={l} n=22: Omega SP/MO/ACS",
              np.round([np.asarray(getattr(res, f'mean_overlaps_{k}'), float)[g, -1] for k in METHOD], 2),
              " hops", np.round([np.asarray(getattr(res, f'mean_hops_{k}'), float)[g, -1] for k in METHOD], 2))


def fig_psi():
    r = sio.loadmat(os.path.join(ROOT, "MEJORA-2-mo-phi/MO_PHI/results_psi_analysis.mat"),
                    squeeze_me=True, struct_as_record=False)["res"]
    psi = np.asarray(r.psi_grid, float)
    lambdas = np.atleast_1d(r.lambdas).astype(int)
    nl = list(np.atleast_1d(r.n_list).astype(int))
    kt = np.asarray(r.k_target, float)               # L x N x T x P
    fig, axes = plt.subplots(1, 2, figsize=(3.5, 1.75), sharey=True)
    for ax, n in zip(axes, (14, 22)):
        ni = nl.index(n)
        for li, l in enumerate(lambdas):
            d = kt[li, ni]                            # T x P
            mu = d.mean(0)
            h = stats.t.ppf(0.975, d.shape[0] - 1) * d.std(0, ddof=1) / np.sqrt(d.shape[0])
            ax.plot(psi, mu, "-o", color=GROUP_COLORS[li], label=f"$\\lambda$={l}")
            ax.fill_between(psi, mu - h, mu + h, color=GROUP_COLORS[li], alpha=0.15, lw=0)
            ia = int(np.argmin(np.abs(psi - l / 66)))
            ax.plot(psi[ia], mu[ia], "*", color=GROUP_COLORS[li], ms=8, mec="black", mew=0.5)
        ax.set_xscale("log")
        ax.set_title(f"$n$={n}")
        ax.set_xlabel("$\\psi$")
    axes[0].set_ylabel("Iteraciones hasta\nla mejor solución")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, -0.07), handlelength=1.2, columnspacing=1.0)
    fig.tight_layout(rect=(0, 0.06, 1, 1), w_pad=0.4)
    save(fig, "fig_psi.png")


def fig_milp():
    d = pd.read_csv(os.path.join(ROOT, "MEJORA-2.5-mo-milp/MO_MILP/instances_milp_final_milp.csv"))
    b = d[(d.variant == "budget") & (d.trial > 10) & (d.status == 0)]
    lambdas = sorted(b["lambda"].unique())
    fig, axes = plt.subplots(2, 3, figsize=(7.16, 3.3))
    for k, lam in enumerate(lambdas):
        s = b[b["lambda"] == lam]
        g = s.groupby("n")
        ns = np.array(sorted(s.n.unique()))
        x = np.arange(ns.size)
        gmo = g.apply(lambda q: (q.omega_mo - q.omega_opt).mean(), include_groups=False).values
        gac = g.apply(lambda q: (q.omega_moaco - q.omega_opt).mean(), include_groups=False).values
        pct = g.apply(lambda q: 100 * (q.omega_mo == q.omega_opt).mean(), include_groups=False).values
        ax = axes[0, k]
        ax.bar(x - 0.2, gmo, 0.4, color="#1f77b4", label="MO")
        ax.bar(x + 0.2, gac, 0.4, color="#d62728", label="MO-ACS")
        for xi, (v, p) in enumerate(zip(gmo, pct)):
            ax.text(xi - 0.2, v, f"{p:.0f}%", ha="center", va="bottom", fontsize=6)
        ax.set_xticks(x)
        ax.set_xticklabels(ns)
        ax.set_ylim(0, max(gmo.max(), 0.1) * 1.3)
        ax.set_title(f"$\\lambda$={lam}: solapes sobre el mínimo")
        ax = axes[1, k]
        m = g.mean(numeric_only=True)
        for key, lab, ls, mk, col in (("sp", "SP", "--", "o", "#7f7f7f"), ("mo", "MO", "-", "s", "#1f77b4"),
                                      ("moaco", "MO-ACS", ":", "^", "#d62728"),
                                      ("opt", "Mínimo exacto", "-", "*", "#2ca02c")):
            ax.plot(m.index, m[f"sched_{key}"], ls, marker=mk, color=col, label=lab,
                    ms=5 if key == "opt" else 3.2, mfc="white" if key == "sp" else col)
        ax.set_ylim(0, 1.03)
        ax.set_xticks(ns)
        ax.set_title(f"$\\lambda$={lam}: planificabilidad (m=8)")
        ax.set_xlabel("Número de flujos, $n$")
    axes[0, 0].legend(loc="upper left", frameon=True, framealpha=0.85, handlelength=1.2)
    axes[0, 0].set_ylabel("$\\Omega-\\Omega^{*}$ promedio")
    axes[1, 0].set_ylabel("Razón")
    axes[1, 0].legend(loc="lower left", frameon=True, framealpha=0.85, handlelength=1.5,
                      borderpad=0.3, labelspacing=0.15)
    fig.tight_layout(h_pad=0.5, w_pad=0.8)
    save(fig, "fig_milp.png")


def fig_tradeoff():
    r = sio.loadmat(os.path.join(ROOT, "MEJORA-3-mo-aco/MO_ACO/results_moaco_pilot.mat"),
                    squeeze_me=True, struct_as_record=False)["raw"]
    s = np.atleast_1d(r.slack_sweep)
    im = list(np.atleast_1d(r.m_list)).index(8)
    om, sc = np.asarray(r.sweep_omega, float), np.asarray(r.sweep_sched, float)[..., im]
    omo, smo = np.asarray(r.omega_mo, float), np.asarray(r.sched_mo, float)[..., im]
    x = np.arange(s.size)
    fig, axes = plt.subplots(1, 2, figsize=(3.5, 1.6))
    for li, l in enumerate((4, 8, 12)):
        red = [100 * (1 - om[li, ..., k].sum() / omo[li].sum()) for k in range(s.size)]
        gain = [100 * (sc[li, ..., k].mean() - smo[li].mean()) for k in range(s.size)]
        axes[0].plot(x, red, "-o", color=GROUP_COLORS[li], label=f"$\\lambda$={l}")
        axes[1].plot(x, gain, "-o", color=GROUP_COLORS[li])
    labels = ["0", "1", "2", "3", "4", "$\\infty$"]
    for ax, t in zip(axes, ("Reducción de $\\Omega$ vs MO (%)", "Ganancia de planif. vs MO (pp)")):
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_xlabel("Saltos extra permitidos")
        ax.set_title(t)
        ax.axvline(2, color="black", lw=0.6, ls=":")
    axes[0].legend(loc="lower right", frameon=True, framealpha=0.85, handlelength=1.0,
                   borderpad=0.3, labelspacing=0.15)
    fig.tight_layout(w_pad=0.6)
    save(fig, "fig_tradeoff.png")


def fig_ejemplo():
    """Routes of SP, MO and MO-ACS on one instance (lambda=8, n=14, topology 81)."""
    import networkx as nx
    e = sio.loadmat(os.path.join(ROOT, "scripts_paper/example_instance.mat"), squeeze_me=True)
    G = nx.Graph()
    G.add_edges_from([tuple(r) for r in np.asarray(e["edges"], int)])
    pos = nx.kamada_kawai_layout(G)
    gw = int(e["gateway"])
    sensors = set(np.atleast_1d(e["sensors"]).astype(int))
    fig, axes = plt.subplots(1, 3, figsize=(7.16, 2.45))
    for ax, key, name in zip(axes, ("sp", "mo", "moaco"), ("SP", "MO", "MO-ACS")):
        paths = [list(np.atleast_1d(p).astype(int)) for p in np.atleast_1d(e[f"{key}_paths"])]
        use = {}
        for p in paths:
            for v in p:
                if v != gw:
                    use[v] = use.get(v, 0) + 1
        shared = {v for v, c in use.items() if c > 1}
        nx.draw_networkx_edges(G, pos, ax=ax, edge_color="#d9d9d9", width=0.4)
        for p in paths:
            nx.draw_networkx_edges(G, pos, edgelist=list(zip(p[:-1], p[1:])), ax=ax,
                                   edge_color="#1f77b4", width=1.1)
        nx.draw_networkx_nodes(G, pos, ax=ax, node_size=5, node_color="#bdbdbd")
        nx.draw_networkx_nodes(G, pos, nodelist=sorted(sensors), ax=ax, node_size=14, node_color="#1f77b4")
        if shared:
            nx.draw_networkx_nodes(G, pos, nodelist=sorted(shared), ax=ax, node_size=42,
                                   node_color="#d62728", edgecolors="black", linewidths=0.4)
        nx.draw_networkx_nodes(G, pos, nodelist=[gw], ax=ax, node_size=90, node_shape="*",
                               node_color="#2ca02c", edgecolors="black", linewidths=0.4)
        ok = "planificable" if int(e[f"{key}_sched"]) else "no planificable"
        ax.set_title(f"{name}: $\\Omega$={int(e[f'{key}_omega'])}, demanda={float(e[f'{key}_demand']):.0f} "
                     f"slots\n({ok}; límite $H$={int(e['H'])})")
        ax.set_axis_off()
    h = [plt.Line2D([], [], marker="*", color="#2ca02c", ls="", ms=8, mec="black", mew=0.4, label="Gateway"),
         plt.Line2D([], [], marker="o", color="#1f77b4", ls="", ms=4, label="Sensor"),
         plt.Line2D([], [], marker="o", color="#d62728", ls="", ms=6, mec="black", mew=0.4,
                    label="Nodo compartido (solape)"),
         plt.Line2D([], [], color="#1f77b4", lw=1.2, label="Ruta")]
    fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(rect=(0, 0.06, 1, 1), w_pad=0.3)
    save(fig, "fig_ejemplo.png")


def fig_demanda():
    """Conflict and contention demand at l=H, normalized by H, for SP, MO and MO-ACS."""
    r = sio.loadmat(os.path.join(ROOT, "MEJORA-3-mo-aco/MO_ACO/results_moaco_final.mat"),
                    squeeze_me=True, struct_as_record=False)
    raw, cfg = r["raw"], r["cfg"]
    n = np.atleast_1d(cfg.n_range).astype(int)
    im = list(np.atleast_1d(raw.m_list)).index(8)
    H = float(cfg.H)
    fig, axes = plt.subplots(1, 2, figsize=(3.5, 1.85), sharey=True)
    for ax, li, lam in zip(axes, (0, 2), (4, 12)):
        for key, (lab, ls, mk, filled) in METHOD.items():
            conf = np.asarray(getattr(raw, f"conflict_{key}"), float)[li].mean(-1) / H
            cont = np.asarray(getattr(raw, f"contention_{key}"), float)[li, :, :, im].mean(-1) / H
            col = {"sp": "#7f7f7f", "mo": "#1f77b4", "moaco": "#d62728"}[key]
            ax.plot(n, conf, ls, marker=mk, color=col, mfc=col if filled else "white", label=f"Conf. {lab}")
            if key == "mo":
                ax.plot(n, cont, "-", color="black", lw=0.9, label="Cont. (todos)")
        ax.axhline(1.0, color="#2ca02c", lw=1.0, ls="-.")
        ax.set_yscale("log")
        ax.set_ylim(0.01, 20)
        ax.set_title(f"$\\lambda$={lam}, m=8")
        ax.set_xlabel("Número de flujos, $n$")
        ax.set_xticks([2, 6, 10, 14, 18, 22])
    axes[0].set_ylabel("Demanda / $H$")
    axes[0].text(2.3, 1.15, "límite", color="#2ca02c", fontsize=6.5)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, -0.09), handlelength=1.4, columnspacing=0.8, fontsize=6.3)
    fig.tight_layout(rect=(0, 0.08, 1, 1), w_pad=0.4)
    save(fig, "fig_demanda.png")
    # numbers for the text: where does conflict demand stop dominating?
    for li, lam in ((0, 4), (2, 12)):
        for key in ("mo", "moaco"):
            conf = np.asarray(getattr(raw, f"conflict_{key}"), float)[li].mean(-1)
            cont = np.asarray(getattr(raw, f"contention_{key}"), float)[li, :, :, im].mean(-1)
            print(f"lambda={lam} {key}: conflict share of demand by n:",
                  dict(zip(n.tolist(), np.round(conf / (conf + cont), 2).tolist())))


def fig_escalabilidad():
    """CPU time of the exact MILP vs MO-ACS as the network grows (MEJORA-2.5 scalability)."""
    path = os.path.join(ROOT, "MEJORA-2.5-mo-milp/MO_MILP/instances_scal_final_milp.csv")
    if not os.path.exists(path):
        print("skip fig_escalabilidad: run main_scalability.m + solve_milp.py first")
        return
    d = pd.read_csv(path)
    Ns = sorted(d.N.unique())
    fig, ax = plt.subplots(figsize=(3.5, 1.9))
    for k, N in enumerate(Ns):
        q = d[d.N == N].groupby("n")
        col = GROUP_COLORS[k]
        ax.plot(q.time_s.median().index, q.time_s.median().values, "-o", color=col, label=f"MILP, N={N}")
        ax.plot(q.time_moaco.median().index, q.time_moaco.median().values, ":^", color=col,
                label=f"MO-ACS, N={N}")
        to = d[(d.N == N) & (d.status != 0)]
        if len(to):
            ax.plot(to.n, to.time_s, "x", color=col, ms=6, mew=1.2)
    ax.set_yscale("log")
    ax.set_xlabel("Número de flujos, $n$")
    ax.set_ylabel("Tiempo de cómputo (s)")
    ax.set_xticks(sorted(d.n.unique()))
    ax.legend(loc="center left", bbox_to_anchor=(1.01, 0.5), frameon=False, handlelength=1.6)
    fig.tight_layout()
    save(fig, "fig_escalabilidad.png")
    print("\nScalability (median times, status counts):")
    for (N, n), q in d.groupby(["N", "n"]):
        print(f"N={N:3d} n={n:2d} | MILP median {q.time_s.median():7.1f}s max {q.time_s.max():6.1f}s "
              f"optimal {int((q.status == 0).sum())}/{len(q)} | MO-ACS median {q.time_moaco.median():5.1f}s | "
              f"MO-ACS = MILP {int((q.omega_moaco == q.omega_opt).sum())}/{len(q)} | "
              f"Omega MO {q.omega_mo.mean():.1f} ACS {q.omega_moaco.mean():.1f} MILP {q.omega_opt.mean():.1f} "
              f"bound {q.dual_bound.mean():.1f}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    fig_escalabilidad()
    fig_6clave()
    fig_psi()
    fig_milp()
    fig_tradeoff()
    fig_ejemplo()
    fig_demanda()
