#!/usr/bin/env python3
"""
MatlabRendererApp - Binaural Audio Renderer

Python port of MatlabRendererAppTuning.mlapp

This application renders spatial audio (Ambisonics, Multichannel, Object-based)
to binaural audio using HRIRs from SOFA files.

Requirements:
    pip install numpy scipy soundfile

Optional (for SOFA file support):
    pip install sofar
    # or
    pip install pysofaconventions

Usage:
    python renderer_app.py
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from typing import Optional
import threading

import numpy as np

from render_config import RenderConfig
from sofa_state import SofaState
from audio_state import AudioState
from utils import (
    get_headphone_eq_filter,
    truncate_hrir_for_mode,
    detect_multichannel_format,
    convolve_hrir,
    resample_hrir
)

from binaural_renderer import (
    load_sofa_hrir,
    load_speaker_angles_from_sofa,
    render_ambisonics,
    render_multichannel,
    render_object,
    get_standard_speaker_layout,
    save_audio
)

try:
    import soundfile as sf
    HAS_SOUNDFILE = True
except ImportError:
    HAS_SOUNDFILE = False
    print("Warning: soundfile not installed. Audio I/O will be limited.")


class RendererApp:
    """Main application class for the binaural renderer."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Binaural Renderer")
        self.root.geometry("900x700")

        # Initialize state management
        self.config = RenderConfig()
        self.sofa_state = SofaState()
        self.audio_state = AudioState()

        # Load headphone names
        self.headphone_names = self._load_headphone_names()

        # Build UI
        self._create_menu()
        self._create_notebook()
        self._create_common_controls()
        self._create_status_bar()

    def _load_headphone_names(self) -> list:
        """Load headphone names from file."""
        default_names = [
            'NoEQ', 'HD 650', 'Meta Quest 2', 'Meta Quest 3',
            'Meta Quest Pro', 'Meta RayBan', 'Generic HD 650',
            'Generic Meta Quest 2', 'Generic Meta Quest 3',
            'Generic Meta Quest Pro', 'All'
        ]
        try:
            hp_file = Path(__file__).parent.parent / 'COD_hpnames_v2.txt'
            if hp_file.exists():
                with open(hp_file, 'r') as f:
                    names = [line.strip() for line in f if line.strip()]
                return names if names else default_names
        except Exception:
            pass
        return default_names

    def _create_menu(self):
        """Create menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Load SOFA File...", command=self._select_sofa_file)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)

        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="About", command=self._show_about)

    def _create_notebook(self):
        """Create tabbed interface."""
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Create tabs
        self._create_ambisonics_tab()
        self._create_multichannel_tab()
        self._create_object_tab()
        self._create_voice_panning_tab()

    def _create_ambisonics_tab(self):
        """Create Ambisonics rendering tab."""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Ambisonics")

        # File selection
        file_frame = ttk.LabelFrame(tab, text="Input Files")
        file_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(file_frame, text="Select Ambisonics File",
                   command=self._select_ambi_file).pack(side=tk.LEFT, padx=5, pady=5)
        self.ambi_file_label = ttk.Label(file_frame, text="No file selected")
        self.ambi_file_label.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        self.ambi_sr_var = tk.StringVar(value="48000")
        ttk.Label(file_frame, text="SR:").pack(side=tk.LEFT, padx=5)
        ttk.Entry(file_frame, textvariable=self.ambi_sr_var, width=8, state='readonly').pack(side=tk.LEFT)

        # HRTF Mode
        mode_frame = ttk.LabelFrame(tab, text="HRTF Mode")
        mode_frame.pack(fill=tk.X, padx=10, pady=5)

        self.ambi_hrtf_mode = tk.StringVar(value="Dry")
        ttk.Radiobutton(mode_frame, text="Dry", variable=self.ambi_hrtf_mode,
                        value="Dry").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="Wet", variable=self.ambi_hrtf_mode,
                        value="Wet").pack(side=tk.LEFT, padx=10)

        # Decoder
        decoder_frame = ttk.LabelFrame(tab, text="Decoder")
        decoder_frame.pack(fill=tk.X, padx=10, pady=5)

        self.decoder_var = tk.StringVar(value="Default")
        for dec in ["Default", "ModeMatch", "MaxRe"]:
            ttk.Radiobutton(decoder_frame, text=dec, variable=self.decoder_var,
                            value=dec).pack(side=tk.LEFT, padx=10)

        # Options
        options_frame = ttk.LabelFrame(tab, text="Options")
        options_frame.pack(fill=tk.X, padx=10, pady=5)

        self.min_phase_var = tk.BooleanVar(value=False)
        self.ambishelf_var = tk.BooleanVar(value=False)
        self.comp_filter_var = tk.BooleanVar(value=False)

        ttk.Checkbutton(options_frame, text="Min Phase",
                        variable=self.min_phase_var).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(options_frame, text="Ambishelf",
                        variable=self.ambishelf_var).pack(side=tk.LEFT, padx=10)
        ttk.Checkbutton(options_frame, text="Compensation Filter",
                        variable=self.comp_filter_var).pack(side=tk.LEFT, padx=10)

        # Render button
        ttk.Button(tab, text="Render Ambisonics",
                   command=self._render_ambisonics).pack(pady=20)

        # Status
        self.ambi_status = ttk.Label(tab, text="Ready")
        self.ambi_status.pack(pady=5)

    def _create_multichannel_tab(self):
        """Create Multichannel rendering tab."""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Multichannel")

        # File selection
        file_frame = ttk.LabelFrame(tab, text="Input Files")
        file_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(file_frame, text="Select Multichannel File",
                   command=self._select_multi_file).pack(side=tk.LEFT, padx=5, pady=5)
        self.multi_file_label = ttk.Label(file_frame, text="No file selected")
        self.multi_file_label.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        info_frame = ttk.Frame(file_frame)
        info_frame.pack(side=tk.RIGHT, padx=5)
        self.multi_format_var = tk.StringVar(value="")
        self.multi_sr_var = tk.StringVar(value="48000")
        ttk.Label(info_frame, text="Format:").pack(side=tk.LEFT)
        ttk.Entry(info_frame, textvariable=self.multi_format_var, width=8, state='readonly').pack(side=tk.LEFT)
        ttk.Label(info_frame, text="SR:").pack(side=tk.LEFT, padx=(10, 0))
        ttk.Entry(info_frame, textvariable=self.multi_sr_var, width=8, state='readonly').pack(side=tk.LEFT)

        # HRTF Mode
        mode_frame = ttk.LabelFrame(tab, text="HRTF Mode")
        mode_frame.pack(fill=tk.X, padx=10, pady=5)

        self.mc_hrtf_mode = tk.StringVar(value="Dry")
        ttk.Radiobutton(mode_frame, text="Dry", variable=self.mc_hrtf_mode,
                        value="Dry").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="Wet", variable=self.mc_hrtf_mode,
                        value="Wet").pack(side=tk.LEFT, padx=10)

        # File Format
        format_frame = ttk.LabelFrame(tab, text="File Format")
        format_frame.pack(fill=tk.X, padx=10, pady=5)

        self.mc_file_format = tk.StringVar(value="Wwise")
        for fmt in ["SMPTE", "Wwise", "PT", "12ch Direct"]:
            val = "12chDirectProcessing" if fmt == "12ch Direct" else fmt
            ttk.Radiobutton(format_frame, text=fmt, variable=self.mc_file_format,
                            value=val).pack(side=tk.LEFT, padx=10)

        # Conv Mode
        conv_frame = ttk.LabelFrame(tab, text="Convolution Mode")
        conv_frame.pack(fill=tk.X, padx=10, pady=5)

        self.conv_mode = tk.StringVar(value="Direct")
        ttk.Radiobutton(conv_frame, text="Direct", variable=self.conv_mode,
                        value="Direct").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(conv_frame, text="OLA", variable=self.conv_mode,
                        value="OLA").pack(side=tk.LEFT, padx=10)

        # Render button
        ttk.Button(tab, text="Render Multichannel",
                   command=self._render_multichannel).pack(pady=20)

        # Status
        self.multi_status = ttk.Label(tab, text="Ready")
        self.multi_status.pack(pady=5)

    def _create_object_tab(self):
        """Create Object-based rendering tab."""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Object")

        # File selection
        file_frame = ttk.LabelFrame(tab, text="Input Files")
        file_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(file_frame, text="Select Object Audio File",
                   command=self._select_obj_file).pack(side=tk.LEFT, padx=5, pady=5)
        self.obj_file_label = ttk.Label(file_frame, text="No file selected")
        self.obj_file_label.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        # HRTF Mode
        mode_frame = ttk.LabelFrame(tab, text="HRTF Mode")
        mode_frame.pack(fill=tk.X, padx=10, pady=5)

        self.obj_hrtf_mode = tk.StringVar(value="Dry")
        ttk.Radiobutton(mode_frame, text="Dry", variable=self.obj_hrtf_mode,
                        value="Dry").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="Wet", variable=self.obj_hrtf_mode,
                        value="Wet").pack(side=tk.LEFT, padx=10)

        # Algorithm
        algo_frame = ttk.LabelFrame(tab, text="Algorithm")
        algo_frame.pack(fill=tk.X, padx=10, pady=5)

        self.obj_algo = tk.StringVar(value="CustomVBAP")
        ttk.Radiobutton(algo_frame, text="Custom VBAP", variable=self.obj_algo,
                        value="CustomVBAP").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(algo_frame, text="Compute Positioning", variable=self.obj_algo,
                        value="ComputePositioning").pack(side=tk.LEFT, padx=10)

        # Options
        options_frame = ttk.LabelFrame(tab, text="Options")
        options_frame.pack(fill=tk.X, padx=10, pady=5)

        self.source_moving_var = tk.BooleanVar(value=False)
        self.multi_objects_var = tk.StringVar(value="Single")

        ttk.Checkbutton(options_frame, text="Source Moving",
                        variable=self.source_moving_var).pack(side=tk.LEFT, padx=10)
        ttk.Label(options_frame, text="Objects:").pack(side=tk.LEFT, padx=(20, 5))
        ttk.Radiobutton(options_frame, text="Single", variable=self.multi_objects_var,
                        value="Single").pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(options_frame, text="Multiple", variable=self.multi_objects_var,
                        value="Multiple").pack(side=tk.LEFT, padx=5)

        # Position
        pos_frame = ttk.LabelFrame(tab, text="Position (degrees)")
        pos_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(pos_frame, text="Azimuth:").pack(side=tk.LEFT, padx=5)
        self.obj_azimuth = tk.DoubleVar(value=0.0)
        ttk.Entry(pos_frame, textvariable=self.obj_azimuth, width=8).pack(side=tk.LEFT)

        ttk.Label(pos_frame, text="Elevation:").pack(side=tk.LEFT, padx=(20, 5))
        self.obj_elevation = tk.DoubleVar(value=0.0)
        ttk.Entry(pos_frame, textvariable=self.obj_elevation, width=8).pack(side=tk.LEFT)

        # Render button
        ttk.Button(tab, text="Render Object",
                   command=self._render_object).pack(pady=20)

        # Status
        self.obj_status = ttk.Label(tab, text="Ready")
        self.obj_status.pack(pady=5)

    def _create_voice_panning_tab(self):
        """Create Voice Panning tab."""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Voice Panning")

        # File selection
        file_frame = ttk.LabelFrame(tab, text="Input Files")
        file_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(file_frame, text="Select Voice Audio File",
                   command=self._select_vp_file).pack(side=tk.LEFT, padx=5, pady=5)
        self.vp_file_label = ttk.Label(file_frame, text="No file selected")
        self.vp_file_label.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        # HRTF Mode
        mode_frame = ttk.LabelFrame(tab, text="HRTF Mode")
        mode_frame.pack(fill=tk.X, padx=10, pady=5)

        self.vp_hrtf_mode = tk.StringVar(value="Dry")
        ttk.Radiobutton(mode_frame, text="Dry", variable=self.vp_hrtf_mode,
                        value="Dry").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(mode_frame, text="Wet", variable=self.vp_hrtf_mode,
                        value="Wet").pack(side=tk.LEFT, padx=10)

        # Render button
        ttk.Button(tab, text="Render Voice Panning",
                   command=self._render_voice_panning).pack(pady=20)

        # Status
        self.vp_status = ttk.Label(tab, text="Ready")
        self.vp_status.pack(pady=5)

    def _create_common_controls(self):
        """Create common controls (SOFA file, HPEQ)."""
        common_frame = ttk.LabelFrame(self.root, text="Common Settings")
        common_frame.pack(fill=tk.X, padx=10, pady=5)

        # SOFA file
        sofa_frame = ttk.Frame(common_frame)
        sofa_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Button(sofa_frame, text="Select SOFA File",
                   command=self._select_sofa_file).pack(side=tk.LEFT, padx=5)
        self.sofa_file_label = ttk.Label(sofa_frame, text="No SOFA file selected")
        self.sofa_file_label.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)

        # HPEQ
        hpeq_frame = ttk.Frame(common_frame)
        hpeq_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(hpeq_frame, text="Headphone EQ:").pack(side=tk.LEFT, padx=5)
        self.hpeq_var = tk.StringVar(value="NoEQ")
        hpeq_combo = ttk.Combobox(hpeq_frame, textvariable=self.hpeq_var,
                                   values=self.headphone_names, state='readonly', width=20)
        hpeq_combo.pack(side=tk.LEFT, padx=5)

        # Client
        ttk.Label(hpeq_frame, text="Client:").pack(side=tk.LEFT, padx=(20, 5))
        self.client_var = tk.StringVar(value="Tuning")
        client_combo = ttk.Combobox(hpeq_frame, textvariable=self.client_var,
                                     values=["Tuning", "FromSoftware", "Custom"], width=15)
        client_combo.pack(side=tk.LEFT, padx=5)

    def _create_status_bar(self):
        """Create status bar."""
        self.status_bar = ttk.Label(self.root, text="Ready", relief=tk.SUNKEN, anchor=tk.W)
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM, padx=5, pady=2)

    # File selection callbacks
    def _select_sofa_file(self):
        """Select SOFA file."""
        filepath = filedialog.askopenfilename(
            title="Select SOFA File",
            filetypes=[("SOFA files", "*.sofa"), ("All files", "*.*")]
        )
        if filepath:
            try:
                # Just store the path info, don't load the actual HRIR yet
                path = Path(filepath)
                self.sofa_state.sofa_pathname = str(path.parent) + '/'
                self.sofa_state.sofa_filename = path.name
                self.sofa_file_label.config(text=f"Loaded: {self.sofa_state.sofa_filename}")
                self.status_bar.config(text=f"Loaded SOFA: {self.sofa_state.sofa_filename}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load SOFA file: {e}")
                print(f"SOFA load error: {e}")
                import traceback
                traceback.print_exc()

    def _select_ambi_file(self):
        """Select Ambisonics audio file."""
        filepath = filedialog.askopenfilename(
            title="Select Ambisonics File",
            filetypes=[("WAV files", "*.wav"), ("All files", "*.*")]
        )
        if filepath:
            try:
                self.audio_state.load_ambisonics(filepath)
                self.ambi_file_label.config(text=f"Loaded: {self.audio_state.ambi_wav_filename}")
                self.ambi_sr_var.set(str(self.audio_state.ambi_sample_rate))
                self.ambi_status.config(
                    text=f"Loaded {self.audio_state.ambi_order}OA "
                         f"({self.audio_state.ambi_channels} channels)"
                )
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {e}")

    def _select_multi_file(self):
        """Select Multichannel audio file."""
        filepath = filedialog.askopenfilename(
            title="Select Multichannel File",
            filetypes=[("WAV files", "*.wav"), ("All files", "*.*")]
        )
        if filepath:
            try:
                self.audio_state.load_multichannel(filepath, self.mc_file_format.get())
                self.multi_file_label.config(text=f"Loaded: {self.audio_state.multi_wav_filename}")
                self.multi_format_var.set(self.audio_state.multi_format)
                self.multi_sr_var.set(str(self.audio_state.multi_sample_rate))
                self.multi_status.config(text=f"Loaded {self.audio_state.multi_format}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {e}")

    def _select_obj_file(self):
        """Select Object audio file."""
        filepath = filedialog.askopenfilename(
            title="Select Object Audio File",
            filetypes=[("WAV files", "*.wav"), ("All files", "*.*")]
        )
        if filepath:
            try:
                self.audio_state.load_object(filepath)
                self.obj_file_label.config(text=f"Loaded: {self.audio_state.obj_wav_filename}")
                self.obj_status.config(text="Object audio loaded")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {e}")

    def _select_vp_file(self):
        """Select Voice Panning audio file."""
        filepath = filedialog.askopenfilename(
            title="Select Voice Audio File",
            filetypes=[("WAV files", "*.wav"), ("All files", "*.*")]
        )
        if filepath:
            try:
                self.audio_state.load_voice_panning(filepath)
                self.vp_file_label.config(text=f"Loaded: {self.audio_state.vp_wav_filename}")
                self.vp_status.config(text="Voice audio loaded")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {e}")

    # Render callbacks
    def _render_ambisonics(self):
        """Render Ambisonics to binaural."""
        if self.audio_state.y_ambi is None:
            messagebox.showwarning("Warning", "Please load an Ambisonics file first")
            return

        if not self.sofa_state.sofa_filename:
            messagebox.showwarning("Warning", "Please load a SOFA file first")
            return

        # Update config
        self.config.hrtf_ambi_mode = self.ambi_hrtf_mode.get()
        self.config.decoder = self.decoder_var.get()
        self.config.min_phase = self.min_phase_var.get()
        self.config.ambishelf = self.ambishelf_var.get()
        self.config.comp_filter_flag = self.comp_filter_var.get()
        self.config.hpeq = self.hpeq_var.get()

        self.ambi_status.config(text="Rendering...")
        self.root.update()

        # Run rendering in thread
        thread = threading.Thread(target=self._do_ambisonics_render)
        thread.start()

    def _do_ambisonics_render(self):
        """Perform Ambisonics rendering (runs in thread)."""
        try:
            # Load HRIR from SOFA
            sofa_path = self.sofa_state.sofa_pathname + self.sofa_state.sofa_filename
            self.ambi_status.config(text="Loading SOFA...")
            self.root.update()

            hrir, hrir_angles, sofa_sr, delays = load_sofa_hrir(sofa_path)

            # Render
            self.ambi_status.config(text="Rendering binaural...")
            self.root.update()

            output = render_ambisonics(
                audio=self.audio_state.y_ambi,
                hrir=hrir,
                hrir_angles=hrir_angles,
                order=self.audio_state.ambi_order,
                sample_rate=self.audio_state.ambi_sample_rate,
                hrir_sample_rate=sofa_sr,
                decoder_type=self.config.decoder,
                hrtf_mode=self.config.hrtf_ambi_mode,
                min_phase=self.config.min_phase,
                ambishelf=self.config.ambishelf,
                delays=delays
            )

            # Save output
            output_path = filedialog.asksaveasfilename(
                title="Save Binaural Output",
                defaultextension=".wav",
                filetypes=[("WAV files", "*.wav")],
                initialfile=f"binaural_ambi_{self.audio_state.ambi_order}OA.wav"
            )

            if output_path:
                save_audio(output_path, output, self.audio_state.ambi_sample_rate)
                self.ambi_status.config(text=f"Saved: {Path(output_path).name}")
                self.status_bar.config(text=f"Rendered {self.audio_state.ambi_order}OA to binaural")
            else:
                self.ambi_status.config(text="Render complete (not saved)")

        except Exception as e:
            self.ambi_status.config(text=f"Error: {e}")
            print(f"Ambisonics render error: {e}")
            import traceback
            traceback.print_exc()

    def _render_multichannel(self):
        """Render Multichannel to binaural."""
        if self.audio_state.s is None:
            messagebox.showwarning("Warning", "Please load a Multichannel file first")
            return

        if not self.sofa_state.sofa_filename:
            messagebox.showwarning("Warning", "Please load a SOFA file first")
            return

        self.config.hrtf_mc_mode = self.mc_hrtf_mode.get()
        self.config.mc_file_format = self.mc_file_format.get()
        self.config.conv_mode = self.conv_mode.get()
        self.config.hpeq = self.hpeq_var.get()

        self.multi_status.config(text="Rendering...")
        self.root.update()

        thread = threading.Thread(target=self._do_multichannel_render)
        thread.start()

    def _do_multichannel_render(self):
        """Perform Multichannel rendering (runs in thread)."""
        try:
            # Load HRIR from SOFA
            sofa_path = self.sofa_state.sofa_pathname + self.sofa_state.sofa_filename
            self.multi_status.config(text="Loading SOFA...")
            self.root.update()

            hrir, hrir_angles, sofa_sr, _ = load_sofa_hrir(sofa_path)

            # Load speaker angles from SOFA extra params (like MATLAB does)
            speaker_angles = load_speaker_angles_from_sofa(
                self.sofa_state.sofa_pathname,
                self.sofa_state.sofa_filename
            )

            # Fall back to standard layout if not found in SOFA
            if speaker_angles is None:
                print(f"Speaker angles not found in SOFA params, using standard {self.audio_state.multi_format} layout")
                speaker_angles = get_standard_speaker_layout(self.audio_state.multi_format)
            else:
                print(f"Loaded {len(speaker_angles)} speaker angles from SOFA params")

            # Render
            self.multi_status.config(text="Rendering binaural...")
            self.root.update()

            output = render_multichannel(
                audio=self.audio_state.s,
                hrir=hrir,
                hrir_angles=hrir_angles,
                speaker_angles=speaker_angles,
                audio_sample_rate=self.audio_state.multi_sample_rate,
                hrir_sample_rate=sofa_sr,
                hrtf_mode=self.config.hrtf_mc_mode,
                conv_mode=self.config.conv_mode
            )

            # Save output
            output_path = filedialog.asksaveasfilename(
                title="Save Binaural Output",
                defaultextension=".wav",
                filetypes=[("WAV files", "*.wav")],
                initialfile=f"binaural_mc_{self.audio_state.multi_format}.wav"
            )

            if output_path:
                save_audio(output_path, output, self.audio_state.multi_sample_rate)
                self.multi_status.config(text=f"Saved: {Path(output_path).name}")
                self.status_bar.config(text=f"Rendered {self.audio_state.multi_format} to binaural")
            else:
                self.multi_status.config(text="Render complete (not saved)")

        except Exception as e:
            self.multi_status.config(text=f"Error: {e}")
            print(f"Multichannel render error: {e}")
            import traceback
            traceback.print_exc()

    def _render_object(self):
        """Render Object audio to binaural."""
        if self.audio_state.y_obj is None:
            messagebox.showwarning("Warning", "Please load an Object audio file first")
            return

        if not self.sofa_state.sofa_filename:
            messagebox.showwarning("Warning", "Please load a SOFA file first")
            return

        self.config.hrtf_obj_mode = self.obj_hrtf_mode.get()
        self.config.obj_algo = self.obj_algo.get()
        self.config.source_moving = self.source_moving_var.get()
        self.config.number_of_objects = self.multi_objects_var.get()
        self.config.hpeq = self.hpeq_var.get()

        self.obj_status.config(text="Rendering...")
        self.root.update()

        thread = threading.Thread(target=self._do_object_render)
        thread.start()

    def _do_object_render(self):
        """Perform Object rendering (runs in thread)."""
        try:
            # Load HRIR from SOFA
            sofa_path = self.sofa_state.sofa_pathname + self.sofa_state.sofa_filename
            self.obj_status.config(text="Loading SOFA...")
            self.root.update()

            hrir, hrir_angles, sofa_sr, _ = load_sofa_hrir(sofa_path)

            # Render
            self.obj_status.config(text="Rendering binaural...")
            self.root.update()

            az = self.obj_azimuth.get()
            el = self.obj_elevation.get()

            output = render_object(
                audio=self.audio_state.y_obj,
                hrir=hrir,
                hrir_angles=hrir_angles,
                object_position=(az, el),
                audio_sample_rate=self.audio_state.obj_sample_rate,
                hrir_sample_rate=sofa_sr,
                hrtf_mode=self.config.hrtf_obj_mode
            )

            # Save output
            output_path = filedialog.asksaveasfilename(
                title="Save Binaural Output",
                defaultextension=".wav",
                filetypes=[("WAV files", "*.wav")],
                initialfile=f"binaural_obj_az{int(az)}_el{int(el)}.wav"
            )

            if output_path:
                save_audio(output_path, output, self.audio_state.obj_sample_rate)
                self.obj_status.config(text=f"Saved: {Path(output_path).name}")
                self.status_bar.config(text=f"Rendered object at Az={az}, El={el}")
            else:
                self.obj_status.config(text="Render complete (not saved)")

        except Exception as e:
            self.obj_status.config(text=f"Error: {e}")
            print(f"Object render error: {e}")
            import traceback
            traceback.print_exc()

    def _render_voice_panning(self):
        """Render Voice Panning to binaural."""
        if self.audio_state.y_vp is None:
            messagebox.showwarning("Warning", "Please load a Voice audio file first")
            return

        if not self.sofa_state.sofa_filename:
            messagebox.showwarning("Warning", "Please load a SOFA file first")
            return

        self.config.hrtf_vp_mode = self.vp_hrtf_mode.get()
        self.config.hpeq = self.hpeq_var.get()

        self.vp_status.config(text="Rendering...")
        self.root.update()

        thread = threading.Thread(target=self._do_voice_panning_render)
        thread.start()

    def _do_voice_panning_render(self):
        """Perform Voice Panning rendering (runs in thread)."""
        try:
            # Load HRIR from SOFA
            sofa_path = self.sofa_state.sofa_pathname + self.sofa_state.sofa_filename
            self.vp_status.config(text="Loading SOFA...")
            self.root.update()

            hrir, hrir_angles, sofa_sr, _ = load_sofa_hrir(sofa_path)

            # Voice panning renders at center (0, 0) by default
            self.vp_status.config(text="Rendering binaural...")
            self.root.update()

            output = render_object(
                audio=self.audio_state.y_vp,
                hrir=hrir,
                hrir_angles=hrir_angles,
                object_position=(0, 0),  # Center position for voice
                audio_sample_rate=self.audio_state.vp_sample_rate,
                hrir_sample_rate=sofa_sr,
                hrtf_mode=self.config.hrtf_vp_mode
            )

            # Save output
            output_path = filedialog.asksaveasfilename(
                title="Save Binaural Output",
                defaultextension=".wav",
                filetypes=[("WAV files", "*.wav")],
                initialfile="binaural_voice.wav"
            )

            if output_path:
                save_audio(output_path, output, self.audio_state.vp_sample_rate)
                self.vp_status.config(text=f"Saved: {Path(output_path).name}")
                self.status_bar.config(text="Rendered voice to binaural")
            else:
                self.vp_status.config(text="Render complete (not saved)")

        except Exception as e:
            self.vp_status.config(text=f"Error: {e}")
            print(f"Voice panning render error: {e}")
            import traceback
            traceback.print_exc()

    def _show_about(self):
        """Show about dialog."""
        messagebox.showinfo(
            "About",
            "Binaural Renderer\n\n"
            "Python port of MatlabRendererAppTuning\n\n"
            "Renders spatial audio to binaural using HRIRs"
        )


def main():
    """Main entry point."""
    root = tk.Tk()
    app = RendererApp(root)
    root.mainloop()


if __name__ == '__main__':
    main()
