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
% applied to the front while 1/boost is applied at the back. This splits
% the dB delta evenly so the total front-vs-back contrast change matches
% the front-only mode at the same g / max_boost_db settings.
%
% Every rear position is processed independently: its boost is built from
% the reference diff interpolated at its front mirror direction
% (180 - az, el), so it does not need a matching front point on the data
% grid. On a front/back-symmetric grid this gives the same result as
% pairing each rear point with its exact front partner.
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
        data_hi_diff = [];
        fprintf('%s: (0,0) or (180,0) not found — using reference for all freqs\n', ...
                d(ind).name);
    end

    %% boost-computation settings shared by front and rear positions
    P = struct('hi_mask', hi_mask, 'HF_cutOff', HF_cutOff, ...
               'have_data_hi', have_data_hi, 'data_hi_diff', data_hi_diff, ...
               'g', g, 'max_boost_lin', max_boost_lin, ...
               'FB_both_enhance', FB_both_enhance, ...
               'directional_enhancement', directional_enhancement);

    is_zenith = abs(el_deg - 90) < tol;
    is_front  = az_norm > -90 + tol & az_norm < 90 - tol & ~is_zenith;
    is_rear   = abs(az_norm) > 90 + tol & ~is_zenith;

    %% interpolate FBdiff IRs at the front mirror direction of each rear position
    % The mirror (180 - az, el) is generally not on the data grid, so the
    % reference is evaluated there directly. This covers rear positions
    % that have no front partner in the data.
    rear_idx = find(is_rear);
    if FB_both_enhance && ~isempty(rear_idx)
        mirror_az_deg = mod(180 - az_deg(rear_idx), 360);       % [0, 360)
        fb_at_mirror  = interpolateHRTF(fb_IRs, [fb_az_deg, fb_el_deg], ...
                                        [mirror_az_deg, el_deg(rear_idx)]);
    end

    %% apply enhancement: boost at front positions, 1/boost at rear positions
    n_front = 0; n_back = 0; n_back_no_partner = 0;

    for k = find(is_front).'
        boost = computeBoost(squeeze(fb_at_data(k, :, :)), az_norm(k), P);

        % log boost for monitored positions
        t_match = find(target_idx == k, 1);
        if ~isempty(t_match)
            boost_log(t_match, :, :) = boost;
        end

        % apply boost to data magnitude at front position, keep data phase
        IRs_new(k, :, :) = applyBoost(squeeze(IRs(k, :, :)), boost, eps_floor, C, L);
        n_front = n_front + 1;
    end

    if FB_both_enhance
        for r = 1:numel(rear_idx)
            k = rear_idx(r);
            mirror_az_n = mod(180 - az_norm(k) + 180, 360) - 180;   % [-180, 180)

            % same boost the front mirror direction gets (same diff, same
            % taper weight cos(mirror_az)), applied as 1/boost (-b dB)
            boost = computeBoost(squeeze(fb_at_mirror(r, :, :)), mirror_az_n, P);
            IRs_new(k, :, :) = applyBoost(squeeze(IRs(k, :, :)), 1 ./ boost, ...
                                          eps_floor, C, L);
            n_back = n_back + 1;

            % diagnostic only: does the data grid have the exact front partner?
            has_partner = any(is_front & ...
                abs(mod(az_norm - mirror_az_n + 180, 360) - 180) < tol & ...
                abs(el_deg - el_deg(k)) < tol);
            n_back_no_partner = n_back_no_partner + ~has_partner;
        end
    end

    n_skip = N - n_front - n_back;
    if FB_both_enhance
        fprintf(['%s: %d front enhanced, %d back de-enhanced ' ...
                 '(%d without a front partner on the grid), %d unchanged\n'], ...
                d(ind).name, n_front, n_back, n_back_no_partner, n_skip);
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

    %%
    hrtfData.Data.IR = IRs_new;
    SOFAsave([d(ind).folder, '/', d(ind).name], hrtfData);
end

%% local: per-bin per-ear boost [C x L] from an interpolated diff IR [C x L]
%  at frontal azimuth az_n (deg, in [-90, 90]). The magnitude of the diff IR
%  is the boost, before the HF handling, cap and directional taper.
function boost = computeBoost(fb_diff_ir, az_n, P)
    mag = abs(fft(fb_diff_ir, [], 2));
    if P.HF_cutOff
        mag(:, P.hi_mask) = 1;                              % 0 dB above hi_split_hz
    elseif P.have_data_hi
        mag(:, P.hi_mask) = P.data_hi_diff(:, P.hi_mask);
    end

    % cap: when FB_both_enhance, halve both the exponent and the cap so the
    % total front-vs-back dB delta (front gets +b, back gets -b) matches
    % front-only at the same g / max_boost_db. Symmetric clip so the back's
    % 1/boost is bounded at deep ref notches.
    if P.FB_both_enhance
        cap_lin = sqrt(P.max_boost_lin);                    % == 10^((max_boost_db/2)/20)
        boost   = min(max(mag.^(P.g/2), 1/cap_lin), cap_lin);
    else
        boost   = min(mag.^P.g, P.max_boost_lin);
    end

    % directional taper: scale boost in dB by cos(azi) so front (azi=0) gets
    % full boost and ±90 gets none. boost^w in linear == w * dB.
    if P.directional_enhancement
        w     = max(cosd(az_n), 0);
        boost = boost .^ w;
    end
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
