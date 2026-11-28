function contention = compute_contention_demand_window(flows, m, ell)
% Channel-contention component in a window of length ell.
%
% Classic EDF DBF normalized by the m channels:
% contention = dbf_total / m
%
% This replaces the earlier total_demand/m at H only.

dbf_total = compute_edf_dbf_window(flows, ell);
contention = dbf_total / m;
end