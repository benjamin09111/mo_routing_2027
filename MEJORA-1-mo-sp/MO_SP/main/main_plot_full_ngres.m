%% main_plot_full_ngres.m
% Loads the simulated results from results_control.mat and plots
% the 6 canonical figures of the NG-RES 2021 replication:
%   1. Overlaps vs. n (for lambda in {4, 8, 12})
%   2. Route length (hops) vs. n
%   3. Conflict demand vs. n
%   4. Contention demand vs. n (for m in {4, 8, 12})
%   5. Schedulability ratio vs. n by density (lambda in {4, 8, 12}, m = 8)
%   6. Schedulability ratio vs. n by channels (m in {2, 8, 16}, lambda = 4)

clear; clc; close all;

this_file = mfilename('fullpath');
if isempty(this_file)
    base_dir = pwd;
else
    this_dir = fileparts(this_file);
    base_dir = fileparts(this_dir);
end

if exist(fullfile(base_dir, 'topology'), 'dir')
    project_root = base_dir;
elseif exist(fullfile(base_dir, 'mo_sp_pt1'), 'dir')
    project_root = fullfile(base_dir, 'mo_sp_pt1');
elseif exist(fullfile(pwd, 'mo_sp_pt1'), 'dir')
    project_root = fullfile(pwd, 'mo_sp_pt1');
else
    project_root = base_dir;
end
addpath(genpath(project_root));

% Find results_control.mat (project root or mo_sp_pt1/)
mat_path = fullfile(project_root, 'results_control.mat');
if ~exist(mat_path, 'file')
    alt_path = fullfile(project_root, 'mo_sp_pt1', 'results_control.mat');
    if exist(alt_path, 'file')
        mat_path = alt_path;
    else
        error('results_control.mat not found in %s. Run main_experiments_control.m first', mat_path);
    end
end

fprintf('Cargando resultados desde: %s\n', mat_path);
data = load(mat_path);

cfg = data.cfg;
results = data.results;
sched = data.sched;

fprintf('Plotting the 6 canonical figures of the paper...\n');

% 1. Overlaps
if isfield(results, 'mean_overlaps_sp') && ~isempty(results.mean_overlaps_sp)
    plot_overlaps_results(results, cfg);
end

% 2. Hops
if isfield(results, 'mean_hops_sp') && ~isempty(results.mean_hops_sp)
    plot_hops_results(results, cfg);
end

% 3. Conflict Demand
if isfield(results, 'mean_conflict_sp') && ~isempty(results.mean_conflict_sp)
    plot_conflict_demand_results(results, cfg);
end

% 4. Contention Demand
if isfield(results, 'mean_contention_sp') && ~isempty(results.mean_contention_sp)
    plot_contention_demand_results(results, cfg);
end

% 5. Schedulability ratio by density
if isfield(sched, 'ratio_density_sp') && ~isempty(sched.ratio_density_sp)
    plot_sched_ratio_density_results(sched, cfg);
end

% 6. Schedulability ratio by channels
if isfield(sched, 'ratio_channels_sp') && ~isempty(sched.ratio_channels_sp)
    plot_sched_ratio_channels_results(sched, cfg);
end

% Save figures automatically
figs_dir = fullfile(project_root, 'figures');
if ~exist(figs_dir, 'dir')
    mkdir(figs_dir);
end

fig_handles = findall(0, 'Type', 'figure');
fprintf('%d figures generated.\n', length(fig_handles));
for fi = 1:length(fig_handles)
    fh = fig_handles(fi);
    fig_name = sprintf('fig_ngres_replica_%d.png', fh.Number);
    saveas(fh, fullfile(figs_dir, fig_name));
end
fprintf('Figures saved to: %s\n', figs_dir);
fprintf('Done. All figures are on screen.\n');
