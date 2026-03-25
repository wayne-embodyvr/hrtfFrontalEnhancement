function [HL, HR, FOAanglesrad, onsets] = CreateHRIRLRarray_App(h,grid, MinPhase,NonSHProcessing)

% This function loads in the sofa file, grid and creates the HL,HR array.
% HL, HR array is then multiplied with the decoder matrix to convert hrirs
% to the spherical harmonics domain.
% Written by Dr. Kaushik Sunder. Updated on Aug 8th, 2022

%% Load sofa file, extract hrir and angles
% [input_sofa_name, pathname] = uigetfile('*.sofa','Pick an hrtf sofa file');
% h = SOFAload([pathname input_sofa_name]);
SofaAngles = h.SourcePosition(:,1:2);

% disp(input_sofa_name)
%% Create FOAangles array that depends on the grid
% FOAangles array arrangement is such that left and right hemisphere hrirs
% are placed in an alternate order
% The angles that are in the saggital plane can go in any order.
% All our products using TOA use Lebedev 26 as the grid

if (strcmp(grid,'Cubic'))
    FOAangles = [135 -35;225 -35;45 -35;315 -35;135 35;225 35;45 35;315 35];
elseif (strcmp(grid,'Dodecahedron'))
    FOAangles = [90,-69.1;270,-69.1;45,-35.3;315,-35.3;135,-35.3;225,-35.3;180,-20.9;0,-20.9;69.1,0;290.9,0;110.9,0;249.1,0;180,20.9;0,20.9;45,35.3;315,35.3;135,35.3;225,35.3;90,69.1;270,69.1];
elseif(strcmp(grid,'Lebedev50'))
    load('Lebedev50_AmbiAngles.mat');
    FOAangles = Ambiangles;
elseif(strcmp(grid,'Lebedev26'))
    load('Lebedev26_AmbiAngles.mat');
    FOAangles = Ambiangles;
% elseif(strcmp(grid,'Wwise54'))
%     load('/InputGrids_AmbisonicOrder/Wwise54_AmbiAngles.mat');
%     FOAangles = Ambiangles;
end

% Converting FOAangles to radians
FOAanglesrad = FOAangles*pi/180;

%% Finding indices of the FOAangles in the Sofaangles and picking the corresponding hrirs
for k = 1:length(FOAangles)
    
    in(k) = find(SofaAngles(:,1) == FOAangles(k,1) & SofaAngles(:,2) == FOAangles(k,2));
end
% Pick corresponding hrirs corresponding to the indices
hrir = h.Data.IR(in,:,:);

%% If MinPhase = 1, then remove the onsets from the hrirs.
% Here, we remove the onsets by converting the hrirs to minphase using
% rceps function.
% Alternatively, you could use the Data.delay field from the sofa file and
% remove the leading zeros.

% grev = 10^(grevdB/20);

% for c = 1:length(FOAangles)
%    hdata = squeeze(hrir(c,:,:))';
%    hdatarevg = [hdata(1:200,:);grev.*hdata(201:end,:)];
%    hrir(c,:,:) = hdatarevg;
%    
% end    


if(MinPhase)
    onsets = h.Data.Delay(in,:);
    for j = 1:length(FOAangles)
        
        hrirL_flattened = squeeze(hrir(j,1,:));
        hrirR_flattened = squeeze(hrir(j,2,:));

        hrirmin(j,1,:) = [hrirL_flattened(onsets(j,1)+1:end) ; zeros(onsets(j,1),1)];
        hrirmin(j,2,:) = [hrirR_flattened(onsets(j,2)+1:end) ; zeros(onsets(j,2),1)];
        
%         hrirminFunc(j,1,:) = getMinimumPhase(hrirL_flattened);
%         hrirminFunc(j,2,:) = getMinimumPhase(hrirR_flattened);
     
    end
    hrir = hrirmin;
end


%% Creating the HL and HR hrir arrays that will be multiplied by the decoder matrix to
% convert the hrirs to spherical harmonics
% For example : if the hlorder is [1 2 3 4 5 6 7 8] and if none of the
% angles are in the median plane, then hrorder will be [2 1 4 3 6 5 8 7].

if(~ NonSHProcessing)

    for j = 1:length(FOAangles)
        % If sagittal plane, then left and right hrir arrays will have the same
        % order

        if(FOAangles(j,1) == 0 || FOAangles(j,1) == 180)
            HL(:,j) = squeeze(hrir(j,1,:));
            HR(:,j) = squeeze(hrir(j,2,:));
            hlorder(j,1) = [j];
            hrorder(j,1) = [j];
        else
            if(mod(j,2))
                HL(:,j) = squeeze(hrir(j,1,:));
                HR(:,j) = squeeze(hrir(j+1,2,:));
                hlorder(j,1) = [j];
                hrorder(j,1) = [j+1];
            else
                HL(:,j) = squeeze(hrir(j,1,:));
                HR(:,j) = squeeze(hrir(j-1,2,:));
                hlorder(j,1) = [j];
                hrorder(j,1) = [j-1];
            end
        end
    end

else

    %% Skip reordering and directly use the HRIRs
    HL = squeeze(hrir(:,1,:))';
    HR = squeeze(hrir(:,2,:))';

end

% Note that the onsets also need to be stacked in the same order as the
% hrirs
if(MinPhase)
    onsets(:,1) = onsets(hlorder,1);
    onsets(:,2) = onsets(hrorder,2);
else
    onsets = zeros(length(FOAangles),2); % If Minphase is 0, then set arbitrary onsets as it will not be used. 
end

end












