function [hrir, angles_hrir, Angles] = loadHRIRForObjectPanning(sofapathname, sofafilename, algorithm)
% LOADHRIRFOROBJECTPANNING Load and prepare HRIR data for object-based panning
%
% Loads the appropriate grid configuration and HRIR data based on the
% specified panning algorithm. Handles both CustomVBAP (25-point grid)
% and ComputePositioning (19-point grid) algorithms.
%
% Inputs:
%   sofapathname - Path to the SOFA file directory
%   sofafilename - SOFA filename
%   algorithm    - 'CustomVBAP' or 'ComputePositioning'
%
% Outputs:
%   hrir        - [N x samples x 2] HRIR array (permuted for easy indexing)
%   angles_hrir - [N x 2] array of HRIR measurement angles [az, el]
%   Angles      - [N x 2] array of speaker/layout angles for panning
%
% See also: SOFAload, PickHRIRs

% Load grid configuration based on algorithm
switch algorithm
    case 'CustomVBAP'
        % 25-point grid for CustomVBAP
        A = load('Object25PointVbapGrid.mat');
        Angles = A.Angles;

        B = load('Object25PointHRIRGrid.mat');
        angles_hrir = B.Angles;

    case 'ComputePositioning'
        % 19-point grid for ComputePositioning
        A = load('Object19PointLayoutVector.mat');
        Angles = A.Angles;  % Used as layoutVec in original code

        B = load('Object19PointHRIRGrid.mat');
        angles_hrir = B.Angles;

    otherwise
        error('Unknown algorithm: %s. Use ''CustomVBAP'' or ''ComputePositioning''.', algorithm);
end

% Load SOFA file
hrir_dry = SOFAload([sofapathname sofafilename]);

% Pick HRIRs at the specified angles
[hrir, ~] = PickHRIRs(hrir_dry, angles_hrir);

% Permute to [N x samples x 2] for easier indexing in convolution loops
% Original format from PickHRIRs is [N x 2 x samples]
hrir = permute(hrir, [1, 3, 2]);

end
