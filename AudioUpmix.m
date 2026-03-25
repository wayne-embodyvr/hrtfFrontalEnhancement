function AudioUpmix(upmixgaindB,Chformat)
% Example : AudioUpmix(-12), where -12 is -12 dB. 
% For EA and 

[filename, pathname] = uigetfile('*.wav', 'Pick 7.1 Audio File to Upmix');

fname = strsplit(filename, '.wav');

[audio_7_1,fs] = audioread([pathname filename]);

upmixgain = 10^(upmixgaindB/20);

% Assuming audio_7_1 is your 7.1 audio matrix with size [num_samples, 8]
num_samples = size(audio_7_1, 1);

% Initialize 7.1.4 audio matrix
audio_7_1_4 = zeros(num_samples, 12);

% Copy 7.1 audio to the appropriate channels
audio_7_1_4(:, 1:8) = audio_7_1;

if(strcmp(Chformat,'SMPTE'))
    % Upmix: Copy surround channels to height channels
    audio_7_1_4(:, 9:10) = upmixgain.*audio_7_1(:, 5:6);  % Left and right surround
    audio_7_1_4(:, 11:12) = upmixgain.*audio_7_1(:, 7:8); % Left and right back
elseif(strcmp(Chformat,'PT'))
    % Upmix: Copy surround channels to height channels
    audio_7_1_4(:, 9:10) = upmixgain.*audio_7_1(:, 4:5);  % Left and right surround
    audio_7_1_4(:, 11:12) = upmixgain.*audio_7_1(:, 6:7); % Left and right back
end


% % Decorrelation using all-pass filter
% b = [0.7; -0.7];  % Filter coefficients, adjust these values to your needs
% a = [1; -0.7];    % Filter coefficients, adjust these values to your needs
% audio_7_1_4(:, 9:12) = filter(b, a, audio_7_1_4(:, 9:12));

if(fs == 48000)
    UpmixtopEQ = audioread('Cyberpunk_upmixtopEQwithHPF_EQ_48000.wav');
elseif (fs == 44100)
    UpmixtopEQ = audioread('Cyberpunk_upmixtopEQwithHPF_EQ_44100.wav');
end

% Filtering for height channels with the Top EQ with HPF

audio_7_1_4(:, 9:12) = filter(UpmixtopEQ, 1, audio_7_1_4(:, 9:12));

audiowrite([pathname fname{1} '_Upmixto7p1p4.wav'],audio_7_1_4,fs,'BitsPerSample', 32);

end