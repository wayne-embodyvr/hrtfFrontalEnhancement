% edit LR channel for the HRTFs
%% load all sofa files
d = dir(fullfile(pwd, '/CLEAN/*.sofa'));


%%
for ind = 1:numel(d)
    hrtfData = SOFAload(fullfile([d(ind).folder, '/' ,d(ind).name]) );

 
    %% load left and right HRIRs, and swap
    IRs = hrtfData.Data.IR;
    left_HRTF = squeeze(IRs(:,1,:));
    right_HRTF = squeeze(IRs(:,2,:));
 
    IRs_new = IRs;
    IRs_new(:, 2, :) = left_HRTF;
    IRs_new(:, 1, :) = right_HRTF;
    
    %% 
    hrtfData.Data.IR = IRs_new;
    SOFAsave([d(ind).folder, '/' ,d(ind).name], hrtfData);

end