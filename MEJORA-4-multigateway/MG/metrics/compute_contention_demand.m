function contention_demand = compute_contention_demand(flows, m, H)
% Average worst-case contention demand
%
% Intuition:
% - the total slot demand depends on C_i and on the number of releases
% - contention decreases as the number of channels m grows
%
% The demand is evaluated at all critical EDF
% windows and the worst case is reported.

windows = generate_sched_windows(flows, H);
contention_demand = 0;

for w_idx = 1:length(windows)
    ell = windows(w_idx);
    contention_ell = compute_contention_demand_window(flows, m, ell);
    contention_demand = max(contention_demand, contention_ell);
end
end
