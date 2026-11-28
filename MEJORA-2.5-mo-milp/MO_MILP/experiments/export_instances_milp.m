function inst = export_instances_milp(cfg, lambdas, n_list, trial_ids, m, with_moaco)
% Builds the instances for the exact (MILP) overlap analysis of MEJORA-2.5.
% Instances are drawn exactly as in MEJORA-1/3 (same seed, topology, sensors,
% periods), so SP and MO coincide with MEJORA-1 and MO-ACS with MEJORA-3.
% For each instance it stores what the Python MILP needs (graph, gateway,
% sensors, periods, hop caps) and the SP / MO / MO-ACS results computed here.
%
% with_moaco: true also runs MO-ACS (MEJORA-3), to compare it with the optimum.

if nargin < 6
    with_moaco = true;
end
combos = [];
for lambda = lambdas
    for n = n_list
        for t = trial_ids
            combos(end + 1, :) = [lambda, n, t]; %#ok<AGROW>
        end
    end
end
K = size(combos, 1);
cells = cell(K, 1);
parfor k = 1:K
    cells{k} = one_instance(cfg, combos(k, 1), combos(k, 2), combos(k, 3), m, with_moaco);
end
inst = [cells{:}];
end

function s = one_instance(cfg, lambda, n, t, m, with_moaco)
seed_val = t + 1000 * lambda + 100000 * n;
rng(seed_val, 'twister');
topo = get_topology_from_dataset(cfg, lambda, t);
G = topo.Graph;
gateway = topo.Gateway;
sensors = select_sensors(G, gateway, n);
T = generate_periods_harmonic(n, cfg);

sp = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
t0 = tic;
[mo, ~, ~, ~, ~, pool] = run_minimal_overlap_routing(G, sp, sensors, gateway, ...
    lambda / cfg.N, cfg.k_max, cfg.mo_penalty_rule);
t_mo = toc(t0);

s = struct();
s.lambda = lambda;
s.n = n;
s.trial = t;
s.edges = G.Edges.EndNodes;
s.gateway = gateway;
s.sensors = sensors(:)';
s.periods = T(:)';
s.sp_links = cellfun(@numel, sp(:)') - 1;
s.mo_links = cellfun(@numel, mo(:)') - 1;
% Hop cap of the "budget" MILP: SP + max_extra_hops, and never below the MO
% route (MO is not hop-capped), the same feasible set as MO-ACS.
s.hop_cap = max(s.sp_links + cfg.aco.max_extra_hops, s.mo_links);
s = add_metrics(s, 'sp', sp, cfg, T, gateway, m);
s = add_metrics(s, 'mo', mo, cfg, T, gateway, m);
s.sp_paths = sp(:)';   % kept to check that the Python test reproduces MATLAB
s.mo_paths = mo(:)';
s.time_mo = t_mo;

if with_moaco
    stream = RandStream('mt19937ar', 'Seed', seed_val);
    A = full(adjacency(G)) > 0;
    t0 = tic;
    cand = build_candidate_paths(G, sensors, gateway, sp, mo, pool, cfg.aco, stream);
    moaco = run_mo_aco_routing(cand, gateway, cfg.aco, stream, A);
    s.time_moaco = t_mo + toc(t0);
    s = add_metrics(s, 'moaco', moaco, cfg, T, gateway, m);
else
    s.time_moaco = nan;
    s = add_metrics(s, 'moaco', {}, cfg, T, gateway, m);
end
end

function s = add_metrics(s, tag, paths, cfg, T, gateway, m)
if isempty(paths)
    s.(['omega_' tag]) = nan;
    s.(['hops_' tag]) = nan;
    s.(['sched_' tag]) = nan;
    s.(['demand_' tag]) = nan;
    return;
end
flows = build_flow_set(paths, cfg, T);
[ok, det] = compute_schedulability_status(flows, gateway, m, cfg.H);
s.(['omega_' tag]) = compute_total_overlaps(paths, gateway);
s.(['hops_' tag]) = sum(cellfun(@numel, paths) - 1);   % total links
s.(['sched_' tag]) = double(ok);
s.(['demand_' tag]) = det.total_demand;
end
