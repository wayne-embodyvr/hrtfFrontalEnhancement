"""
Utility functions for binaural rendering

Equivalent to the helper .m files:
- getHeadphoneEQFilter.m
- truncateHRIRForMode.m
- detectMultichannelFormat.m
- computeVbapGainsWithElevation.m
"""

from typing import Tuple, Optional, Dict, Any
import numpy as np


def get_headphone_eq_filter(
    hpeq: str,
    sofa_hpeq: Optional[Dict[str, Any]] = None
) -> Tuple[Optional[np.ndarray], str]:
    """
    Get headphone EQ filter based on selected headphone model.

    Equivalent to getHeadphoneEQFilter.m

    Args:
        hpeq: Headphone EQ selection ('NoEQ', 'HD 650', 'Meta Quest 3', etc.)
        sofa_hpeq: Dictionary containing HPEQ data from SOFA file

    Returns:
        Tuple of (filter_coefficients, hpeq_string)
    """
    if hpeq == 'NoEQ':
        return None, 'NoHPEQ'

    if sofa_hpeq is None:
        print(f"Warning: No HPEQ data available for {hpeq}")
        return None, 'NoHPEQ'

    # Map headphone names to field names in the SOFA HPEQ data
    hpeq_map = {
        'HD 650': 'HD650HPres',
        'Meta Quest 2': 'MQ2HPres',
        'Meta Quest 3': 'MQ3HPres',
        'Meta Quest Pro': 'MQProHPres',
        'Meta RayBan': 'MRBHPres',
        'Generic HD 650': 'GenHD650HPres',
        'Generic Meta Quest 2': 'GenMQ2HPres',
        'Generic Meta Quest 3': 'GenMQ3HPres',
        'Generic Meta Quest Pro': 'GenMQProHPres',
        'All': 'AllHPres',
    }

    field_name = hpeq_map.get(hpeq)
    if field_name and field_name in sofa_hpeq:
        return sofa_hpeq[field_name], hpeq
    else:
        print(f"Warning: HPEQ '{hpeq}' not found in SOFA data")
        return None, 'NoHPEQ'


def truncate_hrir_for_mode(
    hrir_in: np.ndarray,
    hrtf_mode: str
) -> Tuple[np.ndarray, int]:
    """
    Truncate HRIR based on Dry/Wet mode.

    Equivalent to truncateHRIRForMode.m

    Args:
        hrir_in: Input HRIR array [positions x ears x samples] or [positions x samples x ears]
        hrtf_mode: 'Dry' or 'Wet'

    Returns:
        Tuple of (truncated_hrir, render_id)
    """
    if hrtf_mode == 'Dry':
        # Truncate to 218 or 200 samples for anechoic response
        n_samples = hrir_in.shape[-1]
        if n_samples >= 218:
            truncate_len = 218
        else:
            truncate_len = min(200, n_samples)

        if hrir_in.ndim == 3:
            hrir_out = hrir_in[:, :, :truncate_len]
        else:
            hrir_out = hrir_in[:, :truncate_len]
        render_id = 1
    else:
        # Wet mode: keep full length
        hrir_out = hrir_in.copy()
        render_id = 14

    return hrir_out, render_id


def detect_multichannel_format(num_channels: int) -> str:
    """
    Detect multichannel format from channel count.

    Equivalent to detectMultichannelFormat.m

    Args:
        num_channels: Number of audio channels

    Returns:
        Format string (e.g., '5.1', '7.1.4')
    """
    format_map = {
        6: '5.1',
        8: '7.1',
        10: '7.1.2',
        12: '7.1.4',
        15: '7.1.4.4',
        16: '7.1.4.4',
        17: '8.1.4.4'
    }
    return format_map.get(num_channels, f'{num_channels}ch')


def compute_vbap_gains_with_elevation(
    angles: np.ndarray,
    az: float,
    el: float
) -> np.ndarray:
    """
    Compute VBAP gains with elevation interpolation.

    Equivalent to computeVbapGainsWithElevation.m

    Args:
        angles: Speaker angles array [N x 2] with columns [azimuth, elevation]
        az: Source azimuth in degrees
        el: Source elevation in degrees

    Returns:
        Gains array [N] normalized to unit energy
    """
    # Define elevation bands
    elev_bands = [
        (-90, -45, -60, 0),      # Below -45: interpolate between -60 and 0
        (-45, 0, -30, 0),        # -45 to 0: interpolate between -30 and 0
        (0, 45, 0, 30),          # 0 to 45: interpolate between 0 and 30
        (45, 60, 30, 60),        # 45 to 60: interpolate between 30 and 60
        (60, 90, 60, 90),        # Above 60: interpolate between 60 and 90
    ]

    # Find which band the elevation falls into
    for el_min, el_max, el_low, el_high in elev_bands:
        if el_min <= el < el_max or (el_max == 90 and el <= 90):
            break
    else:
        el_low, el_high = 0, 30  # Default

    # Get speakers at each elevation plane
    tol = 5.0  # Tolerance for elevation matching
    idx_low = np.where(np.abs(angles[:, 1] - el_low) < tol)[0]
    idx_high = np.where(np.abs(angles[:, 1] - el_high) < tol)[0]

    # Compute 2D VBAP gains at each plane
    gains_low = _compute_2d_vbap(angles[idx_low, 0], az) if len(idx_low) > 0 else np.array([])
    gains_high = _compute_2d_vbap(angles[idx_high, 0], az) if len(idx_high) > 0 else np.array([])

    # Interpolation factor based on elevation
    if el_high != el_low:
        alpha = (el - el_low) / (el_high - el_low)
    else:
        alpha = 0.5

    alpha = np.clip(alpha, 0, 1)

    # Combine gains
    gains = np.zeros(len(angles))
    if len(idx_low) > 0:
        gains[idx_low] = (1 - alpha) * gains_low
    if len(idx_high) > 0:
        gains[idx_high] = alpha * gains_high

    # Normalize to unit energy
    norm = np.sqrt(np.sum(gains ** 2))
    if norm > 0:
        gains /= norm

    return gains


