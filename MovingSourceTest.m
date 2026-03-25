
% Set parameters
SourceMoving = 1;Xfade = 0;
SR = 48000;

Trajectory = importtrajweights('Objidx_withWeights.csv');
nframes = size(Trajectory,1);
frame_size = 512; % Number of samples per frame
Traj_len = nframes.*frame_size;


% Read Audio
[obj_audio, obj_fs] = audioread('/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/TOAAudioFiles/CenterCallOut_Mono_10sec.wav');
audio_len = length(obj_audio); % length of audio

if (Traj_len > audio_len)
obj_audio = [obj_audio ; zeros(Traj_len - audio_len, 1)];
end

% Read Sofa 
sofafilename = 'Marielle_cygames_3_originalIR.sofa';
sofapathname = '/Users/kaushiksunder/iCloud Drive (Archive)/Documents/Embody_VR/GroundTruth_GoogleResonance/MatlabRendererApp_v3.0/';


% Initialize variables
obj_length = length(obj_audio);
output_audio = zeros(obj_length + 2*frame_size, 2);
prev_frame = zeros(frame_size, 1);


m = 1:frame_size:obj_length; 

% Loop through frames
for i = 1 : nframes
    disp(i); 
 
    % Extract current frame of object audio
    current_frame = obj_audio(m(i):min(m(i)+frame_size-1, obj_length), :);
    current_frame_length = length(current_frame);
    
     % Read angles, and convert to Spherical 
     xi= Trajectory(i,2);
     yi= Trajectory(i,3);
     zi= Trajectory(i,4);
 
     % Conversion to Spherical 
     azirad = atan(xi / yi); az(i) = azirad.*180/pi;
     elirad =  atan (zi / sqrt(xi^2 + yi^2)); el(i) = elirad.*180/pi;

     if yi < 0
         az(i) = 180 + az(i);
     end
     
     current_locs = [az(i) el(i)];
     current_locs_cart = [xi yi zi];
    
     % Crossfade Algorithm 
     if (Xfade)
         ramp_up = linspace(0, 1, 512); ramp_dwn = 1 - ramp_up;
         current_frame = current_frame.*ramp_up(1:current_frame_length)';
         prev_frame = prev_frame(1:current_frame_length).*ramp_dwn(current_frame_length)';
         [Output_current] = ObjectPanningAlgoApp(current_locs,current_locs_cart,[current_frame; zeros(frame_size, 1)], sofapathname,sofafilename,'Dry','ComputePositioning',SourceMoving);
         
         if(i>1)
             [Output_prev] = ObjectPanningAlgoApp(prev_locs,prev_locs_cart,[prev_frame; zeros(frame_size, 1)], sofapathname,sofafilename,'Dry','ComputePositioning',SourceMoving);
             Output = Output_current + Output_prev;
         elseif(i == 1)
             Output = Output_current;
         end

     elseif (~Xfade)

         [Output] = ObjectPanningAlgoApp(current_locs,current_locs_cart,[current_frame; zeros(frame_size, 1)], sofapathname,sofafilename,'Dry','ComputePositioning',SourceMoving);

     end
    

     % Store Binaural Outputs in conv_left and conv_right
      conv_left = Output(:,1);conv_right = Output(:,2);

    
    % Add current frame to output audio using overlap-add method
    output_audio(m(i):m(i)+current_frame_length+frame_size-1, 1) = ...
        output_audio(m(i):m(i)+current_frame_length+frame_size-1, 1) + conv_left;
    output_audio(m(i):m(i)+current_frame_length+frame_size-1, 2) = ...
        output_audio(m(i):m(i)+current_frame_length+frame_size-1, 2) + conv_right; 

    % Set current frame to prev_frame before the next buffer processing
    prev_frame = current_frame;
    prev_locs = current_locs;
    prev_locs_cart = current_locs_cart; 
    
end

% Trim output audio to original length
output_audio = output_audio(frame_size+1:frame_size+obj_length, :);



% Save output audio
audiowrite('output_audio_xfade.wav', output_audio, obj_fs);
