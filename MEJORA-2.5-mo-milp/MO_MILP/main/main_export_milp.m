%% main_export_milp.m
% MEJORA-2.5-mo-milp, step 1 (MATLAB): build the instances for the exact
% minimum-overlap analysis and solve them with SP, MO and MO-ACS.
% Step 2 (Python) solves the MILP and draws the figures; see README.md.
%
% MODE = 'test'  : 2 topologies, n = 10, 22 (smoke test, ~1 min)
% MODE = 'final' : topologies 1-100, n = {6, 10, 14, 18, 22}
% Output: instances_milp_<mode>.mat in MO_MILP/.

clear; clc;
clear get_topology_from_dataset;
this_file = mfilename('fullpath');
if isempty(this_file)
    project_root = pwd;
else
    project_root = fileparts(fileparts(this_file));
end
addpath(genpath(project_root));

MODE = 'final';
if ~isempty(getenv('MILP_MODE'))
    MODE = getenv('MILP_MODE');
end

cfg = config_mo_aco();          % MEJORA-1 model + MEJORA-3 MO-ACS parameters
cfg.aco.slack_sweep = [];
lambdas = [4, 8, 12];
m = 8;                          % channels for the schedulability test
switch MODE
    case 'test'
        trial_ids = 1:2;
        n_list = [10, 22];
    case 'final'
        trial_ids = 1:100;
        n_list = [6, 10, 14, 18, 22];
    otherwise
        error('Unknown MODE: %s', MODE);
end

fprintf('MEJORA-2.5 export | MODE=%s | %d topologies | n=%s | lambda=%s\n', MODE, ...
    numel(trial_ids), mat2str(n_list), mat2str(lambdas));
if isempty(gcp('nocreate'))
    parpool;
end
t0 = tic;
inst = export_instances_milp(cfg, lambdas, n_list, trial_ids, m, true);
meta.mode = MODE;
meta.m = m;
meta.w = cfg.w;
meta.H = cfg.H;
meta.delay_per_overlap = cfg.conflict_delay_per_overlap;
meta.max_extra_hops = cfg.aco.max_extra_hops;
meta.calibration_trials = 1:10;   % MO-ACS was tuned on these (MEJORA-3)
meta.matlab_version = version;
meta.date = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
meta.elapsed_s = toc(t0);
out = fullfile(project_root, sprintf('instances_milp_%s.mat', MODE));
save(out, 'inst', 'meta', '-v7');
fprintf('Saved %s: %d instances (%.1f min)\n', out, numel(inst), meta.elapsed_s / 60);
fprintf('Next (from MEJORA-2.5-mo-milp): python MO_MILP/milp/solve_milp.py MO_MILP/instances_milp_%s.mat\n', MODE);
