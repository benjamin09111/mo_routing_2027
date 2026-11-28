function cfg = config_mg()
% MEJORA-4-multigateway: setup of the multigateway paper
%   Gutierrez Gaitan, Dujovne, Zuniga, Figueroa, Almeida, "Multigateway Designation
%   for Real-Time TSCH Networks Using Spectral Clustering and Centrality",
%   IEEE Embedded Systems Letters 15(2), 2023 (multigateway_1.pdf), Sec. V-A.
% Values marked [CAL] are not stated unambiguously in the paper and are chosen by
% the Phase A calibration (main_phaseA_calibration.m) to reproduce its Fig. 1(a).

cfg = config_mo_aco();           % flow/demand model + MO/ACO parameters of MEJORA-1..3

% --- Network (ESL Sec. V-A-1)
cfg.N = 75;
cfg.density = 0.1;
cfg.topo_mode = 'triu';          % [CAL] 'triu' or 'or' (see generate_mg_topology)
cfg.num_tests = 100;             % paper: 1000 topologies; here 100 (declared)

% --- Gateways (ESL Sec. IV, V-A-2)
cfg.k_list = [1, 3, 5];
cfg.gw_methods = {'random', 'degree', 'betweenness', 'closeness', 'eigenvector'};
cfg.kmeans_restarts = 10;
cfg.assign_mode = 'cluster';     % [CAL, chosen in Phase A] sensor -> gateway: 'nearest', 'cluster', 'random'

% --- Flows (ESL Sec. V-A-3): n in [1, 30], C_i = slot * hops, T_i in 2^[4,7], D_i = T_i
cfg.n_range = 1:30;
cfg.eta_min = 4;
cfg.eta_max = 7;
cfg.period_values = 2 .^ (cfg.eta_min:cfg.eta_max);
cfg.H = 128;
cfg.w = 1;                       % [CAL] slots per hop: 1 (ESL, gaitan2020) or 2 (WFCS 2021, NG-RES)

% --- Real-time assessment (ESL Sec. V-A-4): l = H, m = 16, EDF, SP (Dijkstra)
cfg.m_fixed = 16;
cfg.delta_mode = 'precise';      % [CAL] 'precise' (ESL Eq. 4), 'worst3', 'overlap1'
cfg.conflict_pair_mode = 'paper_double';   % ESL Eq. 3 sums over i,j = 1..n
cfg.route_length_unit = 'links';

% --- Paper targets (ESL Sec. V-B): largest n with schedulability >= 99%
cfg.target_n99.degree = [11, 17, 21];   % k = 1, 3, 5
cfg.target_n99.random = [5, 5, 6];

% --- Phase C: routing comparison (SP vs MO vs MO+ACO)
cfg.route_gw_methods = {'degree', 'betweenness', 'closeness', 'eigenvector'};
cfg.n_range_routing = 2:2:30;
cfg.psi_mg = 0.1;   % MO penalty: lambda/N analog (avg degree ~7.4 / N=75 ~ d = 0.1) and
                    % best fixed psi of MEJORA-2; MO/ACO parameters are NOT re-tuned here
end
