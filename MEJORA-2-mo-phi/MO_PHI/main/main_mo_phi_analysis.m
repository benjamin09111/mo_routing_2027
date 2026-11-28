%% main_mo_phi_analysis.m
% MEJORA-2-mo-phi: sensitivity of MO to the penalty factor psi, on the
% corrected MO of MEJORA-1-mo-sp (node_incident rule, Dijkstra SP, Delta = 3*delta).
%
% Question (paper NG-RES 2021, footnote 2: psi "can be optimized to provide
% better (e.g., faster) solutions"): how does psi change the QUALITY (Omega,
% hops, schedulability) and the SPEED (iterations to converge) of MO?
%
% Output: results_psi_analysis.mat in MO_PHI/. Figures: run
%   python MO_PHI/plots/plot_psi_analysis.py MO_PHI/results_psi_analysis.mat IMAGENES-GRAFICOS
% from the MEJORA-2-mo-phi folder.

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
QUICK_TEST = false;          % true: 5 topologies, to check that everything runs

num_tests = 100;             % keep 100 (the dataset has 100 topologies per lambda)
lambdas = [4, 8, 12];
n_list = [10, 14, 18, 22];   % n values where schedulability is informative
m = 8;                       % channels for the schedulability test (paper base case)

psi_star_old = 0.02605;      % psi* found in 2-mo-phi with the legacy MO
psi_grid = sort(unique([0.001, 0.003, 0.01, psi_star_old, lambdas / 66, ...
                        0.1, 0.3, 1, 3, 10]));

cfg = config_ngres();        % corrected model (see MEJORA-1-mo-sp/README.md)
cfg.num_tests = num_tests;
cfg.use_topology_dataset = true;

if QUICK_TEST
    cfg_run = cfg;
    cfg_run.num_tests = 5;
else
    cfg_run = cfg;
end

%% ==============================
%  RUN
%% ==============================
fprintf('MEJORA-2-mo-phi | psi sensitivity of MO\n');
fprintf('  rule=%s  sp=%s  Delta/overlap=%d  k_max=%d  m=%d  trials=%d\n', ...
    cfg.mo_penalty_rule, cfg.sp_method, cfg.conflict_delay_per_overlap, ...
    cfg.k_max, m, cfg_run.num_tests);
fprintf('  psi grid: %s\n\n', mat2str(psi_grid, 4));

if isempty(gcp('nocreate'))
    parpool;
end

t_total = tic;
res = run_psi_sensitivity(cfg_run, psi_grid, lambdas, n_list, m);
res.psi_star_old = psi_star_old;
res.cfg = cfg_run;
res.matlab_version = version;
res.date = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
res.elapsed_s = toc(t_total);

if QUICK_TEST
    out_file = fullfile(project_root, 'results_psi_analysis_QUICKTEST.mat');
else
    out_file = fullfile(project_root, 'results_psi_analysis.mat');
end
save(out_file, 'res', '-v7');
fprintf('\nSaved: %s  (%.1f min)\n', out_file, res.elapsed_s / 60);

%% ==============================
%  SUMMARY: psi_auto (paper) vs psi* (old 2-mo-phi) vs fastest psi
%% ==============================
% Omega = mean overlaps; k = mean iterations to reach the best-known Omega of
% each instance (censored at k_max); reach = % of instances where it is reached;
% sch = schedulability ratio (m channels). "Fastest" = smallest mean k.
fprintf('\n%-6s %-3s | %-27s | %-27s | %-38s\n', 'lambda', 'n', ...
    'psi_auto: Omega  k  reach', 'psi*: Omega  k  reach', 'fastest psi: Omega  k  reach');
for li = 1:numel(lambdas)
    [~, i_auto] = min(abs(psi_grid - lambdas(li) / 66));
    [~, i_star] = min(abs(psi_grid - psi_star_old));
    for ni = 1:numel(n_list)
        om = squeeze(mean(res.omega(li, ni, :, :), 3))';
        kt = squeeze(mean(res.k_target(li, ni, :, :), 3))';
        rc = 100 * squeeze(mean(res.reached(li, ni, :, :), 3))';
        [~, i_fast] = min(kt);
        fprintf('%-6d %-3d | %6.2f %5.1f %4.0f%%        | %6.2f %5.1f %4.0f%%        | psi=%-7.4g %6.2f %5.1f %4.0f%%\n', ...
            lambdas(li), n_list(ni), om(i_auto), kt(i_auto), rc(i_auto), ...
            om(i_star), kt(i_star), rc(i_star), psi_grid(i_fast), ...
            om(i_fast), kt(i_fast), rc(i_fast));
    end
end
fprintf('\nNext: python MO_PHI/plots/plot_psi_analysis.py MO_PHI/results_psi_analysis.mat IMAGENES-GRAFICOS\n');
