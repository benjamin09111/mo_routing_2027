function export_instances_moaco(cfg, lambdas, n_list, trial_ids, out_file)
% Export instances (graph, gateway, sensors, SP lengths) together with the MO
% and MO+ACO overlaps, so that the exact optimum can be computed with a MILP
% (plots/milp_optimal_overlaps.py) and the optimality gap reported.
% Instances are drawn exactly as in run_single_trial_moaco (same seeds).

inst = struct('lambda', {}, 'n', {}, 'trial', {}, 'edges', {}, 'gateway', {}, ...
    'sensors', {}, 'sp_links', {}, 'hop_cap', {}, 'omega_sp', {}, 'omega_mo', {}, ...
    'omega_moaco', {}, 'hops_mo', {}, 'hops_moaco', {});
k = 0;
for lambda = lambdas
    for n = n_list
        for t = trial_ids
            seed_val = t + 1000 * lambda + 100000 * n;
            rng(seed_val, 'twister');
            topo = get_topology_from_dataset(cfg, lambda, t);
            G = topo.Graph; gateway = topo.Gateway;
            sensors = select_sensors(G, gateway, n);
            T_common = generate_periods_harmonic(n, cfg); %#ok<NASGU> keep the draw order
            A = full(adjacency(G)) > 0;
            stream = RandStream('mt19937ar', 'Seed', seed_val);
            sp_paths = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
            [mo_paths, ~, ~, ~, ~, pool] = run_minimal_overlap_routing(G, sp_paths, sensors, ...
                gateway, lambda / cfg.N, cfg.k_max, cfg.mo_penalty_rule);
            cand = build_candidate_paths(G, sensors, gateway, sp_paths, mo_paths, pool, cfg.aco, stream);
            moaco_paths = run_mo_aco_routing(cand, gateway, cfg.aco, stream, A);

            k = k + 1;
            inst(k).lambda = lambda;
            inst(k).n = n;
            inst(k).trial = t;
            inst(k).edges = G.Edges.EndNodes;
            inst(k).gateway = gateway;
            inst(k).sensors = sensors(:)';
            inst(k).sp_links = cellfun(@numel, sp_paths(:)') - 1;
            % Same feasible set as MO+ACO: routes within the hop budget, plus the
            % MO route even if longer (MO is not hop-capped).
            inst(k).hop_cap = max(inst(k).sp_links + cfg.aco.max_extra_hops, ...
                cellfun(@numel, mo_paths(:)') - 1);
            inst(k).omega_sp = compute_total_overlaps(sp_paths, gateway);
            inst(k).omega_mo = compute_total_overlaps(mo_paths, gateway);
            inst(k).omega_moaco = compute_total_overlaps(moaco_paths, gateway);
            inst(k).hops_mo = sum(cellfun(@numel, mo_paths) - 1);
            inst(k).hops_moaco = sum(cellfun(@numel, moaco_paths) - 1);
        end
    end
end
max_extra_hops = cfg.aco.max_extra_hops; %#ok<NASGU>
save(out_file, 'inst', 'max_extra_hops', '-v7');
fprintf('Exported %d instances to %s\n', k, out_file);
end
