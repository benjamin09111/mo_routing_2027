"""Overview page."""

from __future__ import annotations

import streamlit as st

from simulator.engine import FlowConfig, RoutingConfig, TopologyConfig, build_scenario, build_topology, layout
from simulator.engine import run_routing
from ui import components, graph_view, theme

MODULES = (
    '<table class="res"><thead><tr><th>Module</th><th>Content</th><th>Computation</th></tr></thead><tbody>'
    '<tr><td>Simulator</td><td>Topology, routing (SP, MO, MO-ACS), gateways and flows on one network; routes, '
    'overlaps, demand and EDF test.</td><td>Live, validated Python engine</td></tr>'
    '<tr><td>Comparison</td><td>Thesis results over 100 topologies, with 95% CIs, paired differences and the '
    'exact optimum (MILP).</td><td>Precomputed in MATLAB</td></tr>'
    '<tr><td>Methodology</td><td>Network and flow model, schedulability test, algorithms, validation and '
    'references.</td><td>—</td></tr></tbody></table>')

VALIDATION = (
    '<table class="res"><thead><tr><th>Component</th><th>Python vs MATLAB comparison</th>'
    '<th>Result</th></tr></thead><tbody>'
    '<tr><td>Gateway, SP, Ω, demand, EDF test</td><td>1500 instances</td><td class="num">100% identical</td></tr>'
    '<tr><td>MO</td><td>21,000 routes</td><td class="num">100% identical</td></tr>'
    '<tr><td>MILP</td><td>3000 optima</td><td class="num">100% identical</td></tr>'
    '<tr><td>MO-ACS</td><td>1500 instances; internal state in 41</td><td class="num">100% identical</td></tr>'
    '<tr><td>Multi-gateway: generation</td><td>100 topologies</td><td class="num">100% identical</td></tr>'
    '<tr><td>Multi-gateway: routing</td><td>684 cases (topology 1 of 100)</td><td class="num">100%; rest pending'
    '</td></tr></tbody></table>')


@st.cache_data(show_spinner=False)
def _example():
    """Thesis instance (lambda = 8, topology 1, n = 16) where routing decides the outcome."""
    topo = TopologyConfig("ngres", "thesis", 66, 8, 0.1, 1, 1)
    flows = FlowConfig(1, "betweenness", "cluster", 16, 8, 2, "worst3", 1)
    g = build_topology(topo)
    scen = build_scenario(g, topo, flows)
    res = run_routing(g, scen, topo, flows, RoutingConfig(("SP", "MO-ACS"), psi=8 / 66))
    return g, layout(g), scen, res


def render():
    components.page_header("Overview", "Routing and EDF schedulability in TSCH networks")
    st.markdown(
        "In industrial wireless networks based on TSCH, every message must reach its gateway before its deadline. "
        "Because all traffic converges to the gateway, routes share the nodes around it, and every shared node "
        "forces transmissions to be serialized: this is the **transmission-conflict demand**, which adding channels "
        "does not reduce. This simulator lets you study how routing — the number of overlaps Ω between routes — "
        "determines whether a set of flows is schedulable under EDF.")
    g, pos, scen, results = _example()
    with st.container(border=True):
        components.panel_title("Same network and flows, two routing algorithms")
        cols = st.columns(2, gap="medium")
        for col, name in zip(cols, ("SP", "MO-ACS")):
            r = results[name]
            with col:
                verdict = ("<span class='v-ok'>schedulable</span>" if r.schedulable
                           else "<span class='v-fail'>not schedulable</span>")
                st.markdown(f"**{theme.ALGO_LABELS[name]}** · Ω = {r.omega} · demand {r.demand:.0f} / 128 "
                            f"slots · {verdict}", unsafe_allow_html=True)
                fig = graph_view.routes_figure(g, pos, scen, r, height=440, show_arrows=True)
                fig.update_layout(showlegend=False)
                st.plotly_chart(fig, theme=None, config=theme.plot_config(f"example_{name}"), key=f"home_{name}")
        components.figure_footer(components.ROUTE_LEGEND,
                                 [("model", "NG-RES"), ("thesis topology", "1"), ("λ", "8"), ("n", "16"),
                                  ("m", "8"), ("w", "2")])
    st.write("")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        components.panel_title("Modules")
        st.markdown(MODULES, unsafe_allow_html=True)
    with c2:
        components.panel_title("Validation of the computation engine")
        components.note("<b>Validated against MATLAB.</b> The Python engine of this simulator reproduces the "
                        "MATLAB implementation of the study exactly: SP, MO, MO-ACS, the exact optimum (MILP) and "
                        "the EDF schedulability test give identical results on every instance compared, so live "
                        "runs are equivalent to the thesis computations.")
        st.markdown(VALIDATION, unsafe_allow_html=True)
    st.caption("Master's thesis, Universidad Diego Portales. Baseline: Gutiérrez Gaitán et al., NG-RES 2021.")
