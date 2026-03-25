function [vx_current, vx_prev] = ComputePositioningEmbodyApp(objpos,objpos_cart,SourceMoving)


if(~SourceMoving)
    GT_ObjAngles = [-45,0;67.5 0;0 5;45 35.26438968;-135 54.73561032;-90 -26.56505118; 0 75; 135 -75];
    indx = find(GT_ObjAngles(:,1) == objpos(1) & GT_ObjAngles(:,2) == objpos(2));
    G = load('CompPositioningWeights.mat');
    vx_current = G.w(:,indx);
    vx_prev = vx_current;
elseif(SourceMoving)
    indx_prev = 1;
    Trajectory = importtrajweights('Objidx_withWeights.csv');
    GT_ObjAngles = Trajectory(:,2:4);
    indx_current = find(ismember(GT_ObjAngles, objpos_cart, 'rows'));
    indx_prev = indx_current - 1;
     if(~indx_prev)
         indx_prev = 1;
     end
    G = Trajectory(:,5:end)';
    vx_current = G(:,indx_current(1));
    vx_prev = G(:,indx_prev(1));
    
end


% if length(angles) ~= uInterChannelsOut
%     return;
% end

% if obj_azi > 180
%     obj_azi = obj_azi - 360;
% end
% 
% vx = zeros(1, length(Angles))';
% 
% for i = 1:length(Angles)
% 
%     % angle = VbapLayouts.angles0(i);
% 
%     if Angles(i,1) == 0 || Angles(i,1) == 180
%         continue;
%     end
% 
%     centeredAzi = 0;
%     weight = 0;
% 
%     if Angles(i,1) == 45 && Angles(i,2) == 0
%         if obj_azi >= -45 && obj_azi < 90
%             centeredAzi = obj_azi + 45;
%             weight = fourierRange135_A(centeredAzi);
%         end
%     elseif Angles(i,1) == -45 && Angles(i,2) == 0
%         if obj_azi > -90 && obj_azi <= 45
%             centeredAzi = obj_azi - 45;
%             weight = fourierRange135_A(-centeredAzi);
%         end
%     elseif Angles(i,1) == 90 && Angles(i,2) == 0
%         if obj_azi >= 45 && obj_azi < 135
%             centeredAzi = obj_azi - 45;
%             weight = fourierRange90_A(centeredAzi);
%         end
%     elseif Angles(i,1) == -90 && Angles(i,2) == 0
%         if obj_azi <= -45 && obj_azi > -135
%             centeredAzi = obj_azi + 45;
%             weight = fourierRange90_A(-centeredAzi);
%         end
%     elseif Angles(i,1) == 135 && Angles(i,2) == 0
%         
%         if obj_azi < 0
%             wrappedAzi = 360 + obj_azi;
%         else
%             wrappedAzi = obj_azi;
%         end
% 
% 
%         if wrappedAzi >= 90 && wrappedAzi < 225
%             centeredAzi = wrappedAzi - 90;
%             weight = fourierRange135_B(centeredAzi);
%         end
%     elseif Angles(i,1) == -135 && Angles(i,2) == 0
% 
%         if obj_azi > 0
%             wrappedAzi = obj_azi - 360;
%         else
%             wrappedAzi = obj_azi;
%         end
% 
% 
%         if wrappedAzi <= -90 && wrappedAzi > -225
%             centeredAzi = wrappedAzi + 90;
%             weight = fourierRange135_B(-centeredAzi);
%         end
%     end
% 
%     weight = max(0, weight);
%     vx(i) = weight;
%     % vx(i) = vx(i) +  weight;
%     % vx(i) = vx(i) + 1.41253754462 * weight;
% 
% end
%     vx = 1.41253754462.*vx; % Similar to voice panning there is + 3 dB gain to the weights 
% end
% 
% 
% function y = fourierRange135_A(x)
% a0 = 0.3717;
% a1 = -0.3681;
% b1 = 0.06569;
% a2 = -0.02601;
% b2 = 0.09029;
% a3 = 0.02056;
% b3 = 0.01364;
% w = 0.03952; 
% 
% y = a0 + a1 * cos(x * w) + b1 * sin(x * w) + a2 * cos(2 * x * w) + b2 * sin(2 * x * w) + a3 * cos(3 * x * w) + b3 * sin(3 * x * w);
%  
% end 
% 
% function y = fourierRange90_A(x)
% a0 = 0.3865;
% a1 = -0.3448;
% b1 = 0.1391;
% a2 = -0.03405;
% b2 = 0.0328;
% w = 0.06129; 
% y = a0 + a1 * cos(x * w) + b1 * sin(x * w) + a2 * cos(2 * x * w) + b2 * sin(2 * x * w);
%  
% end 
% 
% function y = fourierRange135_B(x)
% a0 = 0.3717;
% a1 = -0.268;
% b1 = 0.2608;
% a2 = -0.07721;
% b2 = 0.05354;
% a3 = -0.02365;
% b3 = 0.007036;
% w = 0.03952;
% 
% y = a0 + a1 * cos(x * w) + b1 * sin(x * w) + a2 * cos(2 * x * w) + b2 * sin(2 * x * w) + a3 * cos(3 * x * w) + b3 * sin(3 * x * w);


end







