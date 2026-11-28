%% main_mg_routing.m
% MEJORA-4-multigateway, Phase C: SP vs MO vs MO+ACO with multiple gateways.
% Calibrated baseline of Phase A (triu, flow -> gateway of its cluster, w = 1,
% Delta precise, m = 16). Gateways: degree, betweenness, closeness, eigenvector;
% k = 1, 3, 5; n = 2:2:30. MO (psi = 0.1) and MO+ACO keep the MEJORA-2/3 parameters,
% nothing is tuned on these topologies, so the final run uses all 100.
%
% MODE = 'pilot' (topologies 1-10) or 'final' (1-100).
% Output: results_mg_routing_<mode>.mat in MG/. Figures, from MEJORA-4-multigateway:
%   python MG/plots/plot_phaseC.py MG/results_mg_routing_final.mat IMAGENES-GRAFICOS

clear; clc;
this_file = mfilename('fullpath');
if isempty(this_file)
    project_root = pwd;
else
    project_root = fileparts(fileparts(this_file));
end
addpath(genpath(project_root));

MODE = 'final';
if ~isempty(getenv('MG_MODE'))
    MODE = getenv('MG_MODE');
end
cfg = config_mg();
cfg.n_range = cfg.n_range_routing;
% EXTEND_N: with k = 3 and 5, MO and MO+ACO are still 100% schedulable at n = 30
% (pilot), so the curves saturate; extending n shows where they finally degrade.
% Runtime estimate (100 topologies, 4 workers) [INFERENCE, extrapolated from the pilot]:
%   false -> n = 2:2:30            ~1.7 h
%   true  -> n = 2:2:30, 35:5:50   ~5.5 h (recommended: leave it running overnight)
EXTEND_N = true;
if ~isempty(getenv('MG_EXTEND_N'))
    EXTEND_N = strcmp(getenv('MG_EXTEND_N'), '1');
end
if EXTEND_N
    cfg.n_range = [2:2:30, 35:5:50];
end
switch MODE
    case 'pilot'
        trial_ids = 1:10;
    case 'final'
        trial_ids = 1:100;
    otherwise
        error('Unknown MODE: %s', MODE);
end

fprintf('MEJORA-4 Phase C | MODE=%s | topologies %d-%d | psi=%.3f | k=%s | n=%d..%d\n', MODE, ...
    trial_ids(1), trial_ids(end), cfg.psi_mg, mat2str(cfg.k_list), cfg.n_range(1), cfg.n_range(end));
if isempty(gcp('nocreate'))
    parpool;
end
t0 = tic;
T = numel(trial_ids);
outs = cell(1, T);
parfor t = 1:T
    outs{t} = run_topology_routing_mg(cfg, trial_ids(t));
end

fields = {'sched', 'omega', 'hops', 'conflict', 'contention', 'time'};
raw = struct('trial_ids', trial_ids);
for f = fields
    arr = zeros([size(outs{1}.(f{1})), T]);
    for t = 1:T
        arr(:, :, :, :, t) = outs{t}.(f{1});
    end
    raw.(f{1}) = arr;                                     % [R x M x K x Nn x T]
end
arr = zeros([size(outs{1}.aco_improved), T]);
for t = 1:T
    arr(:, :, :, t) = outs{t}.aco_improved;
end
raw.aco_improved = arr;

meta.mode = MODE;
meta.routings = {'SP', 'MO', 'MO+ACO'};
meta.matlab_version = version;
meta.date = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
meta.elapsed_s = toc(t0);
out_file = fullfile(project_root, sprintf('results_mg_routing_%s.mat', MODE));
save(out_file, 'cfg', 'raw', 'meta', '-v7');
fprintf('Saved %s (%.1f min)\n', out_file, meta.elapsed_s / 60);

% Summary: degree centrality, schedulability SP / MO / MO+ACO and overlaps
im = find(strcmp(cfg.route_gw_methods, 'degree'));
for ki = 1:numel(cfg.k_list)
    fprintf('\nk = %d (degree)\n  n  | sched SP  MO  ACO | Omega SP   MO   ACO\n', cfg.k_list(ki));
    for ni = 1:numel(cfg.n_range)
        s = squeeze(mean(raw.sched(:, im, ki, ni, :), 5));
        o = squeeze(mean(raw.omega(:, im, ki, ni, :), 5));
        fprintf('  %2d | %5.2f %5.2f %5.2f | %6.2f %6.2f %6.2f\n', cfg.n_range(ni), s, o);
    end
end
