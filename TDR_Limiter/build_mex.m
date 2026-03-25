% BUILD_MEX  Compile the TDR Limiter MEX function for MATLAB.
%
% Prerequisites:
%   - macOS TDR library (.a or .dylib) — obtain from team
%   - MATLAB with a supported C compiler (Xcode Command Line Tools on macOS)
%
% Usage:
%   cd into this directory, then run: build_mex

%% ---- Configuration ----
tdr_lib = fullfile(pwd, 'TDR Library E', 'MacOS_Release', 'libTDR Library E.dylib');

% Verify the library exists
if ~isfile(tdr_lib)
    error('TDR library not found at: %s', tdr_lib);
end

%% ---- Build ----
fprintf('Building tdr_limiter_mex...\n');
fprintf('  Header dir: %s\n', pwd);
fprintf('  TDR library: %s\n', tdr_lib);

sdk_path = '/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk';

mex('CC=/usr/bin/clang', ...
    ['CFLAGS=$CFLAGS -isysroot ' sdk_path], ...
    ['LDFLAGS=$LDFLAGS -isysroot ' sdk_path], ...
    'tdr_limiter_mex.c', ...
    ['-I' pwd], ...
    tdr_lib, ...
    '-R2018a');

fprintf('Build successful! You can now use:\n');
fprintf('  output = tdr_limiter_mex(audio, sample_rate)\n');
fprintf('  apply_tdr_limiter(''input.wav'', ''output.wav'')\n');
