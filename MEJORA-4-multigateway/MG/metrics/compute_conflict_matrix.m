function Delta = compute_conflict_matrix(paths, gateways, mode)
% Pairwise transmission-conflict factor Delta(i,j) between routes (gateways excluded).
%
% mode:
%   'worst3'        Delta = 3 * delta_ij, delta_ij = number of shared nodes.
%                   Worst case (Saifullah et al.; gaitan2020 Sec. V-A uses Delta = 3
%                   per overlap); same model as MEJORA-1..3.
%   'precise'       Delta = sum_q min(Len_q, 3) over the maximal shared segments q of
%                   the two routes (multigateway ESL 2023, Eq. 4, after Xia et al. 2016:
%                   "after three hops, slots can be reused"). Len_q = number of
%                   shared nodes in segment q [INFERENCE: the paper does not state
%                   the unit of Len].
%   'overlap1'      Delta = delta_ij (one slot per shared node; legacy 1-mo-sp).
% A shared segment is a maximal run of consecutive nodes of route i that are all in
% route j and are also consecutive in route j.

n = numel(paths);
Delta = zeros(n, n);
for i = 1:n
    pi_ = paths{i};
    for j = i + 1:n
        pj = paths{j};
        is_sh_i = ismember(pi_, pj) & ~ismember(pi_, gateways);
        d = sum(is_sh_i);
        if d == 0
            continue;
        end
        switch mode
            case 'worst3'
                v = 3 * d;
            case 'overlap1'
                v = d;
            case 'precise'
                % position of each node of route i inside route j (0 if absent)
                [~, loc_j] = ismember(pi_, pj);
                v = 0;
                run_len = 0;
                for t = 1:numel(pi_)
                    if is_sh_i(t)
                        if run_len > 0 && abs(loc_j(t) - loc_j(t - 1)) == 1 && is_sh_i(t - 1)
                            run_len = run_len + 1;
                        else
                            v = v + min(run_len, 3);
                            run_len = 1;
                        end
                    else
                        v = v + min(run_len, 3);
                        run_len = 0;
                    end
                end
                v = v + min(run_len, 3);
            otherwise
                error('Unknown delta mode: %s', mode);
        end
        Delta(i, j) = v;
        Delta(j, i) = v;
    end
end
end
