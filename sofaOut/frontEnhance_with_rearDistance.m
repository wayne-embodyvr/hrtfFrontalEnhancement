% Front (and optional back) enhancement for HRTFs using a precomputed
% F/B-diff min-phase SOFA. The reference SOFA's IRs are min-phase filters
% whose magnitude spectra IS the front/back log-magnitude ratio of a
% population average. For each frontal data position p, interpolate the
% diff IR onto p, FFT, and use |H_diff(f)| as the per-bin boost:
%
%   boost(f)      = |H_diff(f)|^g                    (capped at max_boost_db)
%   new_data_mag  = |H_data_front(f)| * boost(f)
%
% When FB_both_enhance = 1, the effective exponent and cap are HALVED
% (g_eff = g/2, cap_eff = max_boost_db/2), and the resulting boost is
% applied to the front while 1/boost is applied at the back mirror. This
% splits the dB delta evenly so the total front-vs-back contrast change
% matches the front-only mode at the same g / max_boost_db settings.
%
% Phase is preserved (data's own phase). After enhancement each modified
% IR is rescaled to its original per-ear energy. The zenith (el = +90)
% and the interaural axis (az = ±90) are always left unchanged.
% Requires Audio Toolbox. Saves over original.

%% load precomputed F/B-diff min-phase SOFA
hrtfFBdiff  = SOFAload('HUTUBS_FBdiff_avg_minphase.sofa');
fb_pos_raw  = hrtfFBdiff.SourcePosition;
fb_az_deg   = mod(fb_pos_raw(:,1), 360);
fb_el_deg   = fb_pos_raw(:,2);
fb_IRs      = hrtfFBdiff.Data.IR;

%% match diff IR length to data length by truncation (fs is unchanged).
% `resample` would rate-convert and shift the FFT bin frequencies, so we
% just truncate/zero-pad. Min-phase IRs are front-loaded so a tail trim
% loses negligible spectral information.
L_target = 200;
[M_fb, C_fb, L_fb] = size(fb_IRs);
if L_fb > L_target
    fb_IRs = fb_IRs(:, :, 1:L_target);
elseif L_fb < L_target
    fb_IRs = cat(3, fb_IRs, zeros(M_fb, C_fb, L_target - L_fb));
end

%% load all data sofa files
d = dir(fullfile(pwd, '/CLEAN/*.sofa'));

%% parameters
tol                     = 1e-3;
g                       = 2;     % dB-domain gain on the precomputed front/back diff
max_boost_db            = 20;    % cap on per-bin boost (dB)
max_boost_lin           = 10^(max_boost_db / 20);
eps_floor               = 1e-9;
hi_split_hz             = 15000; % above this, use data's own (0,0) f/b diff instead of ref
directional_enhancement = 1;     % 1 = scale boost by cos(azi), 0 = uniform across frontal
FB_both_enhance         = 1;     % 1 = also apply 1/boost (subtraction in dB) at back mirrors
HF_cutOff               = 1;     % 1 = force 0 dB boost above hi_split_hz (overrides data-diff splice)

%% rear distance enhancement (applied AFTER all existing F/B modifications)
% Perceptual distance EQ, NOT a physical 1.5m-to-far-field HRTF conversion.
% Both ears receive the SAME frequency response: preserves ILD and original
% phase/ITD. Rear weighting: max(0,-cosd(azimuth)); front remains unchanged.
rear_distance_enable       = 1;
rear_distance_strength     = 1.0;  % 0=off, 0.5=mild, 1=nominal, 1.5=stronger
rear_distance_freq_hz      = [0 500 2000 4000 8000 12000 16000 24000];
rear_distance_eq_db        = [0 0 0 -0.5 -1.5 -2.0 -2.0 -2.0];
rear_distance_common_norm  = 0;    % 0=keep attenuation; 1=joint stereo energy norm

%% boost-diagnostic positions: [az_norm, el] in degrees
target_positions = [0, 0; 30, 0; -30, 0; 60, 0; -60, 0];
target_labels    = {'(0,0)', '(+30,0)', '(-30,0)', '(+60,0)', '(-60,0)'};
n_targets        = size(target_positions, 1);

%% process each file
for ind = 1:numel(d)
    hrtfData = SOFAload(fullfile([d(ind).folder, '/', d(ind).name]));

    SP = hrtfData.SourcePosition;
    az_deg = mod(SP(:,1), 360);    % [0, 360) for interpolateHRTF
    el_deg = SP(:,2);

    az_norm = mod(az_deg + 180, 360) - 180;  % [-180, 180] for partitioning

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

    %% interpolate FBdiff IRs onto the data grid
    % fb_at_data(k, :, :) is the diff IR co-located with data position k
    fb_at_data = interpolateHRTF(fb_IRs, [fb_az_deg, fb_el_deg], ...
                                 [az_deg, el_deg]);

    %% data-derived f/b diff at (0,0): used to replace ref above hi_split_hz
    fs   = hrtfData.Data.SamplingRate;
    freq = (0:L-1) * (fs / L);
    hi_mask = (freq >= hi_split_hz) & (freq <= fs - hi_split_hz);  % symmetric

    idx_front_00 = find(abs(az_norm) < tol & abs(el_deg) < tol, 1);
    idx_back_180 = find(abs(abs(az_norm) - 180) < tol & abs(el_deg) < tol, 1);
    if ~isempty(idx_front_00) && ~isempty(idx_back_180)
        H_data_front_00 = fft(squeeze(IRs(idx_front_00, :, :)), [], 2);  % [C x L]
        H_data_back_180 = fft(squeeze(IRs(idx_back_180, :, :)), [], 2);  % [C x L]
        data_hi_diff = abs(H_data_front_00) ./ max(abs(H_data_back_180), eps_floor);
        have_data_hi = true;
    else
        have_data_hi = false;
        fprintf('%s: (0,0) or (180,0) not found — using reference for all freqs\n', ...
                d(ind).name);
    end

    %% apply enhancement to frontal positions (and back mirrors if enabled)
    n_front = 0; n_back = 0;
    for k = 1:N
        is_frontal = az_norm(k) >= -90 + tol && az_norm(k) <= 90 - tol;
        is_zenith  = abs(el_deg(k) - 90) < tol;

        if ~is_frontal || is_zenith
            % zenith / interaural / back: skip here. back is handled below
            % via the front-mirror iteration when FB_both_enhance is on.
            continue;
        end

        own_ir     = squeeze(IRs(k, :, :));            % [C x L]
        fb_diff_ir = squeeze(fb_at_data(k, :, :));     % [C x L]

        % magnitude of interpolated diff IR is the per-bin per-ear boost
        H_fb = fft(fb_diff_ir, [], 2);
        mag  = abs(H_fb);
        if HF_cutOff
            mag(:, hi_mask) = 1;                                % 0 dB above hi_split_hz
        elseif have_data_hi
            mag(:, hi_mask) = data_hi_diff(:, hi_mask);
        end

        % cap: when FB_both_enhance, halve both the exponent and the cap so
        % the total front-vs-back dB delta (front gets +b, back gets -b)
        % matches front-only at the same g / max_boost_db. Symmetric clip
        % so the back's 1/boost is bounded at deep ref notches.
        if FB_both_enhance
            cap_lin = sqrt(max_boost_lin);                % == 10^((max_boost_db/2)/20)
            boost   = min(max(mag.^(g/2), 1/cap_lin), cap_lin);
        else
            boost   = min(mag.^g, max_boost_lin);
        end

        % directional taper: scale boost in dB by cos(azi) so front (azi=0)
        % gets full boost and ±90 gets none. boost^w in linear == w * dB.
        % Same w applies at the back mirror (since |cos(180-θ)| = |cos(θ)|),
        % and (1/boost)^w = 1/(boost^w), so we can taper boost once.
        if directional_enhancement
            w     = max(cosd(az_norm(k)), 0);
            boost = boost .^ w;
        end

        % log boost for monitored positions
        t_match = find(target_idx == k, 1);
        if ~isempty(t_match)
            boost_log(t_match, :, :) = boost;
        end

        % apply boost to data magnitude at front position, keep data phase
        IRs_new(k, :, :) = applyBoost(own_ir, boost, eps_floor, C, L);
        n_front = n_front + 1;

        % apply 1/boost (subtraction in dB) at back mirror if available
        if FB_both_enhance
            mirror_az_n = mod(180 - az_norm(k) + 180, 360) - 180;
            back_k = find(abs(az_norm - mirror_az_n) < tol & ...
                          abs(el_deg  - el_deg(k))  < tol, 1);
            if ~isempty(back_k)
                own_ir_back = squeeze(IRs(back_k, :, :));
                IRs_new(back_k, :, :) = ...
                    applyBoost(own_ir_back, 1 ./ boost, eps_floor, C, L);
                n_back = n_back + 1;
            end
        end
    end

    n_skip = N - n_front - n_back;
    if FB_both_enhance
        fprintf('%s: %d front enhanced, %d back de-enhanced, %d unchanged\n', ...
                d(ind).name, n_front, n_back, n_skip);
    else
        fprintf('%s: %d frontal positions enhanced, %d unchanged\n', ...
                d(ind).name, n_front, n_skip);
    end

    %% plot boost magnitudes only for selected SOFA files
    do_plot = endsWith(d(ind).name, '_CF17.sofa') || ...
              endsWith(d(ind).name, '_originalIR.sofa');
    if do_plot
        plot_bins = 2:floor(L/2) + 1;   % skip DC, plot up to Nyquist

        figure('Name', sprintf('boost (FBdiff): %s', d(ind).name));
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

    %% rear distance stage: operate on the ALREADY F/B-modified IRs_new
    if rear_distance_enable
        % Use a symmetric frequency response for real-valued time-domain IRs.
        f_fold = min(freq, fs - freq);
        eq_db = interp1(rear_distance_freq_hz, rear_distance_eq_db, ...
                        f_fold, 'pchip', 'extrap');
        % The same gain is used for both ears, so spectral ILD is unchanged.
        for k = 1:N
            if abs(el_deg(k) - 90) < tol
                continue;  % retain original zenith exception
            end
            w_rear = max(0, -cosd(az_norm(k)));
            if w_rear <= 0
                continue;  % front and interaural axis unchanged
            end
            gain_db = rear_distance_strength * w_rear * eq_db;
            gain = 10.^(gain_db / 20);  % [1 x L], same for both ears
            ir_before = squeeze(IRs_new(k, :, :));  % [C x L]
            H = fft(ir_before, [], 2);
            ir_after = real(ifft(H .* gain, [], 2));
            if rear_distance_common_norm
                % One shared scale for BOTH ears; never per-ear normalization.
                e0 = sum(ir_before(:).^2);
                e1 = sum(ir_after(:).^2);
                ir_after = ir_after * sqrt(e0 / max(e1, eps_floor));
            end
            IRs_new(k, :, :) = reshape(ir_after, 1, C, L);
        end
        fprintf('%s: rear distance EQ applied (strength %.2f)\n', ...
                d(ind).name, rear_distance_strength);
    end

    %%
    hrtfData.Data.IR = IRs_new;
    SOFAsave([d(ind).folder, '/', d(ind).name], hrtfData);
end

%% local: apply a [C x L] magnitude boost to a [C x L] IR, preserve phase,
%  renormalize per-ear energy. Returns [1 x C x L] for direct IRs_new assign.
function ir_out = applyBoost(ir_in, boost, eps_floor, C, L)
    H_in    = fft(ir_in, [], 2);
    new_mag = abs(H_in) .* boost;
    ir_new  = real(ifft(new_mag .* exp(1j*angle(H_in)), [], 2));

    orig_energy = sum(ir_in.^2,  2);                            % [C x 1]
    new_energy  = sum(ir_new.^2, 2);                            % [C x 1]
    scale  = sqrt(orig_energy ./ max(new_energy, eps_floor));   % [C x 1]
    ir_new = ir_new .* scale;

    ir_out = reshape(ir_new, 1, C, L);
end
