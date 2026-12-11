% test run for loading embody format sofa
pyenv(Version="/Users/yw_embody/ctc/demos/.venv/bin/python3");

pe = pyenv;
pyCmd = pe.Executable;

PersSofafile = "wayne+le.sofa";    %wayne+reference.sofa hrtf_3V1.sofa  %wayneEmbody`_hrtf.sofa
[PersfolderPath, Persfilename, fileExtension] = fileparts(fullfile(PersSofafile) );


outputDir = [cd, '/sofaOut'];
if ~exist(outputDir, 'dir'); mkdir(outputDir); end

%%
% % insert(py.sys.path,int32(0),'/Users/yw_embody/ctc/demos/MatlabGTRenderer')

% arg = [pyCmd  'sofa_extraction_tool.py -input '   PersSofafile  ' -output ' outputDir];
arg = sprintf('"%s" sofa_extraction_tool.py -input "%s" -output "%s"', pyCmd, PersSofafile, outputDir);
                    
system(arg);

PersSofaMatfilename = [Persfilename '_originalIR.sofa'];
PersSofaParamfilename = [Persfilename '_extra_params.mat'];

% % sofanamelist(:,1).name = PersSofaMatfilename;
% % Sofapathname = PersfolderPath;
% % 
% % namesplt{1,1}  = Persfilename;


%%%     /Users/yw_embody/ctc/demos/.venv/bin/python3

%%%     /opt/homebrew/opt/python@3.11/bin/python3.11