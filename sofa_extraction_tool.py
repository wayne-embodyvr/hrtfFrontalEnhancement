# Tool to extract sofa file constituents.
# Author: Nikhil Javeri, EmbodyVR Inc.
last_updated = "May 9th, 2024"

import os, sys
sys.path.append(os.getcwd())
import h5py
import numpy as np
import netCDF4 as nc
import scipy.io as sio
import argparse
import json
from sofa_utils import sofa_write

# Read the sofa fields
def extract_sofa_contents(options):

    # Parse the options
    input_file = options.input_file
    output_folder = options.output_folder
    sofa = h5py.File(input_file)
    nc_dataset = nc.Dataset(input_file, "r")

    # Iterate over BGM, SFX and CLEAN versions
    data_type_list = ['BGM.', 'SFX.', ''] # Empty one represents clean

    # Extract static fields once at the start
    coord_system = 'spherical'
    sampling_rate = sofa['Data.SamplingRate'][...][0]
    netcdf4_version = '4.3.3.1'
    exec_id = getattr(nc_dataset, 'ApplicationVersion') # ApplicationVersion
    config_name = getattr(nc_dataset, 'DatabaseName') # DatabaseName

    for data_type in data_type_list:

        # Create output folder
        save_suffix = data_type.split('.')[0]
        if(save_suffix == ''):
            save_suffix = 'CLEAN'

        save_folder_path = os.path.join(output_folder, save_suffix)
        if(not os.path.isdir(save_folder_path)):
            os.makedirs(save_folder_path)

        try:
            location_list = np.expand_dims(np.expand_dims(sofa[data_type + 'SourcePosition'], axis = 1), axis = 2)
        except:
            print(data_type + 'SourcePosition not available, reverting reading SourcePosition')
            location_list = np.expand_dims(np.expand_dims(sofa['SourcePosition'], axis = 1), axis = 2)

        data_field = 'Data.' + data_type

        # Errors
        if(data_field + 'CFIR' not in sofa.keys()):
            print(data_field + 'CFIR field missing, check the sofa file if you need that field...')

        if(data_field + 'NFIR' not in sofa.keys()):
            print(data_field + 'NFIR field missing, check the sofa file if you need that field...')

        if(data_field + 'ObjectIR' not in sofa.keys()):
            print(data_field + 'ObjectIR field missing, check the sofa file if you need that field...')

        # Write sofa with the fields
        if(data_field + 'Delay' in sofa.keys()):
            delay = sofa[data_field + 'Delay'][...]

        if(data_field + 'CFIR' in sofa.keys()):
            print(data_field + 'CFIR', 'present, writing it to sofa...')

            # Read the CFlist fields
            CFlist = np.array(np.squeeze(sofa[data_field + 'CFlist'][...]), dtype = np.int32)

            if (CFlist.ndim == 0):
                CFlist = np.array([CFlist])

            ir_length = sofa[data_field + 'CFIR'].shape[-1]
            for i in range(CFlist.shape[-1]):
                cfir_l = sofa[data_field + 'CFIR'][...][i,:,0,:]
                cfir_r = sofa[data_field + 'CFIR'][...][i,:,1,:]
                filename = os.path.split(input_file)[-1].split('.')[0]
                new_sofa_filename = os.path.join(save_folder_path, filename + '_CF' + str(CFlist[i]) + '.sofa')
                print('Now saving:', new_sofa_filename)

                sofa_write(np.expand_dims(np.expand_dims(cfir_l, axis = 1), axis = 2),
                           np.expand_dims(np.expand_dims(cfir_r, axis = 1), axis = 2),
                           delay,
                           location_list, coord_system,\
                           sampling_rate,\
                           ir_length,\
                           new_sofa_filename,\
                           netcdf4_version)

        if(data_field + 'NFIR' in sofa.keys()):
            print(data_field + 'NFIR', 'present, writing it to sofa...')

            ir_length = sofa[data_field + 'NFIR'].shape[-1]
            NFlist = np.array(np.squeeze(sofa[data_field + 'NFlist'][...]), dtype = np.int32)

            if (NFlist.ndim == 0):
                NFlist = np.array([NFlist])

            for i in range(NFlist.shape[-1]):
                nfir_l = sofa[data_field + 'NFIR'][...][i,:,0,:]
                nfir_r = sofa[data_field + 'NFIR'][...][i,:,1,:]
                filename = os.path.split(input_file)[-1].split('.')[0]
                new_sofa_filename = os.path.join(save_folder_path, filename + '_NF' + str(NFlist[i]) + '.sofa')
                print('Now saving:', new_sofa_filename)

                sofa_write(np.expand_dims(np.expand_dims(nfir_l, axis = 1), axis = 2),
                           np.expand_dims(np.expand_dims(nfir_r, axis = 1), axis = 2),
                           delay,
                           location_list, coord_system,\
                           sampling_rate,\
                           ir_length,\
                           new_sofa_filename,\
                           netcdf4_version)

        if(data_field + 'MPCFIR' in sofa.keys()):
            print(data_field + 'MPCFIR', 'present, writing it to sofa...')

            # Read the CFlist fields
            CFlist = np.array(np.squeeze(sofa[data_field + 'CFlist'][...]), dtype = np.int32)

            if (CFlist.ndim == 0):
                CFlist = np.array([CFlist])

            ir_length = sofa[data_field + 'MPCFIR'].shape[-1]
            for i in range(CFlist.shape[-1]):
                mpcfir_l = sofa[data_field + 'MPCFIR'][...][i,:,0,:]
                mpcfir_r = sofa[data_field + 'MPCFIR'][...][i,:,1,:]
                filename = os.path.split(input_file)[-1].split('.')[0]
                new_sofa_filename = os.path.join(save_folder_path, filename + '_MPCFIR' + str(CFlist[i]) + '.sofa')
                print('Now saving:', new_sofa_filename)

                sofa_write(np.expand_dims(np.expand_dims(mpcfir_l, axis = 1), axis = 2),
                           np.expand_dims(np.expand_dims(mpcfir_r, axis = 1), axis = 2),
                           delay,
                           location_list, coord_system,\
                           sampling_rate,\
                           ir_length,\
                           new_sofa_filename,\
                           netcdf4_version)

        if(data_field + 'MPIR' in sofa.keys()):
            print(data_field + 'MPIR', 'present, writing it to sofa...')

            ir_length = sofa[data_field + 'MPIR'].shape[-1]
            mpir_l = sofa[data_field + 'MPIR'][...][:,0,:]
            mpir_r = sofa[data_field + 'MPIR'][...][:,1,:]
            filename = os.path.split(input_file)[-1].split('.')[0]
            new_sofa_filename = os.path.join(save_folder_path, filename + '_MPIR.sofa')
            print('Now saving:', new_sofa_filename)
            sofa_write(np.expand_dims(np.expand_dims(mpir_l, axis = 1), axis = 2),
                       np.expand_dims(np.expand_dims(mpir_r, axis = 1), axis = 2),
                       delay,
                       location_list, coord_system,\
                       sampling_rate,\
                       ir_length,\
                       new_sofa_filename,\
                       netcdf4_version)

        if(data_field + 'ObjectIR' in sofa.keys()):
            print(data_field + 'ObjectIR', 'present, writing it to sofa...')

            ir_length = sofa[data_field + 'ObjectIR'].shape[-1]
            for i in range(sofa[data_field + 'ObjectIR'].shape[0]):
                object_ir_l = sofa[data_field + 'ObjectIR'][...][i,:,0,:]
                object_ir_r = sofa[data_field + 'ObjectIR'][...][i,:,1,:]
                filename = os.path.split(input_file)[-1].split('.')[0]
                new_sofa_filename = os.path.join(save_folder_path, filename + '_ObjectIR_dist' + str(i) + '.sofa')
                print('Now saving:', new_sofa_filename)

                sofa_write(np.expand_dims(np.expand_dims(object_ir_l, axis = 1), axis = 2),
                           np.expand_dims(np.expand_dims(object_ir_r, axis = 1), axis = 2),
                           delay,
                           location_list, coord_system,\
                           sampling_rate,\
                           ir_length,\
                           new_sofa_filename,\
                           netcdf4_version)

        # Write the original Data.IR
        if(data_field + 'IR' in sofa.keys()):
            print(data_field + 'IR', 'present, writing it to sofa...')

            ir_length = sofa[data_field + 'IR'].shape[-1]
            hrir_l = sofa[data_field + 'IR'][...][:,0,:]
            hrir_r = sofa[data_field + 'IR'][...][:,1,:]
            filename = os.path.split(input_file)[-1].split('.')[0]
            new_sofa_filename = os.path.join(save_folder_path, filename + '_originalIR.sofa')
            print('Now saving:', new_sofa_filename)
            sofa_write(np.expand_dims(np.expand_dims(hrir_l, axis = 1), axis = 2),
                       np.expand_dims(np.expand_dims(hrir_r, axis = 1), axis = 2),
                       delay,
                       location_list, coord_system,\
                       sampling_rate,\
                       ir_length,\
                       new_sofa_filename,\
                       netcdf4_version)

        # Save extra params to a mat file
        extra_params = {}

        # Add exec_id and config_name to extra params
        extra_params['exec_id'] = exec_id
        extra_params['config_name'] = config_name
        exta_sofa_params_exist = 1

        # IRlengths
        if(data_field + 'IRlengths' in sofa.keys()):
            print(data_field + 'IRlengths' + ' present, saving it...')
            extra_params['IRlengths'] = sofa[data_field + 'IRlengths'][...].tolist()
            exta_sofa_params_exist = 1

        # IRlengths
        if(data_field + 'StudioSpeakerAngles' in sofa.keys()):
            print(data_field + 'StudioSpeakerAngles' + ' present, saving it...')
            # extra_params['StudioSpeakerAngles'] = sofa[data_field + 'StudioSpeakerAngles'][...].tolist()
            extra_params['StudioSpeakerAnglesAz'] = sofa[data_field + 'StudioSpeakerAngles'][...][:,0].tolist()
            extra_params['StudioSpeakerAnglesEl'] = sofa[data_field + 'StudioSpeakerAngles'][...][:,1].tolist()
            exta_sofa_params_exist = 1

        # IRlengths
        if(data_field + 'StudioLFEGain' in sofa.keys()):
            print(data_field + 'StudioLFEGain' + ' present, saving it...')
            extra_params['StudioLFEGain'] = sofa[data_field + 'StudioLFEGain'][...].tolist()
            exta_sofa_params_exist = 1

        # IRlengths
        if(data_field + 'enable_5OA_upmix' in sofa.keys()):
            print(data_field + 'enable_5OA_upmix' + ' present, saving it...')
            extra_params['enable_5OA_upmix'] = sofa[data_field + 'enable_5OA_upmix'][...].tolist()
            exta_sofa_params_exist = 1

        # SHEncoderMatrix
        if(data_field + 'SHEncoderMatrix' in sofa.keys()):
            print(data_field + 'SHEncoderMatrix' + ' present, saving it...')
            extra_params['SHEncoderMatrix'] = sofa[data_field + 'SHEncoderMatrix'][...].tolist()
            exta_sofa_params_exist = 1

        # Write the extra params if available
        if(exta_sofa_params_exist):
            filename = os.path.split(input_file)[-1].split('.')[0]
            extra_params_filename_mat = os.path.join(save_folder_path, filename + '_extra_params.mat')
            extra_params_filename_json = os.path.join(save_folder_path, filename + '_extra_params.json')
            if(len(extra_params)):
                print('Saving extra sofa params mat here:', extra_params_filename_mat)
                print('Saving extra sofa params json here:', extra_params_filename_json)

                # Save mat
                sio.savemat(extra_params_filename_mat, extra_params)

                # Save json
                with open(extra_params_filename_json, 'w') as fout:
                    json_dumps_str = json.dumps(extra_params, indent=4)
                    print(json_dumps_str, file=fout)

        # PHPEQs
        # Check if any of the keys has PHPEQ
        relevant_keys = [key for key in sofa.keys() if data_field + 'PHPEQ' in key]
        if(len(relevant_keys)):
            # Extract PHPEQ
            phpeq = {}
            for phpeq_key in relevant_keys:
                headphone_name = phpeq_key.split('.')[-1]
                phpeq[headphone_name] = sofa[phpeq_key][...]

            phpeq_filename = os.path.join(save_folder_path, filename + '_phpeq_data.mat')
            print('Now saving:', phpeq_filename)
            sio.savemat(phpeq_filename, phpeq)

def get_options(args=sys.argv[1:]):
    parser = argparse.ArgumentParser(description="Tool to extract sofa file constituents. Last Updated: " + last_updated + " by Nikhil Javeri")
    parser.add_argument("-input", "--input_file", help="(String) Input file path.")
    parser.add_argument("-output", "--output_folder", help="(INT) Output folder path.")
    options = parser.parse_args(args)
    return options

def main():
    options = get_options(sys.argv[1:])
    extract_sofa_contents(options = options)

if __name__ == '__main__':
    main()
