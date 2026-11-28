function avg_len = compute_average_hops(paths, length_unit)
% Average route length.
%
% length_unit:
%   'links' (default, legacy 1-mo-sp): number of edges = nodes_in_route - 1.
%   'nodes' (MEJORA-1-mo-sp reporting): number of nodes in the route. The paper's
%       Fig. 3 ("# of hops") is consistently ~1.0 above our link count for all
%       lambda, which matches counting route nodes. This only affects the REPORTED
%       metric; C_i = (#links) * w is unchanged.

if nargin < 2 || isempty(length_unit)
    length_unit = 'links';
end

n = length(paths);
lens = zeros(n, 1);
for i = 1:n
    lens(i) = length(paths{i}) - 1;
end

switch length_unit
    case 'links'
        % keep as is
    case 'nodes'
        lens = lens + 1;
    otherwise
        error('Unknown length_unit: %s', length_unit);
end

avg_len = mean(lens);
end
