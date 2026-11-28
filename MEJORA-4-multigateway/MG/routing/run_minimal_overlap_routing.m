function [best_paths, best_omega, k_best, k_run, omega_trace, path_pool] = run_minimal_overlap_routing(G, initial_paths, sensors, gateway, psi, k_max, penalty_rule, dest)
% Minimal-Overlap (MO) greedy heuristic, Gutierrez Gaitan et al., NG-RES 2021, Sec. 5.
%
% Step 1: Phi^0 = hop-count shortest paths (initial_paths), Omega^0.
% Step 2: for k = 1..k_max, G^k is G^(k-1) with its edges re-weighted by the
%         node-overlap degree of Phi^(k-1):  W(u,v) = 1 + sum_{e=1}^{delta_ij} psi
%         (Eqs. 5-6), and Phi^k = weighted shortest paths (Dijkstra) on G^k.
% Step 3: return the Phi^k with minimal Omega; stop early when Omega^k = 0.
%
% penalty_rule (which edges receive the delta_ij * psi penalty of a pair i,j):
%   'node_incident' (default, MEJORA-1-mo-sp): every edge of G incident to a node
%       shared by phi_i and phi_j (gateway excluded). Overlaps are node overlaps,
%       so the cost must make the shared NODE expensive regardless of the edge used
%       to enter it; penalizing only the route edges lets Dijkstra re-enter the same
%       node through a neighbouring edge. Empirically this rule reproduces the MO
%       curves of the paper (Fig. 2) within reading error.
%   'route_incident' (legacy 1-mo-sp): only the edges of phi_i and phi_j incident
%       to a shared node.
% Penalties accumulate over iterations (G^k is built from G^(k-1)) and over pairs.
%
% Convergence outputs (MEJORA-2-mo-phi, optional; routing is unchanged):
%   k_best      - first iteration at which the returned (best) Omega was reached;
%                 0 means the initial SP paths were already the best.
%   k_run       - iterations actually executed (< k_max only if Omega reached 0).
%   omega_trace - 1 x (k_max+1) best-so-far Omega; entry 1 is Omega^0 (SP).
%
% Path pool output (MEJORA-3-mo-aco, optional; routing is unchanged):
%   path_pool   - n x 1 cell; path_pool{i} is a cell array with every distinct
%                 route that flow i took in Phi^0..Phi^k_run (SP route first).
%                 These routes are the MO search trajectory, used as ACO candidates.

% MEJORA-4-multigateway: gateway may be the SET of gateways (excluded from overlaps
% and from penalties) and dest(i) the destination gateway of flow i. Without dest,
% every flow goes to gateway (single-gateway case, identical to MEJORA-1..3).
if nargin < 8 || isempty(dest)
    dest = repmat(gateway(1), numel(sensors), 1);
end
if nargin < 7 || isempty(penalty_rule)
    penalty_rule = 'node_incident';
end

n = length(sensors);
end_nodes = G.Edges.EndNodes;
num_edges = size(end_nodes, 1);
num_nodes = numnodes(G);

weights = ones(num_edges, 1);
Phi = initial_paths;

best_paths = Phi;
best_omega = compute_total_overlaps(Phi, gateway);
k_best = 0;
k_run = 0;
omega_trace = repmat(best_omega, 1, k_max + 1);
collect_pool = nargout >= 6;
if collect_pool
    path_pool = cell(n, 1);
    pool_keys = cell(n, 1);
    for i = 1:n
        path_pool{i} = {Phi{i}};
        pool_keys{i} = {path_key(Phi{i})};
    end
end
if best_omega == 0
    return;
end

for k = 1:k_max
    penalty = zeros(num_edges, 1);

    for i = 1:n
        for j = i+1:n
            shared_nodes = intersect(Phi{i}(~ismember(Phi{i}, gateway)), Phi{j}(~ismember(Phi{j}, gateway)));
            delta_ij = numel(shared_nodes);
            if delta_ij == 0
                continue;
            end

            is_shared = false(num_nodes, 1);
            is_shared(shared_nodes) = true;

            switch penalty_rule
                case 'node_incident'
                    selected = is_shared(end_nodes(:, 1)) | is_shared(end_nodes(:, 2));
                case 'route_incident'
                    selected = false(num_edges, 1);
                    selected(route_edges_touching(G, Phi{i}, is_shared)) = true;
                    selected(route_edges_touching(G, Phi{j}, is_shared)) = true;
                otherwise
                    error('Unknown MO penalty_rule: %s', penalty_rule);
            end

            penalty(selected) = penalty(selected) + delta_ij * psi;
        end
    end

    weights = weights + penalty;
    G_k = G;
    G_k.Edges.Weight = weights;

    new_paths = cell(n, 1);
    for i = 1:n
        new_paths{i} = shortestpath(G_k, sensors(i), dest(i), 'Method', 'positive');
    end

    if collect_pool
        for i = 1:n
            key = path_key(new_paths{i});
            if ~any(strcmp(pool_keys{i}, key))
                pool_keys{i}{end + 1} = key;
                path_pool{i}{end + 1} = new_paths{i};
            end
        end
    end

    omega_k = compute_total_overlaps(new_paths, gateway);
    k_run = k;
    if omega_k < best_omega
        best_omega = omega_k;
        best_paths = new_paths;
        k_best = k;
    end
    omega_trace(k + 1:end) = best_omega;

    Phi = new_paths;

    if omega_k == 0
        break;
    end
end
end

function edge_ids = route_edges_touching(G, path, is_shared)
% Edge ids of the route edges that have at least one shared endpoint.
edge_ids = [];
if numel(path) < 2
    return;
end
u = path(1:end-1);
v = path(2:end);
touch = is_shared(u) | is_shared(v);
edge_ids = findedge(G, u(touch), v(touch));
end

function key = path_key(path)
% Text key that identifies a route (node sequence).
key = sprintf('%d,', path);
end
