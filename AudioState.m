classdef AudioState < handle
    % AUDIOSTATE State management for loaded audio data
    %
    % Holds all audio data and metadata that was previously in global variables.
    % Manages audio buffers for different rendering modes (Ambisonics, Multichannel,
    % Object, Voice Panning).
    %
    % Example:
    %   audio = AudioState();
    %   audio.loadAmbisonics('5oa_audio.wav');
    %   fprintf('Channels: %d, SR: %d\n', audio.AmbiChannels, audio.AmbiSampleRate);
    %
    % Python equivalent:
    %   @dataclass
    %   class AudioState:
    %       ambi_audio: np.ndarray = None
    %       ambi_sample_rate: int = 48000
    %       ambi_filename: str = ''
    %
    % See also: RenderConfig, SofaState

    properties
        %% Ambisonics Audio
        y_Ambi = []                     % Ambisonics audio data [samples x channels]
        Ambiwavfilename char = ''       % Ambisonics source filename
        Ambiwavpathname char = ''       % Ambisonics source path
        AmbiSampleRate double = 48000   % TOAwavSR

        %% Multichannel Audio
        s = []                          % Multichannel audio (reordered)
        s1 = []                         % Multichannel audio (original)
        multiwavfilename char = ''
        multiwavpathname char = ''
        MultiSampleRate double = 48000  % MultiwavSR
        Multiformat char = ''           % Detected format (e.g., '7.1.4')
        n_ch double = 0                 % Number of channels

        %% From Software Multichannel
        s2 = []                         % FS multichannel audio
        FSmultiwavfilename char = ''
        FSmultiwavpathname char = ''
        FSMultiSampleRate double = 48000
        FSMultiformat char = ''

        %% Voice Panning Audio
        y_vp = []                       % Voice panning audio
        VPwavfilename char = ''
        VPwavfpathname char = ''
        VPSampleRate double = 48000     % VPwavfSR

        %% Object Audio
        yObj = []                       % Object audio
        Objwavfilename char = ''
        Objwavfpathname char = ''
        ObjSampleRate double = 48000    % ObjwavSR

        %% Ground Truth (for comparison)
        GTwavfilename char = ''
        GTwavpathname char = ''
        GTfolder char = ''

        %% Plugin Output (for comparison)
        PlugOutwavfilename char = ''
        PlugOutwavpathname char = ''
        Pluginfolder char = ''

        %% Rendered Output
        Binaudio_5OAUpmix_NoLFE = []    % Intermediate binaural for upmix
    end

    properties (Dependent)
        AmbiOrder                       % Detected ambisonic order
        AmbiChannels                    % Number of ambisonic channels
    end

    methods
        function obj = AudioState()
            % Constructor
        end

        function loadAmbisonics(obj, filepath)
            % Load ambisonics audio file
            [obj.Ambiwavpathname, name, ext] = fileparts(filepath);
            obj.Ambiwavfilename = [name ext];
            obj.Ambiwavpathname = [obj.Ambiwavpathname '/'];

            [obj.y_Ambi, obj.AmbiSampleRate] = audioread(filepath);
        end

        function loadMultichannel(obj, filepath, fileFormat)
            % Load multichannel audio file
            % fileFormat: 'SMPTE', 'Wwise', 'PT', '12chDirectProcessing'

            [obj.multiwavpathname, name, ext] = fileparts(filepath);
            obj.multiwavfilename = [name ext];
            obj.multiwavpathname = [obj.multiwavpathname '/'];

            [obj.s1, obj.MultiSampleRate] = audioread(filepath);
            obj.n_ch = size(obj.s1, 2);

            % Detect format
            obj.Multiformat = detectMultichannelFormat(obj.n_ch);

            % Reorder channels based on file format
            obj.s = obj.reorderChannels(obj.s1, fileFormat);
        end

        function loadVoicePanning(obj, filepath)
            % Load voice panning audio file
            [obj.VPwavfpathname, name, ext] = fileparts(filepath);
            obj.VPwavfilename = [name ext];
            obj.VPwavfpathname = [obj.VPwavfpathname '/'];

            [obj.y_vp, obj.VPSampleRate] = audioread(filepath);
        end

        function loadObject(obj, filepath)
            % Load object audio file
            [obj.Objwavfpathname, name, ext] = fileparts(filepath);
            obj.Objwavfilename = [name ext];
            obj.Objwavfpathname = [obj.Objwavfpathname '/'];

            [obj.yObj, obj.ObjSampleRate] = audioread(filepath);
        end

        function order = get.AmbiOrder(obj)
            % Get ambisonic order from channel count
            nCh = size(obj.y_Ambi, 2);
            if nCh == 4
                order = 1;
            elseif nCh == 16
                order = 3;
            elseif nCh == 36
                order = 5;
            else
                order = sqrt(nCh) - 1;  % General formula
            end
        end

        function nCh = get.AmbiChannels(obj)
            % Get number of ambisonic channels
            nCh = size(obj.y_Ambi, 2);
        end

        function reset(obj)
            % Clear all audio data
            obj.y_Ambi = [];
            obj.s = [];
            obj.s1 = [];
            obj.s2 = [];
            obj.y_vp = [];
            obj.yObj = [];
            obj.Binaudio_5OAUpmix_NoLFE = [];
        end

        function disp(obj)
            % Custom display
            fprintf('AudioState:\n');
            if ~isempty(obj.y_Ambi)
                fprintf('  Ambisonics: %d samples x %d ch @ %d Hz\n', ...
                    size(obj.y_Ambi, 1), size(obj.y_Ambi, 2), obj.AmbiSampleRate);
            end
            if ~isempty(obj.s)
                fprintf('  Multichannel: %d samples x %d ch @ %d Hz (%s)\n', ...
                    size(obj.s, 1), size(obj.s, 2), obj.MultiSampleRate, obj.Multiformat);
            end
            if ~isempty(obj.y_vp)
                fprintf('  Voice Panning: %d samples @ %d Hz\n', ...
                    size(obj.y_vp, 1), obj.VPSampleRate);
            end
            if ~isempty(obj.yObj)
                fprintf('  Object: %d samples @ %d Hz\n', ...
                    size(obj.yObj, 1), obj.ObjSampleRate);
            end
        end
    end

    methods (Access = private)
        function s_out = reorderChannels(~, s_in, fileFormat)
            % Reorder channels based on file format
            n_ch = size(s_in, 2);

            if strcmp(fileFormat, '12chDirectProcessing')
                s_out = s_in;
            elseif strcmp(fileFormat, 'PT')
                if n_ch >= 9
                    s_out = [s_in(:, 1:7), s_in(:, 9:n_ch), s_in(:, 8)];
                else
                    s_out = s_in;
                end
            else
                % SMPTE/Wwise: Move LFE to end
                if n_ch == 15
                    s_out = s_in;
                elseif n_ch >= 5
                    s_out = [s_in(:, 1:3), s_in(:, 5:n_ch), s_in(:, 4)];
                else
                    s_out = s_in;
                end
            end
        end
    end
end
