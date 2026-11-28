function res = run_psi_sensitivity(cfg, psi_grid, lambdas, n_list, m)
% Sensitivity of MO to the penalty factor psi (MEJORA-2-mo-phi).
%
% For every (lambda, n, trial) the topology, sensors and periods are exactly
% the ones of run_single_trial_ngres (same seed and draw order), so every psi
% value and the SP baseline are compared on identical instances (paired design).
% SP is computed once per trial; MO is run once per psi value.
%
% Per (lambda, n, trial, psi) it stores:
%   omega   - total overlaps of the returned MO paths
%   hops    - average route length (cfg.route_length_unit)
%   k_best  - first iteration at which MO reached its own final Omega
%   k_target, reached - iterations to reach the best Omega found by ANY psi on
%             that instance (the speed metric; censored at k_max if not reached)
%   k_run   - iterations executed
%   time    - wall-clock seconds of the MO call
%   conflict, sched - conflict demand and EDF schedulability (m channels, l = H)
% plus the mean best-so-far Omega trace over iterations (trace_mean).

num_l = numel(lambdas);
num_n = numel(n_list);
num_p = numel(psi_grid);
T = cfg.num_tests;
K1 = cfg.k_max + 1;

res = struct();
res.psi_grid = psi_grid(:)';
res.lambdas = lambdas(:)';
res.n_list = n_list(:)';
res.m = m;
res.num_tests = T;
res.k_max = cfg.k_max;
res.psi_auto = lambdas(:)' / cfg.N;

res.omega = zeros(num_l, num_n, T, num_p);
res.hops = zeros(num_l, num_n, T, num_p);
res.k_best = zeros(num_l, num_n, T, num_p);
res.k_run = zeros(num_l, num_n, T, num_p);
res.time = zeros(num_l, num_n, T, num_p);
res.conflict = zeros(num_l, num_n, T, num_p);
res.sched = false(num_l, num_n, T, num_p);
res.trace_mean = zeros(num_l, num_n, num_p, K1);
res.k_target = zeros(num_l, num_n, T, num_p);
res.reached = false(num_l, num_n, T, num_p);
res.omega_ref = zeros(num_l, num_n, T);
res.omega_sp = zeros(num_l, num_n, T);
res.hops_sp = zeros(num_l, num_n, T);
res.conflict_sp = zeros(num_l, num_n, T);
res.sched_sp = false(num_l, num_n, T);

for li = 1:num_l
    lambda = lambdas(li);
    for ni = 1:num_n
        n = n_list(ni);
        t_start = tic;

        om = zeros(T, num_p); hp = om; kb = om; kr = om; tm = om; cf = om;
        sc = false(T, num_p); kt = om; rc = sc; oref = zeros(T, 1);
        tr = zeros(T, num_p, K1);
        om_sp = zeros(T, 1); hp_sp = om_sp; cf_sp = om_sp; sc_sp = false(T, 1);

        parfor t = 1:T
            [r_sp, r] = run_one_trial(cfg, lambda, n, m, t, psi_grid);
            om_sp(t) = r_sp.omega; hp_sp(t) = r_sp.hops;
            cf_sp(t) = r_sp.conflict; sc_sp(t) = r_sp.sched;
            om(t, :) = r.omega; hp(t, :) = r.hops; kb(t, :) = r.k_best;
            kr(t, :) = r.k_run; tm(t, :) = r.time; cf(t, :) = r.conflict;
            sc(t, :) = r.sched; tr(t, :, :) = r.trace;
            kt(t, :) = r.k_target; rc(t, :) = r.reached; oref(t) = r.omega_ref;
        end

        res.omega(li, ni, :, :) = om;
        res.hops(li, ni, :, :) = hp;
        res.k_best(li, ni, :, :) = kb;
        res.k_run(li, ni, :, :) = kr;
        res.time(li, ni, :, :) = tm;
        res.conflict(li, ni, :, :) = cf;
        res.sched(li, ni, :, :) = sc;
        res.trace_mean(li, ni, :, :) = mean(tr, 1);
        res.k_target(li, ni, :, :) = kt;
        res.reached(li, ni, :, :) = rc;
        res.omega_ref(li, ni, :) = oref;
        res.omega_sp(li, ni, :) = om_sp;
        res.hops_sp(li, ni, :) = hp_sp;
        res.conflict_sp(li, ni, :) = cf_sp;
        res.sched_sp(li, ni, :) = sc_sp;

        fprintf('lambda=%2d n=%2d done in %.1f s | SP Omega=%.2f\n', ...
            lambda, n, toc(t_start), mean(om_sp));
        for p = 1:num_p
            fprintf('   psi=%-8.4g Omega=%6.2f  hops=%4.2f  k_to_best=%5.1f  reached=%3.0f%%  sched=%4.2f\n', ...
                psi_grid(p), mean(om(:, p)), mean(hp(:, p)), mean(kt(:, p)), ...
                100 * mean(rc(:, p)), mean(sc(:, p)));
        end
    end
