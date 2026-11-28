function trace_mo(idx_list, out_file)
% TRACE_MO  Re-runs MATLAB MO on stored instances and saves every iteration.
%
% Diagnostic for MEJORA-6 phase V2: locate the first iteration at which the
% Python MO diverges from MATLAB. Reads (never writes) the MEJORA-2.5
% instances. The MO loop is a verbatim copy of
% MEJORA-2.5-mo-milp/MO_MILP/routing/run_minimal_overlap_routing.m
% (penalty_rule = 'node_incident') with tracing added; the final routes are
% checked against the stored mo_paths to prove the copy is faithful.
%
% Usage (from MEJORA-6-python-val):
%   matlab -batch "addpath('matlab'); trace_mo([201 226 726 1401], 'results/matlab_mo_trace.mat')"

src = fullfile(fileparts(mfilename('fullpath')), '..', '..', ...
    'MEJORA-2.5-mo-milp', 'MO_MILP', 'instances_milp_final.mat');
S = load(src, 'inst');
traces = cell(numel(idx_list), 1);
for q = 1:numel(idx_list)
    I = S.inst(idx_list(q));
    G = graph(I.edges(:, 1), I.edges(:, 2), [], 66);
    gateway = double(I.gateway);
    sensors = double(I.sensors);
    psi = double(I.lambda) / 66;
    n = numel(sensors);
    G_unit = G;
    G_unit.Edges.Weight = ones(numedges(G), 1);
    Phi = cell(n, 1);
    for i = 1:n
        Phi{i} = shortestpath(G_unit, sensors(i), gateway, 'Method', 'positive');
    end
    end_nodes = G.Edges.EndNodes;
    num_edges = size(end_nodes, 1);
    weights = ones(num_edges, 1);
    best_paths = Phi;
    best_omega = omega_of(Phi, gateway);
    W = zeros(100, num_edges);       % weights used at iteration k
    P = cell(100, n);                % routes of iteration k
    O = zeros(100, 1);
    k_run = 0;
    for k = 1:100
        penalty = zeros(num_edges, 1);
        for i = 1:n
            for j = i+1:n
                shared_nodes = intersect(Phi{i}(Phi{i} ~= gateway), Phi{j}(Phi{j} ~= gateway));
                delta_ij = numel(shared_nodes);
                if delta_ij == 0
                    continue;
                end
                is_shared = false(numnodes(G), 1);
                is_shared(shared_nodes) = true;
                selected = is_shared(end_nodes(:, 1)) | is_shared(end_nodes(:, 2));
                penalty(selected) = penalty(selected) + delta_ij * psi;
            end
        end
        weights = weights + penalty;
        G_k = G;
        G_k.Edges.Weight = weights;
        new_paths = cell(n, 1);
        for i = 1:n
            new_paths{i} = shortestpath(G_k, sensors(i), gateway, 'Method', 'positive');
        end
        W(k, :) = weights';
        P(k, :) = new_paths';
        omega_k = omega_of(new_paths, gateway);
        O(k) = omega_k;
        k_run = k;
        if omega_k < best_omega
            best_omega = omega_k;
            best_paths = new_paths;
        end
        Phi = new_paths;
        if omega_k == 0
            break;
        end
    end
    stored = I.mo_paths;
    faithful = true;
    for i = 1:n
        faithful = faithful && isequal(double(best_paths{i}(:)'), double(stored{i}(:)'));
    end
    t = struct();
    t.idx = idx_list(q);
    t.lambda = double(I.lambda); t.n = n; t.trial = double(I.trial);
    t.k_run = k_run;
    t.W = W(1:k_run, :);
    t.P = P(1:k_run, :);
    t.O = O(1:k_run);
    t.faithful = faithful;
    traces{q} = t;
    fprintf('instance %d (lambda=%d n=%d trial=%d): k_run=%d, faithful copy=%d\n', ...
        idx_list(q), t.lambda, n, t.trial, k_run, faithful);
end
meta.matlab_version = version;
meta.date = char(datetime('now'));
save(out_file, 'traces', 'meta', '-v7');
end

function omega = omega_of(paths, gateway)
omega = 0;
for i = 1:numel(paths)
    for j = i+1:numel(paths)
        omega = omega + numel(intersect(paths{i}(paths{i} ~= gateway), paths{j}(paths{j} ~= gateway)));
    end
end
end
