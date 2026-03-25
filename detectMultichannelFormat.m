function [format] = detectMultichannelFormat(numChannels)
% DETECTMULTICHANNELFORMAT Detect multichannel audio format from channel count
%
% Maps the number of audio channels to standard multichannel format names.
% Supports common surround sound formats from 5.1 to 8.1.4.4.
%
% Inputs:
%   numChannels - Number of audio channels (integer)
%
% Outputs:
%   format      - String describing the format:
%                 '5.1'      (6 channels)
%                 '7.1'      (8 channels)
%                 '7.1.2'    (10 channels)
%                 '7.1.4'    (12 channels)
%                 '7.1.4.4'  (15 or 16 channels)
%                 '8.1.4.4'  (17 channels)
%                 'stereo'   (2 channels)
%                 'mono'     (1 channel)
%                 'unknown'  (other)
%
% Example:
%   [audio, fs] = audioread('surround.wav');
%   format = detectMultichannelFormat(size(audio, 2));
%   fprintf('Detected format: %s\n', format);
%
% Channel layouts:
%   5.1:     L, R, C, LFE, Ls, Rs
%   7.1:     L, R, C, LFE, Ls, Rs, Lb, Rb
%   7.1.2:   7.1 + 2 height channels
%   7.1.4:   7.1 + 4 height channels
%   7.1.4.4: 7.1.4 + 4 additional channels
%   8.1.4.4: 8.1 base + 4 height + 4 additional

switch numChannels
    case 1
        format = 'mono';
    case 2
        format = 'stereo';
    case 6
        format = '5.1';
    case 8
        format = '7.1';
    case 10
        format = '7.1.2';
    case 12
        format = '7.1.4';
    case {15, 16}
        format = '7.1.4.4';
    case 17
        format = '8.1.4.4';
    otherwise
        format = 'unknown';
        warning('Unknown channel count: %d', numChannels);
end

end
