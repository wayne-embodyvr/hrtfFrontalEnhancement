% plot the refence / enhanced method1 / enhanced method2 hrtf magspectrum
hrtfData = SOFAload('wayne+reference_CF17.sofa');
hrtfData_enhance =  SOFAload('wayne+reference_CF17_frontEnhanced.sofa');
hrtfData_enhance_avg =  SOFAload('wayne+reference_CF17_frontEnhancedMore.sofa');

cmap = getPyPlot_cMap('magma', 128);
%%
figure; 
subplot(131); SOFAplotHRTF(hrtfData, 'MagHorizontal', 1);  
title('reference HRTF')
colorbar

subplot(132); SOFAplotHRTF(hrtfData_enhance, 'MagHorizontal', 1);
title('enhanced HRTF, self F/B diff')
colorbar

subplot(133); SOFAplotHRTF(hrtfData_enhance_avg, 'MagHorizontal', 1);
title('enhanced HRTF, average F/B diff')
colorbar

colormap(cmap)



figure; 
subplot(131); SOFAplotHRTF(hrtfData, 'MagSagittal', 1);
title('reference HRTF')
colorbar

subplot(132); SOFAplotHRTF(hrtfData_enhance, 'MagSagittal', 1);
title('enhanced HRTF, self F/B diff')
colorbar

subplot(133); SOFAplotHRTF(hrtfData_enhance_avg, 'MagSagittal', 1);
title('enhanced HRTF, average F/B diff')
colorbar

colormap(cmap)



