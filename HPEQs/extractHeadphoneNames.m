function headphoneNames = extractHeadphoneNames(filename)
    % Function to extract headphone names from a text file containing a list in JSON-like format
    %
    % INPUT:
    %   filename - Path to the text file (e.g., 'COD_hpnames_v1.txt')
    % OUTPUT:
    %   headphoneNames - Cell array of headphone names

    % Read the content of the file
    fileContent = fileread(filename);
    
    % Remove braces and split the names by comma
    cleanedContent = strrep(strrep(fileContent, '{', ''), '}', '');
    headphoneNames = strsplit(cleanedContent, ',');
    
    % Trim whitespace and remove any trailing/leading quotes
    headphoneNames = strtrim(strrep(headphoneNames, '"', ''));
end
