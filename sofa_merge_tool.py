# Tool to merge extracted sofa file constituents back into a single sofa file.
# Reverses the operation of sofa_extraction_tool.py.
# Author: Claude (based on sofa_extraction_tool.py by Nikhil Javeri, EmbodyVR Inc.)

import os, sys
sys.path.append(os.getcwd())
import h5py
import numpy as np
import netCDF4 as nc
import scipy.io as sio
import argparse
import json
import re
import datetime


def read_extracted_sofa(filepath):
    """Read an extracted SOFA file and return IR data and metadata."""
    sofa = h5py.File(filepath, 'r')
    ir = sofa['Data.IR'][...]            # (M, R, N)
    source_pos = sofa['SourcePosition'][...]  # (M, C)
    sampling_rate = sofa['Data.SamplingRate'][...][0]
    delay = sofa['Data.Delay'][...]
    sofa.close()
    return ir, source_pos, sampling_rate, delay


def find_extracted_files(folder, base_name):
    """Discover all extracted component files in a subfolder."""
    files = {}

    for f in sorted(os.listdir(folder)):
        # Original IR
        if f == base_name + '_originalIR.sofa':
            files['originalIR'] = os.path.join(folder, f)
            continue

        # MPIR (must check before MPCFIR to avoid false match)
        if f == base_name + '_MPIR.sofa':
            files['MPIR'] = os.path.join(folder, f)
            continue

        # MPCFIR files: {name}_MPCFIR{dist}.sofa
        m = re.match(re.escape(base_name) + r'_MPCFIR(\d+)\.sofa$', f)
        if m:
            files.setdefault('MPCFIR', {})[int(m.group(1))] = os.path.join(folder, f)
            continue

        # CFIR files: {name}_CF{dist}.sofa
        m = re.match(re.escape(base_name) + r'_CF(\d+)\.sofa$', f)
        if m:
            files.setdefault('CFIR', {})[int(m.group(1))] = os.path.join(folder, f)
            continue

        # NFIR files: {name}_NF{dist}.sofa
        m = re.match(re.escape(base_name) + r'_NF(\d+)\.sofa$', f)
        if m:
            files.setdefault('NFIR', {})[int(m.group(1))] = os.path.join(folder, f)
            continue

        # ObjectIR files: {name}_ObjectIR_dist{i}.sofa
        m = re.match(re.escape(base_name) + r'_ObjectIR_dist(\d+)\.sofa$', f)
        if m:
            files.setdefault('ObjectIR', {})[int(m.group(1))] = os.path.join(folder, f)
            continue

    # Extra params
    extra_json = os.path.join(folder, base_name + '_extra_params.json')
    if os.path.isfile(extra_json):
        files['extra_params_json'] = extra_json

    # PHPEQ
    phpeq_mat = os.path.join(folder, base_name + '_phpeq_data.mat')
    if os.path.isfile(phpeq_mat):
        files['phpeq'] = phpeq_mat

    return files


