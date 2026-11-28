"""tschroute: Python engine for EDF-schedulable routing in TSCH networks.

Python re-implementation of the MATLAB code of MEJORA-1 to MEJORA-4
(single-gateway SP / MO / MO-ACS, exact MILP, multi-gateway designation).
It is validated against the MATLAB results in ``validation/`` and is the
engine imported by the web simulator in ``software/``.

Conventions:
    * Nodes are 0-based integers (MATLAB is 1-based; the loader converts).
    * A route is a list of nodes from the sensor to its gateway.
    * Edges are stored as (u, v) with u < v, sorted lexicographically, the same
      order as MATLAB ``G.Edges.EndNodes``.
"""

__version__ = "0.1.0"
