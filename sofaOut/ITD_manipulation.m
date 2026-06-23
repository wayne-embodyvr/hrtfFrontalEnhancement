% edit subjects ITD values for the HRTFs
%% load all sofa files
d = dir(fullfile(pwd, '/CLEAN/*.sofa'));


%%
for ind = 1:numel(d)
    hrtfData = SOFAload(fullfile([d(ind).folder, '/' ,d(ind).name]) );

    %% compute ITDs
    SP=hrtfData.SourcePosition(:,:);
    input_locations_sph = deg2rad(SP(:,1:2));
    TH = input_locations_sph(:,1);
    PHI = input_locations_sph(:,2);

    
    itd = itdestimator(hrtfData);
    figure; plotSphFunctionTriangle_edited(itd, [TH,PHI]);
  
    %% plot the horizontal equator HRIRs
    IRs = hrtfData.Data.IR;
    left_HRTF = squeeze(IRs(:,1,:));
    right_HRTF = squeeze(IRs(:,2,:));
    
    i = find(PHI == 0);

    figure;
    subplot(121); plot(left_HRTF(i,:)'*300 + repmat(rad2deg(SP(i,1)'), size(left_HRTF,2), 1)  ,'k');
    title('left ear hrir, 0 elevation')
    xlabel('time sample')
    ylabel('azimuth angle')

    subplot(122); plot(right_HRTF(i,:)'*300 + repmat(rad2deg(SP(i,1)'), size(left_HRTF,2), 1) ,'k' );
    title('right ear hrir, 0 elevation')
    xlabel('time sample')
    ylabel('azimuth angle')

    %% now create 10%, 15% and 20% increase of ITDs
    itd_intensitfy = itd .* 1.15;

    itd_difference = itd - itd_intensitfy;
    fir_correction = round(itd_difference.*44100./2);

    IRs_new = zeros(size(IRs, 1), 2, 300);  %from 200 to 300, 50 more
    for length_ind = 1:size(IRs, 1) 
        IRs_new( length_ind, 1,  51 - fir_correction(length_ind) *2: 250 - fir_correction(length_ind) *2  ) = IRs(length_ind, 1, :);
        IRs_new( length_ind, 2,  51 + fir_correction(length_ind) *2: 250 + fir_correction(length_ind) *2 ) = IRs(length_ind, 2, :);
 
    end
    
    IRs_new(:, :, 1:50) = [];
    IRs_new(:, :, end - 49: end) = [];

    %% validate
    left_HRTF = squeeze(IRs_new(:,1,:));
    right_HRTF = squeeze(IRs_new(:,2,:));

    i = find(PHI == 0);

    figure;
    subplot(121); plot(left_HRTF(i,:)'*300 + repmat(rad2deg(SP(i,1)'), size(left_HRTF,2), 1)  ,'k');
    title('left ear hrir, 0 elevation')
    xlabel('time sample')
    ylabel('azimuth angle')

    subplot(122); plot(right_HRTF(i,:)'*300 + repmat(rad2deg(SP(i,1)'), size(left_HRTF,2), 1) ,'k' );
    title('right ear hrir, 0 elevation')
    xlabel('time sample')
    ylabel('azimuth angle')

    %% 
    hrtfData.Data.IR = IRs_new;
    SOFAsave('wayneEmbody_hrtf_CF21_ITDmod.sofa', hrtfData);

end