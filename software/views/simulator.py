"""Simulator page: modules 1 to 4.5 (one network, computed live)."""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from simulator.engine import (ALGORITHMS, FlowConfig, RoutingConfig, TopologyConfig, build_scenario,
                              build_topology, flow_contributions, layout, run_record, run_routing, topology_stats)
from simulator.tsch import build_schedule
from ui import charts, components, graph_view, theme, tsch_view

STEPS = ["Topology", "Routing", "Gateways & Flows", "Execution & Analysis"]

DEFAULTS = {
    "generator": "ngres", "source": "random", "N": 66, "lam": 8.0, "lam_thesis": 8, "density": 0.10, "topo_seed": 1, "trial": 1,
    "algorithms": list(ALGORITHMS), "psi": round(8 / 66, 4), "k_max": 100, "max_extra_hops": 2, "num_ants": 10,
    "max_iter": 60, "q0": 0.9,
    "k": 1, "centrality": "betweenness", "assignment": "cluster", "n": 14, "m": 8, "w": 2, "delta_mode": "worst3",
    "flow_seed": 1, "show_ids": False,
}
MODEL_DEFAULTS = {  # per generator: the setting of the corresponding paper
    "ngres": {"N": 66, "m": 8, "w": 2, "delta_mode": "worst3", "k": 1, "centrality": "betweenness", "n": 14},
    "esl": {"N": 75, "m": 16, "w": 1, "delta_mode": "precise", "k": 3, "centrality": "degree", "n": 30, "psi": 0.1},
}
CENTRALITY_LABELS = {"betweenness": "Betweenness", "degree": "Degree", "closeness": "Closeness",
                     "eigenvector": "Eigenvector", "random": "Random"}


# --------------------------------------------------------------------------- state helpers
def _P() -> dict:
    if "params" not in st.session_state:
        st.session_state.params = dict(DEFAULTS)
    return st.session_state.params


def widget(fn, name: str, label: str, **kw):
    """Render a widget whose value persists in params across steps."""
    P = _P()
    key = f"w_{name}"
    if key not in st.session_state:
        st.session_state[key] = P[name]
    val = fn(label, key=key, **kw)
    P[name] = val
    return val


def _set(name, value):
    _P()[name] = value
    st.session_state[f"w_{name}"] = value


def _on_generator():
    gen = st.session_state["w_generator"]
    for k, v in MODEL_DEFAULTS[gen].items():
        _set(k, v)
    if gen == "ngres":
        _set("psi", round(_P()["lam"] / 66, 4))
    _P()["generator"] = gen


def topo_cfg() -> TopologyConfig:
    P = _P()
    thesis = P["source"] == "thesis"
    N = (66 if P["generator"] == "ngres" else 75) if thesis else int(P["N"])
    lam = float(P["lam_thesis"]) if thesis else float(P["lam"])
    return TopologyConfig(P["generator"], P["source"], N, lam, float(P["density"]),
                          int(P["topo_seed"]), int(P["trial"]))


def flow_cfg() -> FlowConfig:
    P = _P()
    return FlowConfig(int(P["k"]), P["centrality"], P["assignment"], int(P["n"]), int(P["m"]), int(P["w"]),
                      "worst3", int(P["flow_seed"]))


def routing_cfg() -> RoutingConfig:
    P = _P()
    algos = tuple(a for a in ALGORITHMS if a in (P["algorithms"] or []))
    return RoutingConfig(algos, float(P["lam"]) / int(P["N"]), int(P["k_max"]), int(P["max_extra_hops"]), int(P["num_ants"]),
                         int(P["max_iter"]), float(P["q0"]))


# --------------------------------------------------------------------------- cached computations
@st.cache_data(show_spinner=False, max_entries=64)
def cached_topology(topo: TopologyConfig):
    g = build_topology(topo)
    return g, layout(g), topology_stats(g)