def load_subfolder_data(folder, base_name):
    """Load all extracted data from one subfolder (CLEAN, BGM, or SFX)."""
    files = find_extracted_files(folder, base_name)
    if not files:
        return None

    data = {}

    # Original IR
    if 'originalIR' in files:
        ir, src_pos, sr, dly = read_extracted_sofa(files['originalIR'])
        data['IR'] = ir                    # (M, R, N)
        data['SourcePosition'] = src_pos   # (M, C)
        data['SamplingRate'] = sr
        data['Delay'] = dly
        print(f"  IR: {ir.shape}")

    # CFIR — stack per-distance files back into (M_CF, M, R, N_CFIR)
    if 'CFIR' in files:
        cf_dists = sorted(files['CFIR'].keys())
        cf_irs = []
        for dist in cf_dists:
            ir, _, _, _ = read_extracted_sofa(files['CFIR'][dist])
            cf_irs.append(ir)
        data['CFIR'] = np.stack(cf_irs, axis=0)
        data['CFlist'] = np.array(cf_dists, dtype=np.int32)
        print(f"  CFIR: {data['CFIR'].shape}, CFlist: {cf_dists}")

    # MPCFIR — same stacking as CFIR
    if 'MPCFIR' in files:
        mpcf_dists = sorted(files['MPCFIR'].keys())
        mpcf_irs = []
        for dist in mpcf_dists:
            ir, _, _, _ = read_extracted_sofa(files['MPCFIR'][dist])
            mpcf_irs.append(ir)
        data['MPCFIR'] = np.stack(mpcf_irs, axis=0)
        print(f"  MPCFIR: {data['MPCFIR'].shape}")

    # NFIR — stack per-distance files
    if 'NFIR' in files:
        nf_dists = sorted(files['NFIR'].keys())
        nf_irs = []
        for dist in nf_dists:
            ir, _, _, _ = read_extracted_sofa(files['NFIR'][dist])
            nf_irs.append(ir)
        data['NFIR'] = np.stack(nf_irs, axis=0)
        data['NFlist'] = np.array(nf_dists, dtype=np.int32)
        print(f"  NFIR: {data['NFIR'].shape}, NFlist: {nf_dists}")

    # MPIR — single file
    if 'MPIR' in files:
        ir, _, _, _ = read_extracted_sofa(files['MPIR'])
        data['MPIR'] = ir
        print(f"  MPIR: {ir.shape}")

    # ObjectIR — stack per-index files
    if 'ObjectIR' in files:
        obj_indices = sorted(files['ObjectIR'].keys())
        obj_irs = []
        for idx in obj_indices:
            ir, _, _, _ = read_extracted_sofa(files['ObjectIR'][idx])
            obj_irs.append(ir)
        data['ObjectIR'] = np.stack(obj_irs, axis=0)
        print(f"  ObjectIR: {data['ObjectIR'].shape}")

    # Extra params
    if 'extra_params_json' in files:
        with open(files['extra_params_json'], 'r') as f:
            data['extra_params'] = json.load(f)
        print(f"  Extra params loaded")

    # PHPEQ
    if 'phpeq' in files:
        phpeq = sio.loadmat(files['phpeq'])
        data['phpeq'] = {k: v for k, v in phpeq.items() if not k.startswith('__')}
        print(f"  PHPEQ keys: {list(data['phpeq'].keys())}")

    return data


