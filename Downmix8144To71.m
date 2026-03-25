function buffer = Downmix8144To71()

[fname, pathname] = uigetfile('.wav'); %
[buffer, fs] = audioread([pathname fname]);
len = size(buffer,1);
nch = size(buffer,2);
% outputpname = [cd '/MatlabRenders/'];

% Constants
kHalfSqrRootTwo = 0.707;
kZeroPointFive = 0.5;

% Channel Mapping (1-based Indexing)
FL = 1;   FR = 2;
RL = 7;   RR = 8;
RC = 9;
TFL = 10;  TFR = 11;
TRL = 12; TRR = 13;

% --- Operations ---
s = zeros(len,8);
s(:,3:6) = buffer(:,3:6);

% Front Left += 0.707 * TopFrontL
s(:, FL) = buffer(:, FL) + (buffer(:, TFL) * kHalfSqrRootTwo);

% Front Right += 0.707 * TopFrontR
s(:, FR) = buffer(:, FR) + (buffer(:, TFR) * kHalfSqrRootTwo);

% Rear Left += 0.5 * TopRearL
s(:, RL) = buffer(:, RL) + (buffer(:, TRL) * kZeroPointFive) + (buffer(:, RC) * kZeroPointFive);

% Rear Right += 0.5 * TopRearR
s(:, RR) = buffer(:, RR) + (buffer(:, TRR) * kZeroPointFive) + (buffer(:, RC) * kZeroPointFive);


audiowrite('7.1_Downmixedfrom8p1p4p4_Callouts_17Ch_-6dB_48000_SMPTE.wav', s, fs, 'BitsPerSample', 32);

end