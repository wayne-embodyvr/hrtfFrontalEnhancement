%% run_split_convolution.m
% Split Convolution Experiment: proves that splitting an HRIR into
% dry (first 256 samples) + reverb (rest) yields identical output
% to a single full-length convolution.
%
% Mirrors the Tuning-mode multichannel Direct convolution path from
% MatlabRendererAppTuning.mlapp.
%
% Usage: edit the paths below, then run this script.

clear; clc; close all;

%% ---- Configuration (edit these) ----
wavPath       = '/Users/kaushiksunder/Documents/MATLAB/AudioFiles/SMPTE/7.1.4.4_Callouts_16ch_-6dB_48000_SMPTE.wav';  % full path to multichannel WAV
sofaFolder    = '/Users/kaushiksunder/Downloads/SofaFiles/CODIW_emb_GT_multituning_22354/CLEAN/';  % folder containing the .sofa and _extra_params.mat files
SofaSR        = 48000;      % SOFA sample rate

SPLIT_POINT   = 256;        % dry/reverb split in samples

%% ---- Load multichannel audio ----
[s, MultiwavSR] = audioread(wavPath);
n_ch = size(s, 2);

% Detect format from channel count
if     n_ch == 6,  Multiformat = '5.1';     numSpeakers = 5;
elseif n_ch == 8,  Multiformat = '7.1';     numSpeakers = 7;
elseif n_ch == 10, Multiformat = '7.1.2';   numSpeakers = 9;
elseif n_ch == 12, Multiformat = '7.1.4';   numSpeakers = 11;
elseif n_ch == 15, Multiformat = '7.1.4.4'; numSpeakers = 15;
elseif n_ch == 16, Multiformat = '7.1.4.4'; numSpeakers = 15;
elseif n_ch == 17, Multiformat = '8.1.4.4'; numSpeakers = 16;
else,  error('Unsupported channel count: %d', n_ch);
end

fprintf('Loaded %s audio: %d samples x %d channels @ %d Hz\n', ...
    Multiformat, size(s,1), n_ch, MultiwavSR);

%% ---- Auto-detect .sofa and .mat files in folder ----
sofaFiles = dir(fullfile(sofaFolder, '*_originalIR.sofa'));
if isempty(sofaFiles)
    sofaFiles = dir(fullfile(sofaFolder, '*.sofa'));
end
if isempty(sofaFiles)
    error('No .sofa file found in: %s', sofaFolder);
end
sofaPath = fullfile(sofaFolder, sofaFiles(1).name);

matFiles = dir(fullfile(sofaFolder, '*_extra_params.mat'));
if isempty(matFiles)
    error('No _extra_params.mat file found in: %s', sofaFolder);
end
paramPath = fullfile(sofaFolder, matFiles(1).name);

fprintf('SOFA file:  %s\n', sofaPath);
fprintf('Params file: %s\n', paramPath);

%% ---- Load speaker angles from params ----
Sofaparam = load(paramPath);
SofaSpeakerAngles = [Sofaparam.StudioSpeakerAnglesAz' Sofaparam.StudioSpeakerAnglesEl'];
GT_SpeakerAngles = SofaSpeakerAngles(1:numSpeakers, :);
SofaLFEGaindB = Sofaparam.StudioLFEGain;
LFE_G = 10^(SofaLFEGaindB / 20);

fprintf('Speaker angles (%d positions):\n', numSpeakers);
disp(GT_SpeakerAngles);

%% ---- Load HRIRs ----
h = SOFAload(sofaPath);
[~, ind] = PickHRIRs(h, GT_SpeakerAngles);
hrir = h.Data.IR(ind, :, :);
hrir = permute(hrir, [1, 3, 2]);  % [numPos, samples, 2]

