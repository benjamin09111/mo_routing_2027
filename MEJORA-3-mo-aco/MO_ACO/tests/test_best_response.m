function test_best_response()
% best_response_route must match brute force (all simple paths) on small random
% graphs: same minimal (cost, hops) under the hop cap.
% Run from MEJORA-3-mo-aco/MO_ACO:  addpath(genpath(pwd)); test_best_response

rs = RandStream('mt19937ar', 'Seed', 1);
num_checked = 0;
for rep = 1:200
    N = 9;
    A = rand(rs, N) < 0.35;
    A = triu(A, 1);
    A = A | A';
    G = graph(A);
    s = randi(rs, N - 1);
    g = N;
    cost = randi(rs, [0, 3], N, 1);
    cap = randi(rs, [1, 6]);
    [p, c, h] = best_response_route(A, cost, s, g, cap);

    P = allpaths(G, s, g, 'MaxPathLength', cap);
    if isempty(P)
        assert(isempty(p), 'found a path where none exists');
        continue;
    end
    best = [inf, inf];
    for k = 1:numel(P)
        q = P{k};
        bc = sum(cost(q(q ~= g)));
        bh = numel(q) - 1;
        if bc < best(1) || (bc == best(1) && bh < best(2))
            best = [bc, bh];
        end
    end
    assert(isequal([c, h], best), 'rep %d: got (%g,%g), brute force (%g,%g)', rep, c, h, best(1), best(2));
    assert(numel(unique(p)) == numel(p), 'path is not simple');
    assert(all(A(sub2ind([N N], p(1:end-1), p(2:end)))), 'path uses a non-edge');
    assert(p(1) == s && p(end) == g, 'wrong endpoints');
    num_checked = num_checked + 1;
end
fprintf('best_response_route OK on %d random instances.\n', num_checked);
end
