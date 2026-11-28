function [paths, dest] = run_sp_multigateway(G, sensors, gateways)
% Hop-count shortest path from each sensor to its NEAREST gateway.
% Implemented as Dijkstra (unit weights) to a virtual super-sink linked to every
% gateway, then removing the super-sink: this is exactly "route to the closest of
% the k gateways" and reduces to the single-gateway SP of MEJORA-1 when k = 1.
% [INFERENCE: the ESL paper only says flows go "toward one of the k gateways";
% nearest-gateway assignment is the standard multi-sink choice under SP routing.]
%
% dest(i) is the gateway reached by flow i.

N = numnodes(G);
s = N + 1;                       % virtual super-sink
H = graph(G.Edges.EndNodes(:, 1), G.Edges.EndNodes(:, 2), [], N);   % unweighted copy
H = addedge(H, gateways, repmat(s, 1, numel(gateways)));
H.Edges.Weight = ones(numedges(H), 1);
n = numel(sensors);
paths = cell(n, 1);
dest = zeros(n, 1);
for i = 1:n
    if ismember(sensors(i), gateways)
        error('A sensor cannot be a gateway');
    end
    p = shortestpath(H, sensors(i), s, 'Method', 'positive');
    p = p(1:end - 1);
    paths{i} = p;
    dest(i) = p(end);
end
end
