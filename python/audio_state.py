"""
AudioState - State management for loaded audio data

Equivalent to AudioState.m in MATLAB
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional
import numpy as np

try:
    import soundfile as sf
    HAS_SOUNDFILE = True
except ImportError:
    HAS_SOUNDFILE = False


def detect_multichannel_format(num_channels: int) -> str:
    """
    Detect multichannel format from channel count.

    Equivalent to detectMultichannelFormat.m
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


@dataclass
class AudioState:
    """
    Holds all audio data and metadata that was previously in global variables.
    Manages audio buffers for different rendering modes.
    """

    # Ambisonics Audio
    y_ambi: Optional[np.ndarray] = None     # Ambisonics audio [samples x channels]
    ambi_wav_filename: str = ''
    ambi_wav_pathname: str = ''
    ambi_sample_rate: int = 48000

    # Multichannel Audio
    s: Optional[np.ndarray] = None          # Multichannel audio (reordered)
    s1: Optional[np.ndarray] = None         # Multichannel audio (original)
    multi_wav_filename: str = ''
    multi_wav_pathname: str = ''
    multi_sample_rate: int = 48000
    multi_format: str = ''                  # Detected format (e.g., '7.1.4')
    n_ch: int = 0                           # Number of channels

    # From Software Multichannel
    s2: Optional[np.ndarray] = None         # FS multichannel audio
    fs_multi_wav_filename: str = ''
    fs_multi_wav_pathname: str = ''
    fs_multi_sample_rate: int = 48000
    fs_multi_format: str = ''

    # Voice Panning Audio
    y_vp: Optional[np.ndarray] = None       # Voice panning audio
    vp_wav_filename: str = ''
    vp_wav_pathname: str = ''
    vp_sample_rate: int = 48000

    # Object Audio
    y_obj: Optional[np.ndarray] = None      # Object audio
    obj_wav_filename: str = ''
    obj_wav_pathname: str = ''
    obj_sample_rate: int = 48000

    # Ground Truth (for comparison)
    gt_wav_filename: str = ''
    gt_wav_pathname: str = ''
    gt_folder: str = ''

    # Plugin Output (for comparison)
    plug_out_wav_filename: str = ''
    plug_out_wav_pathname: str = ''
    plugin_folder: str = ''

    # Rendered Output
    binaudio_5oa_upmix_no_lfe: Optional[np.ndarray] = None

    @property
    def ambi_order(self) -> int:
        """Get ambisonic order from channel count."""
        if self.y_ambi is None:
            return 0
        n_ch = self.y_ambi.shape[1] if self.y_ambi.ndim > 1 else 1
        order_map = {4: 1, 16: 3, 36: 5}
        if n_ch in order_map:
            return order_map[n_ch]
        return int(np.sqrt(n_ch)) - 1  # General formula

    @property
    def ambi_channels(self) -> int:
        """Get number of ambisonic channels."""
        if self.y_ambi is None:
            return 0
        return self.y_ambi.shape[1] if self.y_ambi.ndim > 1 else 1

    def load_ambisonics(self, filepath: str) -> None:
        """Load ambisonics audio file."""
        if not HAS_SOUNDFILE:
            raise ImportError("soundfile library required for audio loading")

        path = Path(filepath)
        self.ambi_wav_pathname = str(path.parent) + '/'
        self.ambi_wav_filename = path.name

        self.y_ambi, self.ambi_sample_rate = sf.read(filepath)
        # Ensure 2D array [samples x channels]
        if self.y_ambi.ndim == 1:
            self.y_ambi = self.y_ambi.reshape(-1, 1)

    def load_multichannel(self, filepath: str, file_format: str = 'Wwise') -> None:
        """
        Load multichannel audio file.

        Args:
            filepath: Path to audio file
            file_format: 'SMPTE', 'Wwise', 'PT', '12chDirectProcessing'
        """
        if not HAS_SOUNDFILE:
            raise ImportError("soundfile library required for audio loading")

        path = Path(filepath)
        self.multi_wav_pathname = str(path.parent) + '/'
        self.multi_wav_filename = path.name

        self.s1, self.multi_sample_rate = sf.read(filepath)
        if self.s1.ndim == 1:
            self.s1 = self.s1.reshape(-1, 1)

        self.n_ch = self.s1.shape[1]
        self.multi_format = detect_multichannel_format(self.n_ch)

        # Reorder channels based on file format
        self.s = self._reorder_channels(self.s1, file_format)

    def _reorder_channels(self, s_in: np.ndarray, file_format: str) -> np.ndarray:
        """Reorder channels based on file format."""
        n_ch = s_in.shape[1]

        if file_format == '12chDirectProcessing':
            return s_in.copy()
        elif file_format == 'PT':
            if n_ch >= 9:
                # Move channel 8 to end
                return np.hstack([s_in[:, :7], s_in[:, 8:], s_in[:, 7:8]])
            return s_in.copy()
        else:
            # SMPTE/Wwise: Move LFE (ch 4) to end
            if n_ch == 15:
                return s_in.copy()
            elif n_ch >= 5:
                return np.hstack([s_in[:, :3], s_in[:, 4:], s_in[:, 3:4]])
            return s_in.copy()

    def load_voice_panning(self, filepath: str) -> None:
        """Load voice panning audio file."""
        if not HAS_SOUNDFILE:
            raise ImportError("soundfile library required for audio loading")

        path = Path(filepath)
        self.vp_wav_pathname = str(path.parent) + '/'
        self.vp_wav_filename = path.name

        self.y_vp, self.vp_sample_rate = sf.read(filepath)
        if self.y_vp.ndim == 1:
            self.y_vp = self.y_vp.reshape(-1, 1)

    def load_object(self, filepath: str) -> None:
        """Load object audio file."""
        if not HAS_SOUNDFILE:
            raise ImportError("soundfile library required for audio loading")

        path = Path(filepath)
        self.obj_wav_pathname = str(path.parent) + '/'
        self.obj_wav_filename = path.name

        self.y_obj, self.obj_sample_rate = sf.read(filepath)
        if self.y_obj.ndim == 1:
            self.y_obj = self.y_obj.reshape(-1, 1)

    def reset(self) -> None:
        """Clear all audio data."""
        self.y_ambi = None
        self.s = None
        self.s1 = None
        self.s2 = None
        self.y_vp = None
        self.y_obj = None
        self.binaudio_5oa_upmix_no_lfe = None

    def __str__(self) -> str:
        lines = ["AudioState:"]
        if self.y_ambi is not None:
            lines.append(
                f"  Ambisonics: {self.y_ambi.shape[0]} samples x "
                f"{self.y_ambi.shape[1]} ch @ {self.ambi_sample_rate} Hz"
            )
        if self.s is not None:
            lines.append(
                f"  Multichannel: {self.s.shape[0]} samples x "
                f"{self.s.shape[1]} ch @ {self.multi_sample_rate} Hz ({self.multi_format})"
            )
        if self.y_vp is not None:
            lines.append(
                f"  Voice Panning: {self.y_vp.shape[0]} samples @ {self.vp_sample_rate} Hz"
            )
        if self.y_obj is not None:
            lines.append(
                f"  Object: {self.y_obj.shape[0]} samples @ {self.obj_sample_rate} Hz"
            )
        return '\n'.join(lines)