def write_data_fields(new_sofa, field_prefix, data, M, R, dim_registry):
    """Write IR fields for one data type (clean, BGM, or SFX) into the SOFA dataset.

    field_prefix: 'Data.' for clean, 'Data.BGM.' for BGM, 'Data.SFX.' for SFX
    dim_registry: dict tracking created dimension names -> sizes (to avoid conflicts)
    """
    # Helper to create a unique dimension name
    def ensure_dim(base_name, size):
        if base_name in dim_registry:
            if dim_registry[base_name] == size:
                return base_name
            # Size conflict — suffix with the field prefix
            suffix = field_prefix.replace('Data.', '').replace('.', '_').rstrip('_')
            alt_name = base_name + '_' + suffix if suffix else base_name
            if alt_name not in dim_registry:
                new_sofa.createDimension(alt_name, size)
                dim_registry[alt_name] = size
            return alt_name
        else:
            new_sofa.createDimension(base_name, size)
            dim_registry[base_name] = size
            return base_name

    # Data.{prefix}IR
    if 'IR' in data:
        ir = data['IR']  # (M, R, N)
        N_dim = ensure_dim('N', ir.shape[-1])
        out_var = new_sofa.createVariable(field_prefix + 'IR', np.float64, ('M', 'R', N_dim))
        out_var[:] = ir

    # Data.{prefix}Delay
    if 'Delay' in data:
        delay = data['Delay']
        if delay.shape[0] == M:
            out_var = new_sofa.createVariable(field_prefix + 'Delay', np.float64, ('M', 'R'))
        else:
            out_var = new_sofa.createVariable(field_prefix + 'Delay', np.float64, ('I', 'R'))
        out_var[:] = delay

    # Data.{prefix}CFIR + CFlist
    if 'CFIR' in data:
        cfir = data['CFIR']  # (M_CF, M, R, N_CFIR)
        M_CF_dim = ensure_dim('M_CF', cfir.shape[0])
        N_CFIR_dim = ensure_dim('N_CFIR', cfir.shape[-1])
        out_var = new_sofa.createVariable(field_prefix + 'CFIR', np.float64, (M_CF_dim, 'M', 'R', N_CFIR_dim))
        out_var[:] = cfir

        # CFlist
        out_var = new_sofa.createVariable(field_prefix + 'CFlist', np.float64, (M_CF_dim, 'I'))
        out_var[:] = data['CFlist'].reshape(-1, 1)

    # Data.{prefix}MPCFIR (shares CFlist with CFIR)
    if 'MPCFIR' in data:
        mpcfir = data['MPCFIR']  # (M_CF, M, R, N_MPCFIR)
        M_MPCF_dim = ensure_dim('M_CF', mpcfir.shape[0])  # reuse M_CF if same size
        N_MPCFIR_dim = ensure_dim('N_MPCFIR', mpcfir.shape[-1])
        out_var = new_sofa.createVariable(field_prefix + 'MPCFIR', np.float64, (M_MPCF_dim, 'M', 'R', N_MPCFIR_dim))
        out_var[:] = mpcfir

    # Data.{prefix}NFIR + NFlist
    if 'NFIR' in data:
        nfir = data['NFIR']  # (M_NF, M, R, N_NFIR)
        M_NF_dim = ensure_dim('M_NF', nfir.shape[0])
        N_NFIR_dim = ensure_dim('N_NFIR', nfir.shape[-1])
        out_var = new_sofa.createVariable(field_prefix + 'NFIR', np.float64, (M_NF_dim, 'M', 'R', N_NFIR_dim))
        out_var[:] = nfir

        # NFlist
        out_var = new_sofa.createVariable(field_prefix + 'NFlist', np.float64, (M_NF_dim, 'I'))
        out_var[:] = data['NFlist'].reshape(-1, 1)

    # Data.{prefix}MPIR
    if 'MPIR' in data:
        mpir = data['MPIR']  # (M, R, N_MPIR)
        N_MPIR_dim = ensure_dim('N_MPIR', mpir.shape[-1])
        out_var = new_sofa.createVariable(field_prefix + 'MPIR', np.float64, ('M', 'R', N_MPIR_dim))
        out_var[:] = mpir

    # Data.{prefix}ObjectIR
    if 'ObjectIR' in data:
        oir = data['ObjectIR']  # (num_obj, M, R, N_OIR)
        M_OBJ_dim = ensure_dim('M_OBJ', oir.shape[0])
        N_OIR_dim = ensure_dim('N_OIR', oir.shape[-1])
        out_var = new_sofa.createVariable(field_prefix + 'ObjectIR', np.float64, (M_OBJ_dim, 'M', 'R', N_OIR_dim))
        out_var[:] = oir

    # Extra params stored as SOFA variables
    if 'extra_params' in data:
        ep = data['extra_params']

        if 'IRlengths' in ep:
            ir_lengths = np.array(ep['IRlengths'])
            L_dim = ensure_dim('L_IRlengths', ir_lengths.shape[-1] if ir_lengths.ndim > 0 else 1)
            out_var = new_sofa.createVariable(field_prefix + 'IRlengths', np.float64, (L_dim,))
            out_var[:] = ir_lengths.flatten()

        if 'StudioSpeakerAnglesAz' in ep and 'StudioSpeakerAnglesEl' in ep:
            az = np.array(ep['StudioSpeakerAnglesAz'])
            el = np.array(ep['StudioSpeakerAnglesEl'])
            angles = np.column_stack([az, el])  # (num_speakers, 2)
            N_SPK_dim = ensure_dim('N_SPK', angles.shape[0])
            out_var = new_sofa.createVariable(field_prefix + 'StudioSpeakerAngles', np.float64, (N_SPK_dim, 'R'))
            out_var[:] = angles

        if 'StudioLFEGain' in ep:
            lfe = np.array(ep['StudioLFEGain'])
            L_LFE_dim = ensure_dim('L_LFE', lfe.shape[-1] if lfe.ndim > 0 else 1)
            out_var = new_sofa.createVariable(field_prefix + 'StudioLFEGain', np.float64, (L_LFE_dim,))
            out_var[:] = lfe.flatten()

        if 'enable_5OA_upmix' in ep:
            upmix = np.array(ep['enable_5OA_upmix'])
            out_var = new_sofa.createVariable(field_prefix + 'enable_5OA_upmix', np.float64, ('I',))
            out_var[:] = upmix.flatten()[:1]

        if 'SHEncoderMatrix' in ep:
            sh_mat = np.array(ep['SHEncoderMatrix'])
            SH_R_dim = ensure_dim('SH_R', sh_mat.shape[0])
            SH_C_dim = ensure_dim('SH_C', sh_mat.shape[1])
            out_var = new_sofa.createVariable(field_prefix + 'SHEncoderMatrix', np.float64, (SH_R_dim, SH_C_dim))
            out_var[:] = sh_mat

    # PHPEQ data
    if 'phpeq' in data:
        for hp_name, hp_data in data['phpeq'].items():
            hp_arr = np.array(hp_data)
            # Create dimensions for PHPEQ shape
            dims = []
            for i, s in enumerate(hp_arr.shape):
                d_name = f'PHPEQ_{hp_name}_d{i}'
                d_name = ensure_dim(d_name, s)
                dims.append(d_name)
            out_var = new_sofa.createVariable(field_prefix + 'PHPEQ.' + hp_name, np.float64, tuple(dims))
            out_var[:] = hp_arr