@st.cache_data(show_spinner=False, max_entries=64)
def cached_scenario(topo: TopologyConfig, flows: FlowConfig):
    g, _, _ = cached_topology(topo)
    return build_scenario(g, topo, flows)


@st.cache_data(show_spinner=False, max_entries=32)
def cached_run(topo: TopologyConfig, flows: FlowConfig, routing: RoutingConfig):
    g, _, _ = cached_topology(topo)
    scen = cached_scenario(topo, flows)
    return run_routing(g, scen, topo, flows, routing)


# --------------------------------------------------------------------------- shared pieces
APP_VERSION = "0.2.0"
GEN_LABEL = {"ngres": "NG-RES (sprand, λ)", "esl": "ESL (Bernoulli, d)"}


def _experiment_chips(topo: TopologyConfig, flows: FlowConfig | None = None) -> list[tuple[str, str]]:
    chips = []
    if topo.source == "thesis":
        chips.append(("reference network", "fixed"))
        if topo.generator == "ngres":
            chips.append(("λ", f"{topo.lam:g}"))
    else:
        chips.append(("N", str(topo.N)))
        chips.append(("λ", f"{topo.lam:.2f}") if topo.generator == "ngres" else ("d", f"{topo.density:.2f}"))
    if flows is not None:
        chips += [("k", str(flows.k)), ("n", str(flows.n)), ("m", str(flows.m)), ("w", str(flows.w))]
    return chips


def _metadata(topo, flows, routing, scen) -> list[tuple[str, str]]:
    import tschroute

    delta = "3·δ_ij (NG-RES)" if flows.delta_mode == "worst3" else "Σ min(Len_q, 3) (ESL Eq. 4)"
    dens = f"λ = {topo.lam:g}" if topo.generator == "ngres" else f"d = {topo.density}"
    gws = f"k = {flows.k}, {flows.centrality}" + (f", assignment {flows.assignment}" if flows.k > 1 else "")
    return [
        ("Simulator", f"v{APP_VERSION}"),
        ("Engine", f"tschroute v{tschroute.__version__} (validated against MATLAB)"),
        ("Network model", GEN_LABEL[topo.generator]),
        ("Origin", "thesis reference network" if topo.source == "thesis" else f"seed {topo.seed}"),
        ("N / density", f"{topo.N} / {dens}"),
        ("Gateways", gws),
        ("Flows", f"n = {flows.n}, seed {flows.seed}"),
        ("Periods", "{16, 32, 64, 128}, D = T, H = 128"),
        ("Scheduling policy", "global EDF, DBF + conflict test at ℓ = H"),
        ("Channels / slots per hop", f"m = {flows.m}, w = {flows.w}"),
        ("Conflict model Δ", delta),
        ("Algorithms", ", ".join(routing.algorithms)),
        ("MO", f"ψ = {routing.psi:g}, k_max = {routing.k_max}"),
        ("MO-ACS", f"extra hops {routing.max_extra_hops}, ants {routing.num_ants}, "
                   f"cycles ≤ {routing.max_iter}, q0 = {routing.q0:g}"),
        ("Thesis instance", "identical to MATLAB" if scen.thesis_instance else "no (new network or flows)"),
    ]


def _figure(fig, key: str, filename: str):
    st.plotly_chart(fig, theme=None, config=theme.plot_config(filename), key=key)


# --------------------------------------------------------------------------- steps
def _title_with_next(title: str, next_step: int, disabled: bool = False, button_share: float = 0.42) -> None:
    """Panel title with the button that goes to the next step, on the same line."""
    a, b = st.columns([1 - button_share, button_share], vertical_alignment="center")
    with a:
        components.panel_title(title)
    with b:
        st.button("Continue →", key=f"next_{next_step}", type="primary", width="stretch",
                  disabled=disabled, on_click=_advance, args=(next_step,))


