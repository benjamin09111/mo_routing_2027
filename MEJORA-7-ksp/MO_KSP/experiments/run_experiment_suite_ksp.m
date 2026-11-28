function [results, sched, raw] = run_experiment_suite_ksp(cfg, trial_ids, variants)
% SP vs MO vs MO-ACS vs K-SP (one or several variants) on every (lambda, n, trial).
% Each instance is routed once per method; all metrics come from that routing.
%
% Outputs (same layout as MEJORA-3, with one more method per K-SP variant):
%   raw     - per-instance arrays [L x Nn x T] (and [.. x M] for m-dependent metrics)
%   results - means: mean_<overlaps|hops|conflict|time>_<tag> (lambda x n),
%             mean_contention_<tag> (m in cfg.m_contention_values x n, lambda fixed)
%   sched   - ratio_density_<tag> (lambda x n, m = cfg.m_fixed) and
%             ratio_channels_<tag> (m in cfg.m_sched_values x n, lambda fixed)

lambdas = cfg.lambdas;
n_range = cfg.n_range;
L = numel(lambdas);
Nn = numel(n_range);
T = numel(trial_ids);
m_list = unique([cfg.m_contention_values, cfg.m_sched_values, cfg.m_fixed]);
M = numel(m_list);
ksp_tags = {variants.tag};
methods = [{'sp', 'mo', 'moaco'}, ksp_tags];

raw = struct();
raw.trial_ids = trial_ids;
raw.m_list = m_list;
raw.variants = variants;
raw.methods = methods;
for k = 1:numel(methods)
    t = methods{k};
    raw.(['omega_' t]) = zeros(L, Nn, T);
    raw.(['hops_' t]) = zeros(L, Nn, T);
    raw.(['conflict_' t]) = zeros(L, Nn, T);
    raw.(['time_' t]) = zeros(L, Nn, T);
    raw.(['contention_' t]) = zeros(L, Nn, T, M);
    raw.(['sched_' t]) = zeros(L, Nn, T, M);
end
for k = 1:numel(ksp_tags)
    t = ksp_tags{k};
    raw.(['omega_greedy_' t]) = zeros(L, Nn, T);
    raw.(['passes_' t]) = zeros(L, Nn, T);
    raw.(['cand_' t]) = zeros(L, Nn, T);
end
raw.time_kspcand = zeros(L, Nn, T);
main_tag = ksp_tags{1};
im8 = find(m_list == cfg.m_fixed);

for li = 1:L
    lambda = lambdas(li);
    fprintf('\n=== lambda = %d ===\n', lambda);
    fprintf('%-4s | %-27s | %-27s | %s\n', 'n', 'Omega SP/MO/ACS/KSP', ...
        'sched(m=8) SP/MO/ACS/KSP', 'time MO/ACS/KSP [ms]');
    for ni = 1:Nn
        n = n_range(ni);
        trials = cell(1, T);
        parfor t = 1:T
            trials{t} = run_single_trial_ksp(cfg, lambda, n, trial_ids(t), m_list, variants);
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
            for k = 1:numel(ksp_tags)
                tag = ksp_tags{k};
                raw.(['omega_greedy_' tag])(li, ni, t) = tr.(['omega_greedy_' tag]);
                raw.(['passes_' tag])(li, ni, t) = tr.(['passes_' tag]);
                raw.(['cand_' tag])(li, ni, t) = tr.(['cand_' tag]);
            end
            raw.time_kspcand(li, ni, t) = tr.time_kspcand;
        end
        fprintf('%-4d | %6.2f %6.2f %6.2f %6.2f | %6.2f %6.2f %6.2f %6.2f | %6.0f %6.0f %6.0f\n', n, ...
            mean(raw.omega_sp(li, ni, :)), mean(raw.omega_mo(li, ni, :)), ...
            mean(raw.omega_moaco(li, ni, :)), mean(raw.(['omega_' main_tag])(li, ni, :)), ...
            mean(raw.sched_sp(li, ni, :, im8)), mean(raw.sched_mo(li, ni, :, im8)), ...
            mean(raw.sched_moaco(li, ni, :, im8)), mean(raw.(['sched_' main_tag])(li, ni, :, im8)), ...
            1000 * mean(raw.time_mo(li, ni, :)), 1000 * mean(raw.time_moaco(li, ni, :)), ...
            1000 * mean(raw.(['time_' main_tag])(li, ni, :)));
    end
end

% --- Aggregate in the MEJORA-1 layout
results = struct('lambdas', lambdas, 'n_range', n_range, 'N', cfg.N, 'num_tests', T, ...
    'm_values', cfg.m_contention_values);
sched = struct('lambdas', lambdas, 'n_range', n_range, 'N', cfg.N, 'num_tests', T, ...
    'm_fixed', cfg.m_fixed, 'm_values', cfg.m_sched_values, 'lambda_fixed', cfg.lambda_fixed_sched);
li_cont = find(lambdas == cfg.lambda_fixed_for_contention);
li_sched = find(lambdas == cfg.lambda_fixed_sched);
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
    sched.(['ratio_density_' t]) = mean(raw.(['sched_' t])(:, :, :, im8), 3);
    ch = zeros(numel(cfg.m_sched_values), Nn);
    for mi = 1:numel(cfg.m_sched_values)
        im = find(m_list == cfg.m_sched_values(mi));
        ch(mi, :) = mean(raw.(['sched_' t])(li_sched, :, :, im), 3);
    end
    sched.(['ratio_channels_' t]) = ch;
end
end
