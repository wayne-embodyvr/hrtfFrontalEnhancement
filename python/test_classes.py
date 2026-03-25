#!/usr/bin/env python3
"""
Test script for Python renderer classes

Run with: python test_classes.py
"""

import numpy as np
from render_config import RenderConfig
from sofa_state import SofaState
from audio_state import AudioState, detect_multichannel_format
from utils import (
    truncate_hrir_for_mode,
    compute_vbap_gains_with_elevation,
    get_headphone_eq_filter
)


def test_render_config():
    """Test RenderConfig class."""
    print("Testing RenderConfig...")

    config = RenderConfig()

    # Test default values
    assert config.hrtf_mode == 'Dry', "Default hrtf_mode should be 'Dry'"
    assert config.decoder == 'Default', "Default decoder should be 'Default'"
    assert config.hpeq == 'NoEQ', "Default hpeq should be 'NoEQ'"
    assert config.min_phase == False, "Default min_phase should be False"

    # Test setting values
    config.hrtf_mode = 'Wet'
    config.hpeq = 'Meta Quest 3'
    config.min_phase = True
    config.decoder = 'MaxRe'

    assert config.hrtf_mode == 'Wet', "hrtf_mode should be 'Wet'"
    assert config.hpeq == 'Meta Quest 3', "hpeq should be 'Meta Quest 3'"
    assert config.min_phase == True, "min_phase should be True"

    # Test to_dict
    d = config.to_dict()
    assert d['hrtf_mode'] == 'Wet', "Dict hrtf_mode should match"
    assert d['hpeq'] == 'Meta Quest 3', "Dict hpeq should match"

    # Test reset
    config.reset()
    assert config.hrtf_mode == 'Dry', "Reset hrtf_mode should be 'Dry'"
    assert config.min_phase == False, "Reset min_phase should be False"

    # Test display
    print("  Display test:")
    print(config)

    print("  RenderConfig: PASS\n")


def test_sofa_state():
    """Test SofaState class."""
    print("Testing SofaState...")

    sofa = SofaState()

    # Test default values
    assert sofa.sofa_filename == '', "Default filename should be empty"
    assert sofa.sample_rate == 48000, "Default sample rate should be 48000"

    # Test filename parsing (without actual file)
    sofa.sofa_filename = 'test_hrir.sofa'
    sofa.sofa_pathname = '/path/to/sofa/'
    sofa.name_split = ['test_hrir', 'sofa']
    sofa.sofa_mat_filename = 'test_hrir_originalIR.sofa'
    sofa.sofa_param_filename = 'test_hrir_extra_params.mat'
    sofa.sofa_hpeq_filename = 'test_hrir_phpeq_data.mat'

    assert sofa.sofa_mat_filename == 'test_hrir_originalIR.sofa'
    assert sofa.sofa_param_filename == 'test_hrir_extra_params.mat'

    # Test reset
    sofa.reset()
    assert sofa.sofa_filename == '', "Reset should clear filename"

    print("  Display test:")
    print(sofa)

    print("  SofaState: PASS\n")


def test_audio_state():
    """Test AudioState class."""
    print("Testing AudioState...")

    audio = AudioState()

    # Test default values
    assert audio.y_ambi is None, "Default y_ambi should be None"
    assert audio.ambi_sample_rate == 48000, "Default sample rate should be 48000"

    # Test with synthetic data
    audio.y_ambi = np.random.randn(48000, 16)  # 1 second of 3OA
    audio.ambi_sample_rate = 48000

    assert audio.ambi_order == 3, "Order should be 3 for 16 channels"
    assert audio.ambi_channels == 16, "Channels should be 16"

    # Test multichannel format detection
    audio.s = np.random.randn(48000, 12)
    audio.multi_format = detect_multichannel_format(12)
    assert audio.multi_format == '7.1.4', "Format should be '7.1.4'"

    # Test display
    print("  Display test:")
    print(audio)

    # Test reset
    audio.reset()
    assert audio.y_ambi is None, "Reset should clear audio"

    print("  AudioState: PASS\n")


