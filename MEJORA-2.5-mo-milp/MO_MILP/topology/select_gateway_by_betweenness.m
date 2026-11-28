function gateway = select_gateway_by_betweenness(G)
% Gateway = node with maximum betweenness centrality
gateway = select_gateway(G, 'betweenness');
end
