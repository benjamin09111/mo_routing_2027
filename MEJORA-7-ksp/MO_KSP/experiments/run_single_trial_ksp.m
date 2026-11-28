function trial = run_single_trial_ksp(cfg, lambda, n, trial_idx, m_list, variants)
% One instance (topology trial_idx of lambda, n flows) solved with SP, MO,
% MO-ACS (exactly as in MEJORA-3-mo-aco, run_single_trial_moaco) and with every
% K-SP variant in `variants` (struct array: tag, K, order, ls_max_passes,
% max_extra_hops). Topology, gateway, sensors, periods and the ant stream are
% drawn as in MEJORA-1/3, so SP, MO and MO-ACS reproduce their results.
%
% Metrics per method (fields <metric>_<tag>): omega, hops, conflict,
% contention (1 x numel(m_list)), sched (1 x numel(m_list)), time [s].
% K-SP extras: omega_greedy_<tag>, passes_<tag>, cand_<tag> (mean candidates per flow).
% With a single variant, its candidates are computed inside its timer (CPU time
% comparable with MO and MO-ACS); with several, they are computed once with the
% largest K and shared (calibration; time_<tag> then excludes candidate generation
% and time_kspcand holds it).

Lambda = lambda / cfg.N;
psi = Lambda;
seed_val = trial_idx + 1000 * lambda + 100000 * n;
rng(seed_val, 'twister');

topo = get_topology_from_dataset(cfg, lambda, trial_idx);
G = topo.Graph;
gateway = topo.Gateway;
sensors = select_sensors(G, gateway, n);
T_common = generate_periods_harmonic(n, cfg);

aco_stream = RandStream('mt19937ar', 'Seed', seed_val);

% --- SP
t0 = tic;
sp_paths = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
time_sp = toc(t0);

% --- MO
t0 = tic;
[mo_paths, ~, ~, ~, ~, path_pool] = run_minimal_overlap_routing(G, sp_paths, sensors, ...
    gateway, psi, cfg.k_max, cfg.mo_penalty_rule);
time_mo = toc(t0);

% --- MO-ACS
t0 = tic;
A = full(adjacency(G)) > 0;
cand = build_candidate_paths(G, sensors, gateway, sp_paths, mo_paths, path_pool, cfg.aco, aco_stream);
[moaco_paths, info_aco] = run_mo_aco_routing(cand, gateway, cfg.aco, aco_stream, A);
time_aco = toc(t0);

trial = struct();
trial = add_metrics(trial, 'sp', sp_paths, cfg, T_common, gateway, m_list);
trial = add_metrics(trial, 'mo', mo_paths, cfg, T_common, gateway, m_list);
trial = add_metrics(trial, 'moaco', moaco_paths, cfg, T_common, gateway, m_list);
trial.time_sp = time_sp;
trial.time_mo = time_mo;
trial.time_moaco = time_mo + time_aco;
assert(info_aco.omega == trial.omega_moaco, 'ACO Omega mismatch');

% --- K-SP variants
shared = numel(variants) > 1;
C_full = [];
trial.time_kspcand = 0;
if shared
    t0 = tic;
    C_full = build_ksp_candidates(A, sensors, gateway, sp_paths, max([variants.K]), ...
        variants(1).max_extra_hops);
    trial.time_kspcand = toc(t0);
    assert(all([variants.max_extra_hops] == variants(1).max_extra_hops), ...
        'shared candidates need one hop budget');
end
for v = 1:numel(variants)
    ksp = variants(v);
    t0 = tic;
    [ksp_paths, info] = run_ksp_routing(A, sensors, gateway, sp_paths, ksp, C_full);
    t = toc(t0);
    tag = ksp.tag;
    trial = add_metrics(trial, tag, ksp_paths, cfg, T_common, gateway, m_list);
    trial.(['time_' tag]) = t;
    trial.(['omega_greedy_' tag]) = info.omega_greedy;
    trial.(['passes_' tag]) = info.passes;
    trial.(['cand_' tag]) = mean(info.num_candidates);
    assert(info.omega == trial.(['omega_' tag]), 'K-SP Omega mismatch');
end
end

function trial = add_metrics(trial, tag, paths, cfg, T_common, gateway, m_list)
flows = build_flow_set(paths, cfg, T_common);
trial.(['omega_' tag]) = compute_total_overlaps(paths, gateway);
trial.(['hops_' tag]) = compute_average_hops(paths, cfg.route_length_unit);
trial.(['conflict_' tag]) = compute_conflict_demand(flows, gateway, cfg.H);
cont = zeros(1, numel(m_list));
sch = zeros(1, numel(m_list));
for k = 1:numel(m_list)
    cont(k) = compute_contention_demand(flows, m_list(k), cfg.H);
    sch(k) = compute_schedulability_status(flows, gateway, m_list(k), cfg.H);
end
trial.(['contention_' tag]) = cont;
trial.(['sched_' tag]) = sch;
end
