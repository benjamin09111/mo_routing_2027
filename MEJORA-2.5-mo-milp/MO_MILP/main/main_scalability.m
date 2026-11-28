%% main_scalability.m
% MEJORA-2.5-mo-milp: how do the exact MILP and MO-ACS scale with the network size?
% lambda = 8 (mean degree kept constant), N in {66, 132, 200}, 5 topologies per case.
% MODE = 'test' (1 topology, small cases) or 'final'.
% Then (from MEJORA-2.5-mo-milp):
%   python MO_MILP/milp/solve_milp.py MO_MILP/instances_scal_final.mat 120 budget

clear; clc;
this_file = mfilename('fullpath');
if isempty(this_file)
    project_root = pwd;
else
    project_root = fileparts(fileparts(this_file));
end
addpath(genpath(project_root));

MODE = 'final';
if ~isempty(getenv('SCAL_MODE'))
    MODE = getenv('SCAL_MODE');
end
cfg = config_mo_aco();
cfg.aco.slack_sweep = [];
lambda = 8;
m = 8;
switch MODE
    case 'test'
        N_list = [66, 132];
        n_by_N = {22, 22};
        trials = 1;
    case 'final'
        N_list = [66, 132, 200];
        n_by_N = {[22, 40], [22, 40, 60], [22, 40, 60]};
        trials = 1:5;
end
if isempty(gcp('nocreate'))
    parpool;
end
t0 = tic;
inst = export_scalability(cfg, N_list, n_by_N, trials, lambda, m);
meta.mode = MODE;
meta.m = m;
meta.w = cfg.w;
meta.H = cfg.H;
meta.delay_per_overlap = cfg.conflict_delay_per_overlap;
meta.max_extra_hops = cfg.aco.max_extra_hops;
meta.matlab_version = version;
meta.date = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
meta.elapsed_s = toc(t0);
out = fullfile(project_root, sprintf('instances_scal_%s.mat', MODE));
save(out, 'inst', 'meta', '-v7');
fprintf('Saved %s: %d instances (%.1f min)\n', out, numel(inst), meta.elapsed_s / 60);
for k = 1:numel(inst)
    fprintf('N=%3d n=%2d t=%d | Omega SP=%3d MO=%3d ACS=%3d | time MO=%.1fs ACS=%.1fs\n', inst(k).N, ...
        inst(k).n, inst(k).trial, inst(k).omega_sp, inst(k).omega_mo, inst(k).omega_moaco, ...
        inst(k).time_mo, inst(k).time_moaco);
end