def step_topology():
    P = _P()
    left, right = st.columns([0.29, 0.71], gap="medium")
    with left:
        with st.container(border=True):
            _title_with_next("Network generator", 2)
            # custom NG-RES network (Gutierrez Gaitan et al., 2021): the user sets N and lambda
            P["generator"], P["source"] = "ngres", "random"
            widget(st.number_input, "N", "Number of nodes N", min_value=10, max_value=150, step=1)
            widget(st.slider, "lam", "Target mean degree λ", min_value=2.0, max_value=16.0, step=0.5)
            n_max = min(50, int(P["N"]) - P["k"])
            if P["n"] > n_max:
                _set("n", n_max)
            widget(st.slider, "n", "Number of senders (flows) n", min_value=1, max_value=n_max)
            st.caption("Each sender is a sensor node that periodically sends a message (a flow) to its gateway. "
                       "They are chosen at random and highlighted in the network.")
            widget(st.toggle, "show_ids", "Show node IDs")
        components.note("<b>Methodological note.</b> Random network as in NG-RES (Gutiérrez Gaitán et al., 2021): "
                        "λ controls the mean degree; repeated links are discarded, so the actual degree is "
                        "slightly below λ.")
    with right:
        with st.spinner("Generating the network"):
            g, pos, stats = cached_topology(topo_cfg())
        components.stats_strip([("Nodes", f"{stats['nodes']}"), ("Edges", f"{stats['edges']}"),
                                ("Mean degree", f"{stats['mean_degree']:.2f}"),
                                ("Diameter", f"{stats['diameter']} hops"),
                                ("Connectivity", "Connected" if stats["connected"] else "Disconnected")])
        with st.container(border=True):
            scen = cached_scenario(topo_cfg(), flow_cfg())
            _figure(graph_view.topology_figure(g, pos, (), None, scen.sensors, None, height=430,
                                               show_ids=P["show_ids"]), "topo_fig", "topology")
            components.figure_footer(components.TOPO_LEGEND + [("fill", "Sender (colour = flow)")],
                                     _experiment_chips(topo_cfg()))


ROUTING_TABLE = (
    '<table class="res"><thead><tr><th>Algorithm</th><th>Description</th><th>Reference</th></tr></thead><tbody>'
    '<tr><td>SP</td><td>Fewest-hop route from each sensor to its gateway (Dijkstra, unit weights).</td>'
    '<td>Baseline of Gutiérrez Gaitán et al. (2021)</td></tr>'
    '<tr><td>MO</td><td>Starts from SP; at each iteration adds ψ·δ<sub>ij</sub> to the edges of the shared nodes '
    'and recomputes the routes; keeps the solution with the lowest Ω within k<sub>max</sub> iterations.</td>'
    '<td>Gutiérrez Gaitán et al. (2021)</td></tr>'
    '<tr><td>MO-ACS</td><td>Refines MO with an Ant Colony System over candidate routes of each flow and a local '
    'search with exact best responses. Seeded with MO, so it never worsens it.</td>'
    '<td>Dorigo and Gambardella (1997)</td></tr>'
    '</tbody></table>')


def step_routing():
    P = _P()
    with st.container(border=True):
        _title_with_next("Routing algorithms", 3, disabled=not P["algorithms"], button_share=0.14)
        widget(st.pills, "algorithms", "Click an algorithm to include or exclude it (selected ones are highlighted)",
               options=list(ALGORITHMS), selection_mode="multi", format_func=lambda a: theme.ALGO_LABELS[a])
        st.markdown(ROUTING_TABLE, unsafe_allow_html=True)
        st.caption("All algorithms use the parameters of the study: ψ = λ/N and k_max = 100 for MO; "
                   "hop budget SP + 2, 10 ants, q0 = 0.9, β = 2, ρ = ξ = 0.1 for MO-ACS.")
    if not P["algorithms"]:
        components.note("Select at least one algorithm to continue.", "warn")


