# chmod +x Run_Matlab_AmbisonicRenderer.sh
# ./Run_Matlab_AmbisonicRenderer.sh

cd '/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/MatlabRendererApp_v3.0/'
/Applications/MATLAB_R2023a.app/bin/matlab -nodisplay -nosplash -nodesktop -r "addpath(genpath(pwd));MatlabRender_AmbisonicsProcessing('/Users/kaushiksunder/Downloads/sofas','5OA_Impulse_Circle.wav','Multichannel','SMPTE','Wet','Placeholder_EQ_48000_-6dB.wav',1,1);"