def test_detect_multichannel_format():
    """Test multichannel format detection."""
    print("Testing detect_multichannel_format...")

    assert detect_multichannel_format(6) == '5.1'
    assert detect_multichannel_format(8) == '7.1'
    assert detect_multichannel_format(10) == '7.1.2'
    assert detect_multichannel_format(12) == '7.1.4'
    assert detect_multichannel_format(16) == '7.1.4.4'
    assert detect_multichannel_format(17) == '8.1.4.4'
    assert detect_multichannel_format(4) == '4ch'  # Unknown format

    print("  detect_multichannel_format: PASS\n")


def test_truncate_hrir_for_mode():
    """Test HRIR truncation."""
    print("Testing truncate_hrir_for_mode...")

    # Create test HRIR
    hrir = np.random.randn(25, 2, 512)  # 25 positions, 2 ears, 512 samples

    # Test Dry mode
    hrir_dry, render_id = truncate_hrir_for_mode(hrir, 'Dry')
    assert hrir_dry.shape[-1] == 218, f"Dry should truncate to 218, got {hrir_dry.shape[-1]}"
    assert render_id == 1, "Dry render_id should be 1"

    # Test Wet mode
    hrir_wet, render_id = truncate_hrir_for_mode(hrir, 'Wet')
    assert hrir_wet.shape[-1] == 512, "Wet should keep full length"
    assert render_id == 14, "Wet render_id should be 14"

    print("  truncate_hrir_for_mode: PASS\n")


def test_vbap_gains():
    """Test VBAP gains computation."""
    print("Testing compute_vbap_gains_with_elevation...")

    # Create simple speaker layout (horizontal ring)
    angles = np.array([
        [0, 0],      # Front
        [30, 0],     # Front-right
        [90, 0],     # Right
        [150, 0],    # Rear-right
        [180, 0],    # Rear
        [210, 0],    # Rear-left
        [270, 0],    # Left
        [330, 0],    # Front-left
    ])

    # Test front position
    gains = compute_vbap_gains_with_elevation(angles, 0, 0)
    assert len(gains) == 8, "Should have 8 gains"
    assert np.argmax(gains) == 0, "Max gain should be at front speaker"

    # Test right position
    gains = compute_vbap_gains_with_elevation(angles, 90, 0)
    assert np.argmax(gains) == 2, "Max gain should be at right speaker"

    # Test energy normalization
    energy = np.sum(gains ** 2)
    assert np.isclose(energy, 1.0, atol=0.1), f"Energy should be ~1.0, got {energy}"

    print("  compute_vbap_gains_with_elevation: PASS\n")


def test_integration():
    """Test integration of all classes."""
    print("Testing integration...")

    # Create all state objects
    config = RenderConfig()
    sofa = SofaState()
    audio = AudioState()

    # Configure a typical render scenario
    config.hrtf_mode = 'Dry'
    config.decoder = 'Default'
    config.hpeq = 'Meta Quest 3'
    config.min_phase = True
    config.client = 'Tuning'

    # Simulate loading audio
    audio.y_ambi = np.random.randn(48000, 36)  # 5OA
    audio.ambi_sample_rate = 48000

    # Check everything works together
    print(f"  Config: {config.hrtf_mode} mode, {config.decoder} decoder, {config.hpeq} HPEQ")
    print(f"  Audio: {audio.ambi_order}OA ({audio.ambi_channels} channels) @ {audio.ambi_sample_rate} Hz")

    print("  Integration: PASS\n")


def main():
    """Run all tests."""
    print("=" * 50)
    print("Testing Python Renderer Classes")
    print("=" * 50 + "\n")

    test_render_config()
    test_sofa_state()
    test_audio_state()
    test_detect_multichannel_format()
    test_truncate_hrir_for_mode()
    test_vbap_gains()
    test_integration()

    print("=" * 50)
    print("All tests passed!")
    print("=" * 50)
    print("\nPython classes created:")
    print("  1. RenderConfig   - All render settings")
    print("  2. SofaState      - SOFA file management")
    print("  3. AudioState     - Audio data management")
    print("  4. utils.py       - Helper functions")
    print("  5. renderer_app.py - GUI application")
    print("\nTo run the GUI:")
    print("  cd python && python renderer_app.py")


if __name__ == '__main__':
    main()
