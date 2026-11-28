function paths = run_shortest_path_routing(G, sensors, gateway, sp_method)
% Baseline SP routing: hop-count shortest paths from each sensor to the gateway.
%
% sp_method:
%   'dijkstra' (default, MEJORA-1-mo-sp): Dijkstra on unit edge weights, as stated
%       in the paper ("hop-count shortest path", Dijkstra in the slides). It is also
%       the same solver MO uses on G^k, so SP and MO share tie-breaking rules.
%   'bfs' (legacy 1-mo-sp): MATLAB 'unweighted' breadth-first search.
% Both give identical hop counts; only the choice among equal-length paths changes.

if nargin < 4 || isempty(sp_method)
    sp_method = 'dijkstra';
end

n = length(sensors);
paths = cell(n, 1);

switch sp_method
    case 'dijkstra'
        G_unit = G;
        G_unit.Edges.Weight = ones(numedges(G), 1);
        for i = 1:n
            paths{i} = shortestpath(G_unit, sensors(i), gateway, 'Method', 'positive');
        end
    case 'bfs'
        for i = 1:n
            paths{i} = shortestpath(G, sensors(i), gateway, 'Method', 'unweighted');
        end
    otherwise
        error('Unknown sp_method: %s', sp_method);
end
end
