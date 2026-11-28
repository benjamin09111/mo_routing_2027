function test_multigateway_units()
% Unit checks of the MEJORA-4 building blocks.
% Run from MEJORA-4-multigateway/MG:  addpath(genpath(pwd)); test_multigateway_units

% --- 1. Delta models on hand-made routes (gateway = 100)
gw = 100;
p1 = [1 2 3 4 5 gw];
p2 = [9 2 3 4 5 gw];          % one shared segment of 4 nodes (2-3-4-5)
p3 = [8 3 7 5 gw];            % shares 3 and 5 but not consecutively -> two segments of 1
p4 = [6 7 gw];                % shares nothing with p1 except the gateway
D = compute_conflict_matrix({p1, p2, p3, p4}, gw, 'precise');
assert(D(1, 2) == 3, 'precise: segment of 4 -> min(4,3) = 3');
assert(D(1, 3) == 2, 'precise: two segments of 1 -> 2');
assert(D(1, 4) == 0, 'precise: gateway excluded');
Dw = compute_conflict_matrix({p1, p2, p3, p4}, gw, 'worst3');
assert(Dw(1, 2) == 12 && Dw(1, 3) == 6, 'worst3 = 3 * shared nodes');
D1 = compute_conflict_matrix({p1, p2}, gw, 'overlap1');
assert(D1(1, 2) == 4, 'overlap1 = shared nodes');
assert(isequal(D1, compute_pairwise_overlap_matrix({p1, p2}, gw)), 'overlap1 = MEJORA-1 matrix');

% --- 2. Super-sink SP = shortest path to the nearest gateway; k=1 equals single SP
for rep = 1:30
    s = RandStream('mt19937ar', 'Seed', rep);
    G = generate_mg_topology(40, 0.1, 'triu', s);
    gws = randperm(s, 40, 3);
    sensors = setdiff(randperm(s, 40), gws, 'stable');
    sensors = sensors(1:10);
    [paths, dest] = run_sp_multigateway(G, sensors, gws);
    Dist = distances(G);
    for i = 1:numel(sensors)
        assert(numel(paths{i}) - 1 == min(Dist(sensors(i), gws)), 'not a shortest path to nearest gateway');
        assert(ismember(dest(i), gws) && paths{i}(1) == sensors(i), 'wrong endpoints');
        assert(sum(ismember(paths{i}, gws)) == 1, 'route crosses another gateway');
    end
    p1g = run_sp_multigateway(G, sensors, gws(1));
    pref = run_shortest_path_routing(G, sensors, gws(1), 'dijkstra');
    assert(isequal(cellfun(@numel, p1g), cellfun(@numel, pref)), 'k=1 differs from single-gateway SP length');
end

% --- 3. Clustering and designation
for rep = 1:20
    s = RandStream('mt19937ar', 'Seed', 100 + rep);
    G = generate_mg_topology(75, 0.1, 'triu', s);
    for k = [1 3 5]
        lab = njw_spectral_clustering(G, k, s, 5);
        assert(numel(unique(lab)) == k, 'empty cluster');
        for method = {'random', 'degree', 'betweenness', 'closeness', 'eigenvector'}
            g = designate_gateways(G, lab, method{1}, k, s);
            assert(numel(unique(g)) == k, 'gateways not distinct');
            if ~strcmp(method{1}, 'random')
                assert(all(lab(g) == (1:k)'), 'gateway outside its cluster');
            end
        end
    end
    % k = 1, degree: gateway is the max-degree node of the whole graph
    g = designate_gateways(G, ones(75, 1), 'degree', 1, s);
    assert(degree(G, g) == max(degree(G)), 'k=1 degree gateway is not max degree');
end
fprintf('test_multigateway_units: all checks passed.\n');
end
