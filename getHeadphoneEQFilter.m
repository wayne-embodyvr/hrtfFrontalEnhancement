function [HPres, HPEQString] = getHeadphoneEQFilter(HPEQ, SofaHPEQ)
% GETHEADPHONEEQFILTER Get headphone EQ filter coefficients for a specific headphone
%
% Returns the appropriate headphone equalization filter based on the
% specified headphone model. Supports both individual and generic profiles.
%
% Inputs:
%   HPEQ     - Headphone model string:
%              'HD 650', 'Meta Quest 2', 'Meta Quest Pro', 'Meta Quest 3', 'Meta RayBan'
%              'GenHD650', 'GenMetaQuest2', 'GenMetaQuestPro', 'GenMetaQuest3', 'GenMetaRayBan'
%              'NoEQ' - returns empty filter
%   SofaHPEQ - Struct containing HPEQ filter data loaded from *_phpeq_data.mat
%
% Outputs:
%   HPres      - [N x 2] Filter coefficients for left and right channels
%                Empty if HPEQ is 'NoEQ'
%   HPEQString - String identifier for use in output filenames
%
% Example:
%   SofaHPEQ = load('subject_phpeq_data.mat');
%   [HPres, HPEQString] = getHeadphoneEQFilter('Meta Quest 3', SofaHPEQ);
%   audioL = filter(HPres(:,1), 1, audioL);
%   audioR = filter(HPres(:,2), 1, audioR);
%
% See also: filter

% Handle NoEQ case
if strcmp(HPEQ, 'NoEQ')
    HPres = [];
    HPEQString = '';
    return;
end

% Map headphone names to struct field names
hpMap = containers.Map(...
    {'HD 650', 'Meta Quest 2', 'Meta Quest Pro', 'Meta Quest 3', 'Meta RayBan', ...
     'GenHD650', 'GenMetaQuest2', 'GenMetaQuestPro', 'GenMetaQuest3', 'GenMetaRayBan'}, ...
    {'HD_650', 'MetaQuest2', 'MetaQuestPro', 'MetaQuest3', 'MetaRayBan', ...
     'generic_HD_650', 'generic_MetaQuest2', 'generic_MetaQuestPro', 'generic_MetaQuest3', 'generic_MetaRayBan'});

% Get filter coefficients
if isKey(hpMap, HPEQ)
    fieldName = hpMap(HPEQ);
    HPres = SofaHPEQ.(fieldName)';
    HPEQString = HPEQ;
else
    error('Unknown headphone type: %s', HPEQ);
end

end


function [HPresmat, HPEQStrings] = getAllHeadphoneEQFilters(SofaHPEQ)
% GETALLHEADPHONEEQFILTERS Get all headphone EQ filters for batch processing
%
% Returns all available headphone EQ filters in a 3D matrix for batch
% rendering with all headphone types.
%
% Inputs:
%   SofaHPEQ - Struct containing HPEQ filter data
%
% Outputs:
%   HPresmat   - [N x 2 x 10] Filter coefficients for all headphones
%   HPEQStrings - Cell array of headphone names for filenames
%
% See also: getHeadphoneEQFilter

HPEQStrings = {'HD 650', 'Meta Quest 2', 'Meta Quest Pro', 'Meta Quest 3', 'Meta RayBan', ...
               'GenHD650', 'GenMetaQuest2', 'GenMetaQuestPro', 'GenMetaQuest3', 'GenMetaRayBan'};

HPresmat(:,:,1) = SofaHPEQ.HD_650';
HPresmat(:,:,2) = SofaHPEQ.MetaQuest2';
HPresmat(:,:,3) = SofaHPEQ.MetaQuestPro';
HPresmat(:,:,4) = SofaHPEQ.MetaQuest3';
HPresmat(:,:,5) = SofaHPEQ.MetaRayBan';
HPresmat(:,:,6) = SofaHPEQ.generic_HD_650';
HPresmat(:,:,7) = SofaHPEQ.generic_MetaQuest2';
HPresmat(:,:,8) = SofaHPEQ.generic_MetaQuestPro';
HPresmat(:,:,9) = SofaHPEQ.generic_MetaQuest3';
HPresmat(:,:,10) = SofaHPEQ.generic_MetaRayBan';

end
