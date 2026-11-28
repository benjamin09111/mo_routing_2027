%% main_ksp.m
% MEJORA-7-ksp: SP vs MO vs MO-ACS vs K-SP on the instances of MEJORA-1/3.
%
% MODE = 'smoke':       topologies 1-2, quick check of the pipeline.
% MODE = 'calibration': topologies 1-10 (the MO-ACS tuning set); grid of K-SP
%                       variants (K, greedy order, local search on/off).
% MODE = 'final':       topologies 11-100 (held out), the chosen K-SP (cfg.ksp).
%
% Output: results_ksp_<mode>.mat in MO_KSP/.
% Run from MO_KSP (or: matlab -batch "run('main/main_ksp.m')" with KSP_MODE set).

clear; clc; close all;
clear get_topology_from_dataset;

this_file = mfilename('fullpath');
if isempty(this_file)
    project_root = pwd;
else
    project_root = fileparts(fileparts(this_file));
end
addpath(genpath(project_root));

MODE = 'final';
if ~isempty(getenv('KSP_MODE'))
    MODE = getenv('KSP_MODE');
end

cfg = config_ksp();
cfg.num_tests = 100;
cfg.use_topology_dataset = true;
cfg.m_fixed = 8;
cfg.m_contention_values = [4, 8, 12];
cfg.m_sched_values = [2, 8, 16];
cfg.lambda_fixed_for_contention = 4;
cfg.lambda_fixed_sched = 4;
cfg.aco.slack_sweep = [];

main_variant = struct('tag', 'ksp', 'K', cfg.ksp.K, 'order', cfg.ksp.order, ...
    'ls_max_passes', cfg.ksp.ls_max_passes, 'max_extra_hops', cfg.ksp.max_extra_hops);

switch MODE
    case 'smoke'
        trial_ids = 1:2;
        cfg.n_range = [6, 14, 22];
        variants = main_variant;
    case 'calibration'
        trial_ids = 1:10;
        variants = main_variant([]);
        for K = [2, 4, 8, 16, 32]
            for order = {'index', 'longest_first'}
                for ls = [0, 10]
                    o = order{1};
                    ls_name = 'greedy';
                    if ls > 0
                        ls_name = 'ls';
                    end
                    tag = sprintf('k%d_%s_%s', K, strrep(o, 'longest_first', 'long'), ls_name);
                    variants(end + 1) = struct('tag', tag, 'K', K, 'order', o, ...
                        'ls_max_passes', ls, 'max_extra_hops', cfg.ksp.max_extra_hops); %#ok<SAGROW>
                end
            end
        end
    case 'calibration2'
        % Second calibration round (topologies 1-10): Omega kept improving up to
        % K = 32 in round 1, so larger K, local search on, both orders.
        trial_ids = 1:10;
        variants = main_variant([]);
        for K = [32, 64, 128, 256]
            for order = {'index', 'longest_first'}
                o = order{1};
                tag = sprintf('k%d_%s_ls', K, strrep(o, 'longest_first', 'long'));
                variants(end + 1) = struct('tag', tag, 'K', K, 'order', o, ...
                    'ls_max_passes', 10, 'max_extra_hops', cfg.ksp.max_extra_hops); %#ok<SAGROW>
            end
        end
    case 'final'
        trial_ids = 11:100;
        variants = main_variant;
    otherwise
        error('Unknown MODE: %s', MODE);
end

fprintf('MEJORA-7-ksp | MODE = %s | topologies %d-%d | %d K-SP variant(s)\n', MODE, ...
    trial_ids(1), trial_ids(end), numel(variants));
for v = variants
    fprintf('  %-22s K=%-3d order=%-14s ls_passes=%d hop budget=+%d\n', v.tag, v.K, v.order, ...
        v.ls_max_passes, v.max_extra_hops);
end

if isempty(gcp('nocreate'))
    parpool;
end

t_total = tic;
[results, sched, raw] = run_experiment_suite_ksp(cfg, trial_ids, variants);
meta.mode = MODE;
meta.matlab_version = version;
meta.date = char(datetime('now', 'Format', 'yyyy-MM-dd HH:mm'));
meta.elapsed_s = toc(t_total);

out_file = fullfile(project_root, sprintf('results_ksp_%s.mat', MODE));
save(out_file, 'cfg', 'results', 'sched', 'raw', 'meta', '-v7');
fprintf('\nSaved: %s  (%.1f min)\n', out_file, meta.elapsed_s / 60);
