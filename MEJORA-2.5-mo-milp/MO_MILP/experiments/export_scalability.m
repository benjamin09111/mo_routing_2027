function inst = export_scalability(cfg, N_list, n_by_N, trials, lambda, m)
% Scalability study of MEJORA-2.5: larger networks than the 66-node dataset.
% Topologies are generated on the fly with the same generator as the dataset
% (sparse random matrix of density lambda/N, connected; lambda fixed so the
% mean degree stays constant as N grows). Gateway = max betweenness.
% For each instance: SP, MO (psi = lambda/N) and MO-ACS with their CPU times,
% plus what the Python MILP needs. Output format = export_instances_milp.
%
% n_by_N: cell array, n_by_N{k} = flow counts used for N_list(k).

combos = [];
for k = 1:numel(N_list)
    for n = n_by_N{k}
        for t = trials
            combos(end + 1, :) = [N_list(k), n, t]; %#ok<AGROW>
        end
    end
end
K = size(combos, 1);
cells = cell(K, 1);
parfor k = 1:K
    cells{k} = one_instance(cfg, combos(k, 1), combos(k, 2), combos(k, 3), lambda, m);
end
inst = [cells{:}];
end

function s = one_instance(cfg, N, n, t, lambda, m)
seed_val = 7e6 + 1000 * N + 10 * n + t;
rng(seed_val, 'twister');
cfg.N = N;
G = generate_random_topology(N, lambda / N);
gateway = select_gateway_by_betweenness(G);
sensors = select_sensors(G, gateway, n);
T = generate_periods_harmonic(n, cfg);

t0 = tic;
sp = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
t_sp = toc(t0);
t0 = tic;
[mo, ~, ~, ~, ~, pool] = run_minimal_overlap_routing(G, sp, sensors, gateway, ...
    lambda / N, cfg.k_max, cfg.mo_penalty_rule);
t_mo = toc(t0);
stream = RandStream('mt19937ar', 'Seed', seed_val);
t0 = tic;
cand = build_candidate_paths(G, sensors, gateway, sp, mo, pool, cfg.aco, stream);
moaco = run_mo_aco_routing(cand, gateway, cfg.aco, stream, full(adjacency(G)) > 0);
t_aco = toc(t0);

s = struct();
s.lambda = lambda;
s.N = N;
s.n = n;
s.trial = t;
s.edges = G.Edges.EndNodes;
s.gateway = gateway;
s.sensors = sensors(:)';
s.periods = T(:)';
s.sp_links = cellfun(@numel, sp(:)') - 1;
s.mo_links = cellfun(@numel, mo(:)') - 1;
s.hop_cap = max(s.sp_links + cfg.aco.max_extra_hops, s.mo_links);
s.time_sp = t_sp;
s.time_mo = t_mo;
s.time_moaco = t_mo + t_aco;
names = {'sp', 'mo', 'moaco'};
all_paths = {sp, mo, moaco};
for k = 1:3
    flows = build_flow_set(all_paths{k}, cfg, T);
    [ok, det] = compute_schedulability_status(flows, gateway, m, cfg.H);
    s.(['omega_' names{k}]) = compute_total_overlaps(all_paths{k}, gateway);
    s.(['hops_' names{k}]) = sum(cellfun(@numel, all_paths{k}) - 1);
    s.(['sched_' names{k}]) = double(ok);
    s.(['demand_' names{k}]) = det.total_demand;
end
s.sp_paths = sp(:)';
s.mo_paths = mo(:)';
end
