function conflict_demand = compute_conflict_demand(flows, gateway, H)
% Worst-case conflict demand up to the hyperperiod H
%
% Following the paper:
% the transmission-conflict component depends on the overlaps Delta(i,j)
% and on the number of flow releases in the interval.
%
% The critical EDF windows are evaluated and
% the worst case is reported.

windows = generate_sched_windows(flows, H);
conflict_demand = 0;

for w_idx = 1:length(windows)
    ell = windows(w_idx);
    conflict_ell = compute_conflict_demand_window(flows, gateway, ell);
    conflict_demand = max(conflict_demand, conflict_ell);
end
end
