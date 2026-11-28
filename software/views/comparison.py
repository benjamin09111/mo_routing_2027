"""Comparison page (module 5): thesis results precomputed in MATLAB, not recomputed."""

from __future__ import annotations

import time

import pandas as pd
import streamlit as st

from simulator import offline
from ui import comparison_charts as cc
from ui import components, theme

ALGOS = ["SP", "MO", "MO-ACS"]
CENTRALITY = {"degree": "Degree", "betweenness": "Betweenness", "closeness": "Closeness",
              "eigenvector": "Eigenvector"}


@st.cache_data(show_spinner=False)
def data():
    return offline.load()


@st.cache_data(show_spinner=False)
def compute(scenario: str, algos: tuple, trials: tuple, m: int, centrality: str, with_milp: bool, metric: str):
    D = data()
    if scenario == "single":
        df = D["single"]
        df = df[(df.m == m) & df.trial.isin(trials) & df.algorithm.isin(algos)]
        facet = "lambda"
        if with_milp and metric in ("omega", "hops", "sched") and (metric != "sched" or m == 8):
            df = pd.concat([df, offline.milp_rows(D["milp"], list(trials))], ignore_index=True)
    else:
        df = D["multi"]
        df = df[(df.centrality == centrality) & df.trial.isin(trials) & df.algorithm.isin(algos)]
        facet = "k"
    return offline.aggregate(df, facet, metric), df, facet


def _restart() -> None:
    """Start again: comparison options back to their defaults and results hidden."""
    for k in [k for k in st.session_state.keys() if str(k).startswith("cmp_")]:
        del st.session_state[k]


def _study_setup() -> None:
    """Configuration of the thesis figures: single gateway, m = 8, SP, MO and MO-ACS with the exact optimum."""
    _restart()
    st.session_state.update(cmp_scenario="single", cmp_m=8, cmp_algos=list(ALGOS), cmp_milp=True,
                            cmp_excl=False, cmp_shown=True)


