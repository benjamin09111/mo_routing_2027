function [is_schedulable, details] = compute_schedulability_status(flows, gateway, m, H)
% Single-window EDF test (l = H), as in the paper's experimental setup.
%
% Checks the schedulability condition at l = H:
%   contention(H) + conflict(H) <= H
%
% Where:
% - contention(H) is the contention demand normalized by the m channels at H.
% - conflict(H) is the transmission-conflict demand at H.

contention = compute_contention_demand_window(flows, m, H);
conflict = compute_conflict_demand_window(flows, gateway, H);
total_demand = contention + conflict;

is_schedulable = (total_demand <= H);

details = struct();
details.windows = H;
details.contention = contention;
details.conflict = conflict;
details.total_demand = total_demand;
details.slack = H - total_demand;
details.worst_window = H;
details.worst_slack = H - total_demand;
if ~is_schedulable
    details.failing_window = H;
else
    details.failing_window = [];
end
end
