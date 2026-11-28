function windows = generate_sched_windows(flows, H)
% Critical EDF windows up to the hyperperiod H.
% Deadline instants are used: k*T_i + D_i + phi_i <= H.
% If phi_i is missing, 0 is assumed.
%
% This is more complete than evaluating H only, because EDF/DBF analyzes
% the cumulative demand over critical time windows.

windows = [];

for i = 1:flows.n
    T_i = flows.T(i);
    D_i = flows.D(i);
    if isfield(flows, 'phi')
        phi_i = flows.phi(i);
    else
        phi_i = 0;
    end

    k = 0;
    while k * T_i + D_i + phi_i <= H
        windows(end+1) = k * T_i + D_i + phi_i; %#ok<AGROW>
        k = k + 1;
    end
end

windows = unique(windows);
windows = windows(windows > 0 & windows <= H);

if isempty(windows)
    windows = H;
end
end
