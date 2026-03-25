"""
Binaural Renderer - Python port of MatlabRendererAppTuning

This package provides binaural audio rendering using HRIRs from SOFA files.
"""

from .render_config import RenderConfig
from .sofa_state import SofaState
from .audio_state import AudioState
from .utils import (
    get_headphone_eq_filter,
    truncate_hrir_for_mode,
    detect_multichannel_format,
    compute_vbap_gains_with_elevation,
    resample_hrir,
    convolve_hrir
)

__version__ = '1.0.0'
__all__ = [
    'RenderConfig',
    'SofaState',
    'AudioState',
    'get_headphone_eq_filter',
    'truncate_hrir_for_mode',
    'detect_multichannel_format',
    'compute_vbap_gains_with_elevation',
    'resample_hrir',
    'convolve_hrir'
]
