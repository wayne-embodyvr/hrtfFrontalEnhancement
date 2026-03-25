function [hrir_out, renderID] = truncateHRIRForMode(hrir_in, HRTFMode)
% TRUNCATEHRIRFORMODE Truncate HRIR based on rendering mode (Dry/Wet)
%
% Applies appropriate truncation to Head-Related Impulse Response based on
% whether anechoic (Dry) or reverberant (Wet) rendering is desired.
%
% Inputs:
%   hrir_in  - Input HRIR, can be:
%              [samples x 2] - Single HRIR (left/right)
%              [N x samples x 2] - Array of HRIRs
%   HRTFMode - 'Dry' (anechoic, truncated) or 'Wet' (full reverb)
%
% Outputs:
%   hrir_out - Truncated HRIR (same format as input)
%   renderID - Numeric ID for output filename:
%              1 for Dry mode, 14 for Wet mode
%
% Truncation rules for Dry mode:
%   - If HRIR length >= 218 samples: truncate to 218
%   - If HRIR length < 218 samples: truncate to 200
%   - Wet mode: no truncation (full length preserved)
%
% Example:
%   [hrir_dry, id] = truncateHRIRForMode(hrir, 'Dry');
%   output = filter(hrir_dry(:,1), 1, input);
%
% See also: loadHRIRForObjectPanning

% Determine render ID based on mode
if strcmp(HRTFMode, 'Wet')
    renderID = 14;
else
    renderID = 1;
end

% Get HRIR dimensions
dims = ndims(hrir_in);
if dims == 2
    numSamples = size(hrir_in, 1);
elseif dims == 3
    numSamples = size(hrir_in, 2);
else
    error('Unexpected HRIR dimensions: %d', dims);
end

% Apply truncation based on mode
if strcmp(HRTFMode, 'Wet')
    % Wet mode: keep full length
    hrir_out = hrir_in;
else
    % Dry mode: truncate to 218 or 200 samples
    if numSamples >= 218
        truncLen = 218;
    else
        truncLen = 200;
    end

    if dims == 2
        hrir_out = hrir_in(1:truncLen, :);
    else
        hrir_out = hrir_in(:, 1:truncLen, :);
    end
end

end


function [hL, hR] = getHRIRChannels(hrir, HRTFMode)
% GETHRIRCHANNELS Extract left/right HRIR channels with mode-based truncation
%
% Convenience function to extract and truncate HRIR channels in one step.
%
% Inputs:
%   hrir     - [samples x 2] Single HRIR
%   HRTFMode - 'Dry' or 'Wet'
%
% Outputs:
%   hL - Left ear impulse response (column vector)
%   hR - Right ear impulse response (column vector)

[hrir_trunc, ~] = truncateHRIRForMode(hrir, HRTFMode);
hL = hrir_trunc(:, 1);
hR = hrir_trunc(:, 2);

end
