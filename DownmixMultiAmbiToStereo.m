function DownmixMultiAmbiToStereo(LPF,Chformat)

% Function to Downmix 7.1.4.4, 7.1.4, 7.1,TOA, 5OA etc to Stereo
% LPF 0 or 1 to apply Low Pass Filter to LFE.
% Chformat : 'SMPTE', 'PT', 'Wwise', 'Ambi'

[fname, pathname] = uigetfile('.wav'); %
[s, fs] = audioread([pathname fname]);
outputpname = [cd '/MatlabRenders/'];
nch = size(s,2);

%% Apply LPF filter to LFE channel
if(LPF==1)
    % [bLp, bHp, a] = bandsplittingfilterscoeffs(120,MultiwavSR);
    % [a,bLp] = ComputeLowPassBiquadCoefficients(48000,120,-15);
    a = [1.04418278,-1.99975324, 0.955817223]; % Biquad coefficients
    bLp = [6.16908073e-05, 0.000123381615, 6.16908073e-05]; % Biquad coefficients

    if(strcmp(Chformat,'SMPTE'))
        s_LFE = filter(bLp, a,s(:,4));
        s(:,4) = s_LFE;
    elseif(strcmp(Chformat,'PT'))
        s_LFE = filter(bLp, a,s(:,8));
        s(:,8) = s_LFE;
    elseif(strcmp(Chformat,'Wwise'))
        s_LFE = filter(bLp, a,s(:,4));
        s(:,4) = s_LFE;
    end

    disp('LPF Filter applied');

    lpfstring = 'LFE_LPF';

else
    lpfstring = 'LFE_Full';
end

%% Downmix Coeffiecients
if(strcmp(Chformat,'SMPTE'))

    if(nch == 17)
       gainL = [1.0, 0.0, 0.707, 1.0, 0.707, 0.0, 0.707, 0.0, 0.5, 0.707, 0.0, 0.5, 0.0, 0.707, 0.0, 0.5, 0.0];
       gainR = [0.0, 1.0, 0.707, 1.0, 0.0, 0.707, 0.0, 0.707, 0.5, 0.0, 0.707, 0.0, 0.5, 0.0, 0.707, 0.0, 0.5];
    else
        gainL = [1.0, 0.0, 0.707, 1.0, 0.707, 0.0, 0.707, 0.0, 0.707, 0.0, 0.5, 0.0, 0.707, 0.0, 0.5, 0.0];
        gainR = [0.0, 1.0, 0.707, 1.0, 0.0, 0.707, 0.0, 0.707, 0.0, 0.707, 0.0, 0.5, 0.0, 0.707, 0.0, 0.5];
    end

elseif(strcmp(Chformat,'PT'))
    gainL = [1.0,0.707, 0.0, 0.707, 0.0, 0.707, 0.0, 1.0 , 0.707, 0.0, 0.5, 0.0, 0.707, 0.0, 0.5, 0.0];
    gainR = [0.0,0.707, 1.0, 0.0, 0.707, 0.0, 0.707, 1.0 , 0.0, 0.707, 0.0, 0.5, 0.0, 0.707, 0.0, 0.5];
elseif(strcmp(Chformat,'Wwise'))
    gainL = [1.0, 0.0, 0.707, 1.0, 0.707, 0.0, 0.707, 0.0, 0.707, 0.0, 0.5, 0.0, 0.707, 0.0, 0.5, 0.0];
    gainR = [0.0, 1.0, 0.707, 1.0, 0.0, 0.707, 0.0, 0.707, 0.0, 0.707, 0.0, 0.5, 0.0, 0.707, 0.0, 0.5];
elseif(strcmp(Chformat,'Ambi'))
    % Decode the ambisonic sound field to a stereo loudspeaker pair.
    Downmix_SpeakerAngles_Az = [90 270]; Downmix_SpeakerAngles_El = [0 0];
    order = sqrt(nch) - 1; % Order of the ambisonic sound field
    gains = ambencodecoeff(order, deg2rad(Downmix_SpeakerAngles_Az), deg2rad(Downmix_SpeakerAngles_El)); % Obtain the decoder coeficients

    % OPTION 1: Apply energy-based normalization to decoder coefficients
    % This maintains relative balance but prevents excessive amplification
    energy_norm_factor = 1.0 / sqrt(max(sum(gains.^2, 2)));
    gains = gains * energy_norm_factor;

    gainL = gains(1,:);
    gainR = gains(2,:);

end

gainL = gainL'; % Convert row matrix to a column matrix
gainR = gainR'; % Convert row matrix to a column matrix

%% Apply the downmix coefficients
outdownmix = [s*gainL(1:nch) s*gainR(1:nch)];

% Optional: Apply a conservative safety limiter instead of normalization
% This clips only the peaks that exceed ±1, maintaining most of the dynamic range

if(strcmp(Chformat,'Ambi'))
safety_threshold = 0.98;
outdownmix = safety_threshold * tanh(outdownmix / safety_threshold);
end
% outdownmix = max(-safety_threshold, min(safety_threshold, outdownmix));


% % Normalize the output to be under 0 dB (peak amplitude <= 1.0)
% % Find the absolute maximum value in the entire output signal
% max_val = max(abs(outdownmix(:)));
% 
% % Define desired headroom in dB (e.g., -0.1 dB means peak will be at -0.1 dBFS)
% headroom_dB = -0.1; % You can adjust this value, e.g., -0.5, -3, etc.
% scale_factor_headroom = 10^(headroom_dB / 20); % Convert dB to linear gain
% 
% if max_val > 0 % Avoid division by zero if the signal is entirely silent
%     outdownmix = outdownmix / max_val; % First, normalize to 0 dBFS (peak at 1.0)
%     disp(['Normalized output by factor: ' num2str(max_val)]);
% end

% % Apply the headroom scaling
% outdownmix = outdownmix * scale_factor_headroom;
% disp(['Applied ' num2str(headroom_dB) ' dB headroom. New peak will be ' num2str(max(abs(outdownmix(:))))]);



%% Write to an Audio File
audiowrite([outputpname 'Downmix_' lpfstring '_' Chformat '_' fname] ,outdownmix, fs, 'BitsPerSample', 32);

end

