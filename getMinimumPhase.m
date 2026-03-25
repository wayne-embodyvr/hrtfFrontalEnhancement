function [ mpImpulse ] = getMinimumPhase( impulse )
%GETMINIMUMPHASE Summary of this function goes here
%  This function loads an impulse response and converts it to a minimum
%  phase IR
% The function uses the rceps function to calculate the minimum phase
% response. 
% Last modified by Dr. Kaushik Sunder on 22 Jan 2017

oLength = length(impulse);
impulse = [ impulse; zeros(length(impulse),1);];
[~, mpImpulse] = rceps(impulse);
mpImpulse = mpImpulse(1:oLength);

end

