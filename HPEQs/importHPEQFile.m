function HPIR = importHPEQFile(hpnames_file, headphone_name)
%IMPORTHPEQFILE Import HPEQ data for a specific headphone
%  HPEQ_COLUMN = IMPORTHPEQFILE(FILENAME, HPNAMES_FILE, HEADPHONE_NAME) 
%  reads HPEQ data from a text file FILENAME using the headphone names 
%  from HPNAMES_FILE and retrieves the column for HEADPHONE_NAME.
%
%  Example:
%  hpeq_column = importHPEQFile("hpeq.txt", "hpnames.txt", "ARCTIS 7+");

    % Read headphone names
    hpnames = importdata(hpnames_file);
    if ~iscell(hpnames)
        error('Headphone names file must contain a list of names.');
    end

    % Clean and normalize headphone names
    if ischar(hpnames{1}) && contains(hpnames{1}, '{')
        hpnames = strsplit(strrep(strrep(hpnames{1}, '{', ''), '}', ''), ', ');
    end
    hpnames = strtrim(lower(strrep(hpnames, '"', '')));
    headphone_name_clean = strtrim(lower(strrep(headphone_name, '"', '')));

    % Find the index of the headphone name
    headphone_index = find(strcmp(hpnames, headphone_name_clean), 1);
    if isempty(headphone_index)
        error("Headphone name '%s' not found in the list. Available options:\n%s", ...
            headphone_name, strjoin(hpnames, ', '));
    end
   
    hpeqfull = load("HPEQ_v2.mat");
    hpeqfull_HPIR = hpeqfull.HPIR;


    % Extract the desired HPEQ column
    HPIR = hpeqfull_HPIR(:, headphone_index);

end
