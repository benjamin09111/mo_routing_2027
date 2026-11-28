function [best_paths, info] = run_mo_aco_routing(cand, gateway, aco, stream, A)
% MO+ACO: Ant Colony System over the candidate routes of each flow.
%
% Problem: choose one candidate route per flow so that the total node overlap
%   Omega = sum_{i<j} |phi_i ∩ phi_j|  (gateway excluded)
% is minimal; ties are broken by the total number of hops.
% With u(v) = number of chosen routes that use node v, Omega = sum_v u(v)(u(v)-1)/2,
% and adding route c to a partial solution increases Omega by M(c,:) * u.
%
% ACO principles used (references in config_mo_aco.m):
%   - Solution construction by ants guided by pheromone tau and heuristic eta,
%     P ~ tau^alpha * eta^beta  ([AS] Eq. 4).
%   - Pseudo-random-proportional rule: with probability q0 take the best option,
%     otherwise sample it with the probabilities above ([ACS] Eq. 3).
%   - Local pheromone update after each choice, tau <- (1-xi) tau + xi tau0,
%     which makes ants diversify ([ACS] Eq. 5).
%   - Global update only on the best-so-far solution,
%     tau <- (1-rho) tau + rho / (1 + Omega_best)  ([ACS] Eq. 4).
%   - Local search on the ant solutions (1-flip descent: re-route one flow at a
%     time to its least-overlapping candidate), analog of ACS-3-opt ([ACS] Sec. V).
%     If aco.best_response is true, the descent also computes the exact best
%     route of the flow on the whole graph (best_response_route, within its hop
%     budget); a strictly better route is added to the flow's candidate set
%     (with pheromone tau0), so the ants' search space grows during the run.
%   - Seeding with the heuristic solution: MO is the initial best-so-far, and
%     tau0 = 1 / (n (1 + Omega_MO)), analog of tau0 = 1/(n L_nn) in [ACS] Sec. III-D
%     (L_nn = tour of the nearest-neighbour heuristic).
% The returned solution is never worse than MO (MO is candidate 1 of every flow).
%
% Inputs: cand (from build_candidate_paths), gateway, aco (cfg.aco), stream (RandStream),
%         A (N x N logical adjacency, needed if aco.best_response).
% Outputs: best_paths (n x 1 cell), info struct (omega, omega_mo, hops, iter_found,
%          iters_run, improved, omega_trace, num_candidates).

n = numel(cand);
N = size(cand(1).M, 2);
K = arrayfun(@(c) numel(c.paths), cand);

% MO solution = candidate 1 of every flow.
a_best = ones(n, 1);
[omega_best, hops_best] = evaluate(a_best, cand, N);
omega_mo = omega_best;

info.omega_mo = omega_mo;
info.num_candidates = K;   % initial set sizes
info.iter_found = 0;
info.iters_run = 0;
info.omega_trace = omega_best;

if omega_best == 0 || (all(K == 1) && ~aco.best_response)
    [best_paths, info] = finish(a_best, omega_best, hops_best, cand, info);
    return;
end

tau0 = 1 / (n * (1 + omega_mo));
tau = arrayfun(@(k) tau0 * ones(k, 1), K, 'UniformOutput', false);
tau = global_update(tau, a_best, aco.rho, 1 / (1 + omega_best));   % elitist seed: MO

if aco.max_iter == 0
    % Ablation mode: no ants, only the local search applied to the MO solution.
    [a_best, cand] = local_search(a_best, cand, tau, tau0, N, aco, A, gateway, stream);
    [omega_best, hops_best] = evaluate(a_best, cand, N);
    [best_paths, info] = finish(a_best, omega_best, hops_best, cand, info);
    return;
end

stall = 0;
omega_trace = zeros(1, aco.max_iter + 1);
omega_trace(1) = omega_best;

