function labels = njw_spectral_clustering(G, k, stream, num_restarts)
% Ng-Jordan-Weiss spectral clustering (ESL 2023, Algorithm 1; Ng et al., NIPS 2001).
%   1. U = first k eigenvectors (smallest eigenvalues) of Lnorm = D^-1/2 L D^-1/2.
%   2. Normalize each row of U to unit length.
%   3. k-means on the rows (k-means++ seeding, num_restarts runs, lowest inertia).
% Only the adjacency matrix is used (position-agnostic). k = 1 returns one cluster.
% Every cluster is non-empty (k-means keeps k centroids; empty ones are re-seeded).

N = numnodes(G);
if k == 1
    labels = ones(N, 1);
    return;
end
if nargin < 4
    num_restarts = 10;
end

A = full(adjacency(G));
deg = sum(A, 2);
Dm = diag(1 ./ sqrt(deg));
Lnorm = Dm * (diag(deg) - A) * Dm;
Lnorm = (Lnorm + Lnorm') / 2;
[V, E] = eig(Lnorm);
[~, order] = sort(diag(E), 'ascend');
U = V(:, order(1:k));
U = U ./ max(sqrt(sum(U .^ 2, 2)), eps);

best_inertia = inf;
labels = ones(N, 1);
for r = 1:num_restarts
    [lab, inertia] = kmeans_pp(U, k, stream);
    if inertia < best_inertia
        best_inertia = inertia;
        labels = lab;
    end
end
end

function [labels, inertia] = kmeans_pp(X, k, stream)
N = size(X, 1);
C = zeros(k, size(X, 2));
C(1, :) = X(randi(stream, N), :);
for c = 2:k
    d2 = min(pdist2_sq(X, C(1:c - 1, :)), [], 2);
    if sum(d2) <= 0
        C(c, :) = X(randi(stream, N), :);
    else
        p = cumsum(d2) / sum(d2);
        C(c, :) = X(find(rand(stream) <= p, 1, 'first'), :);
    end
end
labels = zeros(N, 1);
for it = 1:200
    D = pdist2_sq(X, C);
    [dmin, new_labels] = min(D, [], 2);
    for c = 1:k
        members = new_labels == c;
        if any(members)
            C(c, :) = mean(X(members, :), 1);
        else
            [~, far] = max(dmin);          % re-seed an empty cluster with the farthest point
            C(c, :) = X(far, :);
            new_labels(far) = c;
            dmin(far) = 0;
        end
    end
    if isequal(new_labels, labels)
        break;
    end
    labels = new_labels;
end
D = pdist2_sq(X, C);
inertia = sum(D(sub2ind(size(D), (1:N)', labels)));
end

function D = pdist2_sq(X, C)
D = sum(X .^ 2, 2) + sum(C .^ 2, 2)' - 2 * X * C';
D = max(D, 0);
end
