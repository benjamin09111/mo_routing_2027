function conflict = compute_conflict_demand_window(flows, gateway, ell)
% Transmission-conflict component for a window of length ell.
%
% Following the paper:
% sum_{i,j} Delta_ij * max(ceil(ell/T_i), ceil(ell/T_j))
%
% By default unique pairs i<j are used (no symmetric double counting);

paths = flows.paths;
T = flows.T(:);
n = flows.n;

% MEJORA-1-mo-sp: Delta_ij is a worst-case conflict DELAY in slots, not a raw
% overlap count. Following Saifullah et al. (IEEE Trans. Computers, Sec. 5.2,
% Lemma 2), a lower-priority flow is delayed by at most 3 slots per common path,
% so the worst case used here is Delta_ij = conflict_delay_per_overlap * delta_ij,
% with conflict_delay_per_overlap = 3 (NG-RES 2021: "worst-case Delta_ij as in [11]").
% MEJORA-4-multigateway: flows.delta_mode selects the Delta_ij model
% (see compute_conflict_matrix); default keeps the MEJORA-1 behaviour.
if isfield(flows, 'delta_mode') && ~isempty(flows.delta_mode)
    Delta = compute_conflict_matrix(paths, gateway, flows.delta_mode);
else
    delay_per_overlap = 1;
    if isfield(flows, 'conflict_delay_per_overlap')
        delay_per_overlap = flows.conflict_delay_per_overlap;
    end
    Delta = delay_per_overlap * compute_pairwise_overlap_matrix(paths, gateway);
end

conflict = 0;

pair_mode = 'unique';
if isfield(flows, 'conflict_pair_mode')
    pair_mode = flows.conflict_pair_mode;
end

if strcmp(pair_mode, 'paper_double')
    for i = 1:n
        for j = 1:n
            if i ~= j && Delta(i,j) > 0
                activ_i = ceil(ell / T(i));
                activ_j = ceil(ell / T(j));
                conflict = conflict + Delta(i,j) * max(activ_i, activ_j);
            end
        end
    end
else
    for i = 1:n
        for j = i+1:n
            if Delta(i,j) > 0
                activ_i = ceil(ell / T(i));
                activ_j = ceil(ell / T(j));

                conflict = conflict + Delta(i,j) * max(activ_i, activ_j);
            end
        end
    end
end
end
