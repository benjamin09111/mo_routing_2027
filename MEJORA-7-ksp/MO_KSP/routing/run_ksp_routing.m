function [paths, info] = run_ksp_routing(A, sensors, gateway, sp_paths, ksp, C_full)
% K-SP routing: K shortest loopless paths per flow (Yen) + greedy
% least-overlap selection + 1-flip local search. Deterministic.
%
% Problem (same objective as MO and MO-ACS): choose one route per flow so that
%   Omega = sum_{i<j} |phi_i ∩ phi_j|  (gateway excluded)
% is minimal; ties are broken by the total number of hops.
%
% Steps
%   1. Candidates: the ksp.K shortest loopless routes of each flow in hop count
%      (yen_k_shortest_paths), restricted to links <= links_SP(i) + ksp.max_extra_hops
%      (the hop budget of MO-ACS). The SP route of MEJORA-1 is always candidate 1,
%      so the greedy start can reproduce SP.
%   2. Greedy selection: flows are taken in ksp.order; each one takes the
%      candidate that adds the fewest overlaps to the routes already chosen
%      (ties: fewer hops, then Yen order).
%   3. Local search (ksp.ls_max_passes sweeps, 0 = off): each flow, in index
%      order, moves to the candidate with the fewest overlaps with all the other
%      flows if that strictly improves (overlaps, hops); repeat until no move
%      improves. Only the K-SP candidates are used (no best-response routes),
%      so K-SP stays independent of the MO-ACS machinery.
%
% Inputs: A (N x N logical adjacency), sensors, gateway, sp_paths (cell, SP
%         routes), ksp (cfg.ksp: K, max_extra_hops, order, ls_max_passes),
%         C_full (optional): candidates from build_ksp_candidates with K >= ksp.K;
%         the first ksp.K of each flow are used (Yen's k-th path does not depend
%         on K, so this equals computing them with ksp.K).
% Outputs: paths (n x 1 cell), info (omega_greedy, omega, hops, passes, num_candidates).

n = numel(sensors);
N = size(A, 1);

% --- 1. candidates
if nargin < 6 || isempty(C_full)
    C_full = build_ksp_candidates(A, sensors, gateway, sp_paths, ksp.K, ksp.max_extra_hops);
end
C = cell(n, 1);       % routes
M = cell(n, 1);       % incidence matrices (gateway excluded)
H = cell(n, 1);       % links
for i = 1:n
    P = C_full{i}(1:min(ksp.K, numel(C_full{i})));
    K = numel(P);
    Mi = zeros(K, N);
    for c = 1:K
        p = P{c};
        Mi(c, p(p ~= gateway)) = 1;
    end
    C{i} = P;
    M{i} = Mi;
    H{i} = cellfun(@numel, P(:)) - 1;
end

% --- 2. greedy
switch ksp.order
    case 'index'
        order = 1:n;
    case 'longest_first'
        sp_len = cellfun(@numel, sp_paths(:))';
        [~, order] = sortrows([-sp_len(:), (1:n)']);
        order = order';
    case 'shortest_first'
        sp_len = cellfun(@numel, sp_paths(:))';
        [~, order] = sortrows([sp_len(:), (1:n)']);
        order = order';
    otherwise
        error('Unknown ksp.order: %s', ksp.order);
end
a = zeros(n, 1);
u = zeros(N, 1);
for i = order
    ov = M{i} * u;
    [~, best] = sortrows([ov, H{i}, (1:numel(ov))'], [1, 2, 3]);
    a(i) = best(1);
    u = u + M{i}(a(i), :)';
end
[omega_greedy, ~] = evaluate(a, M, H, N);

% --- 3. local search
passes = 0;
for pass = 1:ksp.ls_max_passes
    improved = false;
    for i = 1:n
        u_others = u - M{i}(a(i), :)';
        ov = M{i} * u_others;
        cur = a(i);
        [~, best] = sortrows([ov, H{i}, (1:numel(ov))'], [1, 2, 3]);
        c = best(1);
        if ov(c) < ov(cur) || (ov(c) == ov(cur) && H{i}(c) < H{i}(cur))
            a(i) = c;
            improved = true;
        end
        u = u_others + M{i}(a(i), :)';
    end
    passes = pass;
    if ~improved
        break;
    end
end

[omega, hops] = evaluate(a, M, H, N);
paths = cell(n, 1);
for i = 1:n
    paths{i} = C{i}{a(i)};
end
info.omega_greedy = omega_greedy;
info.omega = omega;
info.hops = hops;
info.passes = passes;
info.num_candidates = cellfun(@numel, C);
end

function [omega, hops] = evaluate(a, M, H, N)
u = zeros(N, 1);
hops = 0;
for i = 1:numel(a)
    u = u + M{i}(a(i), :)';
    hops = hops + H{i}(a(i));
end
omega = sum(u .* (u - 1)) / 2;
end
