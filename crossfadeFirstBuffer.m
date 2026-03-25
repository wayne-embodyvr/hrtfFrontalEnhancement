function crossfadeFirstBuffer(bufferSize,transition)

% Read two audio files
PerFile = '/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/MatlabRendererApp_v4.9/MatlabRenders/COD/scott_cod_v9(cod_gt_0.7.0)/test/GT/1_Tuning1_15_7.1.4.4_SMPTE_Wet_MatlabRender_Multichannel_LFE_LPF_scott_cod_v9_originalIR.sofa_7.1.4.4_PinkNoise_48k_-12dB_SMPTE.wav_48000_NoHPEQ.wav';
UniFile = '/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/MatlabRendererApp_v4.9/MatlabRenders/COD/scott_cod_v9(cod_gt_0.7.0)/test/GT/2_Tuning1_15_7.1.4.4_SMPTE_Wet_MatlabRender_Multichannel_LFE_LPF_universal_cod_universal_v12_originalIR.sofa_7.1.4.4_PinkNoise_48k_-12dB_SMPTE.wav_48000_NoHPEQ.wav';
Uni_OA_File = '/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/MatlabRendererApp_v4.9/MatlabRenders/COD/scott_cod_v9(cod_gt_0.7.0)/OverlapAdd/Universal_OABuffer_7.1.4PinkNoise.wav';
Per_OA_File = '/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/MatlabRendererApp_v4.9/MatlabRenders/COD/scott_cod_v9(cod_gt_0.7.0)/OverlapAdd/Personalized_OABuffer_7.1.4PinkNoise.wav';

% file1Path = '/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/MatlabRendererApp_v4.8/MatlabRenders/COD/LFE_lpf_Mixergains_DiffStudioSpkrGains/Downmix/Downmix_LFE_LPF_7.1.4.4_PinkNoise_48k.wav';
% file2Path = '/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/MatlabRendererApp_v4.8/MatlabRenders/COD/scott2_cod_013bb6cf5d944c0399019d88bd5aa542_v2p2_all_images_color_scheme_correction/Case5_Immerse_NoXfade/Tuning1_15_7.1.4.4_SMPTE_Wet_MatlabRender_Multichannel_LFE_LPF_scott2_cod_013bb6cf5d944c0399019d88bd5aa542_v2p2_all_images_color_scheme_correction_originalIR.sofa_7.1.4.4_PinkNoise_48k.wav_48000_NoHPEQ.wav';
% File 1 : Downmix is Ramped down
% File 2 : Immerse is Ramped up
[Per, Fs1] = audioread(PerFile);
[Uni, Fs2] = audioread(UniFile);
[Per_OA_buffer, ~] = audioread(Per_OA_File);
[Uni_OA_buffer, ~] = audioread(Uni_OA_File);

% Ensure the audio files have the same sampling rate
if Fs1 ~= Fs2
    error('Sampling rates of the two files must be the same');
end

% Ensure the buffer size is not larger than the smallest file
if bufferSize > min(length(Per), length(Uni))
    error('Buffer size is larger than one of the files');
end

% Extract the first buffer from each file
Perbuffer = Per(1:bufferSize,:);
Unibuffer = Uni(1:bufferSize,:);

% Create a linear crossfade window
crossfadeWindow = ((0:1:bufferSize -1)./(bufferSize - 1))';
% crossfadeWindow = linspace(0, 1, bufferSize)';

% Perform the crossfade
if strcmp(transition,'Per2Uni')
    
    Per_OA_buffer = Per_OA_buffer(1:bufferSize,:);
    Perbuffer = Perbuffer + Per_OA_buffer;
    crossfadedBuffer(:,1) = Perbuffer(:,1) .* (1 - crossfadeWindow) + Unibuffer(:,1) .* crossfadeWindow;
    crossfadedBuffer(:,2) = Perbuffer(:,2) .* (1 - crossfadeWindow) + Unibuffer(:,2) .* crossfadeWindow;
    % Replace the first buffer of file1 with the crossfaded buffer
    Uni(1:bufferSize,:) = crossfadedBuffer;
    fout = Uni;

elseif strcmp(transition,'Uni2Per')
   
        Uni_OA_buffer = Uni_OA_buffer(1:bufferSize,:);
        Unibuffer = Unibuffer + Uni_OA_buffer;
        crossfadedBuffer(:,1) = Unibuffer(:,1) .* (1 - crossfadeWindow) + Perbuffer(:,1) .* crossfadeWindow;
        crossfadedBuffer(:,2) = Unibuffer(:,2) .* (1 - crossfadeWindow) + Perbuffer(:,2) .* crossfadeWindow;
        % Replace the first buffer of file1 with the crossfaded buffer
        Per(1:bufferSize,:) = crossfadedBuffer;
        fout = Per;
    
 elseif strcmp(transition,'Uni2Uni')
        Uni_OA_buffer = [Uni_OA_buffer ; zeros(size(Uni,1) - 1024,2)];
        fout = Uni +  Uni_OA_buffer;
 elseif strcmp(transition,'Per2Per')

        Per_OA_buffer = [Per_OA_buffer ; zeros(size(Per,1) - 1024,2)];
        fout = Per +  Per_OA_buffer;
end


% Write the result to a new file
audiowrite(['crossfadedAudio_' transition '_' num2str(bufferSize) '.wav'], fout, Fs1,'BitsPerSample',32);

end

