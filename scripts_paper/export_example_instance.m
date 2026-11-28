function export_example_instance(lambda, n, trial, out_file)
% Exports the SP, MO and MO-ACS routes of one instance (same generation as
% MEJORA-1/3) for the illustrative figure of the paper.
% Run from the repository root:
%   addpath(genpath('MEJORA-3-mo-aco/MO_ACO'));
%   export_example_instance(8, 14, 81, 'scripts_paper/example_instance.mat')

cfg = config_mo_aco();
cfg.aco.slack_sweep = [];
seed_val = trial + 1000 * lambda + 100000 * n;
rng(seed_val, 'twister');
topo = get_topology_from_dataset(cfg, lambda, trial);
G = topo.Graph;
gateway = topo.Gateway;
sensors = select_sensors(G, gateway, n);
T = generate_periods_harmonic(n, cfg);

sp = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
[mo, ~, ~, ~, ~, pool] = run_minimal_overlap_routing(G, sp, sensors, gateway, ...
    lambda / cfg.N, cfg.k_max, cfg.mo_penalty_rule);
stream = RandStream('mt19937ar', 'Seed', seed_val);
cand = build_candidate_paths(G, sensors, gateway, sp, mo, pool, cfg.aco, stream);
moaco = run_mo_aco_routing(cand, gateway, cfg.aco, stream, full(adjacency(G)) > 0);

m = 8;
names = {'sp', 'mo', 'moaco'};
all_paths = {sp, mo, moaco};
out = struct('edges', G.Edges.EndNodes, 'gateway', gateway, 'sensors', sensors, 'periods', T(:)');
for k = 1:3
    flows = build_flow_set(all_paths{k}, cfg, T);
    [ok, det] = compute_schedulability_status(flows, gateway, m, cfg.H);
    out.([names{k} '_paths']) = all_paths{k}(:)';
    out.([names{k} '_omega']) = compute_total_overlaps(all_paths{k}, gateway);
    out.([names{k} '_sched']) = double(ok);
    out.([names{k} '_demand']) = det.total_demand;
    out.([names{k} '_conflict']) = det.conflict;
    out.([names{k} '_contention']) = det.contention;
    fprintf('%-6s Omega=%d  conflict=%.0f  contention=%.1f  total=%.1f  H=%d  sched=%d\n', ...
        names{k}, out.([names{k} '_omega']), det.conflict, det.contention, det.total_demand, cfg.H, ok);
end
out.lambda = lambda; out.n = n; out.trial = trial; out.H = cfg.H; out.m = m;
save(out_file, '-struct', 'out', '-v7');
end
