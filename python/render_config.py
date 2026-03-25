"""
RenderConfig - Configuration settings for binaural rendering

Equivalent to RenderConfig.m in MATLAB
"""

from dataclasses import dataclass, field, asdict
from typing import Optional, List


@dataclass
class RenderConfig:
    """Centralizes all render settings that were previously global variables."""

    # HRTF Processing Mode
    hrtf_mode: str = 'Dry'              # 'Dry' (anechoic) or 'Wet' (reverberant)
    hrtf_ambi_mode: str = 'Dry'         # HRTF mode for Ambisonics
    hrtf_mc_mode: str = 'Dry'           # HRTF mode for Multichannel
    hrtf_vp_mode: str = 'Dry'           # HRTF mode for Voice Panning
    hrtf_obj_mode: str = 'Dry'          # HRTF mode for Object rendering
    fs_hrtf_mc_mode: str = 'Dry'        # HRTF mode for From Software experiments

    # Ambisonics Settings
    decoder: str = 'Default'            # 'Default', 'ModeMatch', or 'MaxRe'
    min_phase: bool = False             # Use minimum phase HRIRs
    ambishelf: bool = False             # Apply ambishelf filtering
    comp_filter_flag: bool = False      # Apply compensation filter
    coeffs_gain_array: Optional[List[float]] = None  # Custom ambishelf coefficients
    non_sh_processing: bool = False     # Non-spherical harmonics processing
    oa_upmix: bool = False              # Object audio upmix
    ambi_downmix: bool = False          # Downmix ambisonics to stereo

    # Multichannel Settings
    mc_file_format: str = 'Wwise'       # 'SMPTE', 'Wwise', 'PT', '12chDirectProcessing'
    fs_file_format: str = 'Wwise'       # File format for From Software
    conv_mode: str = 'Direct'           # 'Direct' or 'OLA' (overlap-add)
    skip_sh_channel: bool = False       # Skip SH channel processing
    sh_encoder_processing: bool = False
    windows_driver: bool = False        # Windows driver compatibility

    # Headphone EQ
    hpeq: str = 'NoEQ'                  # Headphone model or 'NoEQ'
    hp_name: str = ''                   # Custom headphone name

    # Client/Tuning
    client: str = 'Tuning'              # Client name for speaker angles
    tuning_mode: str = 'CLEAN'          # 'CLEAN', 'BGM', 'SFX'
    tuning_string: str = ''             # Tuning description string
    tuning1: bool = False
    tuning2: bool = False
    tuning3: bool = False

    # LFE Settings
    lfe: bool = False                   # Enable LFE channel
    fs_lfe: bool = False                # LFE for From Software

    # Spatialization (From Software experiments)
    downmix_value: float = 0.0
    side_rear_spatialize_value: float = 0.0
    elev_spatialize_value: float = 0.0
    lcr_spatialize_value: float = 0.0
    enable_lcr_mode_value: bool = False
    elev_mode_value: bool = False

    # Min Phase per channel group
    lcr_min_phase: bool = False
    sides_min_phase: bool = False
    rears_min_phase: bool = False
    tops_min_phase: bool = False

    # Processing Flags
    fs_5oa_render: bool = False
    hybrid_processing: bool = False
    oneclick_flag: bool = False

    # Object Rendering
    obj_algo: str = 'CustomVBAP'        # 'CustomVBAP' or 'ComputePositioning'
    source_moving: bool = False
    number_of_objects: str = 'Single'   # 'Single' or 'Multiple'

    # Output
    render_path: str = field(default_factory=lambda: './MatlabRenders/')

    def reset(self) -> None:
        """Reset all settings to defaults."""
        default = RenderConfig()
        for key in asdict(self).keys():
            setattr(self, key, getattr(default, key))

    def to_dict(self) -> dict:
        """Convert to dictionary for compatibility with legacy code."""
        return asdict(self)

    def load_from_dict(self, d: dict) -> None:
        """Load settings from a dictionary."""
        for key, value in d.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def __str__(self) -> str:
        return (
            f"RenderConfig:\n"
            f"  HRTF Mode:    {self.hrtf_mode}\n"
            f"  Decoder:      {self.decoder}\n"
            f"  HPEQ:         {self.hpeq}\n"
            f"  Client:       {self.client}\n"
            f"  MinPhase:     {self.min_phase}\n"
            f"  Ambishelf:    {self.ambishelf}\n"
            f"  ConvMode:     {self.conv_mode}"
        )
