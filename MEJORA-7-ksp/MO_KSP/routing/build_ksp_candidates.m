function C = build_ksp_candidates(A, sensors, gateway, sp_paths, K, max_extra_hops)
% Candidate routes of K-SP: for each flow, its SP route (MEJORA-1) followed by
% the K shortest loopless routes of Yen's algorithm (without repeating the SP
% route), truncated to K routes and to links <= links_SP + max_extra_hops.
% The SP route goes first because Yen's first path may differ from it by a tie
% among equal-length routes; this way K = 1 reproduces SP exactly.
n = numel(sensors);
C = cell(n, 1);
for i = 1:n
    cap = (numel(sp_paths{i}) - 1) + max_extra_hops;
    P = yen_k_shortest_paths(A, sensors(i), gateway, K, cap);
    sp_key = sprintf('%d,', sp_paths{i});
    keys = cellfun(@(p) sprintf('%d,', p), P, 'UniformOutput', false);
    P = [sp_paths(i), P(~strcmp(keys, sp_key))];
    if numel(P) > K
        P = P(1:K);
    end
    C{i} = P;
end
end