def step_flows():
    P = _P()
    topo = topo_cfg()
    g, pos, _ = cached_topology(topo)
    left, right = st.columns([0.29, 0.71], gap="medium")
    with left:
        with st.container(border=True):
            _title_with_next("Gateways", 4)
            widget(st.segmented_control, "k", "Number of gateways k", options=[1, 2, 3, 4, 5], required=True)
            widget(st.selectbox, "centrality", "Designation (most central node)",
                   options=list(CENTRALITY_LABELS), format_func=CENTRALITY_LABELS.get)
            st.caption("In many networks the same node is the most central for every measure, so the gateway "
                       "may not change.")
            if P["k"] > 1:
                widget(st.segmented_control, "assignment", "Destination of each sensor",
                       options=["cluster", "nearest"], required=True,
                       format_func=lambda a: {"cluster": "gateway of its cluster", "nearest": "nearest gateway"}[a])
                st.caption("With k > 1: NJW spectral clustering, then the most central node of each cluster.")
        with st.container(border=True):
            components.panel_title("Flows and schedulability model")
            c1, c2 = st.columns(2)
            with c1:
                widget(st.selectbox, "m", "Channels m", options=[1, 2, 4, 8, 16])
            with c2:
                widget(st.segmented_control, "w", "Slots per hop w", options=[1, 2], required=True)
            st.caption("**Channels m:** radio channels that can transmit in the same time slot; more channels, "
                       "less contention.  \n"
                       "**Slots per hop w:** time slots reserved for each hop of a message (2 allows one "
                       "retransmission).  \n"
                       "**Conflicts:** when two routes share a node, each delays the other by 3 slots (the model "
                       "of the study).  \n"
                       "**Periods:** each flow sends one message every 16, 32, 64 or 128 slots (drawn at random) and "
                       "must deliver it before the next one; the test covers H = 128 slots.")
    with right:
        flows = flow_cfg()
        scen = cached_scenario(topo, flows)
        per = ", ".join(f"{t}: {scen.periods.count(t)}" for t in (16, 32, 64, 128) if t in scen.periods)
        components.stats_strip([("Gateways", " ".join(f"G{i + 1}=n{v}" for i, v in enumerate(scen.gateways))),
                                ("Flows", str(len(scen.sensors))), ("Periods (T: flows)", per)])
        flow_of = [f"period {t} · destination G{scen.gateways.index(d) + 1}" for t, d in
                   zip(scen.periods, scen.destinations)]
        with st.container(border=True):
            fig = graph_view.topology_figure(g, pos, scen.gateways, scen.labels if P["k"] > 1 else None,
                                             (), None, height=430, show_ids=P["show_ids"])
            _figure(fig, "flows_fig", "gateways_flows")
            components.figure_footer([("", "Node"), ("line", "Wireless link (edge)"), ("sq", "Gateway"),
                                      ("fill", "Cluster (k > 1)")] if P["k"] > 1 else
                                     [("", "Node"), ("line", "Wireless link (edge)"), ("sq", "Gateway")], _experiment_chips(topo, flows))


def _run_key():
    return (topo_cfg(), flow_cfg(), routing_cfg())


