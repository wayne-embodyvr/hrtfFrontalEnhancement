% Front enhancement for HRTFs (dB-domain)
% For each frontal source position p (azimuth in (-90, 90) deg, elevation
% != +90), find its back mirror across the coronal plane. Boost the front
% magnitude by g times the front/back log-magnitude difference:
%
%   new_front_dB  = front_dB + g * (front_dB - back_dB)
%   new_front_mag = mag_front * (mag_front / mag_back)^g
%
% Per-bin boost is capped at max_boost_db to avoid blow-up at deep notches
% in the back HRTF. After enhancement each modified IR is rescaled to its
% original per-ear energy, preserving overall loudness. Phase is
% preserved (front's own phase). Back-half positions, the zenith
% (el = +90), and the interaural axis (az = ±90) are left unchanged.
%
% If a frontal position's back mirror is missing from the grid, the mirror
% IR is generated with interpolateHRTF (Audio Toolbox). Saves over original.

%% load all sofa files
d = dir(fullfile(pwd, '/CLEAN/*.sofa'));

%% process each file
tol           = 1e-3;
g             = 3;     % dB-domain enhancement gain on (front_dB - back_dB)
max_boost_db  = 20;    % cap on per-bin boost (dB) to limit blow-up at deep back notches
max_boost_lin = 10^(max_boost_db / 20);
eps_floor     = 1e-9;

%% boost-diagnostic positions: [az_norm, el] in degrees
target_positions = [0, 0; 30, 0; -30, 0];
target_labels    = {'(0,0)', '(+30,0)', '(-30,0)'};
n_targets        = size(target_positions, 1);

for ind = 1:numel(d)
    hrtfData = SOFAload(fullfile([d(ind).folder, '/', d(ind).name]));

    SP = hrtfData.SourcePosition;
    az_deg = mod(SP(:,1), 360);    % normalize to [0, 360) for interpolateHRTF
    el_deg = SP(:,2);

    % normalized to [-180, 180] for partitioning
    az_norm = mod(az_deg + 180, 360) - 180;

    IRs = hrtfData.Data.IR;
    [N, C, L] = size(IRs);
    IRs_new = IRs;

    %% find indices of monitored positions in the data grid
    target_idx = nan(n_targets, 1);
    for t = 1:n_targets
        idx = find(abs(az_norm - target_positions(t,1)) < tol & ...
                   abs(el_deg  - target_positions(t,2)) < tol, 1);
        if ~isempty(idx)
            target_idx(t) = idx;
        end
    end
    boost_log = nan(n_targets, C, L);   % per-target [C x L] boost (linear)

    %% pass 1: classify each frontal position's mirror status
    % mirror_idx(k):  >0 = grid index of back mirror, 0 = needs interpolation,
    %                 -1 = skip (back hemisphere / zenith / interaural axis)
    mirror_idx = zeros(N, 1);
    mirror_pos_360 = zeros(N, 2);

    for k = 1:N
        is_frontal = az_norm(k) >= -90 + tol && az_norm(k) <= 90 - tol;
        is_zenith  = abs(el_deg(k) - 90) < tol;

        if ~is_frontal || is_zenith
            mirror_idx(k) = -1;
            mirror_pos_360(k, :) = [mod(180 - az_deg(k), 360), el_deg(k)];
            continue;
        end

        mirror_az_n = mod((180 - az_norm(k)) + 180, 360) - 180;
        match = find(abs(az_norm - mirror_az_n) < tol & ...
                     abs(el_deg - el_deg(k)) < tol, 1);

        if isempty(match)
            mirror_idx(k) = 0;
        elseif match == k
            mirror_idx(k) = -1;
        else
            mirror_idx(k) = match;
        end

        mirror_pos_360(k, :) = [mod(180 - az_deg(k), 360), el_deg(k)];
    end

    %% pass 2: batch interpolate any missing back mirrors
    need_interp = find(mirror_idx == 0);
    interp_IRs = [];
    if ~isempty(need_interp)
        interp_IRs = interpolateHRTF(IRs, [az_deg, el_deg], ...
                                     mirror_pos_360(need_interp, :));
    end
    interp_lookup = zeros(N, 1);
    interp_lookup(need_interp) = 1:numel(need_interp);

    %% pass 3: enhance frontal magnitudes
    n_grid = 0; n_interp = 0; n_skip = 0;
    for k = 1:N
        if mirror_idx(k) == -1
            n_skip = n_skip + 1;
            continue;
        end

        if mirror_idx(k) > 0
            mirror_ir = squeeze(IRs(mirror_idx(k), :, :));     % [C x L]
            n_grid = n_grid + 1;
        else
            mirror_ir = squeeze(interp_IRs(interp_lookup(k), :, :));   % [C x L]
            n_interp = n_interp + 1;
        end

        own_ir = squeeze(IRs(k, :, :));    % [C x L]

        H_own = fft(own_ir, [], 2);
        H_mir = fft(mirror_ir, [], 2);

        mag_own = abs(H_own);
        mag_mir = abs(H_mir);

        % dB-domain boost: new_mag = mag_own * (mag_own / mag_mir)^g, capped
        ratio = mag_own ./ max(mag_mir, eps_floor);
        boost = min(ratio.^g, max_boost_lin);
        new_mag = mag_own .* boost;

        % log boost for monitored positions
        t_match = find(target_idx == k, 1);
        if ~isempty(t_match)
            boost_log(t_match, :, :) = boost;
        end

        new_ir = real(ifft(new_mag .* exp(1j*angle(H_own)), [], 2));

        % per-ear energy normalization: preserve original IR energy
        orig_energy = sum(own_ir.^2, 2);                            % [C x 1]
        new_energy  = sum(new_ir.^2, 2);                            % [C x 1]
        scale = sqrt(orig_energy ./ max(new_energy, eps_floor));    % [C x 1]
        new_ir = new_ir .* scale;

        IRs_new(k, :, :) = reshape(new_ir, 1, C, L);
    end

    fprintf(['%s: %d frontal positions enhanced (%d via grid mirror, ' ...
             '%d via interpolation), %d unchanged (back/zenith/interaural)\n'], ...
            d(ind).name, n_grid + n_interp, n_grid, n_interp, n_skip);

    %% plot boost magnitudes only for selected SOFA files
    do_plot = endsWith(d(ind).name, '_CF17.sofa') || ...
              endsWith(d(ind).name, '_originalIR.sofa');
    if do_plot
        fs = hrtfData.Data.SamplingRate;
        freq = (0:L-1) * (fs / L);
        plot_bins = 2:floor(L/2) + 1;   % skip DC, plot up to Nyquist

        figure('Name', sprintf('boost: %s', d(ind).name));
        for ch = 1:C
            subplot(C, 1, ch);
            valid = false(n_targets, 1);
            for t = 1:n_targets
                if isnan(target_idx(t)), continue; end
                b_db = 20 * log10(squeeze(boost_log(t, ch, :)));
                semilogx(freq(plot_bins), b_db(plot_bins), 'LineWidth', 1.2);
                hold on;
                valid(t) = true;
            end
            grid on;
            xlabel('frequency (Hz)');
            ylabel('boost (dB)');
            title(sprintf('%s — ear %d', d(ind).name, ch), 'Interpreter', 'none');
            if any(valid)
                legend(target_labels(valid), 'Location', 'best');
            end
            xlim([200, 20000]);
        end
    end

    %%
    hrtfData.Data.IR = IRs_new;
    SOFAsave([d(ind).folder, '/', d(ind).name], hrtfData);
end
