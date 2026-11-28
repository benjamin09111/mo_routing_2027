function flows = build_flow_set(paths, cfg, T)
% Builds the flow set F = {C_i, D_i, T_i, phi_i}

n = length(paths);

C = compute_route_costs(paths, cfg);

if nargin < 3 || isempty(T)
    T = generate_periods_harmonic(n, cfg);
end

if cfg.use_implicit_deadlines
    D = T;
else
    D = T;
end

flows = struct();
flows.n = n;
flows.C = C(:);
flows.T = T(:);
flows.D = D(:);
flows.phi = zeros(n, 1);
flows.paths = paths(:);
flows.H = cfg.H;
flows.w = cfg.w;
if isfield(cfg, 'conflict_pair_mode')
    flows.conflict_pair_mode = cfg.conflict_pair_mode;
else
    flows.conflict_pair_mode = 'unique';
end
% Worst-case conflict delay (slots) charged per node overlap (MEJORA-1-mo-sp).
% Legacy 1-mo-sp behaviour is 1 (Delta_ij = number of shared nodes).
if isfield(cfg, 'conflict_delay_per_overlap')
    flows.conflict_delay_per_overlap = cfg.conflict_delay_per_overlap;
else
    flows.conflict_delay_per_overlap = 1;
end
% MEJORA-4-multigateway: Delta_ij model ('' keeps conflict_delay_per_overlap * delta_ij).
if isfield(cfg, 'delta_mode')
    flows.delta_mode = cfg.delta_mode;
else
    flows.delta_mode = '';
end
end
