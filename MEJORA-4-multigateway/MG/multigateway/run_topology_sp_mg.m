function out = run_topology_sp_mg(cfg, trial, variants)
% One topology of the multigateway experiment under SP routing, for every gateway
% method x k x n, and for every demand-model variant (w, delta_mode) on the SAME
% routes (routing does not depend on w or Delta).
%
% Common random numbers (paired comparisons between methods):
%   topology  : stream seeded by trial (same graph for every method, k, n)
%   clusters  : stream seeded by (trial, k)  (shared by all centrality methods)
%   random gw : stream seeded by (trial, k)
%   sensors   : one random permutation per (trial, n); sensors = first n nodes of it
%               that are not gateways (so methods differ only where gateways differ)
%   periods   : stream seeded by (trial, n)
% Destination gateway per sensor: cfg.assign_mode (see assign_gateways).
%
% variants: struct array with fields w, delta_mode.
% out.sched [V x M x K x Nn], out.omega / out.hops / out.conflict / out.contention
% [M x K x Nn] (conflict/contention for variants(1)), out.gateways{m,k}.

M = numel(cfg.gw_methods);
K = numel(cfg.k_list);
Nn = numel(cfg.n_range);
V = numel(variants);
base = 4e6;

G = generate_mg_topology(cfg.N, cfg.density, cfg.topo_mode, ...
    RandStream('mt19937ar', 'Seed', base + trial));

out.sched = zeros(V, M, K, Nn);
out.omega = zeros(M, K, Nn);
out.hops = zeros(M, K, Nn);
out.conflict = zeros(M, K, Nn);
out.contention = zeros(M, K, Nn);
out.gateways = cell(M, K);
out.labels = cell(1, K);

% Per-n draws shared by every method and k.
perms = cell(1, Nn);
periods = cell(1, Nn);
for ni = 1:Nn
    n = cfg.n_range(ni);
    s = RandStream('mt19937ar', 'Seed', base + 1e5 + 1000 * trial + n);
    perms{ni} = randperm(s, cfg.N);
    sT = RandStream('mt19937ar', 'Seed', base + 2e5 + 1000 * trial + n);
    periods{ni} = cfg.period_values(randi(sT, numel(cfg.period_values), n, 1));
end

for ki = 1:K
    k = cfg.k_list(ki);
    labels = njw_spectral_clustering(G, k, ...
        RandStream('mt19937ar', 'Seed', base + 3e5 + 10 * trial + k), cfg.kmeans_restarts);
    out.labels{ki} = labels;
    for mi = 1:M
        method = cfg.gw_methods{mi};
        gws = designate_gateways(G, labels, method, k, ...
            RandStream('mt19937ar', 'Seed', base + 4e5 + 10 * trial + k));
        out.gateways{mi, ki} = gws;
        for ni = 1:Nn
            n = cfg.n_range(ni);
            order = perms{ni}(~ismember(perms{ni}, gws));
            sensors = order(1:n);
            if strcmp(cfg.assign_mode, 'nearest')
                paths = run_sp_multigateway(G, sensors, gws);
            else
                dest = assign_gateways(G, sensors, gws, labels, cfg.assign_mode, ...
                    RandStream('mt19937ar', 'Seed', base + 5e5 + 1000 * trial + n));
                paths = run_sp_to_destinations(G, sensors, dest);
            end
            out.omega(mi, ki, ni) = compute_total_overlaps(paths, gws);
            out.hops(mi, ki, ni) = compute_average_hops(paths, cfg.route_length_unit);
            for v = 1:V
                c = cfg;
                c.w = variants(v).w;
                c.delta_mode = variants(v).delta_mode;
                flows = build_flow_set(paths, c, periods{ni});
                [ok, det] = compute_schedulability_status(flows, gws, cfg.m_fixed, cfg.H);
                out.sched(v, mi, ki, ni) = ok;
                if v == 1
                    out.conflict(mi, ki, ni) = det.conflict;
                    out.contention(mi, ki, ni) = det.contention;
                end
            end
        end
    end
end
end