def render():
    components.page_header("Algorithm comparison", "Thesis results over 100 topologies")
    D = data()
    meta = D["meta"]

    with st.container(border=True):
        c1, c2, c3 = st.columns([0.34, 0.36, 0.30], gap="large")
        with c1:
            scenario = st.segmented_control(
                "Scenario", ["single", "multi"], default="single", required=True, key="cmp_scenario",
                format_func=lambda s: {"single": "Single gateway (NG-RES)", "multi": "Multi-gateway (ESL)"}[s])
            if scenario == "single":
                m = st.segmented_control("Channels m", [2, 4, 8, 12, 16], default=8, required=True, key="cmp_m")
                centrality = "degree"
            else:
                centrality = st.selectbox("Gateway designation", list(CENTRALITY),
                                          format_func=CENTRALITY.get, key="cmp_cent")
                m = 16
        with c2:
            algos_sel = st.pills("Algorithms (click to include or exclude)", ALGOS, selection_mode="multi",
                                 default=list(ALGOS), key="cmp_algos")
            with_milp = st.toggle("Show the exact optimum (MILP)", value=scenario == "single",
                                  disabled=scenario != "single", key="cmp_milp",
                                  help="Available for a single gateway only, n ∈ {6, 10, 14, 18, 22}.")
        with c3:
            st.markdown("**Topologies**")
            t1, t2 = st.columns([0.62, 0.38], vertical_alignment="bottom")
            with t1:
                count = 100  # the study ran 100 topologies
                st.segmented_control("Count", [100], default=100, required=True, key="cmp_count",
                                     label_visibility="collapsed")
            with t2:
                st.button("1000", disabled=True, width="stretch", key="cmp_1000",
                          help="Not available: requires running the 1000 topologies in MATLAB.")
            exclude = st.toggle("Exclude 1–10 (MO-ACS tuning set)", value=False, key="cmp_excl",
                                help="MO-ACS was tuned on topologies 1–10; the paper evaluates on 11–100.")
        b1, b2, b3, _ = st.columns([0.16, 0.16, 0.16, 0.52])
        with b1:
            show = st.button("Show results", type="primary", key="cmp_go", width="stretch",
                             disabled=not algos_sel)
        with b2:
            st.button("Study setup", key="cmp_study", width="stretch", on_click=_study_setup,
                      help="Single gateway, m = 8, SP, MO and MO-ACS with the exact optimum: the setting of "
                           "the thesis figures.")
        if st.session_state.get("cmp_shown") or show:
            with b3:
                st.button("Start again", key="cmp_restart", width="stretch", on_click=_restart)

    src = meta["single_gateway"] if scenario == "single" else meta["multigateway"]
    components.note(f"<b>Results precomputed in MATLAB</b> ({src.get('matlab_version', '')}). This module does not "
                    f"recompute anything; it only reads the MATLAB result files of the study. Consistency "
                    f"verified: {meta['cross_check']['instances_checked']} identical instances between the MO-ACS "
                    f"and MILP result files.", "warn")

    if show:
        bar = st.progress(0.0, text="Loading precomputed results")
        for i in range(1, 11):
            time.sleep(0.06)
            bar.progress(i / 10, text=f"Loading precomputed results {i * 10}%")
        bar.empty()
        st.session_state.cmp_shown = True
    if not st.session_state.get("cmp_shown"):
        st.caption("Select a configuration and press «Show results».")
        return

    trials = tuple(offline.trial_set(int(count), exclude))
    algos = tuple(a for a in ALGOS if a in (algos_sel or []))
    if not algos:
        st.caption("Select at least one algorithm.")
        return
    if scenario == "single":
        def facet_label(f):
            return f"λ = {f}"
    else:
        def facet_label(f):
            return f"k = {f} gateway{'s' if f > 1 else ''}"
    n_topo = len(trials)
    desc = (f"{n_topo} topologies ({trials[0]}–{trials[-1]}) · " +
            (f"N = 66, m = {m}, w = 2, Δ = 3·δ" if scenario == "single" else
             f"N = 75, d = 0.1, m = 16, w = 1, Δ by ESL Eq. 4, gateways by {CENTRALITY[centrality].lower()}"))
    st.markdown(f"#### {' vs '.join(algos)}")
    st.caption(desc)

    tabs = st.tabs(["Schedulability", "Overlaps Ω", "Hops", "Conflicts", "Contention", "Difference A − B",
                    "Table"])
    for tab, metric in zip(tabs[:5], ["sched", "omega", "hops", "conflict", "contention"]):
        with tab:
            agg, _, facet = compute(scenario, algos, trials, int(m), centrality, bool(with_milp), metric)
            shown = list(algos) + (["MILP"] if "MILP" in set(agg.algorithm) else [])
            fig = cc.metric_vs_n(agg, facet, facet_label, shown, offline.METRICS[metric],
                                 y_range=[-0.02, 1.02] if metric == "sched" else None)
            st.plotly_chart(fig, key=f"cmp_{metric}", theme=None, config=theme.plot_config(f"comparison_{metric}"))
            if metric == "sched":
                components.note("Fraction of networks in which <b>all</b> flows meet their deadlines (EDF test at "
                                "ℓ = H). Bands are the 95% CI of the mean over the topologies."
                                + (" The MILP curve is the ceiling attainable by any method that minimizes Ω."
                                   if "MILP" in shown else ""))
            elif metric == "omega" and "MILP" in shown:
                components.note("The MILP curve is the exact minimum of Ω with the same hop budget as MO-ACS "
                                "(SP + 2).")
    with tabs[5]:
        d1, d2, _ = st.columns([0.2, 0.2, 0.6])
        with d1:
            alg_a = st.selectbox("Algorithm A", ALGOS, index=1, key="cmp_a")
        with d2:
            alg_b = st.selectbox("Algorithm B", ALGOS, index=2, key="cmp_b")
        if alg_a == alg_b:
            st.info("Select two different algorithms to see their paired difference.")
        else:
            met = st.segmented_control("Metric", ["sched", "omega", "hops", "conflict"], default="sched",
                                       required=True, key="cmp_diffm", format_func=lambda k: offline.METRICS[k])
            _, df, facet = compute(scenario, (alg_a, alg_b), trials, int(m), centrality, False, met)
            diff = offline.paired_difference(df, facet, met, alg_a, alg_b)
            st.plotly_chart(cc.paired_diff(diff, facet, facet_label, alg_a, alg_b, offline.METRICS[met]),
                            key="cmp_diff", theme=None, config=theme.plot_config(f"difference_{met}"))
            components.note(f"Paired difference: both algorithms solve exactly the same networks and flows. A bar "
                            f"in the colour of <b>{alg_a}</b> means {alg_a} has the larger value; in the colour of "
                            f"<b>{alg_b}</b>, {alg_b} does. Grey means the 95% CI includes 0 (no significant "
                            f"difference). For schedulability, larger is better; for overlaps, hops and conflicts, "
                            f"smaller is better.")
    with tabs[6]:
        agg, _, facet = compute(scenario, algos, trials, int(m), centrality, bool(with_milp), "sched")
        agg_o, _, _ = compute(scenario, algos, trials, int(m), centrality, bool(with_milp), "omega")
        t = agg.pivot_table(index=[facet, "n"], columns="algorithm", values="mean")
        o = agg_o.pivot_table(index=[facet, "n"], columns="algorithm", values="mean")
        table = pd.concat({"Schedulability": t, "Overlaps Ω": o}, axis=1).round(3)
        st.dataframe(table, height=480)
        st.download_button("Download table (CSV)", table.to_csv().encode("utf-8"),
                           file_name=f"comparison_{scenario}_{'_'.join(algos)}.csv", mime="text/csv")
