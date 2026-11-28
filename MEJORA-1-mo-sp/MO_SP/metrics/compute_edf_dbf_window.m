function [dbf_total, jobs] = compute_edf_dbf_window(flows, ell)
% Classic EDF demand bound function in a window of length ell.
%
% dbf_i(ell) = max(0, floor((ell - D_i - phi_i)/T_i) + 1) * C_i
% If phi_i is missing, 0 is assumed.
%
% Returns:
% - dbf_total: total transmission demand
% - jobs: number of jobs counted per flow

n = flows.n;
C = flows.C(:);
D = flows.D(:);
T = flows.T(:);
if isfield(flows, 'phi')
    phi = flows.phi(:);
else
    phi = zeros(n, 1);
end

jobs = zeros(n, 1);
dbf_total = 0;

for i = 1:n
    if ell >= D(i)
        jobs(i) = max(0, floor((ell - D(i) - phi(i)) / T(i)) + 1);
    else
        jobs(i) = 0;
    end

    dbf_total = dbf_total + jobs(i) * C(i);
end
end