% Resample if needed
if SofaSR ~= MultiwavSR
    fprintf('Resampling HRIRs from %d to %d Hz...\n', SofaSR, MultiwavSR);
    hrirL = squeeze(hrir(:,:,1))';
    hrirR = squeeze(hrir(:,:,2))';
    hrirRes(:,:,1) = resample(hrirL, MultiwavSR, SofaSR);
    hrirRes(:,:,2) = resample(hrirR, MultiwavSR, SofaSR);
    hrir = permute(hrirRes, [2, 1, 3]);
    sc = SofaSR / MultiwavSR;
    hrir = hrir .* sc;
end

hrirLength = size(hrir, 2);
fprintf('HRIR length: %d samples, split point: %d\n', hrirLength, SPLIT_POINT);

if SPLIT_POINT >= hrirLength
    error('Split point (%d) must be less than HRIR length (%d)', SPLIT_POINT, hrirLength);
end

%% ---- Path A: Reference (full convolution) ----
N = size(s, 1);
ref_L = zeros(N, numSpeakers);
ref_R = zeros(N, numSpeakers);

for j = 1:numSpeakers
    h_ir = squeeze(hrir(j, :, :));
    ref_L(:, j) = filter(h_ir(:, 1), 1, s(:, j));
    ref_R(:, j) = filter(h_ir(:, 2), 1, s(:, j));
end

Bin_ref_L = sum(ref_L, 2);
Bin_ref_R = sum(ref_R, 2);

%% ---- Path B: Split convolution (dry + delayed reverb) ----
dry_L = zeros(N, numSpeakers);
dry_R = zeros(N, numSpeakers);
revLen = hrirLength - SPLIT_POINT;
rev_L = zeros(N, numSpeakers);
rev_R = zeros(N, numSpeakers);

for j = 1:numSpeakers
    h_ir = squeeze(hrir(j, :, :));

    % Dry kernel: first SPLIT_POINT samples
    h_dry_L = h_ir(1:SPLIT_POINT, 1);
    h_dry_R = h_ir(1:SPLIT_POINT, 2);

    % Reverb kernel: remaining samples
    h_rev_L = h_ir(SPLIT_POINT+1:end, 1);
    h_rev_R = h_ir(SPLIT_POINT+1:end, 2);

    dry_L(:, j) = filter(h_dry_L, 1, s(:, j));
    dry_R(:, j) = filter(h_dry_R, 1, s(:, j));
    rev_L(:, j) = filter(h_rev_L, 1, s(:, j));
    rev_R(:, j) = filter(h_rev_R, 1, s(:, j));
end

% Sum across speakers
dry_sum_L = sum(dry_L, 2);
dry_sum_R = sum(dry_R, 2);
rev_sum_L = sum(rev_L, 2);
rev_sum_R = sum(rev_R, 2);

% Delay reverb by SPLIT_POINT samples and combine
% Pad dry to match total length, prepend zeros to reverb for delay
Bin_split_L = dry_sum_L + [zeros(SPLIT_POINT, 1); rev_sum_L(1:end-SPLIT_POINT)];
Bin_split_R = dry_sum_R + [zeros(SPLIT_POINT, 1); rev_sum_R(1:end-SPLIT_POINT)];

%% ---- Add LFE to both paths (same processing) ----
if n_ch ~= 15  % no LFE for 15-channel format
    s_lfe = s(:, end) .* LFE_G;

    % 120 Hz biquad LPF (matches mlapp)
    a_lfe  = [1.04418278, -1.99975324, 0.955817223];
    bLp    = [6.16908073e-05, 0.000123381615, 6.16908073e-05];
    s_lfe_lpf = filter(bLp, a_lfe, s_lfe);

    Bin_ref_L   = Bin_ref_L   + s_lfe_lpf;
    Bin_ref_R   = Bin_ref_R   + s_lfe_lpf;
    Bin_split_L = Bin_split_L + s_lfe_lpf;
    Bin_split_R = Bin_split_R + s_lfe_lpf;

    fprintf('LFE added (gain=%.2f dB, 120 Hz LPF)\n', SofaLFEGaindB);
