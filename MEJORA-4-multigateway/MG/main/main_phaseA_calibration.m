%% main_phaseA_calibration.m
% MEJORA-4-multigateway, Phase A: faithful replication of ESL 2023 Fig. 1(a) with SP.
% The paper leaves four modelling choices implicit; all combinations are run on the
% same topologies, and the one closest to the paper targets is chosen:
%   topo_mode   {'triu', 'or'}                  random matrix -> undirected graph
%   assign_mode {'nearest', 'cluster', 'random'} sensor -> destination gateway
%   w           {1, 2}                           slots per hop in C_i
%   delta_mode  {'precise', 'worst3', 'overlap1'}
% Target (ESL Sec. V-B): largest n with schedulability >= 99% = 11/17/21 (degree,
% k = 1/3/5) and 5/5/6 (random). Score = sum of |n99 - target| over the 6 values.
% Calibrates the BASELINE model only (SP); it does not tune MO or MO+ACO.
%
% Env overrides: MG_NUM_TOPOLOGIES (default 10), MG_TOPO_MODES, MG_ASSIGN_MODES.
% Output: results_phaseA_calibration.mat in MG/.

clear; clc;
this_file = mfilename('fullpath');
if isempty(this_file)
    project_root = pwd;
else
    project_root = fileparts(fileparts(this_file));
end
addpath(genpath(project_root));

cfg = config_mg();
NUM_TOPOLOGIES = env_or('MG_NUM_TOPOLOGIES', 10);
topo_modes = env_list('MG_TOPO_MODES', {'triu', 'or'});
assign_modes = env_list('MG_ASSIGN_MODES', {'nearest', 'cluster', 'random'});
[ww, dd] = ndgrid([1, 2], 1:3);
dmodes = {'precise', 'worst3', 'overlap1'};
variants = struct('w', num2cell(ww(:)'), 'delta_mode', dmodes(dd(:)'));
V = numel(variants);
M = numel(cfg.gw_methods); K = numel(cfg.k_list); Nn = numel(cfg.n_range);
im_deg = find(strcmp(cfg.gw_methods, 'degree'));
im_rnd = find(strcmp(cfg.gw_methods, 'random'));
targets = [cfg.target_n99.degree, cfg.target_n99.random];

[tt, aa] = ndgrid(1:numel(topo_modes), 1:numel(assign_modes));
R = numel(tt);
calib = struct('variants', variants, 'topo_modes', {topo_modes}, 'assign_modes', {assign_modes});
calib.routing = [tt(:), aa(:)];
calib.sched = zeros(R, V, M, K, Nn);
calib.omega = zeros(R, M, K, Nn);
calib.hops = zeros(R, M, K, Nn);
calib.n99 = zeros(R, V, 6);
calib.score = zeros(R, V);

if isempty(gcp('nocreate'))
    parpool;
end
t0 = tic;
fprintf('%-5s %-8s %-2s %-9s | n99 degree k=1,3,5 | n99 random k=1,3,5 | score  (paper: 11 17 21 | 5 5 6)\n', ...
    'topo', 'assign', 'w', 'Delta');
for r = 1:R
    c = cfg;
    c.topo_mode = topo_modes{tt(r)};
    c.assign_mode = assign_modes{aa(r)};
    outs = cell(1, NUM_TOPOLOGIES);
    parfor t = 1:NUM_TOPOLOGIES
        outs{t} = run_topology_sp_mg(c, t, variants);
    end
    for t = 1:NUM_TOPOLOGIES
        calib.sched(r, :, :, :, :) = calib.sched(r, :, :, :, :) + reshape(outs{t}.sched, [1, V, M, K, Nn]);
        calib.omega(r, :, :, :) = calib.omega(r, :, :, :) + reshape(outs{t}.omega, [1, M, K, Nn]);
        calib.hops(r, :, :, :) = calib.hops(r, :, :, :) + reshape(outs{t}.hops, [1, M, K, Nn]);
    end
    calib.sched(r, :, :, :, :) = calib.sched(r, :, :, :, :) / NUM_TOPOLOGIES;
    calib.omega(r, :, :, :) = calib.omega(r, :, :, :) / NUM_TOPOLOGIES;
    calib.hops(r, :, :, :) = calib.hops(r, :, :, :) / NUM_TOPOLOGIES;
    for v = 1:V
        n99 = zeros(1, 6);
        for ki = 1:K
            n99(ki) = n_at(squeeze(calib.sched(r, v, im_deg, ki, :)), cfg.n_range);
            n99(K + ki) = n_at(squeeze(calib.sched(r, v, im_rnd, ki, :)), cfg.n_range);
        end
        calib.n99(r, v, :) = n99;
        calib.score(r, v) = sum(abs(n99 - targets));
        fprintf('%-5s %-8s %-2d %-9s | %4d %4d %4d       | %4d %4d %4d       | %4d\n', ...
            c.topo_mode, c.assign_mode, variants(v).w, variants(v).delta_mode, n99, calib.score(r, v));
    end
end
[best, idx] = min(calib.score(:));
[r_b, v_b] = ind2sub(size(calib.score), idx);
fprintf('\nBest: topo=%s assign=%s w=%d Delta=%s (score %d)\n', topo_modes{tt(r_b)}, ...
    assign_modes{aa(r_b)}, variants(v_b).w, variants(v_b).delta_mode, best);
calib.cfg = cfg;
calib.num_topologies = NUM_TOPOLOGIES;
calib.matlab_version = version;
calib.date = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
calib.elapsed_s = toc(t0);
save(fullfile(project_root, 'results_phaseA_calibration.mat'), 'calib', '-v7');
fprintf('Saved results_phaseA_calibration.mat (%.1f min)\n', calib.elapsed_s / 60);

function n99 = n_at(ratio, n_range)
% Largest n such that the schedulability ratio is >= 0.99 for every n' <= n.
ok = ratio(:)' >= 0.99;
first_bad = find(~ok, 1, 'first');
if isempty(first_bad)
    n99 = n_range(end);
elseif first_bad == 1
    n99 = 0;
else
    n99 = n_range(first_bad - 1);
end
end

function v = env_or(name, default)
s = getenv(name);
if isempty(s)
    v = default;
else
    v = str2double(s);
end
end

function v = env_list(name, default)
s = getenv(name);
if isempty(s)
    v = default;
else
    v = strsplit(s, ',');
end
end
