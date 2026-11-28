function [results, sched, raw] = run_experiment_suite_moaco(cfg, trial_ids)
% SP vs MO vs MO+ACO on every (lambda, n, trial). Each instance is routed once
% and all metrics are taken from that routing (all m values at once).
%
% Outputs:
%   raw     - per-instance arrays [L x Nn x T] (and [.. x M] for m-dependent
%             metrics), for paired statistics.
%   results - means in the MEJORA-1 layout (mean_<metric>_<sp|mo|moaco>):
%             overlaps, hops, conflict per lambda (m = cfg.m_fixed);
%             contention per m in cfg.m_contention_values at
%             lambda = cfg.lambda_fixed_for_contention.
%   sched   - schedulability ratios in the MEJORA-1 layout:
%             ratio_density_* (lambda x n, m = cfg.m_fixed) and
%             ratio_channels_* (m in cfg.m_sched_values x n, lambda = cfg.lambda_fixed_sched).

lambdas = cfg.lambdas;
n_range = cfg.n_range;
L = numel(lambdas);
Nn = numel(n_range);
T = numel(trial_ids);
m_list = unique([cfg.m_contention_values, cfg.m_sched_values, cfg.m_fixed]);
M = numel(m_list);
S = numel(cfg.aco.slack_sweep);
methods = {'sp', 'mo', 'moaco'};

raw = struct();
raw.trial_ids = trial_ids;
raw.m_list = m_list;
raw.slack_sweep = cfg.aco.slack_sweep;
for k = 1:numel(methods)
    t = methods{k};
    raw.(['omega_' t]) = zeros(L, Nn, T);
    raw.(['hops_' t]) = zeros(L, Nn, T);
    raw.(['conflict_' t]) = zeros(L, Nn, T);
    raw.(['time_' t]) = zeros(L, Nn, T);
    raw.(['contention_' t]) = zeros(L, Nn, T, M);
    raw.(['sched_' t]) = zeros(L, Nn, T, M);
end
raw.aco_improved = zeros(L, Nn, T);
raw.aco_iter_found = zeros(L, Nn, T);
raw.aco_iters_run = zeros(L, Nn, T);
raw.aco_mean_candidates = zeros(L, Nn, T);
raw.aco_mean_candidates_final = zeros(L, Nn, T);
raw.sweep_omega = zeros(L, Nn, T, S);
raw.sweep_hops = zeros(L, Nn, T, S);
raw.sweep_conflict = zeros(L, Nn, T, S);
raw.sweep_sched = zeros(L, Nn, T, S, M);

for li = 1:L
    lambda = lambdas(li);
    fprintf('\n=== lambda = %d (psi = %.4f) ===\n', lambda, lambda / cfg.N);
    fprintf('%-4s | %-20s | %-20s | %-20s | %-9s | %s\n', 'n', 'Omega SP/MO/ACO', ...
        'hops SP/MO/ACO', 'sched(m=8) SP/MO/ACO', 'ACO>MO %', 'time MO/ACO [ms]');
    for ni = 1:Nn
        n = n_range(ni);
        trials = cell(1, T);
        parfor t = 1:T
            trials{t} = run_single_trial_moaco(cfg, lambda, n, trial_ids(t), m_list);
        end
        for t = 1:T
            tr = trials{t};
            for k = 1:numel(methods)
                tag = methods{k};
                raw.(['omega_' tag])(li, ni, t) = tr.(['omega_' tag]);
                raw.(['hops_' tag])(li, ni, t) = tr.(['hops_' tag]);
                raw.(['conflict_' tag])(li, ni, t) = tr.(['conflict_' tag]);
                raw.(['time_' tag])(li, ni, t) = tr.(['time_' tag]);
                raw.(['contention_' tag])(li, ni, t, :) = tr.(['contention_' tag]);
                raw.(['sched_' tag])(li, ni, t, :) = tr.(['sched_' tag]);
            end
            raw.aco_improved(li, ni, t) = tr.aco_improved;
            raw.aco_iter_found(li, ni, t) = tr.aco_iter_found;
            raw.aco_iters_run(li, ni, t) = tr.aco_iters_run;
            raw.aco_mean_candidates(li, ni, t) = tr.aco_mean_candidates;
            raw.aco_mean_candidates_final(li, ni, t) = tr.aco_mean_candidates_final;
            if S > 0
                raw.sweep_omega(li, ni, t, :) = tr.sweep_omega;
                raw.sweep_hops(li, ni, t, :) = tr.sweep_hops;
                raw.sweep_conflict(li, ni, t, :) = tr.sweep_conflict;
                raw.sweep_sched(li, ni, t, :, :) = tr.sweep_sched;
            end
        end
        im8 = find(m_list == cfg.m_fixed);
        fprintf('%-4d | %6.2f %6.2f %6.2f | %6.2f %6.2f %6.2f | %6.2f %6.2f %6.2f | %8.0f | %6.0f %6.0f\n', n, ...
            mean(raw.omega_sp(li, ni, :)), mean(raw.omega_mo(li, ni, :)), mean(raw.omega_moaco(li, ni, :)), ...
            mean(raw.hops_sp(li, ni, :)), mean(raw.hops_mo(li, ni, :)), mean(raw.hops_moaco(li, ni, :)), ...
            mean(raw.sched_sp(li, ni, :, im8)), mean(raw.sched_mo(li, ni, :, im8)), mean(raw.sched_moaco(li, ni, :, im8)), ...
            100 * mean(raw.aco_improved(li, ni, :)), ...
            1000 * mean(raw.time_mo(li, ni, :)), 1000 * mean(raw.time_moaco(li, ni, :)));
    end
end

% --- Aggregate in the MEJORA-1 layout
results = struct('lambdas', lambdas, 'n_range', n_range, 'N', cfg.N, 'num_tests', T, ...
    'm_values', cfg.m_contention_values);
sched = struct('lambdas', lambdas, 'n_range', n_range, 'N', cfg.N, 'num_tests', T, ...
    'm_fixed', cfg.m_fixed, 'm_values', cfg.m_sched_values, 'lambda_fixed', cfg.lambda_fixed_sched);
li_cont = find(lambdas == cfg.lambda_fixed_for_contention);
li_sched = find(lambdas == cfg.lambda_fixed_sched);
im_fixed = find(m_list == cfg.m_fixed);
for k = 1:numel(methods)
    t = methods{k};
    results.(['mean_overlaps_' t]) = mean(raw.(['omega_' t]), 3);
    results.(['mean_hops_' t]) = mean(raw.(['hops_' t]), 3);
    results.(['mean_conflict_' t]) = mean(raw.(['conflict_' t]), 3);
    results.(['mean_time_' t]) = mean(raw.(['time_' t]), 3);
    cont = zeros(numel(cfg.m_contention_values), Nn);
    for mi = 1:numel(cfg.m_contention_values)
        im = find(m_list == cfg.m_contention_values(mi));
        cont(mi, :) = mean(raw.(['contention_' t])(li_cont, :, :, im), 3);
    end
    results.(['mean_contention_' t]) = cont;

    sched.(['ratio_density_' t]) = mean(raw.(['sched_' t])(:, :, :, im_fixed), 3);
    ch = zeros(numel(cfg.m_sched_values), Nn);
    for mi = 1:numel(cfg.m_sched_values)
        im = find(m_list == cfg.m_sched_values(mi));
        ch(mi, :) = mean(raw.(['sched_' t])(li_sched, :, :, im), 3);
    end
    sched.(['ratio_channels_' t]) = ch;
end
end
