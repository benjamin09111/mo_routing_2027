function cfg = config_ngres()
% Base configuration of the NG-RES 2021 replication
% Current stage: routing + base flow model

cfg.N = 66;
cfg.lambdas = [4, 8, 12];
cfg.n_range = 2:2:22;

% Paper / presentation parameters
cfg.k_max = 100;
cfg.num_tests = 100;
cfg.m_fixed = 8;   % for overlaps and route length
cfg.use_topology_dataset = true;
cfg.conflict_pair_mode = 'paper_double';

cfg.colors = {
    [0 0.44 0.74], ...
    [0.85 0.32 0.10], ...
    [0.46 0.67 0.18]
};

% =========================================================
% Flow model (as in the paper)
% =========================================================

% Each cost C_i = hops * w (w slots per hop: 1 transmission + 1 retransmission; each slot includes its ACK)
cfg.w = 2;

% Harmonic periods 2^eta, eta in [4,7], drawn uniformly at random per flow
cfg.eta_min = 4;
cfg.eta_max = 7;

% Possible periods => {16, 32, 64, 128}
cfg.period_values = 2.^(cfg.eta_min:cfg.eta_max);

% Expected hyperperiod
cfg.H = max(cfg.period_values);   % 128

% Implicit deadlines: D_i = T_i
cfg.use_implicit_deadlines = true;

% Current stage
cfg.stage = 'flow_model_ready';

% =========================================================
% MEJORA-1-mo-sp: fidelity settings (see README.md)
% Legacy 1-mo-sp values: 'bfs', 'route_incident', 1, 'links'
% =========================================================
cfg.sp_method = 'dijkstra';               % hop-count Dijkstra, same solver as MO
cfg.mo_penalty_rule = 'node_incident';    % penalize every edge touching a shared node
cfg.conflict_delay_per_overlap = 3;       % worst-case Delta_ij (Saifullah et al., Lemma 2)
cfg.route_length_unit = 'nodes';          % reported route length, as in paper Fig. 3
end
