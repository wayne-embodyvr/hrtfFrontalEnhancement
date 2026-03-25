function mixAudioFiles(gains)
    % Use uigetdir to interactively select a folder
    folderPath = uigetdir;
    
    % Get a list of all .wav files in the folder
    files = dir(fullfile(folderPath, '*.wav'));
    numFiles = length(files);
    
    % Check if the number of gains matches the number of files
    if length(gains) ~= numFiles
        error('The number of gains does not match the number of audio files.');
    end
    
    % Initialize a variable to hold the sum of all audio files
    sumAudio = [];
    
    % Loop through each file
    for k = 1:numFiles
        % Read the k-th audio file
        [audioIn, fs] = audioread(fullfile(folderPath, files(k).name));
        
        % Apply the k-th gain
        audioIn = audioIn * gains(k);
        
        % If this is the first file, copy the audio data to the sum
        % Otherwise, add the audio data to the sum
        if isempty(sumAudio)
            sumAudio = audioIn;
        else
            % If the audio files are of different lengths, zero-pad the shorter one
            if size(audioIn, 1) < size(sumAudio, 1)
                audioIn = [audioIn; zeros(size(sumAudio, 1) - size(audioIn, 1), 2)];
            elseif size(audioIn, 1) > size(sumAudio, 1)
                sumAudio = [sumAudio; zeros(size(audioIn, 1) - size(sumAudio, 1), 2)];
            end
            
            % Add the audio data to the sum
            sumAudio = sumAudio + audioIn;
        end
    end
    
    % Write the summed audio to a new .wav file in the same folder
    audiowrite(fullfile(folderPath, 'Tuning123_summedAudio.wav'), sumAudio, fs,'BitsPerSample', 32);
end
