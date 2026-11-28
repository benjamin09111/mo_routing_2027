function export_moacs_routes(idx_list, out_file)
% EXPORT_MOACS_ROUTES  MO-ACS routes of stored instances, for phase V4.
%
% MEJORA-2.5 stored only the metrics of MO-ACS. This script re-runs MO-ACS with
% the ORIGINAL MEJORA-2.5 functions (added to the path, read-only) and the same
% seed as export_instances_milp.m, and saves the routes so that the Python
% port can be compared route by route. It also checks that Omega and hops
% equal the stored values (proof that the re-run is the same computation).
%
% Usage (from MEJORA-6-python-val):
%   matlab -batch "addpath('matlab'); export_moacs_routes(1:37:1500, 'results/matlab_moacs_routes.mat')"

base = fullfile(fileparts(mfilename('fullpath')), '..', '..', 'MEJORA-2.5-mo-milp', 'MO_MILP');
addpath(fullfile(base, 'routing'), fullfile(base, 'metrics'), fullfile(base, 'config'), fullfile(base, 'flows'));
cfg = config_mo_aco();
S = load(fullfile(base, 'instances_milp_final.mat'), 'inst');
out = cell(numel(idx_list), 1);
for q = 1:numel(idx_list)
    I = S.inst(idx_list(q));
    G = graph(double(I.edges(:, 1)), double(I.edges(:, 2)), [], 66);
    gateway = double(I.gateway);
    sensors = double(I.sensors);
    lambda = double(I.lambda);
    n = double(I.n);
    t = double(I.trial);
    seed_val = t + 1000 * lambda + 100000 * n;
    sp = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
    [mo, ~, ~, ~, ~, pool] = run_minimal_overlap_routing(G, sp, sensors, gateway, ...
        lambda / cfg.N, cfg.k_max, cfg.mo_penalty_rule);
    stream = RandStream('mt19937ar', 'Seed', seed_val);
    A = full(adjacency(G)) > 0;
    cand = build_candidate_paths(G, sensors, gateway, sp, mo, pool, cfg.aco, stream);
    [moaco, info] = run_mo_aco_routing(cand, gateway, cfg.aco, stream, A);
    r = struct();
    r.idx = idx_list(q);
    r.paths = moaco(:)';
    r.omega = info.omega;
    r.hops = info.hops;
    r.iters_run = info.iters_run;
    r.num_candidates = info.num_candidates(:)';
    r.num_candidates_final = info.num_candidates_final(:)';
    r.same_as_stored = (info.omega == I.omega_moaco) && (info.hops == I.hops_moaco);
    out{q} = r;
end
routes = [out{:}];
meta.matlab_version = version;
meta.date = char(datetime('now'));
fprintf('exported %d instances; same metrics as stored: %d/%d\n', numel(routes), ...
    sum([routes.same_as_stored]), numel(routes));
save(out_file, 'routes', 'meta', '-v7');
end
