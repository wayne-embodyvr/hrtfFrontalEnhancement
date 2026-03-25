function [G] = computeVbapGainsWithElevation(Angles, Az, El)
% COMPUTEVBAPGAINSWITHELEVATION Compute VBAP gains with elevation interpolation
%
% Computes 2D VBAP gains at two elevation planes and interpolates between
% them based on the source elevation. Handles 5 elevation bands:
%   - El <= -45:      Single plane at -45 degrees
%   - -45 < El <= 0:  Interpolate between -45 and 0 degrees
%   - 0 < El <= 45:   Interpolate between 0 and 45 degrees
%   - 45 < El <= 60:  Interpolate between 45 and 60 degrees
%   - 60 < El <= 90:  Interpolate between 60 and 90 degrees
%
% Inputs:
%   Angles - [N x 2] array of speaker angles [azimuth, elevation] in degrees
%   Az     - Source azimuth in degrees
%   El     - Source elevation in degrees
%
% Outputs:
%   G      - [N x 1] vector of VBAP gains for each speaker
%
% See also: ComputeVbap2D, findLsPairs, invertLsMtx, vbap

% Initialize output gain vector
G = zeros(length(Angles), 1);

% Define the elevation band boundaries and corresponding planes
elevationBands = [-Inf, -45, 0, 45, 60, 90];

% Find which band the source elevation falls into
bandIndex = find(El > elevationBands, 1, 'last');

if bandIndex == 1 || El <= -45
    % Band 1: El <= -45
    % Use single plane at -45 degrees (no interpolation needed)
    ind = find(Angles(:,2) == -45);
    [g] = ComputeVbap2D(Angles(ind)', Az);
    G(ind) = g;

else
    % Bands 2-5: Interpolate between two elevation planes

    % Get the lower and upper elevation planes for this band
    [lowerEl, upperEl, ind0, ind1] = getElevationPlanesForBand(Angles, bandIndex);

    % Compute 2D VBAP gains at each plane
    [g0] = ComputeVbap2D(Angles(ind0)', Az);

    % Handle top plane (90 degrees) - only one speaker
    if upperEl == 90
        g1 = 1;
    else
        [g1] = ComputeVbap2D(Angles(ind1)', Az);
    end

    % Compute interpolation multipliers using elevation mapping
    % Maps [lowerEl, upperEl] to [-45, 45] for vbap interpolation
    mul = computeElevationInterpolation(El, lowerEl, upperEl);

    % Apply interpolation multipliers
    g0 = g0 .* mul(1);
    g1 = g1 .* mul(2);

    % Assign gains to output vector
    G(ind0) = g0;
    G(ind1) = g1;
end

end


function [lowerEl, upperEl, ind0, ind1] = getElevationPlanesForBand(Angles, bandIndex)
% GETELEVATIONPLANESFORBAND Get elevation planes and indices for a given band
%
% Inputs:
%   Angles    - [N x 2] speaker angles
%   bandIndex - Index of elevation band (2-5)
%
% Outputs:
%   lowerEl - Lower elevation plane in degrees
%   upperEl - Upper elevation plane in degrees
%   ind0    - Indices of speakers at lower elevation
%   ind1    - Indices of speakers at upper elevation

switch bandIndex
    case 2  % -45 < El <= 0
        lowerEl = -45;
        upperEl = 0;
    case 3  % 0 < El <= 45
        lowerEl = 0;
        upperEl = 45;
    case 4  % 45 < El <= 60
        lowerEl = 45;
        upperEl = 60;
    case 5  % 60 < El <= 90
        lowerEl = 60;
        upperEl = 90;
    otherwise
        error('Invalid bandIndex: %d', bandIndex);
end

ind0 = find(Angles(:,2) == lowerEl);
ind1 = find(Angles(:,2) == upperEl);

end


function mul = computeElevationInterpolation(El, lowerEl, upperEl)
% COMPUTEELEVATIONINTERPOLATION Compute interpolation weights between planes
%
% Maps the elevation from [lowerEl, upperEl] to [-45, 45] and uses VBAP
% to compute smooth interpolation weights.
%
% Inputs:
%   El      - Source elevation in degrees
%   lowerEl - Lower elevation plane
%   upperEl - Upper elevation plane
%
% Outputs:
%   mul     - [1 x 2] interpolation multipliers [weight0, weight1]

% Calculate the linear mapping coefficients
% We want to map [lowerEl, upperEl] -> [-45, 45]
scale = 90 / (upperEl - lowerEl);
offset = -45 - scale * lowerEl;

% Map the elevation to the interpolation space
mappedEl = scale * El + offset;

% Use VBAP to compute smooth interpolation
Elang = [-45, 45];
[ls_groups] = findLsPairs(Elang);
layoutInvMtx = invertLsMtx(Elang, ls_groups);
mul = vbap(mappedEl, ls_groups, layoutInvMtx);

end
