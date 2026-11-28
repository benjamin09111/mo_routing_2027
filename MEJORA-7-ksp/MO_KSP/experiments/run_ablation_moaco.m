function abl = run_ablation_moaco(cfg, trial_ids, lambdas, n_list)
% Ablation of MO+ACO: contribution of each component on the same instances.
%   MO          corrected MO (MEJORA-1)
%   MO+LS       MO followed only by the 1-flip local search with best response
%               (no ants, no pheromone): isolates the local-search contribution
%   ACO-noBR    MO+ACO with fixed candidates (no best response)
%   MO+ACO      full method
% Output abl.omega / abl.hops: [L x Nn x T x V]; abl.variants: names.

variants = {'MO', 'MO+LS', 'ACO-noBR', 'MO+ACO'};
L = numel(lambdas); Nn = numel(n_list); T = numel(trial_ids); V = numel(variants);
abl.variants = variants;
abl.lambdas = lambdas;
abl.n_list = n_list;
abl.trial_ids = trial_ids;
abl.omega = zeros(L, Nn, T, V);
abl.hops = zeros(L, Nn, T, V);
abl.time = zeros(L, Nn, T, V);

for li = 1:L
    for ni = 1:Nn
        lambda = lambdas(li); n = n_list(ni);
        om = zeros(T, V); hp = zeros(T, V); tm = zeros(T, V);
        parfor t = 1:T
            [om(t, :), hp(t, :), tm(t, :)] = one_instance(cfg, lambda, n, trial_ids(t));
        end
        abl.omega(li, ni, :, :) = om;
        abl.hops(li, ni, :, :) = hp;
        abl.time(li, ni, :, :) = tm;
        cells = [variants; num2cell(mean(om, 1))];
        fprintf('lambda=%2d n=%2d | Omega %s\n', lambda, n, sprintf('%s=%.2f  ', cells{:}));
    end
end
end

function [om, hp, tm] = one_instance(cfg, lambda, n, trial_idx)
seed_val = trial_idx + 1000 * lambda + 100000 * n;
rng(seed_val, 'twister');
topo = get_topology_from_dataset(cfg, lambda, trial_idx);
G = topo.Graph; gateway = topo.Gateway;
sensors = select_sensors(G, gateway, n);
generate_periods_harmonic(n, cfg);   % keep the draw order of MEJORA-1
A = full(adjacency(G)) > 0;

sp_paths = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
t0 = tic;
[mo_paths, ~, ~, ~, ~, pool] = run_minimal_overlap_routing(G, sp_paths, sensors, gateway, ...
    lambda / cfg.N, cfg.k_max, cfg.mo_penalty_rule);
t_mo = toc(t0);

om = zeros(1, 4); hp = zeros(1, 4); tm = zeros(1, 4);
om(1) = compute_total_overlaps(mo_paths, gateway);
hp(1) = compute_average_hops(mo_paths, cfg.route_length_unit);
tm(1) = t_mo;

settings = {struct('max_iter', 0, 'best_response', true), ...
            struct('max_iter', cfg.aco.max_iter, 'best_response', false), ...
            struct('max_iter', cfg.aco.max_iter, 'best_response', true)};
for v = 1:3
    aco = cfg.aco;
    aco.max_iter = settings{v}.max_iter;
    aco.best_response = settings{v}.best_response;
    stream = RandStream('mt19937ar', 'Seed', seed_val);
    t0 = tic;
    cand = build_candidate_paths(G, sensors, gateway, sp_paths, mo_paths, pool, aco, stream);
    paths = run_mo_aco_routing(cand, gateway, aco, stream, A);
    tm(v + 1) = t_mo + toc(t0);
    om(v + 1) = compute_total_overlaps(paths, gateway);
    hp(v + 1) = compute_average_hops(paths, cfg.route_length_unit);
end
end
