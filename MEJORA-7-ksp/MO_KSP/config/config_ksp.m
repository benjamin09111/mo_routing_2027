function cfg = config_ksp()
% Configuration of MEJORA-7-ksp: the model, dataset, MO and MO-ACS of
% MEJORA-3-mo-aco (config_mo_aco) + the K-SP routing algorithm.
%
% K-SP reference: J. Y. Yen, "Finding the k shortest loopless paths in a
% network", Management Science 17(11):712-716, 1971.
% Calibrated on topologies 1-10 (main_ksp.m, modes 'calibration' and
% 'calibration2'). Selection criterion: lowest total Omega (the objective of
% MO, MO-ACS and K-SP). Omega stops improving at K = 128 (K = 256 gives the same),
% the local search is essential and the 'index' order gives the lowest Omega.

cfg = config_mo_aco();

cfg.ksp.K = 128;                   % candidate routes per flow (Yen)
cfg.ksp.max_extra_hops = 2;        % hop budget: links <= links_SP + this (same as MO-ACS)
cfg.ksp.order = 'index';           % greedy order: 'index', 'longest_first', 'shortest_first'
cfg.ksp.ls_max_passes = 10;        % local-search sweeps (0 = greedy only)
end
