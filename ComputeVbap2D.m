function [g] = ComputeVbap2D(ang,objpos)

[ls_groups] = findLsPairs(ang);
layoutInvMtx = invertLsMtx(ang, ls_groups);
g = vbap(objpos, ls_groups, layoutInvMtx);

end