function dest = assign_gateways(G, sensors, gateways, labels, mode, stream)
% Destination gateway of each sensor [CAL: the ESL paper does not state it].
%   'nearest' : closest gateway in hops (multi-sink SP; ties -> lowest index).
%   'cluster' : the gateway designated for the sensor's own cluster, i.e.
%               gateways(labels(sensor)). For 'random' designation the k random
%               gateways are matched to clusters 1..k in draw order (no geometry).
%   'random'  : a gateway drawn uniformly at random for each sensor.
% Routing is then global hop-count SP on the whole graph to that gateway.

n = numel(sensors);
switch mode
    case 'nearest'
        D = distances(G, sensors, gateways);
        [~, idx] = min(D, [], 2);
        dest = gateways(idx);
    case 'cluster'
        dest = gateways(labels(sensors));
    case 'random'
        dest = gateways(randi(stream, numel(gateways), n, 1));
    otherwise
        error('Unknown assignment mode: %s', mode);
end
dest = dest(:);
end
