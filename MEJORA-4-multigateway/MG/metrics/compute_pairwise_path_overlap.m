function ov = compute_pairwise_path_overlap(path_a, path_b, gateway)
% Overlap = shared nodes, excluding the gateway(s)

if isempty(path_a) || isempty(path_b)
    ov = 0;
    return;
end

a = path_a(~ismember(path_a, gateway));
b = path_b(~ismember(path_b, gateway));

ov = length(intersect(a, b));
end