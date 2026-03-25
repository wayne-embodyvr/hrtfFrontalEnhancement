function downmix7_1_4_4_to_7_1()
    % Function to downmix a 7.1.4.4 file to 7.1 format
    % Format of 7.1.4.4:
    % FL, FR, C, LFE, Ls, Rs, Lr, Rr, LTF, RTF, LTR, RTR, LBF, RBF, LBR, RBR
    % Ensure you have MATLAB's Audio Toolbox installed

    % Prompt user to select an audio file
    [file, path] = uigetfile({'*.wav;*.flac;*.mp3', 'Audio Files (*.wav, *.flac, *.mp3)'}, ...
                             'Select a 7.1.4.4 Audio File');
    if isequal(file, 0)
        disp('No file selected. Exiting...');
        return;
    end
    filename = fullfile(path, file);

    % Read the audio file
    [audioData, fs] = audioread(filename);
    numChannels = size(audioData, 2);

    % Ensure the file is in 7.1.4.4 format
    % if numChannels ~= 16
    %     error('Input file must have 16 channels in 7.1.4.4 format.');
    % end

    % Initialize the 7.1 downmixed audio output
    downmixedAudio = zeros(size(audioData, 1), 8);

    % Extract individual channels from the input
    FL = audioData(:, 1);
    FR = audioData(:, 2);
    C = audioData(:, 3);
    LFE = audioData(:, 4);
    Ls = audioData(:, 5);
    Rs = audioData(:, 6);
    Lr = audioData(:, 7);
    Rr = audioData(:, 8);
    LTF = audioData(:, 9);
    RTF = audioData(:, 10);
    LTR = audioData(:, 11);
    RTR = audioData(:, 12);
    % LBF = audioData(:, 13);
    % RBF = audioData(:, 14);
    % LBR = audioData(:, 15);
    % RBR = audioData(:, 16);

    % Apply the downmixing algorithm


    % downmixedAudio(:, 1) = FL + 0.707 * LTF + 0.707 * LBF; % FL
    % downmixedAudio(:, 2) = FR + 0.707 * RTF + 0.707 * RBF; % FR
    % downmixedAudio(:, 3) = C;                     % C
    % downmixedAudio(:, 4) = LFE;                           % LFE
    % downmixedAudio(:, 5) = Ls;                    % Ls
    % downmixedAudio(:, 6) = Rs;                    % Rs
    % downmixedAudio(:, 7) = Lr + 0.5 * LTR + 0.5 * LBR; % Lr
    % downmixedAudio(:, 8) = Rr + 0.5 * RTR + 0.5 * RBR; % Rr


    % downmixedAudio(:, 1) = FL + 0.707 * LTF ; % FL
    % downmixedAudio(:, 2) = FR + 0.707 * RTF ; % FR
    % downmixedAudio(:, 3) = C;                     % C
    % downmixedAudio(:, 4) = LFE;                           % LFE
    % downmixedAudio(:, 5) = Ls;                    % Ls
    % downmixedAudio(:, 6) = Rs;                    % Rs
    % downmixedAudio(:, 7) = Lr + 0.5 * LTR ; % Lr
    % downmixedAudio(:, 8) = Rr + 0.5 * RTR ; % Rr

    downmixedAudio(:, 1) = FL + 0.707 * LTF ; % FL
    downmixedAudio(:, 2) = FR + 0.707 * RTF ; % FR
    downmixedAudio(:, 3) = C;                     % C
    downmixedAudio(:, 4) = LFE;                           % LFE
    downmixedAudio(:, 5) = Ls;                    % Ls
    downmixedAudio(:, 6) = Rs;                    % Rs
    downmixedAudio(:, 7) = Lr + 0.5 * LTR ; % Lr
    downmixedAudio(:, 8) = Rr + 0.5 * RTR ; % Rr

    % downmixedAudio(:, 1) = FL ; % FL
    % downmixedAudio(:, 2) = FR; % FR
    % downmixedAudio(:, 3) = C;                     % C
    % downmixedAudio(:, 4) = LFE;                           % LFE
    % downmixedAudio(:, 5) = Ls;                    % Ls
    % downmixedAudio(:, 6) = Rs;                    % Rs
    % downmixedAudio(:, 7) = Lr ; % Lr
    % downmixedAudio(:, 8) = Rr ; % Rr
    % Normalize the output to avoid clipping
    % downmixedAudio = downmixedAudio / max(abs(downmixedAudio(:)));

    % Save the downmixed file
    [saveFile, savePath] = uiputfile('downmixed_7.1.wav', 'Save Downmixed 7.1 File');
    if isequal(saveFile, 0)
        disp('File not saved. Exiting...');
        return;
    end
    audiowrite(fullfile(savePath, saveFile), downmixedAudio, fs);
    disp('Downmixing complete. File saved.');
end
