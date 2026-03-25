%{
Copyright 2018 Google Inc. All Rights Reserved.

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at

    http://www.apache.org/licenses/LICENSE-2.0

Unless required by applicable law or agreed to in writing, software
distributed under the License is distributed on an "AS-IS" BASIS,
WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
See the License for the specific language governing permissions and
limitations under the License.
%}

function audioOut = shbinauralrendersymmetric_evr(audioL,audioR, shHrirsL,shHrirsR)
%SHBINAURALRENDERSYMMETRIC Binaurally renders an Ambisonic sound field.
%   Binaurally renders an Ambisonic sound field of an arbitrary order by
%   performing convolution in the spherical harmonics domain. The order
%   (hence the number of channels) of the input must match the order (hence
%   the number of channels) of the spherical harmonic-encoded HRIRs
%   |shHrirs|. Assumes that HRIRs are symmetric with respect to the
%   sagittal plane.
%
%   inputs:
%
%   audioIn - Ambisonic sound field input with channels in colums and audio
%             data in rows. Expected channel sequence is ACN.
%   shHrirs - Matrix of spherical harmonics-encoded Head Related Impulse
%             Responses (HRIRs) with channels in columns and audio data in
%             rows. Expected channel sequence is ACN.
%
%   output:
%
%   audioOut  - Binaural 2-channel output.

% if nargin ~= 2
%     error('Number of arguments must be exactly 2.');
% end

% Check if the |audioIn| and |shHrirs| have the same number of channels.
numAudioInChannels = size(audioL, 2);
numShHrirsChannels = size(shHrirsL, 2);
if numAudioInChannels ~= numShHrirsChannels
    error('Number of channels in input signal and HRIRs must be the same.');
end

audioInLength = size(audioL, 1);
shHrirLength = size(shHrirsL, 1);
audioOutLength = audioInLength + shHrirLength - 1;

% Pre-allocate data matrices for speed.
% audioOut = single(zeros(audioOutLength, 2));
audioOut = (zeros(audioOutLength, 2));
% Zero-pad |audioIn| and |shHrirs| matrices for frequency domain convolution.
audioL = [audioL; zeros(shHrirLength - 1, numAudioInChannels)];
audioR = [audioR; zeros(shHrirLength - 1, numAudioInChannels)];
shHrirsL = [shHrirsL; zeros(audioInLength - 1, numShHrirsChannels)];
shHrirsR = [shHrirsR; zeros(audioInLength - 1, numShHrirsChannels)];

% %% Do convolution only for 29 channels
% g = 1:numShHrirsChannels; k = [15,18,24,27,31,33,35]; 
% logical_index = ~ismember(g, k);
% 
% % Use logical indexing to create the h vector
% h = g(logical_index); 

% for channel = 1:length(h)
%% 
% Main processing loop. 
for channel = 1:numShHrirsChannels
    harmonic = channel - 1; % because of 1-based indexing used in MATLAB.
    % disp(h(channel));
   % harmonic = h(channel) - 1; % because of 1-based indexing used in MATLAB.
    [~, m] = getnm(harmonic);

    % filteredAudioInL = fftfilt(audioL(:, h(channel)), shHrirsL(:, h(channel)));
    % filteredAudioInR = fftfilt(audioR(:, h(channel)), shHrirsR(:, h(channel)));

    filteredAudioInL = fftfilt(audioL(:, channel), shHrirsL(:, channel));
    filteredAudioInR = fftfilt(audioR(:, channel), shHrirsR(:, channel));
    if m < 0
        % Asymetric spherical harmonic case.
        audioOut(:, 1) = audioOut(:, 1) + filteredAudioInL;
        audioOut(:, 2) = audioOut(:, 2) - filteredAudioInR;
    else
        % Symetric spherical harmonic case.
        audioOut(:, 1) = audioOut(:, 1) + filteredAudioInL;
        audioOut(:, 2) = audioOut(:, 2) + filteredAudioInR;
    end
    deg1(channel,1) = m;
end


end