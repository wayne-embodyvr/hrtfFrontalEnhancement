function [hrir, In] = PickHRIRs(h,angles)
%% This function is part of the HummingBird Architecture codebase 
% This function parses through the hrir sofa file with 1250 points and
% picks the right hrirs corresponding to the angles passed

for k = 1:size(angles,1)

In(k,1) = find(h.SourcePosition(:,1) == angles(k,1) & h.SourcePosition(:,2) == angles(k,2));

end

hrir = h.Data.IR(In,:,:);

end







