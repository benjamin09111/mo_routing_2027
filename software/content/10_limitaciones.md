## Limitations and future work

- **Optimizing the demand rather than the overlaps.** $\Omega$ counts all overlaps equally, but an overlap between flows of period 16 weighs eight times more than one between flows of period 128. A natural next step is to weight every overlap and every hop by its contribution to the demand, and to optimize the slack of the test directly. Both the colony and the MILP accommodate this objective without structural changes.
- **Interference model.** A worst-case delay of three slots per shared node is assumed, and the test is evaluated at the hyperperiod. Other definitions would change the magnitudes: shared segments [10], intermediate evaluation windows or non-harmonic periods. Since all methods use the same model, their ranking is expected to hold, but this should be confirmed with a sensitivity analysis.
- **Joint routing and gateway selection.** With several gateways, choosing the route and the destination gateway of each flow jointly is an open question that neither MO nor MO-ACS addresses.
- **Real deployments.** The results assume lossless links, a single route per flow and synthetic topologies. Open questions include:
  - redundant graph routing (WirelessHART);
  - the effect of retransmissions;
  - traces from real networks;
  - online admission of new flows.
- **Scale of the evaluation.** 100 topologies per scenario were used; the ESL paper uses 1000. The comparison module reserves that option.
