function test_reproduces_mejora1()
% Checks that SP and MO in MEJORA-3 give exactly the MEJORA-1 results on the same
% instances (same seeds, sensors, periods), and that MO+ACO is never worse than MO.
% Run from MEJORA-3-mo-aco/MO_ACO:  addpath(genpath(pwd)); test_reproduces_mejora1

cfg = config_mo_aco();
cfg.aco.slack_sweep = [];
cases = [4 6 1; 8 14 3; 12 22 7; 4 22 10];   % [lambda n trial]
m = 8;
m_list = 8;
for c = 1:size(cases, 1)
    lambda = cases(c, 1); n = cases(c, 2); t = cases(c, 3);
    ref = run_single_trial_ngres(cfg, lambda, n, m, t);
    new = run_single_trial_moaco(cfg, lambda, n, t, m_list);
    assert(ref.omega_sp == new.omega_sp && ref.omega_mo == new.omega_mo, 'Omega differs');
    assert(abs(ref.avg_hops_sp - new.hops_sp) < 1e-12 && abs(ref.avg_hops_mo - new.hops_mo) < 1e-12, 'hops differ');
    assert(abs(ref.conflict_mo - new.conflict_mo) < 1e-9, 'conflict differs');
    assert(abs(ref.contention_mo - new.contention_mo) < 1e-9, 'contention differs');
    assert(ref.sched_mo == new.sched_mo && ref.sched_sp == new.sched_sp, 'sched differs');
    assert(new.omega_moaco <= new.omega_mo, 'MO+ACO worse than MO');
    fprintf('OK lambda=%d n=%d t=%d | Omega SP=%d MO=%d MO+ACO=%d\n', lambda, n, t, ...
        new.omega_sp, new.omega_mo, new.omega_moaco);
end
fprintf('All checks passed.\n');
end
