function T = generate_periods_harmonic(n, cfg)
% Generates n harmonic periods of the form 2^eta
% with eta drawn uniformly at random in [cfg.eta_min, cfg.eta_max]
%
% As in the paper:
% eta in [4,7] => T in {16, 32, 64, 128}

possible_periods = cfg.period_values;
idx = randi(length(possible_periods), n, 1);
T = possible_periods(idx);
end