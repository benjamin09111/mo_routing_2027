function out = run_topology_routing_mg(cfg, trial)
% Phase C: one topology, SP vs MO vs MO+ACO for every gateway method x k x n.
% Instances (topology, clusters, gateways, sensors, periods, destinations) are drawn
% exactly as in run_topology_sp_mg (Phase A), so the SP results coincide with the
% calibrated baseline. Each flow goes to the gateway of its cluster (cfg.assign_mode).
%
% out.<metric>  [R x M x K x Nn], R = 3 routings (1 SP, 2 MO, 3 MO+ACO):
%   sched (m = cfg.m_fixed), omega, hops, conflict, contention, time [s]
% out.aco_improved [M x K x Nn]

methods = cfg.route_gw_methods;
M = numel(methods);
K = numel(cfg.k_list);
Nn = numel(cfg.n_range);
R = 3;
base = 4e6;

G = generate_mg_topology(cfg.N, cfg.density, cfg.topo_mode, ...
    RandStream('mt19937ar', 'Seed', base + trial));
A = full(adjacency(G)) > 0;

z = zeros(R, M, K, Nn);
out = struct('sched', z, 'omega', z, 'hops', z, 'conflict', z, 'contention', z, 'time', z);
out.aco_improved = zeros(M, K, Nn);

for ki = 1:K
    k = cfg.k_list(ki);
    labels = njw_spectral_clustering(G, k, ...
        RandStream('mt19937ar', 'Seed', base + 3e5 + 10 * trial + k), cfg.kmeans_restarts);
    for mi = 1:M
        gws = designate_gateways(G, labels, methods{mi}, k, ...
            RandStream('mt19937ar', 'Seed', base + 4e5 + 10 * trial + k));
        for ni = 1:Nn
            n = cfg.n_range(ni);
            % same draws as Phase A (run_topology_sp_mg)
            perm = randperm(RandStream('mt19937ar', 'Seed', base + 1e5 + 1000 * trial + n), cfg.N);
            sT = RandStream('mt19937ar', 'Seed', base + 2e5 + 1000 * trial + n);
            T_common = cfg.period_values(randi(sT, numel(cfg.period_values), n, 1));
            order = perm(~ismember(perm, gws));
            sensors = order(1:n);
            dest = assign_gateways(G, sensors, gws, labels, cfg.assign_mode, ...
                RandStream('mt19937ar', 'Seed', base + 5e5 + 1000 * trial + n));

            t0 = tic;
            sp_paths = run_sp_to_destinations(G, sensors, dest);
            t_sp = toc(t0);

            t0 = tic;
            [mo_paths, ~, ~, ~, ~, pool] = run_minimal_overlap_routing(G, sp_paths, sensors, ...
                gws, cfg.psi_mg, cfg.k_max, cfg.mo_penalty_rule, dest);
            t_mo = toc(t0);

            t0 = tic;
            stream = RandStream('mt19937ar', 'Seed', base + 6e5 + 1000 * trial + 100 * k + n);
            cand = build_candidate_paths(G, sensors, gws, sp_paths, mo_paths, pool, cfg.aco, stream, dest);
            [aco_paths, info] = run_mo_aco_routing(cand, gws, cfg.aco, stream, A);
            t_aco = t_mo + toc(t0);

            all_paths = {sp_paths, mo_paths, aco_paths};
            times = [t_sp, t_mo, t_aco];
            for r = 1:R
                paths = all_paths{r};
                flows = build_flow_set(paths, cfg, T_common);
                [ok, det] = compute_schedulability_status(flows, gws, cfg.m_fixed, cfg.H);
                out.sched(r, mi, ki, ni) = ok;
                out.omega(r, mi, ki, ni) = compute_total_overlaps(paths, gws);
                out.hops(r, mi, ki, ni) = compute_average_hops(paths, cfg.route_length_unit);
                out.conflict(r, mi, ki, ni) = det.conflict;
                out.contention(r, mi, ki, ni) = det.contention;
                out.time(r, mi, ki, ni) = times(r);
            end
            out.aco_improved(mi, ki, ni) = info.improved;
            assert(out.omega(3, mi, ki, ni) <= out.omega(2, mi, ki, ni), 'MO+ACO worse than MO');
            assert(out.omega(2, mi, ki, ni) <= out.omega(1, mi, ki, ni), 'MO worse than SP');
            assert(all(cellfun(@(p, d) p(end) == d, aco_paths(:), num2cell(dest(:)))), 'wrong destination');
        end
    end
end
end
