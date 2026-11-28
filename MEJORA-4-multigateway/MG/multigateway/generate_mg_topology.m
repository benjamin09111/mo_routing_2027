function G = generate_mg_topology(N, density, mode, stream)
% Random connected topology as in the multigateway papers: "sparse uniformly
% distributed binary random matrix of N x N" with target density d
% (ESL 2023 Sec. V-A; WFCS 2021 Sec. IV-A). Same generator family as the NG-RES
% dataset of MEJORA-1 (sprand + spones).
%
% mode (how the random matrix becomes an undirected graph) [INFERENCE, calibrated]:
%   'triu' upper triangle mirrored: each pair is linked with probability ~d
%          (same as MEJORA-1 / 4-multigateway).
%   'or'   A | A': each pair is linked with probability ~1-(1-d)^2 ~ 2d.
% Connectivity is forced by linking every extra component to the main one.
% All random draws come from stream (reproducible, independent of the global rng).

A = rand(stream, N, N) < density;   % uniform sparse binary matrix (sprand+spones equivalent)
A(1:N + 1:end) = false;
switch mode
    case 'triu'
        A = triu(A, 1);
        A = A | A';
    case 'or'
        A = A | A';
    otherwise
        error('Unknown topology mode: %s', mode);
end
G = graph(A);

bins = conncomp(G);
while max(bins) > 1
    main_nodes = find(bins == 1);
    for c = 2:max(bins)
        comp = find(bins == c);
        u = main_nodes(randi(stream, numel(main_nodes)));
        v = comp(randi(stream, numel(comp)));
        G = addedge(G, u, v);
    end
    bins = conncomp(G);
end
end
