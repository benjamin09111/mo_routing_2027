function paths = yen_k_shortest_paths(A, source, target, K, max_links)
% K shortest loopless paths in hop count (Yen's algorithm).
%
% Reference: J. Y. Yen, "Finding the k shortest loopless paths in a network",
% Management Science 17(11):712-716, 1971. Description followed: deviation
% paradigm as summarised in Yu et al. (arXiv:2312.12687, Sec. 5.3.1): the
% (k+1)-th path is the shortest among the deviation paths of the k-th path;
% each deviation path = root (prefix of the k-th path up to the deviation node)
% + spur (shortest path from the deviation node to the target, with the next
% edge of every already-found path sharing that root removed and the root
% nodes, except the deviation node, removed).
%
% Inputs:
%   A          N x N logical adjacency (undirected, no self loops)
%   source     source node
%   target     target node (gateway)
%   K          maximum number of paths
%   max_links  only paths with at most this many links are returned (Inf = no cap)
% Output:
%   paths      1 x k cell of node sequences (source ... target), k <= K, in
%              non-decreasing number of links. Ties in length are resolved
%              deterministically: BFS takes the lowest-id predecessor, and among
%              candidate deviation paths of equal length the lexicographically
%              smallest node sequence is taken first.

if nargin < 5
    max_links = Inf;
end
paths = {};
first = bfs_path(A, source, target, false(size(A, 1), 1), false(size(A)));
if isempty(first) || numel(first) - 1 > max_links
    return;
end
paths{1} = first;
keys = {sprintf('%d,', first)};
B = {};        % candidate pool
Bkeys = {};

for k = 2:K
    prev = paths{k - 1};
    for j = 1:numel(prev) - 1
        spur_node = prev(j);
        root = prev(1:j);
        blocked_edges = false(size(A));
        for p = 1:numel(paths)
            q = paths{p};
            if numel(q) > j && isequal(q(1:j), root)
                blocked_edges(q(j), q(j + 1)) = true;
                blocked_edges(q(j + 1), q(j)) = true;
            end
        end
        blocked_nodes = false(size(A, 1), 1);
        blocked_nodes(root(1:end - 1)) = true;
        spur = bfs_path(A, spur_node, target, blocked_nodes, blocked_edges);
        if isempty(spur)
            continue;
        end
        cand = [root(1:end - 1), spur];
        if numel(cand) - 1 > max_links
            continue;
        end
        key = sprintf('%d,', cand);
        if any(strcmp(key, keys)) || any(strcmp(key, Bkeys))
            continue;
        end
        B{end + 1} = cand; %#ok<AGROW>
        Bkeys{end + 1} = key; %#ok<AGROW>
    end
    if isempty(B)
        break;
    end
    % Shortest candidate; ties: lexicographically smallest node sequence.
    lens = cellfun(@numel, B);
    best = find(lens == min(lens));
    if numel(best) > 1
        best = best(lex_min(B(best)));
    end
    paths{end + 1} = B{best}; %#ok<AGROW>
    keys{end + 1} = Bkeys{best}; %#ok<AGROW>
    B(best) = [];
    Bkeys(best) = [];
end
end

% ---------------------------------------------------------------------------
function path = bfs_path(A, s, t, blocked_nodes, blocked_edges)
% Fewest-hop path from s to t avoiding blocked nodes and edges. Nodes are
% expanded in increasing id within each BFS layer, so every node keeps the
% lowest-id predecessor among those at the previous layer (deterministic).
N = size(A, 1);
pred = zeros(N, 1);
seen = false(N, 1);
seen(s) = true;
seen(blocked_nodes) = true;
seen(s) = true;
frontier = s;
found = (s == t);
while ~isempty(frontier) && ~found
    next = [];
    for u = sort(frontier(:))'
        nb = find(A(u, :) & ~blocked_edges(u, :));
        for v = nb
            if ~seen(v)
                seen(v) = true;
                pred(v) = u;
                next(end + 1) = v; %#ok<AGROW>
                if v == t
                    found = true;
                end
            end
        end
    end
    frontier = next;
end
if ~found
    path = [];
    return;
end
path = t;
while path(1) ~= s
    path = [pred(path(1)), path]; %#ok<AGROW>
end
end

function idx = lex_min(C)
% Index of the lexicographically smallest numeric vector in C (equal lengths).
M = cell2mat(C(:));
[~, order] = sortrows(M);
idx = order(1);
end
