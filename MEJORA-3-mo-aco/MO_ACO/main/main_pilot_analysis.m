%% main_pilot_analysis.m
% MEJORA-3-mo-aco, calibration topologies (1-10) only:
%   1) ablation: contribution of local search, best response and ants;
%   2) export of the instances for the exact MILP optimum
%      (python MO_ACO/plots/milp_optimal_overlaps.py MO_ACO/instances_pilot.mat).

clear; clc;
clear get_topology_from_dataset;
this_file = mfilename('fullpath');
if isempty(this_file)
    project_root = pwd;
else
    project_root = fileparts(fileparts(this_file));
end
addpath(genpath(project_root));

cfg = config_mo_aco();
trial_ids = 1:10;
lambdas = [4, 8, 12];
n_list = [10, 14, 18, 22];

if isempty(gcp('nocreate'))
    parpool;
end

t0 = tic;
abl = run_ablation_moaco(cfg, trial_ids, lambdas, n_list);
abl.cfg = cfg;
abl.matlab_version = version;
abl.date = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
save(fullfile(project_root, 'results_ablation_pilot.mat'), 'abl', '-v7');

export_instances_moaco(cfg, lambdas, n_list, trial_ids, fullfile(project_root, 'instances_pilot.mat'));
fprintf('Done in %.1f min\n', toc(t0) / 60);
