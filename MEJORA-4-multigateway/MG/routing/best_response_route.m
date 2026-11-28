function [path, cost, hops] = best_response_route(A, node_cost, source, gateway, hop_cap)
% Route from source to gateway with at most hop_cap links that minimizes
% (sum of node_cost over its nodes, then number of links), lexicographically.
%
% Used as the best response of one flow given the other flows' routes:
% node_cost(v) = number of other flows that use node v, so the cost of a route
% is exactly the number of overlaps it adds to Omega. Exact, by dynamic
% programming over the number of links (hop-constrained Bellman-Ford).
% node_cost must be >= 0, so an optimal walk can always be shortened to a simple
% path (removing a cycle never increases cost or links); the result is simple.
%
% A         - N x N logical adjacency matrix (symmetric)
% node_cost - N x 1 nonnegative costs (the gateway cost is ignored)
% hop_cap   - maximum number of links (finite)

N = size(A, 1);
node_cost = node_cost(:);
node_cost(gateway) = 0;
hop_cap = min(hop_cap, N - 1);

dist = inf(N, 1);
dist(source) = node_cost(source);
parent = zeros(N, hop_cap);
best_cost = inf;
best_h = 0;

for h = 1:hop_cap
    B = repmat(dist, 1, N);          % B(u, v) = dist(u)
    B(~A) = inf;
    [prev_min, prev_arg] = min(B, [], 1);
    new_dist = prev_min(:) + node_cost;
    parent(:, h) = prev_arg(:);
    dist = new_dist;
    if dist(gateway) < best_cost
        best_cost = dist(gateway);
        best_h = h;
    end
    if best_cost == node_cost(source)  % cannot do better than the unavoidable source cost
        break;
    end
end

if isinf(best_cost)
    path = [];
    cost = inf;
    hops = inf;
    return;
end

path = zeros(1, best_h + 1);
path(end) = gateway;
v = gateway;
for h = best_h:-1:1
    v = parent(v, h);
    path(h) = v;
end
% Remove cycles if any (possible only with zero-cost ties).
[~, first_idx] = unique(path, 'stable');
if numel(first_idx) < numel(path)
    path = simplify_walk(path);
end
cost = best_cost;
hops = numel(path) - 1;
end

function p = simplify_walk(w)
% Cut every cycle of a walk: when a node repeats, drop the loop in between.
p = w(1);
for k = 2:numel(w)
    idx = find(p == w(k), 1);
    if isempty(idx)
        p(end + 1) = w(k); %#ok<AGROW>
    else
        p = p(1:idx);
    end
end
end
