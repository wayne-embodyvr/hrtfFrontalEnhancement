% Rear-only perceptual distance EQ for already F/B-enhanced SOFA HRTFs.
% Input:  sofaout/CLEAN/*.sofa (read-only)
% Output: sofaout/rearEnhance_xx/*.sofa (new folder; no input overwrite)
% Does NOT repeat or alter the existing F/B enhancement.
% Same EQ applied to both ears: spectral ILD and interaural phase preserved.
% This is NOT a physical conversion from 1.5 m to a farther HRTF.
%
% Requires SOFAload/SOFAsave on MATLAB path.

%% Paths (relative to the current MATLAB working directory)
input_dir = fullfile(pwd, 'CLEAN');
output_root = fullfile(pwd);

%% Rear enhancement parameters
rear_distance_strength    = 1.25;   % 0=off, 0.5=mild, 1=nominal, 1.5=strong
rear_distance_freq_hz     = [0 500 2000 4000 8000 12000 16000 24000];
rear_distance_eq_db       = [0 0 0 -0.5 -1.5 -2.0 -2.0 -2.0];
rear_distance_common_norm = false; % true: one shared stereo energy normalization
skip_zenith               = true;
tol                       = 1e-3;
eps_floor                 = 1e-9;

% Folder label, e.g. rearEnhance_1p0. Change this manually to compare variants.
strength_tag = strrep(sprintf('%.1f', rear_distance_strength), '.', 'p');
output_dir = fullfile(output_root, ['rearEnhance_' strength_tag]);

if ~isfolder(input_dir)
    error('Input folder does not exist: %s', input_dir);
end
if ~isfolder(output_dir)
    mkdir(output_dir);
end
files = dir(fullfile(input_dir, '*.sofa'));
if isempty(files)
    error('No SOFA files found in: %s', input_dir);
end

%% Process each SOFA independently
for ind = 1:numel(files)
    input_path = fullfile(files(ind).folder, files(ind).name);
    output_path = fullfile(output_dir, files(ind).name);
    if isfile(output_path)
        error('Output already exists; refusing to overwrite: %s', output_path);
    end
    sofa = SOFAload(input_path);
    IRs = sofa.Data.IR;
    [N, C, L] = size(IRs);
    fs = sofa.Data.SamplingRate;
    if numel(fs) ~= 1 || fs <= 0
        error('Invalid sampling rate in %s', files(ind).name);
    end
    if size(sofa.SourcePosition, 1) ~= N
        error('SourcePosition and Data.IR dimensions disagree in %s', files(ind).name);
    end
    az_norm = mod(sofa.SourcePosition(:,1) + 180, 360) - 180;
    el_deg = sofa.SourcePosition(:,2);

    % FFT-bin magnitudes: symmetric about Nyquist for real-valued HRIRs.
    freq = (0:L-1) * fs/L;
    f_fold = min(freq, fs-freq);
    % Clamp to provided EQ range, avoiding extrapolation for high sample rates.
    f_query = max(rear_distance_freq_hz(1), ...
                  min(f_fold, rear_distance_freq_hz(end)));
    eq_db = interp1(rear_distance_freq_hz, rear_distance_eq_db, ...
                    f_query, 'pchip');  % [1 x L]

    IRs_new = IRs;
    n_modified = 0;
    for k = 1:N
        if skip_zenith && abs(el_deg(k)-90) < tol
            continue;
        end
        % Full correction at +/-180 deg, none at +/-90 deg or in front.
        w_rear = max(0, -cosd(az_norm(k)));
        if w_rear < tol || rear_distance_strength == 0
            continue;
        end
        gain_db = rear_distance_strength * w_rear * eq_db;
        gain = 10.^(gain_db/20); % same gain for both ears

        ir_before = reshape(IRs(k,:,:), C, L);
        H = fft(ir_before, [], 2);
        ir_after = real(ifft(H .* gain, [], 2));
        if rear_distance_common_norm
            e0 = sum(ir_before(:).^2);
            e1 = sum(ir_after(:).^2);
            ir_after = ir_after * sqrt(e0/max(e1, eps_floor));
        end
        IRs_new(k,:,:) = reshape(ir_after, 1, C, L);
        n_modified = n_modified + 1;
    end

    sofa.Data.IR = IRs_new;
    SOFAsave(output_path, sofa);
    fprintf('%s: %d/%d directions rear-EQ processed -> %s\n', ...
            files(ind).name, n_modified, N, output_path);
end
fprintf('Done. Input untouched: %s\nOutput: %s\n', input_dir, output_dir);
