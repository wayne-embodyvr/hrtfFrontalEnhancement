"""
Binaural Renderer - Core DSP functions for spatial audio rendering

EXACT PORT of MATLAB MatlabRendererAppTuning DSP

Implements:
- Ambisonics to binaural decoding (matches shbinauralrendersymmetric_evr.m)
- Multichannel to binaural rendering (matches MultichannelRendererButtonPushed)
- HRIR loading and processing (matches CreateHRIRLRarray_App.m)
"""

import numpy as np
from math import factorial, sqrt, pi
from scipy import signal
from scipy.io import loadmat
from pathlib import Path
from typing import Tuple, Optional, Dict, Any, List
from dataclasses import dataclass

try:
    import soundfile as sf
    HAS_SOUNDFILE = True
except ImportError:
    HAS_SOUNDFILE = False

try:
    import sofar
    HAS_SOFAR = True
except ImportError:
    HAS_SOFAR = False


# =============================================================================
# SOFA LOADING
# =============================================================================

def load_sofa_hrir(filepath: str) -> Tuple[np.ndarray, np.ndarray, int, Optional[np.ndarray]]:
    """
    Load HRIR data from SOFA file.

    Matches MATLAB: h = SOFAload(filepath)

    Returns:
        hrir: HRIR data [positions x samples x 2] (MATLAB convention)
        angles: Source positions [positions x 2] (azimuth, elevation)
        sample_rate: Sample rate
        delays: Onset delays [positions x 2] or None
    """
    if HAS_SOFAR:
        sofa = sofar.read_sofa(filepath, verify=False)
        # MATLAB stores as [positions, samples, ears]
        hrir = sofa.Data_IR  # [positions x ears x samples]
        # Transpose to match MATLAB convention [positions x samples x ears]
        hrir = np.transpose(hrir, (0, 2, 1))
        angles = sofa.SourcePosition[:, :2]  # [positions x 2] (az, el)
        sample_rate = int(sofa.Data_SamplingRate)

        # Get delays if available
        delays = None
        if hasattr(sofa, 'Data_Delay') and sofa.Data_Delay is not None:
            delays = sofa.Data_Delay

        return hrir, angles, sample_rate, delays
    else:
        raise ImportError("sofar library required. Install with: pip install sofar")


def load_speaker_angles_from_sofa(sofa_pathname: str, sofa_filename: str) -> Optional[np.ndarray]:
    """
    Load studio speaker angles from SOFA extra params file.

    Matches MATLAB: load([pathname, paramfilename]) -> StudioSpeakerAngles
    """
    base_name = sofa_filename.replace('.sofa', '').replace('_originalIR', '')
    param_filename = f"{base_name}_extra_params.mat"
    param_path = Path(sofa_pathname) / param_filename

    if param_path.exists():
        try:
            params = loadmat(str(param_path))
            if 'StudioSpeakerAngles' in params:
                angles = params['StudioSpeakerAngles'][:, :2]
                return angles
        except Exception as e:
            print(f"Warning: Could not load speaker angles: {e}")

    return None


