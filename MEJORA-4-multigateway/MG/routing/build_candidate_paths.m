function cand = build_candidate_paths(G, sensors, gateway, sp_paths, mo_paths, path_pool, aco, stream, dest)
% MEJORA-4-multigateway: gateway = set of gateways (overlaps exclude all of them),
% dest(i) = destination gateway of flow i (default: gateway(1) for every flow).
% Candidate routes per flow for the MO+ACO search.
%
% For each flow i the candidate set contains:
%   1. the MO route (always candidate 1, so the MO solution is always feasible),
%   2. the SP route,
%   3. the distinct routes MO visited along its iterations (path_pool{i}),
%   4. congestion-aware routes: Dijkstra with node cost c(v) = mu * u_{-i}(v),
%      where u_{-i}(v) is the number of OTHER flows whose route uses node v
%      (gateway excluded), in the MO solution and in the SP solution, for each
%      mu in aco.cand_mu. Edge weight = 1 + (c(a) + c(b)) / 2.
%   5. randomized congestion-aware routes (aco.cand_random routes): the same
%      weights with mu ~ U(0, max(cand_mu)) and multiplicative edge noise
%      U(1, 1 + aco.cand_noise), drawn from stream, for diversity.
%   6. the exact best response (best_response_route): fewest overlaps with the
%      other flows of the MO solution within the hop budget.
% Routes longer than links_SP(i) + aco.max_extra_hops are discarded (except the
% MO and SP routes). If more than aco.max_candidates remain, the ones with the
% fewest overlaps against the MO solution are kept (ties: fewer hops).
%
% Output cand (n x 1 struct array):
%   cand(i).paths - 1 x K cell of routes (node sequences, sensor -> gateway)
%   cand(i).M     - K x N double incidence matrix, M(c, v) = 1 if route c uses
%                   node v (gateway excluded). Overlap of route c with a usage
%                   vector u is M * u.
%   cand(i).hops  - K x 1 number of links of each route

n = numel(sensors);
N = numnodes(G);
end_nodes = G.Edges.EndNodes;

if nargin < 9 || isempty(dest)
    dest = repmat(gateway(1), numel(sensors), 1);
end
A = full(adjacency(G)) > 0;
usage_mo = node_usage(mo_paths, gateway, N);
usage_sp = node_usage(sp_paths, gateway, N);

cand = repmat(struct('paths', {{}}, 'M', [], 'hops', [], 'source', 0, 'dest', 0, 'hop_cap', 0), n, 1);

for i = 1:n
    hop_cap = (numel(sp_paths{i}) - 1) + aco.max_extra_hops;

    pool = [{mo_paths{i}, sp_paths{i}}, path_pool{i}];

    % Congestion-aware routes w.r.t. the MO and the SP solutions.
    bases = {usage_mo - own_usage(mo_paths{i}, gateway, N), ...
             usage_sp - own_usage(sp_paths{i}, gateway, N)};
    for b = 1:numel(bases)
        for mu = aco.cand_mu
            c = mu * bases{b};
            c(gateway) = 0;
            H = G;
            H.Edges.Weight = 1 + (c(end_nodes(:, 1)) + c(end_nodes(:, 2))) / 2;
            pool{end + 1} = shortestpath(H, sensors(i), dest(i), 'Method', 'positive'); %#ok<AGROW>
        end
    end
    for r = 1:aco.cand_random
        b = bases{1 + (rand(stream) < 0.5)};
        c = rand(stream) * max(aco.cand_mu) * b;
        c(gateway) = 0;
        H = G;
        noise = 1 + aco.cand_noise * rand(stream, numel(end_nodes(:, 1)), 1);
        H.Edges.Weight = noise .* (1 + (c(end_nodes(:, 1)) + c(end_nodes(:, 2))) / 2);
        pool{end + 1} = shortestpath(H, sensors(i), dest(i), 'Method', 'positive'); %#ok<AGROW>
    end
    br_cap = hop_cap;
    if isinf(br_cap)
        br_cap = N - 1;
    end
    br = best_response_route(A, bases{1}, sensors(i), dest(i), br_cap);
    if ~isempty(br)
        pool{end + 1} = br; %#ok<AGROW>
    end

    % Deduplicate (keep first occurrence, so MO stays first and SP second).
    keys = cellfun(@(p) sprintf('%d,', p), pool, 'UniformOutput', false);
    [~, first] = unique(keys, 'stable');
    pool = pool(first);
    keys = keys(first);
    % MO route is pool{1}; the SP route is protected too (it is pool{2} unless equal to MO).
    num_protected = 1 + ~strcmp(keys{1}, sprintf('%d,', sp_paths{i}));

    hops = cellfun(@numel, pool) - 1;
    keep = hops <= hop_cap;
    keep(1:num_protected) = true;   % MO and SP routes always kept
    pool = pool(keep);
    hops = hops(keep);

    % Cap the set size: keep MO and SP, then the least-overlapping routes.
    if numel(pool) > aco.max_candidates
        u_others = usage_mo - own_usage(mo_paths{i}, gateway, N);
        extra = num_protected + 1:numel(pool);
        ov = cellfun(@(p) sum(u_others(p(~ismember(p, gateway)))), pool(extra));
        [~, order] = sortrows([ov(:), hops(extra)'], [1, 2]);
        chosen = [1:num_protected, extra(order(1:aco.max_candidates - num_protected))];
        pool = pool(chosen);
        hops = hops(chosen);
    end

    K = numel(pool);
    M = zeros(K, N);
    for c = 1:K
        p = pool{c};
        M(c, p(~ismember(p, gateway))) = 1;
    end

    cand(i).paths = pool;
    cand(i).M = M;
    cand(i).hops = hops(:);
    cand(i).source = sensors(i);
    cand(i).dest = dest(i);
    cand(i).hop_cap = br_cap;
end
end

function u = node_usage(paths, gateway, N)
% Number of routes that use each node (gateway excluded).
u = zeros(N, 1);
for k = 1:numel(paths)
    p = paths{k};
    p = p(~ismember(p, gateway));
    u(p) = u(p) + 1;
end
end

function u = own_usage(path, gateway, N)
u = zeros(N, 1);
p = path(~ismember(path, gateway));
u(p) = 1;
end