def step_execute():
    P = _P()
    topo, flows, routing = _run_key()
    if not routing.algorithms:
        components.note("Go back to step 2 and select at least one algorithm.", "warn")
        return
    c1, c2, c3 = st.columns([0.16, 0.16, 0.68], vertical_alignment="center")
    with c1:
        run = st.button("Run", type="primary", width="stretch")
    if st.session_state.get("last_key") is not None or run:
        with c2:
            st.button("Start again", width="stretch", on_click=_restart, key="restart")
    elif st.session_state.get("last_key") is None:
        with c3:
            st.caption("Computes the routes, the overlaps and the EDF schedulability test of each algorithm.")
    if run:
        with st.spinner("Running"):
            cached_run(topo, flows, routing)
        st.session_state.last_key = (topo, flows, routing)
    if st.session_state.get("last_key") is None:
        return
    topo, flows, routing = st.session_state.last_key
    g, pos, _ = cached_topology(topo)
    scen = cached_scenario(topo, flows)
    results = cached_run(topo, flows, routing)

    components.results_table(results)
    st.write("")

    # ---- route visualization
    names = list(results)
    flow_names = [f"F{i + 1}" for i in range(len(scen.sensors))]
    left, right = st.columns([0.24, 0.76], gap="medium")
    with left:
        with st.container(border=True):
            components.panel_title("Inspection")
            algo = st.segmented_control("Algorithm", names, default=names[-1], required=True, key="viz_algo")
            side = st.toggle("Side-by-side comparison", value=False, key="viz_side") if len(names) > 1 else False
            chosen = st.multiselect("Visible flows", flow_names, key="viz_flows", placeholder="All")
            only_shared = st.toggle("Only flows with overlaps", value=False, key="viz_shared")
            arrows = st.toggle("Traffic direction", value=True, key="viz_arrows")
            ids = st.toggle("Node IDs", value=P["show_ids"], key="viz_ids")
            r = results[algo]
            extra = ""
            if "k_best" in r.extra:
                extra += f" Best solution at iteration {r.extra['k_best']}."
            if "iters_run" in r.extra:
                it = r.extra["iters_run"]
                extra += f" {it} colony cycle{'s' if it != 1 else ''}."
            st.caption(f"{algo}: Ω = {r.omega}, {r.hops} hops, demand {r.demand:.1f} / 128.{extra}")
    with right:
        with st.container(border=True):
            if side:
                cols = st.columns(len(names))
                for c, name in zip(cols, names):
                    rr = results[name]
                    with c:
                        verdict = "schedulable" if rr.schedulable else "not schedulable"
                        st.markdown(f"**{name}** · Ω = {rr.omega} · {verdict}")
                        fig = graph_view.routes_figure(g, pos, scen, rr, _visible(rr, scen, None, only_shared),
                                                       height=420, show_arrows=arrows, show_ids=ids)
                        fig.update_layout(showlegend=False)
                        _figure(fig, f"side_{name}", f"routes_{name}")
            else:
                sel = [flow_names.index(f) for f in chosen] if chosen else None
                fig = graph_view.routes_figure(g, pos, scen, r, _visible(r, scen, sel, only_shared), height=470,
                                               show_arrows=arrows, show_ids=ids)
                _figure(fig, "routes_fig", f"routes_{algo}")
            components.figure_footer(components.ROUTE_LEGEND,
                                     _experiment_chips(topo, flows) + [("algorithm", "all" if side else algo)])

    tsch_section(results, scen, flows, topo)

    # ---- analysis
    st.markdown("#### Analysis")
    tabs = st.tabs(["Comparison", "Demand vs H", "Demand per flow", "Conflicts Δ", "Node load", "Convergence",
                    "Flows", "Export and metadata"])
    with tabs[0]:
        _figure(charts.metrics_bars(results), "metrics_bars", "metrics_comparison")
        components.note("Ω sums, over every pair of routes, the nodes they share (gateways excluded). Fewer "
                        "overlaps mean fewer transmission conflicts and therefore less demand.")
    with tabs[1]:
        _figure(charts.demand_bars(results), "demand_bars", "demand_vs_H")
        components.note("EDF test: schedulable if contention + conflicts ≤ H at ℓ = H. Contention is shared among "
                        "the m channels; conflicts are not, because a node cannot transmit and receive at once.")
    with tabs[2]:
        algo_t = st.segmented_control("Algorithm", names, default=names[-1], required=True, key="flowdem_algo")
        cont, conf = flow_contributions(results[algo_t], scen, flows)
        _figure(charts.flow_demand(cont, conf, scen.periods), "flow_demand", f"demand_per_flow_{algo_t}")
        components.note("Contribution of each flow to the demand of the test (ℓ = H). An overlap between two "
                        "flows of period 16 costs 8 times more than one between two flows of period 128.")
    with tabs[3]:
        algo_h = st.segmented_control("Algorithm", names, default=names[-1], required=True, key="heat_algo")
        _figure(charts.conflict_heatmap(results[algo_h]), "heatmap", f"conflicts_{algo_h}")
        mode = "3·δ_ij" if flows.delta_mode == "worst3" else "Σ min(Len, 3) over shared segments (ESL Eq. 4)"
        components.note(f"Conflict factor Δ_ij = {mode} between every pair of flows.")
    with tabs[4]:
        algo_n = st.segmented_control("Algorithm", names, default=names[-1], required=True, key="load_algo")
        _figure(charts.node_load(results[algo_n], scen.gateways), "node_load", f"node_load_{algo_n}")
    with tabs[5]:
        if "MO" in results or "MO-ACS" in results:
            _figure(charts.convergence(results), "convergence", "convergence")
        else:
            st.caption("Convergence applies to MO and MO-ACS.")
    with tabs[6]:
        st.dataframe(_flow_table(results, scen, flows), hide_index=True)
    with tabs[7]:
        components.metadata_panel(_metadata(topo, flows, routing, scen))
        st.write("")
        rec = run_record(topo, flows, routing, scen, results)
        rec["simulator_version"] = APP_VERSION
        summary = pd.DataFrame([{"algorithm": k, "omega": r.omega, "hops": r.hops, "hops_per_route": r.avg_hops,
                                 "contention": r.contention, "conflict": r.conflict, "demand": r.demand,
                                 "schedulable": bool(r.schedulable), "time_s": r.time_s}
                                for k, r in results.items()])
        e1, e2, e3 = st.columns(3)
        e1.download_button("Configuration and results (JSON)", json.dumps(rec, indent=2, ensure_ascii=False),
                           file_name="tsch_experiment.json", mime="application/json", width="stretch")
        e2.download_button("Results per algorithm (CSV)", summary.to_csv(index=False).encode("utf-8"),
                           file_name="results_per_algorithm.csv", mime="text/csv", width="stretch")
        e3.download_button("Routes per flow (CSV)",
                           _flow_table(results, scen, flows).to_csv(index=False).encode("utf-8"),
                           file_name="routes_per_flow.csv", mime="text/csv", width="stretch")
        st.caption("The JSON holds every parameter and seed: with them the simulator reproduces this run exactly. "
                   "Each figure is exported as SVG from its toolbar.")


