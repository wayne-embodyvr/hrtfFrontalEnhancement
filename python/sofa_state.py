"""
SofaState - State management for SOFA file data

Equivalent to SofaState.m in MATLAB
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List, Dict, Any
import numpy as np

# Optional: Use pysofaconventions or sofar for SOFA file handling
try:
    import sofar
    HAS_SOFAR = True
except ImportError:
    HAS_SOFAR = False

try:
    from pysofaconventions import SOFAFile
    HAS_PYSOFACONVENTIONS = True
except ImportError:
    HAS_PYSOFACONVENTIONS = False


@dataclass
class SofaState:
    """Holds all SOFA-related data that was previously in global variables."""

    # File paths
    sofa_filename: str = ''             # Current SOFA filename
    sofa_pathname: str = ''             # Path to SOFA directory
    sofa_mat_filename: str = ''         # Processed MAT filename (*_originalIR.sofa)
    sofa_param_filename: str = ''       # Extra params file (*_extra_params.mat)
    sofa_hpeq_filename: str = ''        # HPEQ data file (*_phpeq_data.mat)

    # File list (for batch processing)
    sofa_name_list: List[Dict[str, str]] = field(default_factory=list)

    # Parsed name
    name_split: List[str] = field(default_factory=list)

    # Sample rate
    sample_rate: int = 48000

    # Loaded data
    sofa_param: Optional[Dict[str, Any]] = None
    speaker_angles: Optional[np.ndarray] = None
    lfe_gain: float = 0.0

    # HRIR data (loaded from SOFA)
    hrir: Optional[np.ndarray] = None
    hrir_angles: Optional[np.ndarray] = None

    def load_sofa_file(self, filepath: str) -> None:
        """
        Load a single SOFA file.

        Args:
            filepath: Full path to .sofa file
        """
        path = Path(filepath)
        self.sofa_pathname = str(path.parent) + '/'
        self.sofa_filename = path.name

        # Parse filename
        self.name_split = path.stem.split('.')
        base_name = self.name_split[0] if self.name_split else path.stem

        # Set derived filenames
        self.sofa_mat_filename = f"{base_name}_originalIR.sofa"
        self.sofa_param_filename = f"{base_name}_extra_params.mat"
        self.sofa_hpeq_filename = f"{base_name}_phpeq_data.mat"

        # Initialize file list with single file
        self.sofa_name_list = [{'name': self.sofa_mat_filename}]

        # Load SOFA data if library available
        if HAS_SOFAR:
            self._load_with_sofar(filepath)
        elif HAS_PYSOFACONVENTIONS:
            self._load_with_pysofaconventions(filepath)

    def _load_with_sofar(self, filepath: str) -> None:
        """Load SOFA file using sofar library."""
        sofa = sofar.read_sofa(filepath)
        self.hrir = sofa.Data_IR
        self.sample_rate = int(sofa.Data_SamplingRate)
        # Source positions [azimuth, elevation, distance]
        self.hrir_angles = sofa.SourcePosition

    def _load_with_pysofaconventions(self, filepath: str) -> None:
        """Load SOFA file using pysofaconventions library."""
        sofa = SOFAFile(filepath, 'r')
        self.hrir = sofa.getDataIR()
        self.sample_rate = int(sofa.getSamplingRate()[0])
        self.hrir_angles = sofa.getSourcePositionValues()

    def load_sofa_folder(self, folderpath: str) -> None:
        """
        Load all SOFA files from a folder.

        Args:
            folderpath: Path to folder containing .sofa files
        """
        folder = Path(folderpath)
        self.sofa_pathname = str(folder) + '/'

        # Get list of SOFA files
        sofa_files = list(folder.glob('*.sofa'))
        self.sofa_name_list = []

        for sofa_file in sofa_files:
            name_parts = sofa_file.stem.split('.')
            base_name = name_parts[0] if name_parts else sofa_file.stem
            self.sofa_name_list.append({
                'name': sofa_file.name,
                'matname': f"{base_name}_originalIR.sofa"
            })

    def load_params(self) -> None:
        """Load extra parameters if available."""
        try:
            import scipy.io as sio
            param_file = Path(self.sofa_pathname) / self.sofa_param_filename
            if param_file.exists():
                self.sofa_param = sio.loadmat(str(param_file))
                if 'StudioSpeakerAngles' in self.sofa_param:
                    self.speaker_angles = self.sofa_param['StudioSpeakerAngles'][:, :2]
                if 'StudioLFEGain' in self.sofa_param:
                    self.lfe_gain = float(self.sofa_param['StudioLFEGain'])
        except ImportError:
            print("scipy not available for loading .mat files")

    def load_hpeq(self) -> Optional[Dict[str, Any]]:
        """Load headphone EQ data."""
        try:
            import scipy.io as sio
            hpeq_file = Path(self.sofa_pathname) / self.sofa_hpeq_filename
            if hpeq_file.exists():
                return sio.loadmat(str(hpeq_file))
            else:
                print(f"Warning: HPEQ file not found: {hpeq_file}")
                return None
        except ImportError:
            print("scipy not available for loading .mat files")
            return None

    def reset(self) -> None:
        """Clear all loaded data."""
        self.sofa_filename = ''
        self.sofa_pathname = ''
        self.sofa_mat_filename = ''
        self.sofa_param_filename = ''
        self.sofa_hpeq_filename = ''
        self.sofa_name_list = []
        self.name_split = []
        self.sofa_param = None
        self.speaker_angles = None
        self.lfe_gain = 0.0
        self.hrir = None
        self.hrir_angles = None

    def __str__(self) -> str:
        return (
            f"SofaState:\n"
            f"  Filename:    {self.sofa_filename}\n"
            f"  Path:        {self.sofa_pathname}\n"
            f"  Sample Rate: {self.sample_rate} Hz\n"
            f"  Files in list: {len(self.sofa_name_list)}"
        )
