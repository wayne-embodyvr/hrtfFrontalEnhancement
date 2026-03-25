function [] = MatlabRender_AmbisonicsProcessing(sofapathname,audiofilename,HRTFAmbiMode,AmbishelfProcessing,PostCompensationFilter)

% Convert 5OA or TOA audio to Binaural
% Input is 5OA or TOA, Output is Binaural

%% Load Sofa files from the given folder
tic;
sofanamelist = dir(fullfile(sofapathname, '*.sofa'));

arg = ['sh sofa_extraction_tool.sh --input_folder '  sofapathname  ' --output_folder ' sofapathname];
system(arg);

SofaSR = 48000;

% Load Audio File

[y_Ambi,AmbiwavSR] = audioread(audiofilename);

renderpname = [cd '/MatlabRenders/'];
mkdir(renderpname);


if(size(y_Ambi,2) == 16)

    grid = 'Lebedev26';
    order = 3;
    Decoder = 'Default';

elseif(size(y_Ambi,2) == 36)

    grid = 'Lebedev50';
    order = 5;

end

DecMat = load("DecodingMatrix_5thOrder_50Lebedev_Default.mat");

for k = 1:length(sofanamelist)
    Sofafilename = sofanamelist(k).name;
    namesplt = strsplit(Sofafilename,'.');
    SofaMatfilename = [namesplt{1,1} '_originalIR.sofa'];
    SofaParamfilename = [namesplt{1,1} '_extra_params.mat'];
    sofanamelistnew(k).name = SofaMatfilename;


    h = SOFAload([sofapathname '/' SofaMatfilename]);
    [HL, HR, Ambianglesrad,onsets] = CreateHRIRLRarray_App(h,grid, 0, 0);


    shHrirL = (HL*DecMat.decodingMatrix);
    shHrirR = (HR*DecMat.decodingMatrix);


    if (AmbishelfProcessing)
        disp('Ambishelf Processing...');
        shHrirL = ambishelffilter(shHrirL, SofaSR);
        shHrirR = ambishelffilter(shHrirR, SofaSR);
    end


    if(strcmp(HRTFAmbiMode,'Wet'))
        shHrirL  = shHrirL;
        shHrirR  = shHrirR;
        id = 14;
    elseif (strcmp(HRTFAmbiMode,'Dry'))

        if(size(shHrirL,1) < 218)
            shHrirL  = shHrirL(1:200,:);
            shHrirR  = shHrirR(1:200,:);
        else
            shHrirL  = shHrirL(1:218,:);
            shHrirR  = shHrirR(1:218,:);
        end

        id = 1;
    end

    disp(['Running Binaural Convolution in ' HRTFAmbiMode 'Mode ...'  ]);

    Binaudiohrir_OutFinal = shbinauralrendersymmetric_evr(y_Ambi,y_Ambi,shHrirL,shHrirR);
    BinaudioFinal = Binaudiohrir_OutFinal;


    if (PostCompensationFilter)
        disp('Applying Compensation Filter...');
        if(AmbiwavSR == 48000)
            if(order ==5)
                load('5OA_PostCompensationFIRFilter_48k.mat');
                GainMatch = 10^(3.5/20);
            elseif(order == 3)
                % [Compfilter, fs]= audioread('/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/SquareEnixAmbisonicsTestFiles/AmbishelfandCompensationFilters/Ambisonic_Post_CompensationFilter_44kSR_512.wav');
                load('TOA_PostCompensationFIRFilter_48k.mat');
                GainMatch = 10^(3.5/20);
            end
        elseif(AmbiwavSR == 44100)
            load('CompensationFilter_44k.mat');
            GainMatch = 10^(3.5/20);
        end

        BinaudioFinal_L = filter(Compfilter,1,BinaudioFinal(:,1));
        BinaudioFinal_R = filter(Compfilter,1,BinaudioFinal(:,2));
        BinaudioFinal  = [BinaudioFinal_L BinaudioFinal_R].*GainMatch;



    end


    audiowrite([renderpname Sofafilename  '_AmbiOrder_' num2str(order) '_' HRTFAmbiMode '_MatlabRender_Ambisonics'  '_Ambishelf_' num2str(AmbishelfProcessing) '_Compfilter_' num2str(PostCompensationFilter) '_' num2str(AmbiwavSR)  '.wav'],[BinaudioFinal],AmbiwavSR, 'BitsPerSample', 32); % Write the final binaural audio output
    disp('Output file stored in the current folder...');


    % Stop the timer and display the elapsed time
    elapsed_time = toc;
    fprintf('Elapsed time: %.2f seconds\n', elapsed_time);

end




end