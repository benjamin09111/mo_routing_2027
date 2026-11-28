function trial = run_single_trial_moaco(cfg, lambda, n, trial_idx, m_list)
% One instance (topology trial_idx of lambda, n flows) solved with SP, MO and
% MO+ACO. Topology, gateway, sensors and periods are drawn exactly as in
% MEJORA-1-mo-sp (run_single_trial_ngres), so SP and MO reproduce its results.
%
% Metrics per method (fields <metric>_<sp|mo|moaco>):
%   omega       total node overlaps
%   hops        average route length (cfg.route_length_unit)
%   conflict    conflict demand (window l = H)
%   contention  1 x numel(m_list) contention demand for each m
%   sched       1 x numel(m_list) EDF schedulability (0/1) for each m
%   time        routing CPU time [s] (MO+ACO includes MO and candidate generation)
% plus ACO diagnostics and, if cfg.aco.slack_sweep is set, the trade-off sweep.

Lambda = lambda / cfg.N;
psi = Lambda;
seed_val = trial_idx + 1000 * lambda + 100000 * n;
rng(seed_val, 'twister');

topo = get_topology_from_dataset(cfg, lambda, trial_idx);
G = topo.Graph;
gateway = topo.Gateway;
sensors = select_sensors(G, gateway, n);
T_common = generate_periods_harmonic(n, cfg);

% Independent stream for the ants: does not alter the draws above.
aco_stream = RandStream('mt19937ar', 'Seed', seed_val);

% --- SP
t0 = tic;
sp_paths = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
time_sp = toc(t0);

% --- MO (corrected, MEJORA-1)
t0 = tic;
[mo_paths, ~, ~, ~, ~, path_pool] = run_minimal_overlap_routing(G, sp_paths, sensors, ...
    gateway, psi, cfg.k_max, cfg.mo_penalty_rule);
time_mo = toc(t0);

% --- MO+ACO
t0 = tic;
A = full(adjacency(G)) > 0;
cand = build_candidate_paths(G, sensors, gateway, sp_paths, mo_paths, path_pool, cfg.aco, aco_stream);
[moaco_paths, info] = run_mo_aco_routing(cand, gateway, cfg.aco, aco_stream, A);
time_aco = toc(t0);

trial = struct();
trial = add_metrics(trial, 'sp', sp_paths, cfg, T_common, gateway, m_list);
trial = add_metrics(trial, 'mo', mo_paths, cfg, T_common, gateway, m_list);
trial = add_metrics(trial, 'moaco', moaco_paths, cfg, T_common, gateway, m_list);
trial.time_sp = time_sp;
trial.time_mo = time_mo;
trial.time_moaco = time_mo + time_aco;

trial.aco_improved = info.improved;
trial.aco_iter_found = info.iter_found;
trial.aco_iters_run = info.iters_run;
trial.aco_mean_candidates = mean(info.num_candidates);
trial.aco_mean_candidates_final = mean(info.num_candidates_final);

% Sanity check: the ACO bookkeeping of Omega must match the official metric.
assert(info.omega == trial.omega_moaco, 'ACO Omega mismatch');
assert(trial.omega_moaco <= trial.omega_mo, 'MO+ACO worse than MO');

% --- Optional trade-off sweep over the hop budget (same instance, same seed)
slacks = cfg.aco.slack_sweep;
trial.sweep_omega = nan(1, numel(slacks));
trial.sweep_hops = nan(1, numel(slacks));
trial.sweep_conflict = nan(1, numel(slacks));
trial.sweep_sched = nan(numel(slacks), numel(m_list));
for s = 1:numel(slacks)
    aco_s = cfg.aco;
    aco_s.max_extra_hops = slacks(s);
    stream_s = RandStream('mt19937ar', 'Seed', seed_val);
    cand_s = build_candidate_paths(G, sensors, gateway, sp_paths, mo_paths, path_pool, aco_s, stream_s);
    paths_s = run_mo_aco_routing(cand_s, gateway, aco_s, stream_s, A);
    tmp = add_metrics(struct(), 'x', paths_s, cfg, T_common, gateway, m_list);
    trial.sweep_omega(s) = tmp.omega_x;
    trial.sweep_hops(s) = tmp.hops_x;
    trial.sweep_conflict(s) = tmp.conflict_x;
    trial.sweep_sched(s, :) = tmp.sched_x;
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
