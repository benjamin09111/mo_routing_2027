function topology = get_topology_from_dataset(cfg, lambda, trial_idx)
% Loads one topology from the previously generated dataset.

persistent loaded_data;
this_file = mfilename('fullpath');
if isempty(this_file)
    project_root = pwd;
else
    this_dir = fileparts(this_file);
    project_root = fileparts(this_dir);
end

dataset_path = fullfile(project_root, 'dataset_topologies.dat');
if ~exist(dataset_path, 'file')
    alt_path = which('dataset_topologies.dat');
    if ~isempty(alt_path) && exist(alt_path, 'file')
        dataset_path = alt_path;
    elseif exist(fullfile(pwd, 'dataset_topologies.dat'), 'file')
        dataset_path = fullfile(pwd, 'dataset_topologies.dat');
    end
end

if isempty(loaded_data) || ~isfield(loaded_data, 'topologies_data')
    if exist(dataset_path, 'file')
        loaded_data = load(dataset_path, '-mat');
    else
        fprintf('Dataset not found in %s. Generating it...\n', dataset_path);
        generate_topology_dataset(cfg);
        if exist(dataset_path, 'file')
            loaded_data = load(dataset_path, '-mat');
        elseif exist(fullfile(pwd, 'dataset_topologies.dat'), 'file')
            loaded_data = load(fullfile(pwd, 'dataset_topologies.dat'), '-mat');
        else
            error('No se pudo crear o cargar dataset_topologies.dat.');
        end
    end
end

if isfield(cfg, 'num_tests')
    if ~isfield(loaded_data, 'K') || loaded_data.K < cfg.num_tests || ~isfield(loaded_data, 'N') || loaded_data.N ~= cfg.N
        fprintf('Dataset desactualizado (K=%d, requerido=%d). Regenerando...\n', loaded_data.K, cfg.num_tests);
        generate_topology_dataset(cfg);
        loaded_data = load(dataset_path, '-mat');
    end
end

if trial_idx < 1 || trial_idx > loaded_data.K
    error('trial_idx=%d out of range. The dataset has K=%d topologies per lambda.', trial_idx, loaded_data.K);
end

lambda_idx = find(loaded_data.lambdas == lambda, 1);
if isempty(lambda_idx)
    error('Lambda %d not found in the dataset.', lambda);
end

topology = loaded_data.topologies_data{lambda_idx, trial_idx};
end
