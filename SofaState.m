classdef SofaState < handle
    % SOFASTATE State management for SOFA file data
    %
    % Holds all SOFA-related data that was previously in global variables.
    % Manages HRIR files, paths, and associated metadata.
    %
    % Example:
    %   sofa = SofaState();
    %   sofa.loadSofaFile('/path/to/hrir.sofa');
    %   fprintf('Sample rate: %d Hz\n', sofa.SampleRate);
    %
    % Python equivalent:
    %   @dataclass
    %   class SofaState:
    %       filename: str = ''
    %       pathname: str = ''
    %       sample_rate: int = 48000
    %
    % See also: RenderConfig, AudioState

    properties
        %% File paths
        Sofafilename char = ''          % Current SOFA filename
        Sofapathname char = ''          % Path to SOFA directory
        SofaMatfilename char = ''       % Processed MAT filename (*_originalIR.sofa)
        SofaParamfilename char = ''     % Extra params file (*_extra_params.mat)
        SofaHPEQfilename char = ''      % HPEQ data file (*_phpeq_data.mat)

        %% File list (for batch processing)
        sofanamelist = []               % List of SOFA files in folder

        %% Parsed name
        namesplt cell = {}              % Split filename parts

        %% Sample rate
        SampleRate double = 48000       % SOFA sample rate (SofaSR)

        %% Loaded data
        Sofaparam = []                  % Extra parameters struct
        SpeakerAngles = []              % Speaker angles from params
        LFEGain = 0                     % LFE gain from params
    end

    methods
        function obj = SofaState()
            % Constructor
        end

        function loadSofaFile(obj, filepath)
            % Load a single SOFA file
            % filepath: full path to .sofa file

            [obj.Sofapathname, name, ext] = fileparts(filepath);
            obj.Sofafilename = [name ext];
            obj.Sofapathname = [obj.Sofapathname '/'];

            % Parse filename
            obj.namesplt = strsplit(obj.Sofafilename, '.');

            % Set derived filenames
            obj.SofaMatfilename = [obj.namesplt{1} '_originalIR.sofa'];
            obj.SofaParamfilename = [obj.namesplt{1} '_extra_params.mat'];
            obj.SofaHPEQfilename = [obj.namesplt{1} '_phpeq_data.mat'];

            % Initialize file list with single file
            obj.sofanamelist = struct('name', obj.SofaMatfilename);
        end

        function loadSofaFolder(obj, folderpath)
            % Load all SOFA files from a folder
            % folderpath: path to folder containing .sofa files

            obj.Sofapathname = folderpath;
            if ~endsWith(obj.Sofapathname, '/')
                obj.Sofapathname = [obj.Sofapathname '/'];
            end

            % Get list of SOFA files
            obj.sofanamelist = dir(fullfile(obj.Sofapathname, '*.sofa'));

            % Process each file to get derived names
            for k = 1:length(obj.sofanamelist)
                namesplt_k = strsplit(obj.sofanamelist(k).name, '.');
                obj.sofanamelist(k).matname = [namesplt_k{1} '_originalIR.sofa'];
            end
        end

        function loadParams(obj)
            % Load extra parameters if available
            paramFile = fullfile(obj.Sofapathname, obj.SofaParamfilename);
            if exist(paramFile, 'file')
                obj.Sofaparam = load(paramFile);
                if isfield(obj.Sofaparam, 'StudioSpeakerAngles')
                    obj.SpeakerAngles = obj.Sofaparam.StudioSpeakerAngles(:, 1:2);
                end
                if isfield(obj.Sofaparam, 'StudioLFEGain')
                    obj.LFEGain = obj.Sofaparam.StudioLFEGain;
                end
            end
        end

        function hpeq = loadHPEQ(obj)
            % Load headphone EQ data
            hpeqFile = fullfile(obj.Sofapathname, obj.SofaHPEQfilename);
            if exist(hpeqFile, 'file')
                hpeq = load(hpeqFile);
            else
                hpeq = [];
                warning('HPEQ file not found: %s', hpeqFile);
            end
        end

        function reset(obj)
            % Clear all loaded data
            obj.Sofafilename = '';
            obj.Sofapathname = '';
            obj.SofaMatfilename = '';
            obj.SofaParamfilename = '';
            obj.SofaHPEQfilename = '';
            obj.sofanamelist = [];
            obj.namesplt = {};
            obj.Sofaparam = [];
            obj.SpeakerAngles = [];
            obj.LFEGain = 0;
        end

        function disp(obj)
            % Custom display
            fprintf('SofaState:\n');
            fprintf('  Filename:    %s\n', obj.Sofafilename);
            fprintf('  Path:        %s\n', obj.Sofapathname);
            fprintf('  Sample Rate: %d Hz\n', obj.SampleRate);
            fprintf('  Files in list: %d\n', length(obj.sofanamelist));
        end
    end
end