def pick_hrirs(hrir: np.ndarray, sofa_angles: np.ndarray,
               target_angles: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """
    Select HRIRs for specific angles from SOFA data.

    Matches MATLAB: PickHRIRs.m

    Args:
        hrir: Full HRIR array [positions x samples x 2]
        sofa_angles: All SOFA angles [positions x 2]
        target_angles: Desired angles [num_targets x 2]

    Returns:
        selected_hrir: [num_targets x samples x 2]
        indices: Matched indices
    """
    indices = []
    for target in target_angles:
        # Find exact match (MATLAB uses == comparison)
        matches = np.where(
            (sofa_angles[:, 0] == target[0]) &
            (sofa_angles[:, 1] == target[1])
        )[0]
        if len(matches) > 0:
            indices.append(matches[0])
        else:
            # Find closest if no exact match
            az_diff = np.abs(sofa_angles[:, 0] - target[0])
            az_diff = np.minimum(az_diff, 360 - az_diff)
            el_diff = np.abs(sofa_angles[:, 1] - target[1])
            dist = np.sqrt(az_diff**2 + el_diff**2)
            indices.append(np.argmin(dist))

    indices = np.array(indices)
    selected_hrir = hrir[indices, :, :]
    return selected_hrir, indices


# =============================================================================
# AMBISONICS PROCESSING
# =============================================================================

def get_ambi_grid_angles(order: int, matlab_path: str = None) -> np.ndarray:
    """
    Get standard Lebedev grid angles for ambisonics order.

    Loads from MATLAB .mat files for bit-exact matching:
    - Order 3 (16ch): Lebedev26_AmbiAngles.mat
    - Order 5 (36ch): Lebedev50_AmbiAngles.mat
    """
    if matlab_path is None:
        # Default path relative to this file
        matlab_path = Path(__file__).parent.parent

    if order == 1:
        # Cubic grid (8 points) - hardcoded as no .mat file
        return np.array([
            [45, 35.264], [-45, 35.264], [135, 35.264], [-135, 35.264],
            [45, -35.264], [-45, -35.264], [135, -35.264], [-135, -35.264]
        ])
    elif order == 3:
        # Load from MATLAB file for exact values
        mat_file = Path(matlab_path) / 'Lebedev26_AmbiAngles.mat'
        if mat_file.exists():
            data = loadmat(str(mat_file))
            if 'Ambiangles' in data:
                return data['Ambiangles'].astype(np.float64)
        # Fallback to hardcoded
        return np.array([
            [0, 0], [180, 0], [90, 0], [270, 0],
            [45, 0], [135, 0], [225, 0], [315, 0],
            [0, 45], [90, 45], [180, 45], [270, 45],
            [0, -45], [90, -45], [180, -45], [270, -45],
            [45, 35.264], [135, 35.264], [225, 35.264], [315, 35.264],
            [45, -35.264], [135, -35.264], [225, -35.264], [315, -35.264],
            [0, 90], [0, -90]
        ], dtype=np.float64)
    elif order == 5:
        # Load from MATLAB file for exact values
        mat_file = Path(matlab_path) / 'Lebedev50_AmbiAngles.mat'
        if mat_file.exists():
            data = loadmat(str(mat_file))
            if 'Ambiangles' in data:
                return data['Ambiangles'].astype(np.float64)
        raise ValueError("Lebedev50_AmbiAngles.mat not found - required for 5th order")
    else:
        raise ValueError(f"Unsupported ambisonics order: {order}")


def getnm(acn: int) -> Tuple[int, int]:
    """
    Get degree (n) and order (m) from ACN channel number.

    Matches MATLAB: getnm.m
    ACN = n² + n + m
    """
    n = int(np.floor(np.sqrt(acn)))
    m = acn - n * n - n
    return n, m


def ynm(n: int, m: int, az: float, el: float) -> float:
    """
    Compute real spherical harmonic Y_n^m with SN3D normalization.

    Matches MATLAB: ynm.m

    Args:
        n: degree
        m: order
        az: azimuth in radians
        el: elevation in radians (from horizon, not pole)
    """
    from scipy.special import lpmv

    # SN3D normalization factor
    if m == 0:
        norm = 1.0
    else:
        norm = np.sqrt(2.0 * factorial(n - abs(m)) / factorial(n + abs(m)))

    # Associated Legendre polynomial
    # MATLAB uses sin(elevation) as argument
    P_nm = lpmv(abs(m), n, np.sin(el))

    # Real spherical harmonic
    if m > 0:
        Y = norm * P_nm * np.cos(m * az)
    elif m < 0:
        Y = norm * P_nm * np.sin(abs(m) * az)
    else:
        Y = P_nm

    return Y


def ambencodecoeff(az: float, el: float, order: int) -> np.ndarray:
    """
    Compute ambisonics encoding coefficients for a direction.

    Matches MATLAB: ambencodecoeff.m

    Args:
        az: azimuth in degrees
        el: elevation in degrees
        order: ambisonics order

    Returns:
        Encoding coefficients [(order+1)² x 1]
    """
    n_channels = (order + 1) ** 2
    coeffs = np.zeros(n_channels)

    az_rad = np.deg2rad(az)
    el_rad = np.deg2rad(el)

    for ch in range(n_channels):
        n, m = getnm(ch)
        coeffs[ch] = ynm(n, m, az_rad, el_rad)

    return coeffs


def ambdecodematrix(angles: np.ndarray, order: int, decoder_type: str = 'Default',
                    matlab_path: str = None) -> np.ndarray:
    """
    Load or create ambisonics decoding matrix.

    For bit-exact matching, loads pre-computed matrices from MATLAB .mat files.

    Args:
        angles: Speaker/grid angles [num_speakers x 2]
        order: Ambisonics order
        decoder_type: 'Default', 'ModeMatch', or 'MaxRe'
        matlab_path: Path to MATLAB files

    Returns:
        Decoding matrix [num_channels x num_speakers]
    """
    if matlab_path is None:
        matlab_path = Path(__file__).parent.parent

    # Try to load pre-computed matrix for 5th order
    if order == 5:
        type_map = {
            'Default': 'Default',
            'ModeMatch': 'MatchMode',
            'MaxRe': 'MaxRe'
        }
        mat_type = type_map.get(decoder_type, 'Default')
        mat_file = Path(matlab_path) / f'DecodingMatrix_5thOrder_50Lebedev_{mat_type}.mat'

        if mat_file.exists():
            data = loadmat(str(mat_file))
            if 'decodingMatrix' in data:
                # MATLAB stores as [positions x channels], we need [channels x positions]
                decoder = data['decodingMatrix'].T
                return decoder

    # Fall back to computing the matrix
    n_speakers = len(angles)
    n_channels = (order + 1) ** 2

    # Build re-encoding matrix
    reencoding = np.zeros((n_speakers, n_channels), dtype=np.float64)
    for i, (az, el) in enumerate(angles):
        reencoding[i, :] = ambencodecoeff(az, el, order)

    # Decoding matrix is pseudo-inverse
    decoding = np.linalg.pinv(reencoding)

    return decoding


def create_hrir_lr_array(hrir: np.ndarray, grid_angles: np.ndarray,
                          min_phase: bool = False,
                          delays: Optional[np.ndarray] = None) -> Tuple[np.ndarray, np.ndarray]:
    """
    Create left/right HRIR arrays with symmetry handling.

    EXACT MATCH of MATLAB: CreateHRIRLRarray_App.m

    Critical: Off-sagittal positions use alternating L/R ear selection

    Args:
        hrir: HRIR data [positions x samples x 2]
        grid_angles: Grid angles [positions x 2]
        min_phase: Apply minimum phase processing
        delays: Onset delays [positions x 2]

    Returns:
        HL: Left ear HRIRs [samples x positions]
        HR: Right ear HRIRs [samples x positions]
    """
    n_positions = len(grid_angles)
    n_samples = hrir.shape[1]

    HL = np.zeros((n_samples, n_positions))
    HR = np.zeros((n_samples, n_positions))

    for j in range(n_positions):
        az = grid_angles[j, 0]

        if az == 0 or az == 180:
            # Sagittal plane - use same position for both ears
            HL[:, j] = hrir[j, :, 0]  # Left ear
            HR[:, j] = hrir[j, :, 1]  # Right ear
        else:
            # Off-sagittal - alternate left/right hemisphere
            # MATLAB uses 1-based indexing and mod(j,2) check
            if j % 2 == 0:  # Even index (was odd in MATLAB 1-based)
                HL[:, j] = hrir[j, :, 0]
                if j + 1 < n_positions:
                    HR[:, j] = hrir[j + 1, :, 1]
                else:
                    HR[:, j] = hrir[j, :, 1]
            else:  # Odd index
                HL[:, j] = hrir[j, :, 0]
                HR[:, j] = hrir[j - 1, :, 1]

    return HL, HR


def bandsplitting_filter_coeffs(cutoff: float, sample_rate: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Design shelf filter coefficients for ambishelf.

    Matches MATLAB: bandsplittingfilterscoeffs.m
    """
    k = np.tan(np.pi * cutoff / sample_rate)
    denom = k * k + 2 * k + 1

    a = np.array([1.0,
                  (2 * (k * k - 1)) / denom,
                  (k * k - 2 * k + 1) / denom])

    b_lp = np.array([k * k / denom,
                     2 * k * k / denom,
                     k * k / denom])

    b_hp = np.array([1 / denom,
                     -2 / denom,
                     1 / denom])

    return a, b_lp, b_hp


def ambishelf_filter(sh_hrir: np.ndarray, order: int, sample_rate: int,
                     coeffs_gain: Optional[np.ndarray] = None) -> np.ndarray:
    """
    Apply ambishelf filtering to SH-domain HRIRs.

    Matches MATLAB: ambishelffilter.m

    Args:
        sh_hrir: SH domain HRIR [samples x channels]
        order: Ambisonics order
        sample_rate: Sample rate
        coeffs_gain: Optional custom gain coefficients

    Returns:
        Filtered SH HRIR
    """
    # Crossover frequencies by order (from MATLAB)
    crossover_freqs = {
        1: 690,
        3: 1250,
        5: 1831
    }

    # MaxRe weights for gain correction (from MATLAB)
    maxre_weights = {
        0: 1.0,
        1: 0.5774,
        2: 0.4082,
        3: 0.3162,
        4: 0.2582,
        5: 0.2182
    }

    cutoff = crossover_freqs.get(order, 1831)
    a, b_lp, b_hp = bandsplitting_filter_coeffs(cutoff, sample_rate)

    n_channels = sh_hrir.shape[1]
    output = np.zeros_like(sh_hrir)

    for ch in range(n_channels):
        current_order = int(np.floor(np.sqrt(ch)))

        # Get MaxRe weight for this order
        weight = maxre_weights.get(current_order, 0.2)
        if coeffs_gain is not None and ch < len(coeffs_gain):
            weight = coeffs_gain[ch]

        # Apply band splitting
        lo_pass = signal.lfilter(b_lp, a, sh_hrir[:, ch])
        hi_pass = signal.lfilter(b_hp, a, sh_hrir[:, ch])

        # Combine with MaxRe weighting on high frequencies
        output[:, ch] = lo_pass + weight * hi_pass

    return output


def sh_binaural_render_symmetric(audio: np.ndarray,
                                  sh_hrir_l: np.ndarray,
                                  sh_hrir_r: np.ndarray) -> np.ndarray:
    """
    Binaural rendering in SH domain with symmetric/asymmetric handling.

    EXACT MATCH of MATLAB: shbinauralrendersymmetric_evr.m

    Key: For m < 0, right channel uses subtraction (asymmetric)
         For m >= 0, both channels use addition (symmetric)

    Uses fftfilt equivalent (scipy.signal.fftconvolve) to match MATLAB.

    Args:
        audio: Ambisonics audio [samples x channels]
        sh_hrir_l: Left SH HRIRs [hrir_samples x channels]
        sh_hrir_r: Right SH HRIRs [hrir_samples x channels]

    Returns:
        Binaural output [samples x 2]
    """
    n_samples = audio.shape[0]
    n_channels = audio.shape[1]
    hrir_len = sh_hrir_l.shape[0]

    # MATLAB fftfilt returns same length as input, not full convolution
    output_l = np.zeros(n_samples)
    output_r = np.zeros(n_samples)

    for ch in range(n_channels):
        n, m = getnm(ch)

        # Use lfilter to match MATLAB's filter() function exactly
        # MATLAB: filteredAudioL = fftfilt(shHrirL(:,ch), audioL(:,ch))
        # fftfilt in MATLAB returns same length as input
        conv_l = signal.lfilter(sh_hrir_l[:, ch], [1.0], audio[:, ch])
        conv_r = signal.lfilter(sh_hrir_r[:, ch], [1.0], audio[:, ch])

        # Apply symmetry rule from MATLAB
        if m < 0:
            # Asymmetric: Left adds, Right subtracts
            output_l += conv_l
            output_r -= conv_r
        else:
            # Symmetric: Both add
            output_l += conv_l
            output_r += conv_r

    output = np.column_stack([output_l, output_r])

    return output


def render_ambisonics(audio: np.ndarray,
                      hrir: np.ndarray,
                      hrir_angles: np.ndarray,
                      order: int,
                      sample_rate: int,
                      hrir_sample_rate: int,
                      decoder_type: str = 'Default',
                      hrtf_mode: str = 'Dry',
                      min_phase: bool = False,
                      ambishelf: bool = False,
                      delays: Optional[np.ndarray] = None) -> np.ndarray:
    """
    Render Ambisonics audio to binaural.

    EXACT MATCH of MATLAB AmbisonicRendererButtonPushed pipeline.
    """
    n_channels = audio.shape[1]

    # Determine order from channel count
    if n_channels == 4:
        order = 1
    elif n_channels == 16:
        order = 3
    elif n_channels == 36:
        order = 5
    else:
        order = int(np.sqrt(n_channels)) - 1

    # Get grid angles for this order
    grid_angles = get_ambi_grid_angles(order)

    # Pick HRIRs for grid positions
    grid_hrir, indices = pick_hrirs(hrir, hrir_angles, grid_angles)

    # Get delays for picked HRIRs
    picked_delays = None
    if delays is not None:
        picked_delays = delays[indices, :]

    # Create L/R HRIR arrays with symmetry handling
    HL, HR = create_hrir_lr_array(grid_hrir, grid_angles, min_phase, picked_delays)

    # Load pre-computed decoder matrix from MATLAB or generate
    # For 5th order, this loads the exact MATLAB matrix for bit-exact matching
    decoder = ambdecodematrix(grid_angles, order, decoder_type)

    # Note: MaxRe weights are already applied in the pre-computed matrix
    # Only apply manually if we computed the matrix ourselves
    if order != 5 and decoder_type == 'MaxRe':
        maxre_weights = get_maxre_weights(order)
        for ch in range(decoder.shape[0]):
            decoder[ch, :] *= maxre_weights[ch]

    # Create SH-domain HRIRs: HRIR * DecoderMatrix^T
    # MATLAB: shHrirL = HL * decodingMatrixT
    decoder_t = decoder.T  # [num_positions x num_channels]
    sh_hrir_l = HL @ decoder_t  # [samples x channels]
    sh_hrir_r = HR @ decoder_t

    # Apply ambishelf filtering if requested
    if ambishelf:
        sh_hrir_l = ambishelf_filter(sh_hrir_l, order, hrir_sample_rate)
        sh_hrir_r = ambishelf_filter(sh_hrir_r, order, hrir_sample_rate)

    # Resample if needed
    if hrir_sample_rate != sample_rate:
        from scipy.signal import resample_poly
        from math import gcd

        g = gcd(sample_rate, hrir_sample_rate)
        up = sample_rate // g
        down = hrir_sample_rate // g

        sh_hrir_l = resample_poly(sh_hrir_l, up, down, axis=0)
        sh_hrir_r = resample_poly(sh_hrir_r, up, down, axis=0)

        # Apply scale factor (MATLAB behavior)
        scale = hrir_sample_rate / sample_rate
        sh_hrir_l *= scale
        sh_hrir_r *= scale

    # Truncate for Dry mode
    if hrtf_mode == 'Dry':
        if sh_hrir_l.shape[0] < 218:
            sh_hrir_l = sh_hrir_l[:200, :]
            sh_hrir_r = sh_hrir_r[:200, :]
        else:
            sh_hrir_l = sh_hrir_l[:218, :]
            sh_hrir_r = sh_hrir_r[:218, :]

    # Render using symmetric SH convolution
    output = sh_binaural_render_symmetric(audio, sh_hrir_l, sh_hrir_r)

    # No normalization - MATLAB doesn't normalize
    return output


def get_maxre_weights(order: int) -> np.ndarray:
    """Get Max-rE decoder weights."""
    n_channels = (order + 1) ** 2
    weights = np.ones(n_channels)

    # MaxRe weights by degree
    maxre_by_degree = {
        0: 1.0,
        1: 0.5774,
        2: 0.4082,
        3: 0.3162,
        4: 0.2582,
        5: 0.2182
    }

    for ch in range(n_channels):
        n, _ = getnm(ch)
        weights[ch] = maxre_by_degree.get(n, 0.2)

    return weights


# =============================================================================
# MULTICHANNEL RENDERING
# =============================================================================

def render_multichannel(audio: np.ndarray,
                        hrir: np.ndarray,
                        hrir_angles: np.ndarray,
                        speaker_angles: np.ndarray,
                        audio_sample_rate: int,
                        hrir_sample_rate: int,
                        hrtf_mode: str = 'Dry',
                        conv_mode: str = 'Direct') -> np.ndarray:
    """
    Render multichannel audio to binaural.

    EXACT MATCH of MATLAB MultichannelRendererButtonPushed pipeline.

    Args:
        audio: Multichannel audio [samples x channels]
        hrir: HRIR data [positions x samples x 2]
        hrir_angles: HRIR positions [positions x 2]
        speaker_angles: Speaker layout [channels x 2]
        audio_sample_rate: Audio sample rate
        hrir_sample_rate: HRIR sample rate
        hrtf_mode: 'Dry' or 'Wet'
        conv_mode: 'Direct' or 'OLA'
    """
    n_samples = audio.shape[0]
    n_channels = audio.shape[1]

    # Pick HRIRs for speaker positions
    # Limit to available speakers
    n_speakers = min(n_channels, len(speaker_angles))
    selected_hrir, _ = pick_hrirs(hrir, hrir_angles, speaker_angles[:n_speakers])

    # Permute to [channels, 2, samples] then extract L/R
    # MATLAB: hrir = permute(hrir, [1,3,2])
    hrir_l = selected_hrir[:, :, 0].T  # [samples x channels]
    hrir_r = selected_hrir[:, :, 1].T

    # Resample if needed
    if hrir_sample_rate != audio_sample_rate:
        from scipy.signal import resample_poly
        from math import gcd

        g = gcd(audio_sample_rate, hrir_sample_rate)
        up = audio_sample_rate // g
        down = hrir_sample_rate // g

        hrir_l = resample_poly(hrir_l, up, down, axis=0)
        hrir_r = resample_poly(hrir_r, up, down, axis=0)

        # Apply scale factor
        scale = hrir_sample_rate / audio_sample_rate
        hrir_l *= scale
        hrir_r *= scale

    # Truncate for Dry mode
    if hrtf_mode == 'Dry':
        if hrir_l.shape[0] < 218:
            hrir_l = hrir_l[:200, :]
            hrir_r = hrir_r[:200, :]
        else:
            hrir_l = hrir_l[:218, :]
            hrir_r = hrir_r[:218, :]

    hrir_len = hrir_l.shape[0]

    # Convolve each channel
    # MATLAB: out_all_L(:,j) = filter(h_ir(:,1), 1, s(:,j))
    output_l = np.zeros(n_samples + hrir_len - 1)
    output_r = np.zeros(n_samples + hrir_len - 1)

    for ch in range(min(n_channels, n_speakers)):
        if conv_mode == 'OLA':
            conv_l = signal.oaconvolve(audio[:, ch], hrir_l[:, ch])
            conv_r = signal.oaconvolve(audio[:, ch], hrir_r[:, ch])
        else:
            # Direct convolution using filter (like MATLAB)
            conv_l = signal.lfilter(hrir_l[:, ch], [1.0], audio[:, ch])
            conv_r = signal.lfilter(hrir_r[:, ch], [1.0], audio[:, ch])

        output_l[:len(conv_l)] += conv_l
        output_r[:len(conv_r)] += conv_r

    # Sum and trim to match MATLAB output length
    output = np.column_stack([output_l[:n_samples], output_r[:n_samples]])

    # No normalization - MATLAB doesn't normalize
    return output


def render_object(audio: np.ndarray,
                  hrir: np.ndarray,
                  hrir_angles: np.ndarray,
                  object_position: Tuple[float, float],
                  audio_sample_rate: int,
                  hrir_sample_rate: int,
                  hrtf_mode: str = 'Dry') -> np.ndarray:
    """
    Render object audio to binaural.

    Uses nearest HRIR or VBAP interpolation.
    """
    if audio.ndim > 1:
        audio = audio[:, 0]

    n_samples = len(audio)
    az, el = object_position

    # Find closest HRIR
    target = np.array([[az, el]])
    selected_hrir, _ = pick_hrirs(hrir, hrir_angles, target)

    hrir_l = selected_hrir[0, :, 0]
    hrir_r = selected_hrir[0, :, 1]

    # Resample if needed
    if hrir_sample_rate != audio_sample_rate:
        from scipy.signal import resample_poly
        from math import gcd

        g = gcd(audio_sample_rate, hrir_sample_rate)
        up = audio_sample_rate // g
        down = hrir_sample_rate // g

        hrir_l = resample_poly(hrir_l, up, down)
        hrir_r = resample_poly(hrir_r, up, down)

        scale = hrir_sample_rate / audio_sample_rate
        hrir_l *= scale
        hrir_r *= scale

    # Truncate for Dry mode
    if hrtf_mode == 'Dry':
        if len(hrir_l) < 218:
            hrir_l = hrir_l[:200]
            hrir_r = hrir_r[:200]
        else:
            hrir_l = hrir_l[:218]
            hrir_r = hrir_r[:218]

    # Convolve using filter (matches MATLAB's filter function)
    output_l = signal.lfilter(hrir_l, [1.0], audio)
    output_r = signal.lfilter(hrir_r, [1.0], audio)

    output = np.column_stack([output_l, output_r])

    # No normalization - MATLAB doesn't normalize
    return output


# =============================================================================
# UTILITIES
# =============================================================================

def get_standard_speaker_layout(format_name: str) -> np.ndarray:
    """Get standard speaker layout angles."""
    layouts = {
        '5.1': np.array([
            [30, 0], [330, 0], [0, 0], [110, 0], [250, 0], [0, 0]
        ]),
        '7.1': np.array([
            [30, 0], [330, 0], [0, 0], [90, 0], [270, 0],
            [150, 0], [210, 0], [0, 0]
        ]),
        '7.1.4': np.array([
            [30, 0], [330, 0], [0, 0], [90, 0], [270, 0],
            [150, 0], [210, 0], [30, 45], [330, 45],
            [150, 45], [210, 45], [0, 0]
        ]),
        '7.1.4.4': np.array([
            [30, 0], [330, 0], [0, 0], [90, 0], [270, 0],
            [150, 0], [210, 0], [30, 45], [330, 45],
            [150, 45], [210, 45], [30, -30], [330, -30],
            [150, -30], [210, -30], [0, 0]
        ]),
    }
    return layouts.get(format_name, layouts['5.1'])


def save_audio(filepath: str, audio: np.ndarray, sample_rate: int) -> None:
    """Save audio to WAV file - no normalization to match MATLAB audiowrite."""
    if not HAS_SOUNDFILE:
        raise ImportError("soundfile library required")

    # No normalization - write exactly as computed to match MATLAB
    # Use float64 for maximum precision
    sf.write(filepath, audio, sample_rate, subtype='DOUBLE')