def _compute_2d_vbap(speaker_azimuths: np.ndarray, source_az: float) -> np.ndarray:
    """
    Compute 2D VBAP gains for a horizontal speaker array.

    Args:
        speaker_azimuths: Array of speaker azimuths in degrees
        source_az: Source azimuth in degrees

    Returns:
        Gains array for each speaker
    """
    n_speakers = len(speaker_azimuths)
    if n_speakers == 0:
        return np.array([])

    # Sort speakers by azimuth
    sorted_idx = np.argsort(speaker_azimuths)
    sorted_az = speaker_azimuths[sorted_idx]

    # Normalize source azimuth to [0, 360)
    source_az = source_az % 360

    # Find the two speakers that bound the source
    gains_sorted = np.zeros(n_speakers)

    for i in range(n_speakers):
        az1 = sorted_az[i]
        az2 = sorted_az[(i + 1) % n_speakers]

        # Handle wrap-around
        if az2 < az1:
            az2 += 360

        src = source_az
        if src < az1:
            src += 360

        if az1 <= src <= az2:
            # Source is between speaker i and i+1
            span = az2 - az1
            if span > 0:
                t = (src - az1) / span
                gains_sorted[i] = np.cos(t * np.pi / 2)
                gains_sorted[(i + 1) % n_speakers] = np.sin(t * np.pi / 2)
            else:
                gains_sorted[i] = 1.0
            break

    # Unsort gains
    gains = np.zeros(n_speakers)
    gains[sorted_idx] = gains_sorted

    return gains


def resample_hrir(
    hrir: np.ndarray,
    source_sr: int,
    target_sr: int
) -> np.ndarray:
    """
    Resample HRIR with gain compensation.

    Equivalent to resampleHRIR.m

    Args:
        hrir: Input HRIR array
        source_sr: Source sample rate
        target_sr: Target sample rate

    Returns:
        Resampled HRIR
    """
    if source_sr == target_sr:
        return hrir.copy()

    try:
        from scipy import signal
        from math import gcd

        # Find resampling ratio
        g = gcd(source_sr, target_sr)
        up = target_sr // g
        down = source_sr // g

        # Resample with gain compensation
        scale_factor = source_sr / target_sr

        if hrir.ndim == 1:
            resampled = signal.resample_poly(hrir, up, down)
        elif hrir.ndim == 2:
            resampled = signal.resample_poly(hrir, up, down, axis=0)
        else:
            # 3D array: resample along last axis
            resampled = signal.resample_poly(hrir, up, down, axis=-1)

        return resampled * scale_factor

    except ImportError:
        print("scipy required for resampling")
        return hrir


def convolve_hrir(
    audio: np.ndarray,
    hrir_left: np.ndarray,
    hrir_right: np.ndarray,
    mode: str = 'Direct'
) -> np.ndarray:
    """
    Convolve audio with HRIR to produce binaural output.

    Args:
        audio: Input audio [samples] or [samples x channels]
        hrir_left: Left ear HRIR
        hrir_right: Right ear HRIR
        mode: 'Direct' or 'OLA' (overlap-add)

    Returns:
        Binaural audio [samples x 2]
    """
    try:
        from scipy import signal

        if audio.ndim == 1:
            audio = audio.reshape(-1, 1)

        n_samples = audio.shape[0]
        n_channels = audio.shape[1]

        # Initialize output
        out_len = n_samples + len(hrir_left) - 1
        output = np.zeros((out_len, 2))

        if mode == 'OLA':
            # Overlap-add convolution (more efficient for long signals)
            for ch in range(n_channels):
                output[:, 0] += signal.oaconvolve(audio[:, ch], hrir_left[ch] if hrir_left.ndim > 1 else hrir_left)
                output[:, 1] += signal.oaconvolve(audio[:, ch], hrir_right[ch] if hrir_right.ndim > 1 else hrir_right)
        else:
            # Direct convolution
            for ch in range(n_channels):
                h_l = hrir_left[ch] if hrir_left.ndim > 1 else hrir_left
                h_r = hrir_right[ch] if hrir_right.ndim > 1 else hrir_right
                output[:, 0] += signal.fftconvolve(audio[:, ch], h_l, mode='full')[:out_len]
                output[:, 1] += signal.fftconvolve(audio[:, ch], h_r, mode='full')[:out_len]

        return output[:n_samples]  # Trim to original length

    except ImportError:
        print("scipy required for convolution")
        return np.zeros((audio.shape[0], 2))