def merge_sofa(options):
    """Merge extracted SOFA components back into a single SOFA file."""
    input_folder = options.input_folder
    output_file = options.output_file
    base_name = options.base_name

    # Map subfolder names to the data_type prefix used in the original SOFA
    data_type_map = {
        'CLEAN': '',
        'BGM': 'BGM.',
        'SFX': 'SFX.',
    }

    # Load data from each subfolder
    all_data = {}
    for subfolder_name, data_prefix in data_type_map.items():
        subfolder = os.path.join(input_folder, subfolder_name)
        if not os.path.isdir(subfolder):
            continue
        print(f"\n--- Loading {subfolder_name} ---")
        data = load_subfolder_data(subfolder, base_name)
        if data:
            all_data[data_prefix] = data

    if not all_data:
        print("ERROR: No extracted data found. Check input_folder and base_name.")
        return

    # Use the first available data to get shared metadata
    ref_data = next(iter(all_data.values()))
    source_position = ref_data['SourcePosition']
    sampling_rate = ref_data['SamplingRate']
    M = source_position.shape[0]
    R = 2
    C = 3
    I = 1
    E = 1

    # Get exec_id and config_name from extra_params
    exec_id = ''
    config_name = ''
    for data in all_data.values():
        if 'extra_params' in data:
            exec_id = data['extra_params'].get('exec_id', exec_id)
            config_name = data['extra_params'].get('config_name', config_name)
            break

    # Create output directory if needed
    out_dir = os.path.dirname(output_file)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir)

    # Create the merged SOFA file
    new_sofa = nc.Dataset(output_file, "w")
    timestamp = str(datetime.datetime.utcnow()).split('.')[0]

    # Global attributes (matching sofa_write_params style)
    new_sofa.setncattr("Conventions", "SOFA")
    new_sofa.setncattr("Version", "1.0")
    new_sofa.setncattr("SOFAConventions", "SimpleFreeFieldHRIR")
    new_sofa.setncattr("SOFAConventionsVersion", "1.0")
    new_sofa.setncattr("APIName", "ARI SOFA API for Matlab/Octave")
    new_sofa.setncattr("APIVersion", "1.0.2")
    new_sofa.setncattr("DataType", "FIR")
    new_sofa.setncattr("RoomType", "free field")
    new_sofa.setncattr("ApplicationVersion", str(exec_id))
    new_sofa.setncattr("DatabaseName", str(config_name))
    new_sofa.setncattr("DateModified", timestamp)
    new_sofa.setncattr("DateCreated", timestamp)
    new_sofa.setncattr("Origin", "EmbodyVR Inc.")
    new_sofa.setncattr("References", "www.embodyvr.co")
    new_sofa.setncattr("Organization", "EmbodyVR Inc. (All rights reserved)")
    new_sofa.setncattr("License", "This HRTF is a property of EmbodyVR Inc. All rights reserved.")
    new_sofa.setncattr("History", "Merged from extracted SOFA components by sofa_merge_tool.py")
    new_sofa.setncattr("Comment", "Re-assembled from extracted components.")
    new_sofa.setncattr("AuthorContact", "info@embodyvr.co")
    new_sofa.setncattr("ApplicationName", "EmbodyVR Immerse")
    new_sofa.setncattr("ListenerShortName", "user")
    new_sofa.setncattr("Title", "EmbodyVR Personalized Spatial Audio HRIR.")

    # Core dimensions
    new_sofa.createDimension('I', I)
    new_sofa.createDimension('C', C)
    new_sofa.createDimension('R', R)
    new_sofa.createDimension('E', E)
    new_sofa.createDimension('M', M)
    new_sofa.createDimension('S', None)

    # Standard position variables
    out_var = new_sofa.createVariable('ListenerPosition', np.float64, ('I', 'C'))
    out_var.setncatts({'Type': 'cartesian', 'Units': 'metre'})
    out_var[:] = np.zeros((I, C))

    out_var = new_sofa.createVariable('ReceiverPosition', np.float64, ('R', 'C', 'I'))
    out_var.setncatts({'Type': 'cartesian', 'Units': 'metre'})
    rp = np.zeros((R, C, I))
    rp[0, 1, 0] = 0.09
    rp[1, 1, 0] = -0.09
    out_var[:] = rp

    out_var = new_sofa.createVariable('SourcePosition', np.float64, ('M', 'C'))
    out_var.setncatts({'Type': 'spherical', 'Units': 'degree, degree, metre'})
    out_var[:] = source_position

    out_var = new_sofa.createVariable('EmitterPosition', np.float64, ('E', 'C', 'I'))
    out_var.setncatts({'Type': 'cartesian', 'Units': 'metre'})
    out_var[:] = np.zeros((E, C, I))

    out_var = new_sofa.createVariable('ListenerUp', np.float64, ('I', 'C'))
    lu = np.zeros((I, C))
    lu[0, 2] = 1
    out_var[:] = lu

    out_var = new_sofa.createVariable('ListenerView', np.float64, ('I', 'C'))
    out_var.setncatts({'Type': 'cartesian', 'Units': 'metre'})
    lv = np.zeros((I, C))
    lv[0, 0] = 1
    out_var[:] = lv

    out_var = new_sofa.createVariable('Data.SamplingRate', np.float64, ('I',))
    out_var.setncatts({'Units': 'hertz'})
    out_var[:] = np.array([sampling_rate])

    # Track dynamically-created dimensions
    dim_registry = {
        'I': I, 'C': C, 'R': R, 'E': E, 'M': M,
    }

    # Write each data type's fields
    for data_prefix, data in all_data.items():
        field_prefix = 'Data.' + data_prefix  # 'Data.' | 'Data.BGM.' | 'Data.SFX.'
        label = data_prefix.rstrip('.') or 'CLEAN'
        print(f"\n--- Writing {label} fields ---")
        write_data_fields(new_sofa, field_prefix, data, M, R, dim_registry)

    new_sofa.close()
    print(f"\nMerged SOFA saved to: {output_file}")


def get_options(args=sys.argv[1:]):
    parser = argparse.ArgumentParser(
        description="Merge extracted SOFA components back into a single SOFA file. "
                    "Reverses sofa_extraction_tool.py."
    )
    parser.add_argument("-input", "--input_folder",
                        help="Root folder containing CLEAN/, BGM/, SFX/ subfolders from extraction.")
    parser.add_argument("-output", "--output_file",
                        help="Output SOFA file path.")
    parser.add_argument("-name", "--base_name",
                        help="Base name of the original SOFA file (without extension). "
                             "E.g., if original was 'MyHRTF.sofa', use 'MyHRTF'.")
    return parser.parse_args(args)


def main():
    options = get_options(sys.argv[1:])
    merge_sofa(options)


if __name__ == '__main__':
    main()
