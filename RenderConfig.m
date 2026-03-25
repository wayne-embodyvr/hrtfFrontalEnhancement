classdef RenderConfig < handle
    % RENDERCONFIG Configuration settings for binaural rendering
    %
    % Centralizes all render settings that were previously global variables.
    % This class prepares the codebase for Python migration where it maps
    % directly to a @dataclass.
    %
    % Example:
    %   config = RenderConfig();
    %   config.HRTFMode = 'Dry';
    %   config.HPEQ = 'Meta Quest 3';
    %   config.MinPhase = true;
    %
    % Python equivalent:
    %   @dataclass
    %   class RenderConfig:
    %       hrtf_mode: str = 'Dry'
    %       hpeq: str = 'NoEQ'
    %       min_phase: bool = False
    %
    % See also: SofaState, AudioState

    properties
        %% HRTF Processing Mode
        HRTFMode char = 'Dry'           % 'Dry' (anechoic) or 'Wet' (reverberant)
        HRTFAmbiMode char = 'Dry'       % HRTF mode for Ambisonics
        HRTFMCMode char = 'Dry'         % HRTF mode for Multichannel
        HRTFVPMode char = 'Dry'         % HRTF mode for Voice Panning
        HRTFObjMode char = 'Dry'        % HRTF mode for Object rendering
        FSHRTFMCMode char = 'Dry'       % HRTF mode for From Software experiments

        %% Ambisonics Settings
        Decoder char = 'Default'        % 'Default', 'ModeMatch', or 'MaxRe'
        MinPhase logical = false        % Use minimum phase HRIRs
        Ambishelf logical = false       % Apply ambishelf filtering
        Compfilterflg logical = false   % Apply compensation filter
        CoeffsGainArray = []            % Custom ambishelf coefficients
        NonSHProcessing logical = false % Non-spherical harmonics processing
        OAUpmix logical = false         % Object audio upmix
        AmbiDownmix logical = false     % Downmix ambisonics to stereo

        %% Multichannel Settings
        MCFileFormat char = 'Wwise'     % 'SMPTE', 'Wwise', 'PT', '12chDirectProcessing'
        FSFileFormat char = 'Wwise'     % File format for From Software
        ConvMode char = 'Direct'        % 'Direct' or 'OLA' (overlap-add)
        SkipSHChannel logical = false   % Skip SH channel processing
        SHEncoderProcessing logical = false
        WindowsDriver logical = false   % Windows driver compatibility

        %% Headphone EQ
        HPEQ char = 'NoEQ'              % Headphone model or 'NoEQ'
        HPname char = ''                % Custom headphone name

        %% Client/Tuning
        Client char = 'Tuning'          % Client name for speaker angles
        TuningMode char = 'CLEAN'       % 'CLEAN', 'BGM', 'SFX'
        TuningString char = ''          % Tuning description string
        Tuning1 logical = false
        Tuning2 logical = false
        Tuning3 logical = false

        %% LFE Settings
        LFE logical = false             % Enable LFE channel
        FSLFE logical = false           % LFE for From Software

        %% Spatialization (From Software experiments)
        Downmixvalue double = 0
        SideRearSpatializevalue double = 0
        ElevSpatializevalue double = 0
        LCRSpatializevalue double = 0
        EnableLCRModeValue logical = false
        ElevModeValue logical = false

        %% Min Phase per channel group
        LCRMinPhase logical = false
        SidesMinPhase logical = false
        RearsMinPhase logical = false
        TopsMinPhase logical = false

        %% Processing Flags
        FS5OARender logical = false
        HybridProcessing logical = false
        OneclickFlg logical = false

        %% Object Rendering
        ObjAlgo char = 'CustomVBAP'     % 'CustomVBAP' or 'ComputePositioning'
        SourceMoving logical = false
        NumberofObjects char = 'Single' % 'Single' or 'Multiple'

        %% Output
        renderpname char = ''           % Output render path
    end

    methods
        function obj = RenderConfig()
            % Constructor - initialize with defaults
            obj.renderpname = [pwd '/MatlabRenders/'];
        end

        function reset(obj)
            % Reset all settings to defaults
            mc = metaclass(obj);
            props = mc.PropertyList;
            for i = 1:length(props)
                if ~props(i).Constant && ~props(i).Dependent
                    obj.(props(i).Name) = props(i).DefaultValue;
                end
            end
        end

        function s = toStruct(obj)
            % Convert to struct for compatibility with legacy code
            mc = metaclass(obj);
            props = mc.PropertyList;
            s = struct();
            for i = 1:length(props)
                if ~props(i).Constant && ~props(i).Dependent
                    s.(props(i).Name) = obj.(props(i).Name);
                end
            end
        end

        function loadFromStruct(obj, s)
            % Load settings from a struct
            fields = fieldnames(s);
            for i = 1:length(fields)
                if isprop(obj, fields{i})
                    obj.(fields{i}) = s.(fields{i});
                end
            end
        end

        function disp(obj)
            % Custom display
            fprintf('RenderConfig:\n');
            fprintf('  HRTF Mode:    %s\n', obj.HRTFMode);
            fprintf('  Decoder:      %s\n', obj.Decoder);
            fprintf('  HPEQ:         %s\n', obj.HPEQ);
            fprintf('  Client:       %s\n', obj.Client);
            fprintf('  MinPhase:     %d\n', obj.MinPhase);
            fprintf('  Ambishelf:    %d\n', obj.Ambishelf);
            fprintf('  ConvMode:     %s\n', obj.ConvMode);
        end
    end
end
