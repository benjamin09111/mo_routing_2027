function C = compute_route_costs(paths, cfg)
% Computes C_i = (#hops) * w
% where w is the number of slots per hop (1 transmission + w-1 retransmissions;
%
% each slot includes the ACK). As in the paper/presentation:
% C_i = zeta_i * w, with w = 2

n = length(paths);
C = zeros(n, 1);

for i = 1:n
    hops_i = length(paths{i}) - 1;
    C(i) = hops_i * cfg.w;
end
end