@st.cache_data(show_spinner=False, max_entries=32)
def cached_schedule(routes: tuple, periods: tuple, gateways: tuple, w: int, m: int, gw_half_duplex: bool):
    return build_schedule([list(r) for r in routes], list(periods), list(gateways), w, m, 128, gw_half_duplex)


def tsch_section(results, scen, flows, topo):
    st.markdown("#### TSCH schedule")
    names = list(results)
    left, right = st.columns([0.24, 0.76], gap="medium")
    with left:
        with st.container(border=True):
            components.panel_title("Slotframe")
            algo = st.segmented_control("Algorithm", names, default=names[-1], required=True, key="tsch_algo")
            gw_hd = st.toggle("Gateway is half-duplex", value=False, key="tsch_gwhd",
                              help="Off: the gateway can receive several transmissions in one slot on different "
                                   "channels (multi-radio access point), consistent with the thesis model, which "
                                   "excludes the gateway from the overlaps.")
            width = st.segmented_control("Window (slots)", [16, 32, 128], default=32, required=True,
                                         key="tsch_width",
                                         format_func=lambda v: {16: "16 · links", 32: "32 · flows", 128: "128 · all"}[v])
            starts = list(range(0, 128, width))
            start = st.select_slider("First slot", options=starts, value=starts[0], key=f"tsch_start_{width}",
                                     disabled=len(starts) == 1)
            r = results[algo]
            sch = cached_schedule(tuple(tuple(x) for x in r.routes), tuple(scen.periods), tuple(scen.gateways),
                                  flows.w, flows.m, gw_hd)
            st.download_button("Schedule cells (CSV)", tsch_view.cells_csv(sch) if sch.cells else b"",
                               file_name=f"tsch_schedule_{algo}.csv", mime="text/csv", width="stretch",
                               disabled=not sch.cells)
    with right:
        jobs = sum(f.jobs for f in sch.flows)
        components.stats_strip([
            ("Occupied cells", f"{len(sch.cells)} / {sch.H * sch.m}"),
            ("Occupancy", f"{100 * sch.occupancy:.1f}%"),
            ("Jobs in H", str(jobs)),
            ("Deadline misses", str(sch.total_misses)),
            ("Analytic EDF test", "Schedulable" if r.schedulable else "Not schedulable"),
        ])
        with st.container(border=True):
            fig = tsch_view.slotframe_figure(sch, len(r.routes), (start, start + width - 1))
            _figure(fig, "tsch_grid", f"tsch_schedule_{algo}")
            components.figure_footer(
                [("fill", "Transmission (colour = flow)"), ("", "Idle cell")],
                [("H", "128"), ("m", str(flows.m)), ("w", str(flows.w)), ("policy", "global EDF"),
                 ("algorithm", algo)])
    components.note(
        "Illustrative schedule, built by simulating global EDF slot by slot over one hyperperiod: each hop "
        f"occupies w = {flows.w} cell(s) (R = reserved retransmission), at most m = {flows.m} transmissions per slot, "
        "and a node takes part in at most one transmission per slot. Dotted lines mark multiples of 16 slots. "
        "The thesis results rely on the <b>analytic</b> test, which is sufficient and therefore pessimistic: "
        "a «Not schedulable» verdict does not imply that this concrete EDF schedule misses deadlines. On 270 thesis "
        "instances (λ ∈ {4, 8, 12}, n ∈ {6, 10, 14}, topologies 1–10, three algorithms) the constructed schedule "
        "never missed a deadline when the test declared the flow set schedulable.")
    with st.expander("Per-flow response times"):
        st.dataframe(tsch_view.flow_table(sch, r.routes), hide_index=True)


