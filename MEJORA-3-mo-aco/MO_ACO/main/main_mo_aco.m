%% main_mo_aco.m
% MEJORA-3-mo-aco: SP vs MO (corrected, MEJORA-1) vs MO+ACO (Ant Colony System).
%
% MODE = 'pilot': topologies 1-10, used to calibrate MO+ACO; also runs the
%                 overlap/hops trade-off sweep over the hop budget.
% MODE = 'final': topologies 11-100 (held out from the calibration), the
%                 reported comparison. Same 6 figures as MEJORA-1.
%
% Output: results_moaco_<mode>.mat in MO_ACO/. Figures, from MEJORA-3-mo-aco:
%   python MO_ACO/plots/plot_moaco_6plots.py MO_ACO/results_moaco_final.mat IMAGENES-GRAFICOS
%   python MO_ACO/plots/plot_moaco_tradeoff.py MO_ACO/results_moaco_pilot.mat IMAGENES-GRAFICOS

clear; clc; close all;
clear get_topology_from_dataset;

this_file = mfilename('fullpath');
if isempty(this_file)
    project_root = pwd;
else
    project_root = fileparts(fileparts(this_file));
end
addpath(genpath(project_root));

%% ==============================
%  CONFIGURATION
%% ==============================
MODE = 'final';               % 'pilot' or 'final'
if ~isempty(getenv('MOACO_MODE'))
    MODE = getenv('MOACO_MODE');  % optional override from the shell
end

cfg = config_mo_aco();        % network/flow model of MEJORA-1 + ACO parameters
cfg.num_tests = 100;          % dataset size (100 topologies per lambda)
cfg.use_topology_dataset = true;
cfg.m_fixed = 8;
cfg.m_contention_values = [4, 8, 12];
cfg.m_sched_values = [2, 8, 16];
cfg.lambda_fixed_for_contention = 4;
cfg.lambda_fixed_sched = 4;

switch MODE
    case 'pilot'
        trial_ids = 1:10;
        cfg.aco.slack_sweep = [0, 1, 2, 3, 4, Inf];
    case 'final'
        trial_ids = 11:100;
        cfg.aco.slack_sweep = [];
    otherwise
        error('Unknown MODE: %s', MODE);
end

%% ==============================
%  RUN
%% ==============================
fprintf('MEJORA-3-mo-aco | MODE = %s | topologies %d-%d\n', MODE, trial_ids(1), trial_ids(end));
fprintf('  MO: rule=%s psi=lambda/N k_max=%d | ACO: ants=%d iter=%d q0=%.2f beta=%g rho=%.2f xi=%.2f LS=%s | hop budget=+%g\n', ...
    cfg.mo_penalty_rule, cfg.k_max, cfg.aco.num_ants, cfg.aco.max_iter, cfg.aco.q0, ...
    cfg.aco.beta, cfg.aco.rho, cfg.aco.xi, cfg.aco.local_search, cfg.aco.max_extra_hops);

if isempty(gcp('nocreate'))
    parpool;
end

t_total = tic;
[results, sched, raw] = run_experiment_suite_moaco(cfg, trial_ids);
meta.mode = MODE;
meta.matlab_version = version;
meta.date = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
meta.elapsed_s = toc(t_total);

out_file = fullfile(project_root, sprintf('results_moaco_%s.mat', MODE));
save(out_file, 'cfg', 'results', 'sched', 'raw', 'meta', '-v7');
fprintf('\nSaved: %s  (%.1f min)\n', out_file, meta.elapsed_s / 60);

%% ==============================
%  SUMMARY (paired MO+ACO - MO, all lambda, n)
%% ==============================
d_omega = raw.omega_moaco - raw.omega_mo;
d_hops = raw.hops_moaco - raw.hops_mo;
im8 = find(raw.m_list == cfg.m_fixed);
d_sched = raw.sched_moaco(:, :, :, im8) - raw.sched_mo(:, :, :, im8);
fprintf('\nOverall: Omega %+.2f (%.1f%% of MO) | hops %+.3f | sched(m=8) %+.3f | ACO improves MO in %.0f%% of instances\n', ...
    mean(d_omega(:)), 100 * sum(d_omega(:)) / max(sum(raw.omega_mo(:)), eps), mean(d_hops(:)), ...
    mean(d_sched(:)), 100 * mean(raw.aco_improved(:)));
