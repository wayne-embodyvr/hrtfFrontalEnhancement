function [Output] = ObjectPanningAlgoApp(objpos, objpos_cart, s, sofapathname, sofafilename, HRTFMode, Algo, SourceMoving, MultipleObjects)
% OBJECTPANNINGALGOAPP Render object-based audio to binaural using HRIR convolution
%
% Inputs:
%   objpos          - [1x2] Object position [azimuth, elevation] in degrees
%   objpos_cart     - [1x3] Object position in Cartesian coordinates [x, y, z]
%   s               - [samples x channels] Input audio (25ch for CustomVBAP, 19ch for ComputePositioning)
%   sofapathname    - Path to SOFA file directory
%   sofafilename    - SOFA filename
%   HRTFMode        - 'Dry' (anechoic, truncated) or 'Wet' (full reverb)
%   Algo            - 'CustomVBAP' or 'ComputePositioning'
%   SourceMoving    - Boolean, true if source position changes over time
%   MultipleObjects - Boolean, true if rendering multiple objects
%
% Output:
%   Output          - [samples x 2] Binaural stereo output [Left, Right]
%
% See also: loadHRIRForObjectPanning, computeVbapGainsWithElevation

Az = objpos(:, 1);
El = objpos(:, 2);

%% Algorithm-specific panning
if strcmp(Algo, 'CustomVBAP')

    % Load HRIR data
    [hrir, angles_hrir, Angles] = loadHRIRForObjectPanning(sofapathname, sofafilename, 'CustomVBAP');

    % Compute VBAP gains with elevation interpolation
    G = computeVbapGainsWithElevation(Angles, Az, El);

    % Normalize gains (L1 norm)
    G = G ./ sum(abs(G));

    % Apply azimuth-dependent gain adjustment
    gain45dB = azimuthToGainL45(Az);
    gain0dB = azimuthToGainL0(Az);
    g45_adj = 10^(gain45dB / 20);
    g0_adj = 10^(gain0dB / 20);

    ind0 = find(Angles(:, 2) == 0);
    ind45 = find(Angles(:, 2) == 45);
    indn45 = find(Angles(:, 2) == -45);

    G_adj = ones(length(Angles), 1);
    G_adj(ind0) = g0_adj;
    G_adj(ind45) = g45_adj;
    G_adj(indn45) = g45_adj;

    % Apply gains to audio
    GTot = G .* G_adj;
    s = s .* GTot';

elseif strcmp(Algo, 'ComputePositioning')

    % Load HRIR data
    [hrir, angles_hrir, layoutVec] = loadHRIRForObjectPanning(sofapathname, sofafilename, 'ComputePositioning');

    % Diffusion parameters
    cutOff = 0.23;
    minDiffusion = 0.48;
    maxDiffusion = 0.50;
    slope = (minDiffusion - maxDiffusion) / 90;
    totalEnergy = slope * abs(El) + maxDiffusion;

    if SourceMoving
        % Crossfade between previous and current position
        frame_size = 512;
        [vx_current, vx_prev] = ComputePositioningEmbodyApp(objpos, objpos_cart, SourceMoving);

        s_curr = s .* vx_current';
        s_prev = s .* vx_prev';

        ramp_up = linspace(0, 1, frame_size);
        ramp_dwn = 1 - ramp_up;

        s_curr_xfade = s_curr(1:frame_size, :) .* ramp_up';
        s_prev_xfade = s_prev(1:frame_size, :) .* ramp_dwn';
        s_curr_xfade = [s_curr_xfade; zeros(frame_size, 19)];
        s_prev_xfade = [s_prev_xfade; zeros(frame_size, 19)];

        s = s_curr_xfade + s_prev_xfade;

    else
        % Static source positioning
        if ~MultipleObjects
            [vx_current, ~] = ComputePositioningEmbodyApp(objpos, objpos_cart, SourceMoving);
            [~, GTot] = getDiffusionVector(layoutVec, objpos, vx_current, totalEnergy, cutOff);
        else
            Multdata = importcsvtocell('MultipleObjectsGT');
            Gdata = cell2mat(Multdata(4:end, 8:end));
            GT_ObjAngles = cell2mat(Multdata(4:end, 5:7));
            indx = find(ismember(GT_ObjAngles, objpos_cart, 'rows'));
            GTot = Gdata(indx(1), :)';
        end

        s = s .* GTot';
    end
end

%% Binaural convolution
numChannels = length(angles_hrir);
numSamples = size(s, 1);
out_L = zeros(numSamples, numChannels);
out_R = zeros(numSamples, numChannels);

for ch = 1:numChannels
    h = squeeze(hrir(ch, :, :));

    % Determine HRIR length based on mode
    if strcmp(HRTFMode, 'Wet')
        hL = h(:, 1);
        hR = h(:, 2);
    else  % Dry mode - truncate HRIR
        irLen = 218;
        if size(h, 1) < 218
            irLen = 200;
        end
        hL = h(1:irLen, 1);
        hR = h(1:irLen, 2);
    end

    out_L(:, ch) = filter(hL, 1, s(:, ch));
    out_R(:, ch) = filter(hR, 1, s(:, ch));
end

%% Sum channels to binaural output
Output = [sum(out_L, 2), sum(out_R, 2)];

end
