function sensors = select_sensors(G, gateway, n)
% Selects n distinct sensors uniformly at random (randperm, no repetition),
% excluding the gateway. Note: randi could repeat nodes; randperm cannot.
% The gateway's neighbours are NOT excluded (an older comment said so).

N = numnodes(G);
all_nodes = 1:N;
potential = setdiff(all_nodes, gateway);

idx = randperm(numel(potential), n);
sensors = potential(idx);
end