for it = 1:aco.max_iter
    iter_a = zeros(n, aco.num_ants);
    iter_omega = zeros(1, aco.num_ants);
    iter_hops = zeros(1, aco.num_ants);

    for ant = 1:aco.num_ants
        a = zeros(n, 1);
        u = zeros(N, 1);
        for i = randperm(stream, n)
            d_omega = cand(i).M * u;
            eta = (1 ./ (1 + d_omega)) .* (min(cand(i).hops) ./ cand(i).hops) .^ aco.hop_gamma;
            score = (tau{i} .^ aco.alpha) .* (eta .^ aco.beta);
            if rand(stream) < aco.q0
                best = find(score == max(score));
                c = best(randi(stream, numel(best)));
            else
                c = roulette(score, stream);
            end
            a(i) = c;
            u = u + cand(i).M(c, :)';
            tau{i}(c) = (1 - aco.xi) * tau{i}(c) + aco.xi * tau0;   % local update
        end

        if strcmp(aco.local_search, 'all')
            [a, cand, tau] = local_search(a, cand, tau, tau0, N, aco, A, gateway, stream);
        end
        [iter_omega(ant), iter_hops(ant)] = evaluate(a, cand, N);
        iter_a(:, ant) = a;
    end

    [~, order] = sortrows([iter_omega', iter_hops'], [1, 2]);
    ib = order(1);
    a_ib = iter_a(:, ib);
    omega_ib = iter_omega(ib);
    hops_ib = iter_hops(ib);
    if strcmp(aco.local_search, 'iter_best')
        [a_ib, cand, tau] = local_search(a_ib, cand, tau, tau0, N, aco, A, gateway, stream);
        [omega_ib, hops_ib] = evaluate(a_ib, cand, N);
    end

    if omega_ib < omega_best || (omega_ib == omega_best && hops_ib < hops_best)
        a_best = a_ib;
        omega_best = omega_ib;
        hops_best = hops_ib;
        info.iter_found = it;
        stall = 0;
    else
        stall = stall + 1;
    end

    tau = global_update(tau, a_best, aco.rho, 1 / (1 + omega_best));
    omega_trace(it + 1) = omega_best;
    info.iters_run = it;

    if omega_best == 0 || stall >= aco.stall_iter
        break;
    end
end

info.omega_trace = omega_trace(1:info.iters_run + 1);
[best_paths, info] = finish(a_best, omega_best, hops_best, cand, info);
end

% ---------------------------------------------------------------------------
function [omega, hops] = evaluate(a, cand, N)
% Total node overlap and total hops of assignment a.
u = zeros(N, 1);
hops = 0;
for i = 1:numel(a)
    u = u + cand(i).M(a(i), :)';
    hops = hops + cand(i).hops(a(i));
end
omega = sum(u .* (u - 1)) / 2;
end

function [a, cand, tau] = local_search(a, cand, tau, tau0, N, aco, A, gateway, stream)
% 1-flip descent: move one flow at a time to the candidate with the fewest
% overlaps with all the other flows (ties: fewer hops); repeat until no move
% improves (Omega, hops) lexicographically. With aco.best_response, the exact
% best route on the graph is also considered and added to the candidates.
max_passes = aco.ls_max_passes;
n = numel(a);
u = zeros(N, 1);
for i = 1:n
    u = u + cand(i).M(a(i), :)';
end
for pass = 1:max_passes
    improved = false;
    for i = randperm(stream, n)
        u_others = u - cand(i).M(a(i), :)';
        ov = cand(i).M * u_others;
        cur = a(i);
        [~, best] = sortrows([ov, cand(i).hops], [1, 2]);
        c = best(1);
        if aco.best_response
            [p, cost, h] = best_response_route(A, u_others, cand(i).source, cand(i).dest, cand(i).hop_cap);
            if ~isempty(p) && (cost < ov(c) || (cost == ov(c) && h < cand(i).hops(c)))
                row = zeros(1, N);
                row(p(~ismember(p, gateway))) = 1;
                cand(i).paths{end + 1} = p;
                cand(i).M(end + 1, :) = row;
                cand(i).hops(end + 1, 1) = h;
                tau{i}(end + 1, 1) = tau0;
                c = numel(cand(i).paths);
                ov(c) = cost;
            end
        end
        if ov(c) < ov(cur) || (ov(c) == ov(cur) && cand(i).hops(c) < cand(i).hops(cur))
            a(i) = c;
            improved = true;
        end
        u = u_others + cand(i).M(a(i), :)';
    end
    if ~improved
        break;
    end
end
end

function tau = global_update(tau, a, rho, deposit)
for i = 1:numel(a)
    tau{i}(a(i)) = (1 - rho) * tau{i}(a(i)) + rho * deposit;
end
end

function c = roulette(score, stream)
p = cumsum(score) / sum(score);
c = find(rand(stream) <= p, 1, 'first');
if isempty(c)
    c = numel(score);
end
end

function [best_paths, info] = finish(a, omega, hops, cand, info)
n = numel(a);
best_paths = cell(n, 1);
for i = 1:n
    best_paths{i} = cand(i).paths{a(i)};
end
info.omega = omega;
info.hops = hops;
info.improved = omega < info.omega_mo;
info.num_candidates_final = arrayfun(@(c) numel(c.paths), cand);
info.assignment = a;
end
