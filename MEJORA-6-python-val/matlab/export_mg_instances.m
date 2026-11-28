function export_mg_instances(trial_ids, out_file)
% EXPORT_MG_INSTANCES  Generation data of MEJORA-4 (multi-gateway), for phase V5.
%
% Re-runs ONLY the generation steps of MEJORA-4 run_topology_routing_mg.m with
% its original functions and seeds (added to the path, read-only): topology,
% NJW clusters for k = 1, 3, 5, gateways per designation method, and per n the
% sensors, their destination gateway and their periods. No routing is done.
% Python regenerates the same data independently and compares it exactly.
%
% Usage (from MEJORA-6-python-val):
%   matlab -batch "addpath('matlab'); export_mg_instances(1:100, 'results/matlab_mg_instances.mat')"

base_dir = fullfile(fileparts(mfilename('fullpath')), '..', '..', 'MEJORA-4-multigateway', 'MG');
addpath(fullfile(base_dir, 'multigateway'), fullfile(base_dir, 'config'));
cfg = config_mg();
cfg.n_range = [2:2:30, 35:5:50];          % as main_mg_routing.m with EXTEND_N = true
methods = [{'random'}, cfg.route_gw_methods];
base = 4e6;
T = numel(trial_ids);
recs = cell(T, 1);
for q = 1:T
    trial = trial_ids(q);
    G = generate_mg_topology(cfg.N, cfg.density, cfg.topo_mode, ...
        RandStream('mt19937ar', 'Seed', base + trial));
    r = struct();
    r.trial = trial;
    r.edges = G.Edges.EndNodes;
    r.labels = zeros(cfg.N, numel(cfg.k_list));
    r.gateways = cell(numel(cfg.k_list), numel(methods));
    for ki = 1:numel(cfg.k_list)
        k = cfg.k_list(ki);
        labels = njw_spectral_clustering(G, k, ...
            RandStream('mt19937ar', 'Seed', base + 3e5 + 10 * trial + k), cfg.kmeans_restarts);
        r.labels(:, ki) = labels;
        for mi = 1:numel(methods)
            r.gateways{ki, mi} = designate_gateways(G, labels, methods{mi}, k, ...
                RandStream('mt19937ar', 'Seed', base + 4e5 + 10 * trial + k));
        end
    end
    % sensors / periods / destinations for the degree gateways (route_gw_methods{1})
    nn = numel(cfg.n_range);
    r.sensors = cell(numel(cfg.k_list), nn);
    r.dest = cell(numel(cfg.k_list), nn);
    r.periods = cell(1, nn);
    for ki = 1:numel(cfg.k_list)
        gws = r.gateways{ki, 2};   % 'degree'
        for ni = 1:nn
            n = cfg.n_range(ni);
            perm = randperm(RandStream('mt19937ar', 'Seed', base + 1e5 + 1000 * trial + n), cfg.N);
            sT = RandStream('mt19937ar', 'Seed', base + 2e5 + 1000 * trial + n);
            r.periods{ni} = cfg.period_values(randi(sT, numel(cfg.period_values), n, 1));
            order = perm(~ismember(perm, gws));
            sensors = order(1:n);
            r.sensors{ki, ni} = sensors;
            r.dest{ki, ni} = assign_gateways(G, sensors, gws, r.labels(:, ki), cfg.assign_mode, ...
                RandStream('mt19937ar', 'Seed', base + 5e5 + 1000 * trial + n))';
        end
    end
    recs{q} = r;
end
inst = [recs{:}];
meta.methods = methods;
meta.k_list = cfg.k_list;
meta.n_range = cfg.n_range;
meta.matlab_version = version;
meta.date = char(datetime('now'));
save(out_file, 'inst', 'meta', '-v7');
fprintf('exported %d topologies\n', T);
end
