function [diffusionVec, vx] = getDiffusionVector(layoutVec, obj_angle, vx, totalEnergy, cutOff)

[x,y,z] = sphericalToCartesian(obj_angle(:,1), obj_angle(:,2));

summation = 0;
deficitSummation = 0;
deficitEnergy = 0;

numSpeakers = length(layoutVec);


diffusionVecLocal = zeros(numSpeakers, 1);
overflowVec = false(numSpeakers, 1);
lowerCutoffVec = false(numSpeakers, 1);

for i = 1:numSpeakers
    % EU distance:
    distanceFactor = sqrt((x - layoutVec(i,1))^2 + (y - layoutVec(i,2))^2 + (z - layoutVec(i,3))^2);
    
    if distanceFactor > 1.4142 % maximum Eu distance to consider 
        lowerCutoffVec(i) = true;
    end
    
    distanceFactor = snapToZeroOrOne(distanceFactor);
    
    if ~lowerCutoffVec(i)
        if distanceFactor ~= 0
            distanceFactor = 1 / distanceFactor;
        else
            distanceFactor = 40;
        end
        
        summation = summation + distanceFactor;
        diffusionVecLocal(i) = distanceFactor;
    end
end

diffusionVec = zeros(numSpeakers, 1);

for i = 1:numSpeakers
    if summation ~= 0
        diffusionVec(i) = diffusionVecLocal(i) / summation;
    end
    
    diffusionVec(i) = diffusionVec(i) * totalEnergy;
    
    if diffusionVec(i) >= cutOff
        deficitEnergy = deficitEnergy + totalEnergy - cutOff;
        overflowVec(i) = true;
        diffusionVec(i) = cutOff;
        deficitSummation = deficitSummation + summation - diffusionVecLocal(i);
    end
end

for i = 1:numSpeakers
    if ~overflowVec(i) && deficitSummation ~= 0
        diffusionVec(i) = diffusionVecLocal(i) / deficitSummation;
        diffusionVec(i) = diffusionVec(i) * deficitEnergy;
        diffusionVec(i) = min(diffusionVec(i), cutOff);
    end
    
    vx(i)  = vx(i) + diffusionVec(i,:);
    
    if vx(i) <= 0.16
        vx(i) = smoothenedVal(vx(i));
    end
end

end

function [x, y, z] = sphericalToCartesian(azimuth, elevation)
% Converts spherical coordinates (azimuth, elevation) to cartesian coordinates (x, y, z)
% Inputs:
%   azimuth: azimuth angle in degrees
%   elevation: elevation angle in degrees
% Outputs:
%   x, y, z: cartesian coordinates

    degToRad = pi / 180.0;
    azimuth = azimuth * degToRad;
    elevation = elevation * degToRad;

    cosElevation = cos(elevation);
    x = cosElevation * cos(azimuth);
    y = cosElevation * sin(azimuth);
    z = sin(elevation);
end

function snapped = snapToZeroOrOne(value)
if value < 0.00001
    snapped = 0;
elseif (abs(value - 1) < 0.00001)
    snapped = 1;
end
snapped = value;
end

function smoothed = smoothenedVal(param)
% Computes smoothed value of the input parameter
% Input:
%   param: input parameter
% Output:
%   smoothed: smoothed value of the input parameter

    if (param >= 0.08)
        smoothed = 1.5 * param - 0.08;
    elseif (param >= 0.05)
        smoothed = param - 0.04;
    elseif (param >= 0.025)
        smoothed = 0.4285714 * param - 0.0057142;
    else
        smoothed = 0.2 * param;
    end
end

