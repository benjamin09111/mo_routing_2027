function paths = run_sp_to_destinations(G, sensors, dest)
% Hop-count shortest path (Dijkstra, unit weights) from each sensor to its own
% destination gateway dest(i), on the whole graph.
H = graph(G.Edges.EndNodes(:, 1), G.Edges.EndNodes(:, 2), [], numnodes(G));
H.Edges.Weight = ones(numedges(H), 1);
n = numel(sensors);
paths = cell(n, 1);
for i = 1:n
    paths{i} = shortestpath(H, sensors(i), dest(i), 'Method', 'positive');
end
end
