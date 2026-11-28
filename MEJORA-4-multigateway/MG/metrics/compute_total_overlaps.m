function omega = compute_total_overlaps(paths, gateway)
% Omega = sum over route pairs of the number of shared nodes
% Gateway(s) excluded (MEJORA-4: gateway may be a vector), consistent with Delta_ij and the reference

omega = 0;

for i = 1:length(paths)
    for j = i+1:length(paths)
        shared = intersect(paths{i}(~ismember(paths{i}, gateway)), paths{j}(~ismember(paths{j}, gateway)));
        omega = omega + length(shared);
    end
end
end
