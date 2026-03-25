function [diffusionVec] = getDiffusionVector(layoutVec, az, el, vx, totalEnergy)
% EmbodyObjectRendererFX::getDiffusionVector implementation in Matlab

[x,y,z] = sphericalToCartesian(az, el);


summation = 0;
deficitSummation = 0;
deficitEnergy = 0;

numSpeakers = single(length(layoutVec));
cutOff = 1.25 / numSpeakers;

diffusionVecLocal = zeros(length(layoutVec), 1, 'single');
overflowVec = false(length(layoutVec), 1);

for i = 1:length(layoutVec)
    % Euclidean distance:
    distanceFactor = sqrt((x - layoutVec(i,4))^2 + (y - layoutVec(i,5))^2);
    % distanceFactor = snapToZeroOrOne(distanceFactor);

    if distanceFactor ~= 0
        distanceFactor = 1 / distanceFactor;
    else
        distanceFactor = 40;
    end


    summation = summation + distanceFactor;
    diffusionVecLocal(i) = distanceFactor;
end

% Compute the percentage of each inverse speaker distance and multiply by the total energy:
diffusionVec = zeros(length(layoutVec), 1, 'single');
for i = 1:length(layoutVec)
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

for i = 1:length(layoutVec)
    if ~overflowVec(i) && deficitSummation ~= 0
        diffusionVec(i) = diffusionVecLocal(i) / deficitSummation;
        diffusionVec(i) = diffusionVec(i) * deficitEnergy;
        diffusionVec(i) = min(diffusionVec(i), cutOff);
    end
    vx(layoutVec(i,3)) = vx(layoutVec(i,3)) + diffusionVec(i);
end

end 

function [x,y,z] = sphericalToCartesian(azimuth, elevation)
azimuth = deg2rad(azimuth);
elevation = deg2rad(elevation);
cosElevation = cos(elevation);
x = cosElevation * cos(azimuth);
y = cosElevation * sin(azimuth);
z = sin(elevation);
end

 % layoutVec = [-45,0,1,0.7071,-0.7071,0;45,0,2,0.7071,0.7071,0;-90,0,3,0,-1,0;90,0,4,0,1,0;-135,0,5,-0.7071,-0.7071,0;135,0,6,-0.7071,0.7071,0];

