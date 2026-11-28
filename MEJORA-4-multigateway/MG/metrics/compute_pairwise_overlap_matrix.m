function Delta = compute_pairwise_overlap_matrix(paths, gateway)
% Pairwise overlap matrix Delta between routes
% Delta(i,j) = number of nodes shared by path_i and path_j
% excluding the gateway(s)
%
% This matrix is the basis of the transmission conflicts

n = length(paths);
Delta = zeros(n, n);

for i = 1:n
    for j = i+1:n
        pi = paths{i};
        pj = paths{j};

        if isempty(pi) || isempty(pj)
            ov = 0;
        else
            pi_no_gw = pi(~ismember(pi, gateway));
            pj_no_gw = pj(~ismember(pj, gateway));
            ov = length(intersect(pi_no_gw, pj_no_gw));
        end

        Delta(i, j) = ov;
        Delta(j, i) = ov;
    end
end
end