end
end

function [r_sp, r] = run_one_trial(cfg, lambda, n, m, trial_idx, psi_grid)
% Same instance generation as run_single_trial_ngres (seed, topology,
% sensors, then periods), so results are paired with MEJORA-1-mo-sp.
rng(trial_idx + 1000 * lambda + 100000 * n, 'twister');
topo = get_topology_from_dataset(cfg, lambda, trial_idx);
G = topo.Graph;
gateway = topo.Gateway;
sensors = select_sensors(G, gateway, n);
T_common = generate_periods_harmonic(n, cfg);

sp_paths = run_shortest_path_routing(G, sensors, gateway, cfg.sp_method);
sp_flows = build_flow_set(sp_paths, cfg, T_common);
r_sp.omega = compute_total_overlaps(sp_paths, gateway);
r_sp.hops = compute_average_hops(sp_paths, cfg.route_length_unit);
r_sp.conflict = compute_conflict_demand(sp_flows, gateway, cfg.H);
r_sp.sched = compute_schedulability_status(sp_flows, gateway, m, cfg.H);

num_p = numel(psi_grid);
r.omega = zeros(1, num_p); r.hops = r.omega; r.k_best = r.omega;
r.k_run = r.omega; r.time = r.omega; r.conflict = r.omega;
r.sched = false(1, num_p);
r.trace = zeros(num_p, cfg.k_max + 1);
for p = 1:num_p
    t0 = tic;
    [mo_paths, omega, k_best, k_run, trace] = run_minimal_overlap_routing( ...
        G, sp_paths, sensors, gateway, psi_grid(p), cfg.k_max, cfg.mo_penalty_rule);
    r.time(p) = toc(t0);
    mo_flows = build_flow_set(mo_paths, cfg, T_common);
    r.omega(p) = omega;
    r.hops(p) = compute_average_hops(mo_paths, cfg.route_length_unit);
    r.k_best(p) = k_best;
    r.k_run(p) = k_run;
    r.conflict(p) = compute_conflict_demand(mo_flows, gateway, cfg.H);
    r.sched(p) = compute_schedulability_status(mo_flows, gateway, m, cfg.H);
    r.trace(p, :) = trace;
end

% Speed to a common target. omega_ref is the best Omega reached by ANY psi on
% this instance (best-known solution). k_target(p) is the first iteration at
% which psi_grid(p) reaches it (0 = already at SP); if it never does within
% k_max, k_target = k_max and reached = false (censored). k_best alone is
% misleading: a too-small psi stalls early on a worse Omega and looks "fast".
omega_ref = min(r.omega);
r.omega_ref = omega_ref;
r.k_target = cfg.k_max * ones(1, num_p);
r.reached = false(1, num_p);
for p = 1:num_p
    idx = find(r.trace(p, :) <= omega_ref, 1, 'first');
    if ~isempty(idx)
        r.k_target(p) = idx - 1;
        r.reached(p) = true;
    end
end
end
