function cfg = config_mo_aco()
% Configuration of MEJORA-3-mo-aco: corrected MO of MEJORA-1-mo-sp + an Ant
% Colony System (ACS) refinement stage that minimizes node overlaps.
%
% Network, flow and demand model: identical to MEJORA-1-mo-sp (config_ngres).
% MO uses psi = lambda / N, as in the paper and in MEJORA-1.
%
% ACO references (PDFs in the project root):
%   [AS]  Dorigo, Maniezzo, Colorni, "The Ant System: Optimization by a colony of
%         cooperating agents", IEEE Trans. SMC-B 26(1), 1996.
%   [ACS] Dorigo, Gambardella, "Ant Colony System: A Cooperative Learning Approach
%         to the Traveling Salesman Problem", IEEE Trans. Evol. Comput. 1(1), 1997.

cfg = config_ngres();

% ---------------------------------------------------------------------------
% Candidate routes per flow (the ACO search space)
% ---------------------------------------------------------------------------
% Every flow gets a small set of candidate routes; the ants choose one per flow.
% Sources: (a) the routes MO visited along its k_max iterations (its search
% trajectory), (b) congestion-aware Dijkstra routes that avoid nodes used by the
% other flows (node cost = mu * number of other flows on the node), (c) randomized
% versions of (b) for diversity, (d) the exact best response of the flow to the
% MO solution. During the run the local search adds new best-response routes.
% Calibrated on topologies 1-10 (pilot); see README.md.
cfg.aco.cand_mu = [0.5, 1, 2, 4, 8, 16];   % congestion weights for (b)
cfg.aco.cand_random = 10;                 % randomized congestion-aware routes per flow (diversity)
cfg.aco.cand_noise = 0.5;                 % multiplicative edge-weight noise U(1, 1+noise) for those routes
cfg.aco.max_candidates = 20;              % cap per flow of the initial set (MO and SP routes always kept)
cfg.aco.max_extra_hops = 2;               % hop budget: links <= links_SP + this (Inf = no cap)

% ---------------------------------------------------------------------------
% Ant Colony System parameters ([ACS], Sec. III; defaults of Sec. III-D)
% ---------------------------------------------------------------------------
cfg.aco.num_ants = 10;        % ants per iteration ([ACS]: m = 10)
cfg.aco.max_iter = 60;        % ACO iterations (cycles)
cfg.aco.stall_iter = 20;      % stop if the best-so-far does not improve in this many iterations
cfg.aco.alpha = 1;            % pheromone exponent ([AS] Eq. 4; [ACS] uses 1)
cfg.aco.beta = 2;             % heuristic exponent ([ACS]: beta = 2)
cfg.aco.q0 = 0.9;             % exploitation probability, pseudo-random-proportional rule ([ACS] Eq. 3)
cfg.aco.rho = 0.1;            % global evaporation, best-so-far update ([ACS] Eq. 4)
cfg.aco.xi = 0.1;             % local update rate ([ACS] Eq. 5)
cfg.aco.hop_gamma = 1;        % heuristic hop term: eta = (1/(1+dOmega)) * (h_min/h)^hop_gamma
cfg.aco.local_search = 'all'; % 'all' ants, 'iter_best' or 'none' (1-flip descent, analog of ACS-3-opt)
cfg.aco.ls_max_passes = 10;   % max sweeps of the 1-flip local search
cfg.aco.best_response = true; % local search also uses the exact best route on the graph (grows candidates)

% Slack values for the overlap/hops trade-off analysis (empty = skip).
cfg.aco.slack_sweep = [];
end