def _visible(r, scen, sel, only_shared):
    vis = list(range(len(r.routes))) if sel is None else sel
    if only_shared:
        gw = set(scen.gateways)
        sets = [set(p) - gw for p in r.routes]
        vis = [i for i in vis if any(i != j and sets[i] & sets[j] for j in range(len(sets)))]
    return vis


def _flow_table(results, scen, flows) -> pd.DataFrame:
    rows = []
    for i, s in enumerate(scen.sensors):
        row = {"Flow": f"F{i + 1}", "Sensor": s, "Gateway": scen.destinations[i], "Period T": scen.periods[i]}
        for name, r in results.items():
            route = r.routes[i]
            row[f"{name}: hops"] = len(route) - 1
            row[f"{name}: C (slots)"] = (len(route) - 1) * flows.w
            row[f"{name}: overlaps"] = int(r.overlaps[i].sum())
            row[f"{name}: route"] = " → ".join(map(str, route))
        rows.append(row)
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- page
def _goto(step: int) -> None:
    """Move to a step already reached (Previous, or a tab of a reached step)."""
    if step <= st.session_state.get("max_step", 1):
        st.session_state.step = step


def _restart() -> None:
    """Start again: every parameter back to its default, wizard back to step 1."""
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.session_state.step = 1
    st.session_state.max_step = 1


def _advance(step: int) -> None:
    """Continue: moves forward and unlocks the step."""
    st.session_state.max_step = max(st.session_state.get("max_step", 1), step)
    st.session_state.step = step


def render():
    _P()
    step = st.session_state.setdefault("step", 1)
    reachable = st.session_state.setdefault("max_step", 1)
    components.page_header("Network simulation", "Experimental framework for industrial wireless networks")
    components.step_tabs(STEPS, step, _goto, reachable=reachable)
    [step_topology, step_routing, step_flows, step_execute][step - 1]()
    st.write("")
    b1, _, b2 = st.columns([0.16, 0.68, 0.16])
    if step > 1:
        b1.button("← Previous", width="stretch", on_click=_goto, args=(step - 1,), key="nav_prev")
