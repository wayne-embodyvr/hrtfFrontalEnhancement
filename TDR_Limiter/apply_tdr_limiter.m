function output_audio = apply_tdr_limiter(input_wav_path, output_wav_path)
% APPLY_TDR_LIMITER  Apply TDR Limiter to a stereo WAV file.
%
%   Reads a stereo WAV, applies the TDR limiter with Immerse plugin defaults
%   (+2 dB input gain, SINGLE_BAND mode, threshold=-0.1 dB, knee=2 dB,
%   release=50 ms, brickwall=on), and writes the result.
%
%   Usage:
%       apply_tdr_limiter('binaural_output.wav', 'binaural_limited.wav')
%
%       output = apply_tdr_limiter('binaural_output.wav')
%       % Returns limited audio without writing to file
%
%   Inputs:
%       input_wav_path  - Path to input stereo WAV file
%       output_wav_path - (Optional) Path to write limited WAV file
%
%   Output:
%       output_audio    - Nx2 double matrix of limited stereo audio

    [audio, fs] = audioread(input_wav_path, 'native');
    audio = double(audio);

    if size(audio, 2) ~= 2
        error('Input audio must be stereo (2 channels). Got %d channels.', size(audio, 2));
    end

    % Apply TDR Limiter via MEX
    output_audio = tdr_limiter_mex(audio, fs);

    % Write output if path provided
    if nargin >= 2 && ~isempty(output_wav_path)
        audiowrite(output_wav_path, output_audio, fs, 'BitsPerSample', 64);
        fprintf('Wrote limited audio to: %s\n', output_wav_path);
    end
end
