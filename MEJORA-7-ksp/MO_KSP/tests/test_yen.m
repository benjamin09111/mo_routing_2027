%% test_yen.m
% Checks yen_k_shortest_paths against brute-force enumeration (allpaths) on
% random graphs: the returned paths are simple, distinct, start/end correctly,
% are sorted by length, and their lengths equal the K smallest lengths of all
% simple paths within the hop cap.
% Run from MO_KSP:  addpath(genpath(pwd)); test_yen

rng(7, 'twister');
num_graphs = 150;
checked = 0;
for g = 1:num_graphs
    N = randi([6, 14]);
    p = 0.2 + 0.4 * rand;
    U = triu(rand(N) < p, 1);
    A = (U | U');
    G = graph(A);
    s = 1;
    t = N;
    K = randi([1, 12]);
    cap = randi([2, 6]);
    P = yen_k_shortest_paths(A, s, t, K, cap);

    all_p = allpaths(G, s, t, 'MaxPathLength', cap);
    all_len = sort(cellfun(@numel, all_p) - 1);
    expected = all_len(1:min(K, numel(all_len)));

    got_len = cellfun(@numel, P) - 1;
    assert(numel(P) == numel(expected), 'graph %d: count %d vs %d', g, numel(P), numel(expected));
    assert(isequal(got_len(:), expected(:)), 'graph %d: lengths differ', g);
    keys = cellfun(@(q) sprintf('%d,', q), P, 'UniformOutput', false);
    assert(numel(unique(keys)) == numel(P), 'graph %d: duplicate paths', g);
    for q = P
        q = q{1};
        assert(q(1) == s && q(end) == t, 'graph %d: wrong ends', g);
        assert(numel(unique(q)) == numel(q), 'graph %d: path not simple', g);
        for e = 1:numel(q) - 1
            assert(A(q(e), q(e + 1)), 'graph %d: missing edge', g);
        end
    end
    checked = checked + 1;
end
fprintf('test_yen: OK (%d random graphs)\n', checked);
