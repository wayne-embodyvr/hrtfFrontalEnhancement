%% ABANDONED.

% Front-back magnitude swap for HRTFs
% For every source position p in the grid, find its mirror across the
% coronal plane (same elevation, azimuth = 180 - az). Replace p's IR with
% mirror_magnitude * exp(j * own_phase) so that magnitude spectra are
% effectively swapped between front/back pairs while phase (and thus ITD)
% is preserved.
%
% If a position's mirror is missing from the grid, the mirror IR is
% generated with interpolateHRTF (Audio Toolbox). Saves over the original.

%% load all sofa files
d = dir(fullfile(pwd, '/CLEAN/*.sofa'));

%% process each file
tol = 1e-3;

for ind = 1:numel(d)
    hrtfData = SOFAload(fullfile([d(ind).folder, '/', d(ind).name]));

    SP = hrtfData.SourcePosition;
    az_deg = mod(SP(:,1), 360);    % normalize to [0, 360) for interpolateHRTF
    el_deg = SP(:,2);

    % normalized to [-180, 180] for matching mirror positions
    az_norm = mod(az_deg + 180, 360) - 180;

    IRs = hrtfData.Data.IR;
    [N, C, L] = size(IRs);
    IRs_new = IRs;

    %% pass 1: classify each position's mirror status
    % mirror_idx(k):  >0 = grid index of mirror, 0 = needs interpolation,
    %                 -1 = on interaural axis (mirror == self), skip
    mirror_idx = zeros(N, 1);
    mirror_pos_360 = zeros(N, 2);

    for k = 1:N
        % skip the zenith (elevation = +90): no meaningful front/back pair
        if abs(el_deg(k) - 90) < tol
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

    %% pass 2: batch interpolate any missing mirrors
    need_interp = find(mirror_idx == 0);
    interp_IRs = [];
    if ~isempty(need_interp)
        interp_IRs = interpolateHRTF(IRs, [az_deg, el_deg], ...
                                     mirror_pos_360(need_interp, :));
    end
    interp_lookup = zeros(N, 1);
    interp_lookup(need_interp) = 1:numel(need_interp);

    %% pass 3: apply magnitude swap
    n_grid = 0; n_interp = 0; n_skip = 0;
    for k = 1:N
        if mirror_idx(k) == -1
            n_skip = n_skip + 1;
            continue;
        end

        if mirror_idx(k) > 0
            mirror_ir = squeeze(IRs(mirror_idx(k), :, :));   % [C x L]
            n_grid = n_grid + 1;
        else
            mirror_ir = squeeze(interp_IRs(interp_lookup(k), :, :));   % [C x L]
            n_interp = n_interp + 1;
        end

        own_ir = squeeze(IRs(k, :, :));   % [C x L]

        H_own = fft(own_ir, [], 2);
        H_mir = fft(mirror_ir, [], 2);

        new_ir = real(ifft(abs(H_mir) .* exp(1j*angle(H_own)), [], 2));

        IRs_new(k, :, :) = reshape(new_ir, 1, C, L);
    end

    fprintf(['%s: %d positions updated (%d via grid mirror, %d via ' ...
             'interpolation), %d skipped (zenith / interaural axis)\n'], ...
            d(ind).name, n_grid + n_interp, n_grid, n_interp, n_skip);

    %%
    hrtfData.Data.IR = IRs_new;
    SOFAsave([d(ind).folder, '/', d(ind).name], hrtfData);
end
