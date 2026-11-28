function gateways = designate_gateways(G, labels, method, k, stream)
% Gateway designation (ESL 2023 Sec. IV-B; WFCS 2021 for k = 1).
%   centrality methods ('degree', 'betweenness', 'closeness', 'eigenvector'):
%       in each cluster, the node with the highest centrality computed on the
%       cluster subgraph (Table I: cluster centrality metrics). Ties: lowest node id.
%   'random': k distinct nodes chosen uniformly at random from the whole network,
%       before/independently of clustering (ESL: "the random designation is done
%       before clusters are created").
% Returns a 1 x k vector of node ids.

if strcmp(method, 'random')
    gateways = randperm(stream, numnodes(G), k);
    return;
end

gateways = zeros(1, k);
for c = 1:k
    nodes = find(labels == c);
    if numel(nodes) == 1
        gateways(c) = nodes;
        continue;
    end
    H = subgraph(G, nodes);
    switch method
        case 'degree'
            score = centrality(H, 'degree');
        case 'betweenness'
            score = centrality(H, 'betweenness');
        case 'closeness'
            score = centrality(H, 'closeness');
        case 'eigenvector'
            score = centrality(H, 'eigenvector');
        otherwise
            error('Unknown gateway method: %s', method);
    end
    score(~isfinite(score)) = -inf;
    [~, idx] = max(score);
    gateways(c) = nodes(idx);
end
end