end

%% ---- Compare ----
Bin_ref   = [Bin_ref_L,   Bin_ref_R];
Bin_split = [Bin_split_L, Bin_split_R];

err = Bin_ref - Bin_split;
maxErr_L = max(abs(err(:, 1)));
maxErr_R = max(abs(err(:, 2)));

% SNR
sig_power_L = sum(Bin_ref(:, 1).^2);
err_power_L = sum(err(:, 1).^2);
sig_power_R = sum(Bin_ref(:, 2).^2);
err_power_R = sum(err(:, 2).^2);

if err_power_L > 0
    snr_L = 10 * log10(sig_power_L / err_power_L);
else
    snr_L = Inf;
end
if err_power_R > 0
    snr_R = 10 * log10(sig_power_R / err_power_R);
else
    snr_R = Inf;
end

fprintf('\n===== RESULTS =====\n');
fprintf('Max absolute error  L: %.2e   R: %.2e\n', maxErr_L, maxErr_R);
fprintf('SNR                 L: %.1f dB   R: %.1f dB\n', snr_L, snr_R);

if maxErr_L < 1e-10 && maxErr_R < 1e-10
    fprintf('PASS: Split convolution matches reference.\n');
else
    fprintf('FAIL: Outputs differ beyond tolerance.\n');
end

%% ---- Plot ----
t = (0:N-1) / MultiwavSR;

figure('Name', 'Split Convolution Comparison', 'Position', [100 100 1200 800]);

subplot(3, 2, 1);
plot(t, Bin_ref(:, 1), 'b'); hold on;
plot(t, Bin_split(:, 1), 'r--');
title('Left Channel - Overlay');
xlabel('Time (s)'); ylabel('Amplitude');
legend('Reference', 'Split');

subplot(3, 2, 2);
plot(t, Bin_ref(:, 2), 'b'); hold on;
plot(t, Bin_split(:, 2), 'r--');
title('Right Channel - Overlay');
xlabel('Time (s)'); ylabel('Amplitude');
legend('Reference', 'Split');

subplot(3, 2, 3);
plot(t, err(:, 1));
title(sprintf('Left Difference (max=%.2e)', maxErr_L));
xlabel('Time (s)'); ylabel('Error');

subplot(3, 2, 4);
plot(t, err(:, 2));
title(sprintf('Right Difference (max=%.2e)', maxErr_R));
xlabel('Time (s)'); ylabel('Error');

subplot(3, 2, 5);
plot(t, 20*log10(abs(Bin_ref(:, 1)) + eps), 'b'); hold on;
plot(t, 20*log10(abs(Bin_split(:, 1)) + eps), 'r--');
title('Left Channel - dB');
xlabel('Time (s)'); ylabel('dB');
legend('Reference', 'Split');

subplot(3, 2, 6);
plot(t, 20*log10(abs(Bin_ref(:, 2)) + eps), 'b'); hold on;
plot(t, 20*log10(abs(Bin_split(:, 2)) + eps), 'r--');
title('Right Channel - dB');
xlabel('Time (s)'); ylabel('dB');
legend('Reference', 'Split');

%% ---- Write output WAVs ----
renderpname = fullfile(cd, 'MatlabRenders');
if ~exist(renderpname, 'dir'), mkdir(renderpname); end

[~, wavName, ~] = fileparts(wavPath);

audiowrite(fullfile(renderpname, [wavName '_ref_full_conv.wav']), ...
    Bin_ref, MultiwavSR, 'BitsPerSample', 32);
audiowrite(fullfile(renderpname, [wavName '_split_conv.wav']), ...
    Bin_split, MultiwavSR, 'BitsPerSample', 32);

fprintf('\nWrote reference:  %s\n', fullfile(renderpname, [wavName '_ref_full_conv.wav']));
fprintf('Wrote split:      %s\n', fullfile(renderpname, [wavName '_split_conv.wav']));
