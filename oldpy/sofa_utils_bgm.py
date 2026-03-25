# This utility is to write and manipulate sofa files

# Standard Library Imports
import datetime
import os
import math

# Third Party Imports
import numpy as np

# import netCDF4_1p2p2 as nc_1p2p2
# import netCDF4_1p3p1 as nc_1p3p1
# print("Loading netCDF4_1p2p2: ", nc_1p2p2.__version__, nc_1p2p2.getlibversion())
# print("Loading netCDF4_1p3p1: ", nc_1p3p1.__version__, nc_1p3p1.getlibversion())
import netCDF4 as nc
from resample_hrir import resample

def intaur2sph(location):

    """Convert the location list from one co-ordinate system to another.
    Args
    ----
    location : ndarray
        Spatial Location for the corresponding indices in the hrir_* arrays in the Inter Aural format.

    Returns
    -------
    converted_location : ndarray
        Converted version of location in the desired convert_to_coord_system.

    """
    az = location[0]
    el = location[1]
    r = location[2]

    phi_rads_in = math.cos(math.radians(az))*math.sin(math.radians(el))
    if(phi_rads_in > 1):
        phi_rads_in = 1
    elif(phi_rads_in < -1):
        phi_rads_in = -1
    phi = math.degrees(math.asin(phi_rads_in))

    theta_rads_in = (math.cos(math.radians(az))*math.cos(math.radians(el)))/math.cos(math.radians(phi))
    if(theta_rads_in > 1):
        theta_rads_in = 1
    elif(theta_rads_in < -1):
        theta_rads_in = -1
    if(az > 0):
        theta = 360 - math.degrees(math.acos(theta_rads_in))
    else:
        theta = math.degrees(math.acos(theta_rads_in))

    if(abs(theta) < 1e-10):
        theta = 0.0
    if(abs(phi) < 1e-10):
        phi = 0.0

    converted_location = np.array([theta, phi, r])

    return converted_location

def sph2sph(location):

    return location

def convert_and_flatten_location_list(location_list, coord_system, convert_to_coord_system):

    """Convert the location list from one co-ordinate system to another.
    Args
    ----
    location_list : ndarray
        List of Spatial Locations for the corresponding indices in the hrir_* arrays. Can be in three formats.
    coord_system : str
        Type of the co-ordinate system convention used in the location list. Acceptable values are 'spherical', 'inter_aural'(CIPIC) and 'cartesian'.
    convert_to_coord_system : str
        One of the three co-ordinate systems to convert the existing one to.

    Returns
    -------
    converted_location_list : ndarray
        Converted version of location list in the desired convert_to_coord_system.
    sofa_flattened_location_list : ndarray
        One by three dimensional flattened location list according to the SOFA convention of flattening. Flattening proceeds in dimensions from outer to inner. E.g. dim1 is outer dimension and dim3 is inner dimension.

    Co-ordiante Systems should follow the specified convetions given below.
    'spherical' : [theta, phi, radius]
    'inter_aural' : [azimuth, elevation, radius]
    'cartesian' " [x, y, z]

    """
    # Convert the location_list to the new co-ordinate system
    i = 0
    converted_location_list = np.zeros(shape = (location_list.shape))
    sofa_flattened_location_list = np.zeros(shape = (np.prod(location_list.shape[:-1]), location_list.shape[-1]))
    for dim1 in range(location_list.shape[0]):
        for dim2 in range(location_list.shape[1]):
            for dim3 in range(location_list.shape[2]):

                if(coord_system == 'inter_aural'):
                    if(convert_to_coord_system == 'spherical'):
                        converted_location_list[dim1, dim2, dim3, :] = intaur2sph(location_list[dim1, dim2, dim3, :])
                        sofa_flattened_location_list[i, :] = converted_location_list[dim1, dim2, dim3, :]

                if(coord_system == 'spherical'):
                    converted_location_list[dim1, dim2, dim3, :] = location_list[dim1, dim2, dim3, :]
                    sofa_flattened_location_list[i,:] = location_list[dim1, dim2, dim3, :]
                i += 1

    return converted_location_list, sofa_flattened_location_list

#@profile
def sofa_write(hrir_l, hrir_r, delay, location_list, coord_system,\
                sampling_rate,\
                ir_length,\
                new_sofa_filename,\
                netcdf4_version):
    """Write Head Related Impulse Responses in the SOFA Convention.

    Args
    ----
    hrir_l : ndarray
        Time domain impulse response for Left Ear.
    hrir_r : ndarray
        Time domain impulse response for Right Ear.
    location_list : ndarray
        List of Spatial Locations for the corresponding indices in the hrir_* arrays. Can be in three formats.
    coord_system : str
        Type of the co-ordinate system convention used in the location list. Acceptable values are 'spherical', 'inter_aural'(CIPIC) and 'cartesian'.
    sampling_rate : int
        Sampling rate of the hrirs.
    ir_length : int
        IR length of the final hrirs.
    new_sofa_filename : str
        Name fo the sofa file to be written. Has to include complete path. The function greps the name by splitting on last '/'.
    netcdf4_version: str
        netCDF4 version to use for writing. Allowed values are 4.3.3.1 and 4.4.1.1
    """

    # Initial Exceptions
    if(coord_system not in ['spherical', 'inter_aural', 'cartesian']):
        raise ValueError("Co-ordinate System not acceptable.")

    # Create the sofa file
    # If path doesnt exist to create the sofa file then create it
    new_sofa_filepath = new_sofa_filename[:len(new_sofa_filename) - len(new_sofa_filename.split('/')[-1])]

    if not os.path.exists(new_sofa_filepath):
        os.makedirs(new_sofa_filepath)

    # if netcdf4_version == '4.4.1.1':
    #     print("Using nc_1p3p1")
    #     new_sofa = nc_1p3p1.Dataset(new_sofa_filename, "w")
    # if netcdf4_version == '4.3.3.1':
    #     print("Using nc_1p2p2")
    #     new_sofa = nc_1p2p2.Dataset(new_sofa_filename, "w")
    # if netcdf4_version == 'libmysofa_support':
    #     print("Using nc_1p2p2 with libmysofa_support")
    #     return sofa_write_libmysofa_v0p5(hrir_l, hrir_r, location_list, coord_system,\
    #             sampling_rate, ir_length, new_sofa_filename, '4.3.3.1')

    new_sofa = nc.Dataset(new_sofa_filename, "w")

    # Create the Time Stamp
    timestamp = str(datetime.datetime.utcnow()).split('.')[0]

    # Create the Attributes
    new_sofa.setncattr("Conventions", "SOFA".encode('utf8'))
    new_sofa.setncattr("Version", "1.0".encode('utf8'))
    new_sofa.setncattr("SOFAConventions", "SimpleFreeFieldHRIR".encode('utf8'))
    new_sofa.setncattr("SOFAConventionsVersion", "1.0".encode('utf8'))
    new_sofa.setncattr("APIName", "ARI SOFA API for Matlab/Octave".encode('utf8'))
    new_sofa.setncattr("APIVersion", "1.0.2".encode('utf8'))
    new_sofa.setncattr("DataType", "FIR".encode('utf8'))
    new_sofa.setncattr("RoomType", "free field".encode('utf8'))
    new_sofa.setncattr("ApplicationVersion", "".encode('utf8'))
    new_sofa.setncattr("DatabaseName", "".encode('utf8'))
    new_sofa.setncattr("DateModified", timestamp.encode('utf8'))
    new_sofa.setncattr("DateCreated", timestamp.encode('utf8'))
    new_sofa.setncattr("Origin", "EmbodyVR Inc.".encode('utf8'))
    new_sofa.setncattr("References", "www.embodyvr.co".encode('utf8'))
    new_sofa.setncattr("Organization", "EmbodyVR Inc. (All rights reserved)".encode('utf8'))
    new_sofa.setncattr("License",
                            "This HRTF is a property of EmbodyVR Inc. All rights reserved.".encode('utf8'))
    new_sofa.setncattr("History", "Generated from EmbodyVR Immerse Engine.".encode('utf8'))
    new_sofa.setncattr("Comment",
                            "For use by designated customer only. Do not distribute. Property of EmbodyVR. All rights reserved.".encode(
                                'utf8'))
    new_sofa.setncattr("AuthorContact", "info@embodyvr.co".encode('utf8'))
    new_sofa.setncattr("ApplicationName", "EmbodyVR Immerse".encode('utf8'))
    new_sofa.setncattr("ListenerShortName", "user".encode('utf8'))
    new_sofa.setncattr("Title", "EmbodyVR Personalized Spatial Audio HRIR.".encode('utf8'))

    # Find IR length based on sampling rate
    # TODO: Do this on the API call level, not inside the function here!
    """
    if sampling_rate == 96000:
        # This is simply done for 96k to get nearest power of 2 as ir_length
        resampled_length = math.ceil((hrir_l.shape[-1] * sampling_rate) / 44100)
        ir_length = int(2**(math.floor(math.log(resampled_length, 2))))
        print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
    else:
        ir_length = hrir_l.shape[-1]
        print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
    """

    # Dimension Variables
    I = 1
    C = 3
    R = 2
    E = 1
    N = ir_length
    M = np.prod(location_list.shape[:-1])# Spatial Resolution
    S = None

    # Create the Dimensions
    new_sofa.createDimension('I', I)
    new_sofa.createDimension('C', C)
    new_sofa.createDimension('R', R)
    new_sofa.createDimension('E', E)
    new_sofa.createDimension('N', N)
    new_sofa.createDimension('M', M)
    new_sofa.createDimension('S', S)

    # Create the Variables
    # Listener Position
    out_var = new_sofa.createVariable('ListenerPosition', np.float64, ('I','C'))
    out_var.setncatts({'Type': 'cartesian',
                      'Units': 'metre'})
    ListenerPosition_data = np.zeros((I,C))
    out_var[:] = ListenerPosition_data

    # Receiver Position
    out_var = new_sofa.createVariable('ReceiverPosition', np.float64, ('R','C', 'I'))
    out_var.setncatts({'Type': 'cartesian',
                      'Units': 'metre'})
    ReceiverPosition_data = np.zeros((R,C,I))
    ReceiverPosition_data[0,1,0] = 0.089999999999999997
    ReceiverPosition_data[1,1,0] = -0.089999999999999997
    out_var[:] = ReceiverPosition_data

    # Source Position
    out_var = new_sofa.createVariable('SourcePosition', np.float64, ('M','C'))
    out_var.setncatts({'Type': 'spherical',
                      'Units': 'degree, degree, metre'})
    SourcePosition_data = np.ones((M,C))# Modify this field
    _, SourcePosition_data = convert_and_flatten_location_list(location_list, coord_system, convert_to_coord_system = 'spherical')
    out_var[:] = SourcePosition_data

    # Emitter Position
    out_var = new_sofa.createVariable('EmitterPosition', np.float64, ('E','C', 'I'))
    out_var.setncatts({'Type': 'cartesian',
                      'Units': 'metre'})
    EmitterPosition_data = np.zeros((E,C,I))
    out_var[:] = EmitterPosition_data

    # Listener Up
    out_var = new_sofa.createVariable('ListenerUp', np.float64, ('I', 'C'))
    # No ncattrs
    ListenerUp_data = np.zeros((I,C))
    ListenerUp_data[0,2] = 1
    out_var[:] = ListenerUp_data

    # Listener View
    out_var = new_sofa.createVariable('ListenerView', np.float64, ('I', 'C'))
    out_var.setncatts({'Type': 'cartesian',
                      'Units': 'metre'})
    ListenerView_data = np.zeros((I,C))
    ListenerView_data[0,0] = 1
    out_var[:] = ListenerView_data

    # Data Sampling Rate
    out_var = new_sofa.createVariable('Data.SamplingRate', np.float64, ('I'))
    out_var.setncatts({'Units': 'hertz'})
    Data_SamplingRate_data = np.array([sampling_rate])
    out_var[:] = Data_SamplingRate_data

    # Data Delay
    if(len(delay) > 1):
        out_var = new_sofa.createVariable('Data.Delay', np.float64, ('M', 'R'))
    else:
        out_var = new_sofa.createVariable('Data.Delay', np.float64, ('I', 'R'))
    # No ncattrs
    # Data_Delay_data = np.zeros((I,R))
    Data_Delay_data = delay
    out_var[:] = Data_Delay_data

    # Data IR
    out_var = new_sofa.createVariable('Data.IR', np.float64, ('M', 'R', 'N'))
    # No ncattrs

    # Put the HRIR data in
    hrir_complete = np.zeros(shape=(M, R, N))

    # Resample the data, if needed
    # Do not resample this just writes the data as is

    # if sampling_rate != 44100:
    #     print("Applying sampling rate conversion in sofa_write")
    #     hrir_l = resample(hrir_l, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)
    #     hrir_r = resample(hrir_r, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)

    # Insert the data
    """
    i = 0
    for theta in range(location_list.shape[0]):
        for phi in range(location_list.shape[1]):
            for r in range(location_list.shape[2]):
                hrir_complete[i, 0, :] = hrir_l[theta, phi, r, :]
                hrir_complete[i, 1, :] = hrir_r[theta, phi, r, :]

                i += 1
    """
    hrir_complete[:, 0, :] = np.reshape(hrir_l, (hrir_l.shape[0]*hrir_l.shape[1]*hrir_l.shape[2], hrir_l.shape[3]))
    hrir_complete[:, 1, :] = np.reshape(hrir_r, (hrir_r.shape[0]*hrir_r.shape[1]*hrir_r.shape[2], hrir_r.shape[3]))

    # Insert the new data
    out_var[:] = hrir_complete

    # Close the sofa file after writing
    new_sofa.close()

def sofa_write_libmysofa_v0p5(hrir_l, hrir_r, location_list, coord_system,\
                sampling_rate,\
                ir_length,\
                new_sofa_filename,\
                netcdf4_version):

    """Write Head Related Impulse Responses in the SOFA Convention.
    This is written specifically to support reading on libmysofa v0.5.

    Args
    ----
    hrir_l : ndarray
        Time domain impulse response for Left Ear.
    hrir_r : ndarray
        Time domain impulse response for Right Ear.
    location_list : ndarray
        List of Spatial Locations for the corresponding indices in the hrir_* arrays. Can be in three formats.
    coord_system : str
        Type of the co-ordinate system convention used in the location list. Acceptable values are 'spherical', 'inter_aural'(CIPIC) and 'cartesian'.
    sampling_rate : int
        Sampling rate of the hrirs.
    ir_length : int
        IR length of the final hrirs.
    new_sofa_filename : str
        Name fo the sofa file to be written. Has to include complete path. The function greps the name by splitting on last '/'.
    netcdf4_version: str
        netCDF4 version to use for writing. Allowed values are 4.3.3.1
    """
    # Initial Exceptions
    if (coord_system not in ['spherical', 'inter_aural', 'cartesian']):
        raise ValueError("Co-ordinate System not acceptable.")

    # Create the sofa file
    # If path doesnt exist to create the sofa file then create it
    new_sofa_filepath = new_sofa_filename[:len(new_sofa_filename) - len(new_sofa_filename.split('/')[-1])]

    if not os.path.exists(new_sofa_filepath):
        os.makedirs(new_sofa_filepath)

    if netcdf4_version == '4.3.3.1':
        print("Using nc_1p2p2 with libmysofa support")
        new_sofa = nc_1p2p2.Dataset(new_sofa_filename, "w")
    else:
        raise ValueError("NetCDF4 version not supported")

    # Create the Time Stamp
    timestamp = str(datetime.datetime.utcnow()).split('.')[0]

    # Create the Attributes
    new_sofa.Conventions = "SOFA".encode('utf8')
    new_sofa.Version = "1.0".encode('utf8')
    new_sofa.SOFAConventions = "SimpleFreeFieldHRIR".encode('utf8')
    new_sofa.SOFAConventionsVersion = "1.0".encode('utf8')
    new_sofa.APIName = "ARI SOFA API for Matlab/Octave".encode('utf8')
    new_sofa.APIVersion = "1.0.2".encode('utf8')
    new_sofa.DataType = "FIR".encode('utf8')
    new_sofa.RoomType = "free field".encode('utf8')
    new_sofa.ApplicationVersion = "".encode('utf8')
    new_sofa.DatabaseName = "".encode('utf8')
    new_sofa.DateModified = timestamp.encode('utf8')
    new_sofa.DateCreated = timestamp.encode('utf8')
    new_sofa.Origin = "EmbodyVR Inc.".encode('utf8')
    new_sofa.References = "www.embodyvr.co".encode('utf8')
    new_sofa.Organization = "EmbodyVR Inc. (All rights reserved)".encode('utf8')
    new_sofa.License = "This HRTF is a property of EmbodyVR Inc. All rights reserved.".encode('utf8')
    new_sofa.History = "Generated from EmbodyVR Immerse Engine.".encode('utf8')
    new_sofa.Comment = "For use by designated customer only. Do not distribute. Property of EmbodyVR. All rights reserved.".encode('utf8')
    new_sofa.AuthorContact = "info@embodyvr.co".encode('utf8')
    new_sofa.ApplicationName = "EmbodyVR Immerse".encode('utf8')
    new_sofa.ListenerShortName = "user".encode('utf8')
    new_sofa.Title = "EmbodyVR Personalized Spatial Audio HRIR.".encode('utf8')

    # Find IR length based on sampling rate
    # TODO: Do this on the API call level, not inside the function here!
    """
    if sampling_rate == 96000:
        # This is simply done for 96k to get nearest power of 2 as ir_length
        resampled_length = math.ceil((hrir_l.shape[-1] * sampling_rate) / 44100)
        ir_length = int(2**(math.floor(math.log(resampled_length, 2))))
        print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
    else:
        ir_length = hrir_l.shape[-1]
        print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
    """

    # Dimension Variables
    I = 1
    C = 3
    R = 2
    E = 1
    N = ir_length
    M = np.prod(location_list.shape[:-1])  # Spatial Resolution
    S = None

    # Create the Dimensions
    new_sofa.createDimension('I', I)
    new_sofa.createDimension('C', C)
    new_sofa.createDimension('R', R)
    new_sofa.createDimension('E', E)
    new_sofa.createDimension('N', N)
    new_sofa.createDimension('M', M)
    new_sofa.createDimension('S', S)

    # Create the Variables
    # Listener Position
    out_var = new_sofa.createVariable('ListenerPosition', 'f8', ('I', 'C'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I, C), endian='little')
    out_var.Type = "cartesian".encode('utf8')
    out_var.Units = "metre".encode('utf8')
    ListenerPosition_data = np.zeros((I, C))
    out_var[:] = ListenerPosition_data

    # Receiver Position
    out_var = new_sofa.createVariable('ReceiverPosition', 'f8', ('R', 'C', 'I'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(R, C, I), endian='little')
    out_var.Type = "cartesian".encode('utf8')
    out_var.Units = "metre".encode('utf8')
    ReceiverPosition_data = np.zeros((R, C, I))
    ReceiverPosition_data[0, 1, 0] = -0.089999999999999997 #TOCHECK: Writing ReceiverPosition inverted to pass libmysofa check.
    ReceiverPosition_data[1, 1, 0] = 0.089999999999999997
    out_var[:] = ReceiverPosition_data

    # Source Position
    out_var = new_sofa.createVariable('SourcePosition', 'f8', ('M', 'C'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(M, C), endian='little')
    out_var.Type = "spherical".encode('utf8')
    out_var.Units = "degree, degree, metre".encode('utf8')
    SourcePosition_data = np.ones((M, C))  # Modify this field
    _, SourcePosition_data = convert_and_flatten_location_list(location_list, coord_system,
                                                               convert_to_coord_system='spherical')
    out_var[:] = SourcePosition_data

    # Emitter Position
    out_var = new_sofa.createVariable('EmitterPosition', 'f8', ('E', 'C', 'I'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(E, C, I), endian='little')
    out_var.Type = "cartesian".encode('utf8')
    out_var.Units = "metre".encode('utf8')
    EmitterPosition_data = np.zeros((E, C, I))
    out_var[:] = EmitterPosition_data

    # Listener Up
    out_var = new_sofa.createVariable('ListenerUp', 'f8', ('I', 'C'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I, C), endian='little')
    # No ncattrs
    ListenerUp_data = np.zeros((I, C))
    ListenerUp_data[0, 2] = 1
    out_var[:] = ListenerUp_data

    # Listener View
    out_var = new_sofa.createVariable('ListenerView', 'f8', ('I', 'C'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I, C), endian='little')
    out_var.Type = "cartesian".encode('utf8')
    out_var.Units = "metre".encode('utf8')
    ListenerView_data = np.zeros((I, C))
    ListenerView_data[0, 0] = 1.0
    out_var[:] = ListenerView_data

    # Data Sampling Rate
    out_var = new_sofa.createVariable('Data.SamplingRate', 'f8', ('I'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I,), endian='little')
    out_var.Units = "hertz".encode('utf8')
    Data_SamplingRate_data = np.array([sampling_rate])
    out_var[:] = Data_SamplingRate_data

    # Data Delay
    out_var = new_sofa.createVariable('Data.Delay', 'f8', ('I', 'R'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I, R), endian='little')
    # No ncattrs
    Data_Delay_data = np.zeros((I, R))
    out_var[:] = Data_Delay_data

    # Data IR
    out_var = new_sofa.createVariable('Data.IR', 'f8', ('M', 'R', 'N'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(M, R, N), endian='little')
    # No ncattrs

    # Put the HRIR data in
    hrir_complete = np.zeros(shape=(M, R, N))

    # Resample the data, if needed
    """
    if sampling_rate != 44100:
        print("Applying sampling rate conversion in sofa_write")
        if sampling_rate == 96000:
            resampled_length = math.ceil((hrir_l.shape[-1] * sampling_rate) / 44100)
            ir_length = int(2**(math.floor(math.log(resampled_length, 2))))
            print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
        else:
            ir_length = hrir_l.shape[-1]
            print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
        hrir_l = resample(hrir_l, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)
        hrir_r = resample(hrir_r, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)
    """
    # if sampling_rate != 44100:
    #     print("Applying sampling rate conversion in sofa_write")
    #     hrir_l = resample(hrir_l, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)
    #     hrir_r = resample(hrir_r, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)

    # Insert the data
    """
    i = 0
    for theta in range(location_list.shape[0]):
        for phi in range(location_list.shape[1]):
            for r in range(location_list.shape[2]):
                hrir_complete[i, 0, :] = hrir_l[theta, phi, r, :]
                hrir_complete[i, 1, :] = hrir_r[theta, phi, r, :]

                i += 1
    """
    hrir_complete[:, 0, :] = np.reshape(hrir_l, (hrir_l.shape[0]*hrir_l.shape[1]*hrir_l.shape[2], hrir_l.shape[3]))
    hrir_complete[:, 1, :] = np.reshape(hrir_r, (hrir_r.shape[0]*hrir_r.shape[1]*hrir_r.shape[2], hrir_r.shape[3]))

    # Insert the new data
    out_var[:] = hrir_complete

    # Close the sofa file after writing
    new_sofa.close()

#####################################################################################################################
# Clear Field and additional data sofa
def sofa_write_params(params):
    """Write Head Related Impulse Responses in the SOFA Convention.

    Args
    ----
    hrir_l : ndarray
        Time domain impulse response for Left Ear.
    hrir_r : ndarray
        Time domain impulse response for Right Ear.
    location_list : ndarray
        List of Spatial Locations for the corresponding indices in the hrir_* arrays. Can be in three formats.
    coord_system : str
        Type of the co-ordinate system convention used in the location list. Acceptable values are 'spherical', 'inter_aural'(CIPIC) and 'cartesian'.
    sampling_rate : int
        Sampling rate of the hrirs.
    ir_length : int
        IR length of the final hrirs.
    new_sofa_filename : str
        Name fo the sofa file to be written. Has to include complete path. The function greps the name by splitting on last '/'.
    netcdf4_version: str
        netCDF4 version to use for writing. Allowed values are 4.3.3.1 and 4.4.1.1
    """

    hrir_l = params['Data']['hrir_l']
    hrir_r = params['Data']['hrir_r']
    location_list = params['location_list']
    coord_system = params['coord_system']
    sampling_rate = params['sampling_rate']
    ir_length = params['ir_length']
    new_sofa_filename = params['new_sofa_filename']
    netcdf4_version = params['netcdf4_version']

    # Initial Exceptions
    if(coord_system not in ['spherical', 'inter_aural', 'cartesian']):
        raise ValueError("Co-ordinate System not acceptable.")

    # Create the sofa file
    # If path doesnt exist to create the sofa file then create it
    new_sofa_filepath = new_sofa_filename[:len(new_sofa_filename) - len(new_sofa_filename.split('/')[-1])]

    if not os.path.exists(new_sofa_filepath):
        os.makedirs(new_sofa_filepath)

    # if netcdf4_version == '4.4.1.1':
    #     print("Using nc_1p3p1")
    #     new_sofa = nc_1p3p1.Dataset(new_sofa_filename, "w")
    # if netcdf4_version == '4.3.3.1':
    #     print("Using nc_1p2p2")
    #     new_sofa = nc_1p2p2.Dataset(new_sofa_filename, "w")
    # if netcdf4_version == 'libmysofa_support':
    #     print("Using nc_1p2p2 with libmysofa_support")
        # params['netcdf4_version'] = '4.3.3.1'
    #     return sofa_write_libmysofa_v0p5(params)

    new_sofa = nc.Dataset(new_sofa_filename, "w")

    # Create the Time Stamp
    timestamp = str(datetime.datetime.utcnow()).split('.')[0]

    # Create the Attributes
    new_sofa.setncattr("Conventions", "SOFA".encode('utf8'))
    new_sofa.setncattr("Version", "1.0".encode('utf8'))
    new_sofa.setncattr("SOFAConventions", "SimpleFreeFieldHRIR".encode('utf8'))
    new_sofa.setncattr("SOFAConventionsVersion", "1.0".encode('utf8'))
    new_sofa.setncattr("APIName", "ARI SOFA API for Matlab/Octave".encode('utf8'))
    new_sofa.setncattr("APIVersion", "1.0.2".encode('utf8'))
    new_sofa.setncattr("DataType", "FIR".encode('utf8'))
    new_sofa.setncattr("RoomType", "free field".encode('utf8'))
    new_sofa.setncattr("ApplicationVersion", "".encode('utf8'))
    new_sofa.setncattr("DatabaseName", "".encode('utf8'))
    new_sofa.setncattr("DateModified", timestamp.encode('utf8'))
    new_sofa.setncattr("DateCreated", timestamp.encode('utf8'))
    new_sofa.setncattr("Origin", "EmbodyVR Inc.".encode('utf8'))
    new_sofa.setncattr("References", "www.embodyvr.co".encode('utf8'))
    new_sofa.setncattr("Organization", "EmbodyVR Inc. (All rights reserved)".encode('utf8'))
    new_sofa.setncattr("License",
                            "This HRTF is a property of EmbodyVR Inc. All rights reserved.".encode('utf8'))
    new_sofa.setncattr("History", "Generated from EmbodyVR Immerse Engine.".encode('utf8'))
    new_sofa.setncattr("Comment",
                            "For use by designated customer only. Do not distribute. Property of EmbodyVR. All rights reserved.".encode(
                                'utf8'))
    new_sofa.setncattr("AuthorContact", "info@embodyvr.co".encode('utf8'))
    new_sofa.setncattr("ApplicationName", "EmbodyVR Immerse".encode('utf8'))
    new_sofa.setncattr("ListenerShortName", "user".encode('utf8'))
    new_sofa.setncattr("Title", "EmbodyVR Personalized Spatial Audio HRIR.".encode('utf8'))

    # Find IR length based on sampling rate
    # TODO: Do this on the API call level, not inside the function here!
    """
    if sampling_rate == 96000:
        # This is simply done for 96k to get nearest power of 2 as ir_length
        resampled_length = math.ceil((hrir_l.shape[-1] * sampling_rate) / 44100)
        ir_length = int(2**(math.floor(math.log(resampled_length, 2))))
        print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
    else:
        ir_length = hrir_l.shape[-1]
        print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
    """

    # Dimension Variables
    I = 1
    C = 3
    R = 2
    E = 1
    N = ir_length
    M = np.prod(location_list.shape[:-1])# Spatial Resolution
    S = None

    # Create the Dimensions
    new_sofa.createDimension('I', I)
    new_sofa.createDimension('C', C)
    new_sofa.createDimension('R', R)
    new_sofa.createDimension('E', E)
    new_sofa.createDimension('N', N)
    new_sofa.createDimension('M', M)
    new_sofa.createDimension('S', S)

    # Create the Variables
    # Listener Position
    out_var = new_sofa.createVariable('ListenerPosition', np.float64, ('I','C'))
    out_var.setncatts({'Type': 'cartesian',
                      'Units': 'metre'})
    ListenerPosition_data = np.zeros((I,C))
    out_var[:] = ListenerPosition_data

    # Receiver Position
    out_var = new_sofa.createVariable('ReceiverPosition', np.float64, ('R','C', 'I'))
    out_var.setncatts({'Type': 'cartesian',
                      'Units': 'metre'})
    ReceiverPosition_data = np.zeros((R,C,I))
    ReceiverPosition_data[0,1,0] = 0.089999999999999997
    ReceiverPosition_data[1,1,0] = -0.089999999999999997
    out_var[:] = ReceiverPosition_data

    # Source Position
    out_var = new_sofa.createVariable('SourcePosition', np.float64, ('M','C'))
    out_var.setncatts({'Type': 'spherical',
                      'Units': 'degree, degree, metre'})
    SourcePosition_data = np.ones((M,C))# Modify this field
    _, SourcePosition_data = convert_and_flatten_location_list(location_list, coord_system, convert_to_coord_system = 'spherical')
    out_var[:] = SourcePosition_data

    # Emitter Position
    out_var = new_sofa.createVariable('EmitterPosition', np.float64, ('E','C', 'I'))
    out_var.setncatts({'Type': 'cartesian',
                      'Units': 'metre'})
    EmitterPosition_data = np.zeros((E,C,I))
    out_var[:] = EmitterPosition_data

    # Listener Up
    out_var = new_sofa.createVariable('ListenerUp', np.float64, ('I', 'C'))
    # No ncattrs
    ListenerUp_data = np.zeros((I,C))
    ListenerUp_data[0,2] = 1
    out_var[:] = ListenerUp_data

    # Listener View
    out_var = new_sofa.createVariable('ListenerView', np.float64, ('I', 'C'))
    out_var.setncatts({'Type': 'cartesian',
                      'Units': 'metre'})
    ListenerView_data = np.zeros((I,C))
    ListenerView_data[0,0] = 1
    out_var[:] = ListenerView_data

    # Data Sampling Rate
    out_var = new_sofa.createVariable('Data.SamplingRate', np.float64, ('I'))
    out_var.setncatts({'Units': 'hertz'})
    Data_SamplingRate_data = np.array([sampling_rate])
    out_var[:] = Data_SamplingRate_data

    # Data Delay
    # Add onsets if available
    if 'Delay' in params['Data'].keys():
        print('Onsets present, adding them in sofa')
        out_var = new_sofa.createVariable('Data.Delay', var_dtype, ('M', 'R'))
        # No ncattrs
        out_var[:] = params['Data']['Delay']
    else:
        out_var = new_sofa.createVariable('Data.Delay', var_dtype, ('I', 'R'))
        # No ncattrs
        Data_Delay_data = np.zeros((I,R))
        out_var[:] = Data_Delay_data

    # Data IR
    out_var = new_sofa.createVariable('Data.IR', np.float64, ('M', 'R', 'N'))
    # No ncattrs

    # Put the HRIR data in
    hrir_complete = np.zeros(shape=(M, R, N))

    # Resample the data, if needed
    # if sampling_rate != 44100:
    #     print("Applying sampling rate conversion in sofa_write")
    #     hrir_l = resample(hrir_l, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)
    #     hrir_r = resample(hrir_r, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)

    # Insert the data
    hrir_complete[:, 0, :] = np.reshape(hrir_l, (hrir_l.shape[0]*hrir_l.shape[1]*hrir_l.shape[2], hrir_l.shape[3]))
    hrir_complete[:, 1, :] = np.reshape(hrir_r, (hrir_r.shape[0]*hrir_r.shape[1]*hrir_r.shape[2], hrir_r.shape[3]))

    # Insert the new data
    out_var[:] = hrir_complete

    ##############################################################################################################
    # Only process this data if it is available
    # Clear Field
    if 'cfir' in params['Data'].keys():
        print('CFIR present in keys')
        cfir = params['Data']['cfir']
        clear_field_list = params['Data']['clear_field_list']
        cfir_length = params['cfir_length']

        N_CFIR = cfir_length
        M_CF = len(clear_field_list)

        new_sofa.createDimension('N_CFIR', N_CFIR)
        new_sofa.createDimension('M_CF', M_CF)

        # Data CFIR
        out_var = new_sofa.createVariable('Data.CFIR', np.float64, ('M_CF', 'M', 'R', 'N_CFIR'))
        out_var.setncatts({'M_CF': str(M_CF),
                          'N_CFIR': str(N_CFIR)})

        # Resample the data, if needed
        # if sampling_rate != 44100:
        #     print("Applying sampling rate conversion to CFIR in sofa_write")
        #     cfir = resample(cfir, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=cfir_length)

        # Insert the new data
        out_var[:] = cfir

        # Insert NF List
        out_var = new_sofa.createVariable('Data.CFlist', np.float64, ('M_CF', 'I'))
        out_var.setncatts({'M_CF': str(M_CF)})
        out_var[:] = np.reshape(clear_field_list, (-1,1))

    # Near Field
    if 'nfir' in params['Data'].keys():
        print('NFIR present in keys')
        nfir = params['Data']['nfir']
        near_field_list = params['Data']['near_field_list']

        N_NFIR = nfir.shape[-1]
        M_NF = len(near_field_list)

        new_sofa.createDimension('M_NF', M_NF)
        new_sofa.createDimension('N_NFIR', N_NFIR)

        # NF filters
        out_var = new_sofa.createVariable('Data.NFIR', np.float64, ('M_NF', 'M', 'R', 'N_NFIR'))
        out_var.setncatts({'M_NF': str(M_NF),
                          'N_NFIR': str(N_NFIR)})

        # Put the NFIR data in
        # Resample the data, if needed
        # if sampling_rate != 44100:
        #     print("Applying sampling rate conversion to NFIR in sofa_write")
        #     nfir = resample(nfir, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=N_NFIR)

        # Insert the data
        out_var[:] = nfir

        # Insert NF List
        out_var = new_sofa.createVariable('Data.NFlist', np.float64, ('M_NF', 'I'))
        out_var.setncatts({'M_NF': str(M_NF)})
        out_var[:] = np.reshape(near_field_list, (-1,1))

    # Close the sofa file after writing
    new_sofa.close()

def sofa_write_libmysofa_v0p5_params(params):

    """Write Head Related Impulse Responses in the SOFA Convention.
    This is written specifically to support reading on libmysofa v0.5.

    Args
    ----
    hrir_l : ndarray
        Time domain impulse response for Left Ear.
    hrir_r : ndarray
        Time domain impulse response for Right Ear.
    location_list : ndarray
        List of Spatial Locations for the corresponding indices in the hrir_* arrays. Can be in three formats.
    coord_system : str
        Type of the co-ordinate system convention used in the location list. Acceptable values are 'spherical', 'inter_aural'(CIPIC) and 'cartesian'.
    sampling_rate : int
        Sampling rate of the hrirs.
    ir_length : int
        IR length of the final hrirs.
    new_sofa_filename : str
        Name fo the sofa file to be written. Has to include complete path. The function greps the name by splitting on last '/'.
    netcdf4_version: str
        netCDF4 version to use for writing. Allowed values are 4.3.3.1
    """
    hrir_l = params['Data']['hrir_l']
    hrir_r = params['Data']['hrir_r']
    location_list = params['location_list']
    coord_system = params['coord_system']
    sampling_rate = params['sampling_rate']
    ir_length = params['ir_length']
    new_sofa_filename = params['new_sofa_filename']
    netcdf4_version = params['netcdf4_version']

    # Initial Exceptions
    if (coord_system not in ['spherical', 'inter_aural', 'cartesian']):
        raise ValueError("Co-ordinate System not acceptable.")

    # Create the sofa file
    # If path doesnt exist to create the sofa file then create it
    new_sofa_filepath = new_sofa_filename[:len(new_sofa_filename) - len(new_sofa_filename.split('/')[-1])]

    if not os.path.exists(new_sofa_filepath):
        os.makedirs(new_sofa_filepath)

    if netcdf4_version == '4.3.3.1':
        print("Using nc_1p2p2 with libmysofa support")
        new_sofa = nc_1p2p2.Dataset(new_sofa_filename, "w")
    else:
        raise ValueError("NetCDF4 version not supported")

    # Create the Time Stamp
    timestamp = str(datetime.datetime.utcnow()).split('.')[0]

    # Create the Attributes
    new_sofa.Conventions = "SOFA".encode('utf8')
    new_sofa.Version = "1.0".encode('utf8')
    new_sofa.SOFAConventions = "SimpleFreeFieldHRIR".encode('utf8')
    new_sofa.SOFAConventionsVersion = "1.0".encode('utf8')
    new_sofa.APIName = "ARI SOFA API for Matlab/Octave".encode('utf8')
    new_sofa.APIVersion = "1.0.2".encode('utf8')
    new_sofa.DataType = "FIR".encode('utf8')
    new_sofa.RoomType = "free field".encode('utf8')
    new_sofa.ApplicationVersion = "".encode('utf8')
    new_sofa.DatabaseName = "".encode('utf8')
    new_sofa.DateModified = timestamp.encode('utf8')
    new_sofa.DateCreated = timestamp.encode('utf8')
    new_sofa.Origin = "EmbodyVR Inc.".encode('utf8')
    new_sofa.References = "www.embodyvr.co".encode('utf8')
    new_sofa.Organization = "EmbodyVR Inc. (All rights reserved)".encode('utf8')
    new_sofa.License = "This HRTF is a property of EmbodyVR Inc. All rights reserved.".encode('utf8')
    new_sofa.History = "Generated from EmbodyVR Immerse Engine.".encode('utf8')
    new_sofa.Comment = "For use by designated customer only. Do not distribute. Property of EmbodyVR. All rights reserved.".encode('utf8')
    new_sofa.AuthorContact = "info@embodyvr.co".encode('utf8')
    new_sofa.ApplicationName = "EmbodyVR Immerse".encode('utf8')
    new_sofa.ListenerShortName = "user".encode('utf8')
    new_sofa.Title = "EmbodyVR Personalized Spatial Audio HRIR.".encode('utf8')

    # Find IR length based on sampling rate
    # TODO: Do this on the API call level, not inside the function here!
    """
    if sampling_rate == 96000:
        # This is simply done for 96k to get nearest power of 2 as ir_length
        resampled_length = math.ceil((hrir_l.shape[-1] * sampling_rate) / 44100)
        ir_length = int(2**(math.floor(math.log(resampled_length, 2))))
        print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
    else:
        ir_length = hrir_l.shape[-1]
        print("sampling rate is: ", sampling_rate,  " and ir_length is: ", ir_length)
    """

    # Dimension Variables
    I = 1
    C = 3
    R = 2
    E = 1
    N = ir_length
    M = np.prod(location_list.shape[:-1])  # Spatial Resolution
    S = None

    # Create the Dimensions
    new_sofa.createDimension('I', I)
    new_sofa.createDimension('C', C)
    new_sofa.createDimension('R', R)
    new_sofa.createDimension('E', E)
    new_sofa.createDimension('N', N)
    new_sofa.createDimension('M', M)
    new_sofa.createDimension('S', S)

    # Create the Variables
    # Listener Position
    out_var = new_sofa.createVariable('ListenerPosition', 'f8', ('I', 'C'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I, C), endian='little')
    out_var.Type = "cartesian".encode('utf8')
    out_var.Units = "metre".encode('utf8')
    ListenerPosition_data = np.zeros((I, C))
    out_var[:] = ListenerPosition_data

    # Receiver Position
    out_var = new_sofa.createVariable('ReceiverPosition', 'f8', ('R', 'C', 'I'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(R, C, I), endian='little')
    out_var.Type = "cartesian".encode('utf8')
    out_var.Units = "metre".encode('utf8')
    ReceiverPosition_data = np.zeros((R, C, I))
    ReceiverPosition_data[0, 1, 0] = -0.089999999999999997 #TOCHECK: Writing ReceiverPosition inverted to pass libmysofa check.
    ReceiverPosition_data[1, 1, 0] = 0.089999999999999997
    out_var[:] = ReceiverPosition_data

    # Source Position
    out_var = new_sofa.createVariable('SourcePosition', 'f8', ('M', 'C'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(M, C), endian='little')
    out_var.Type = "spherical".encode('utf8')
    out_var.Units = "degree, degree, metre".encode('utf8')
    SourcePosition_data = np.ones((M, C))  # Modify this field
    _, SourcePosition_data = convert_and_flatten_location_list(location_list, coord_system,
                                                               convert_to_coord_system='spherical')
    out_var[:] = SourcePosition_data

    # Emitter Position
    out_var = new_sofa.createVariable('EmitterPosition', 'f8', ('E', 'C', 'I'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(E, C, I), endian='little')
    out_var.Type = "cartesian".encode('utf8')
    out_var.Units = "metre".encode('utf8')
    EmitterPosition_data = np.zeros((E, C, I))
    out_var[:] = EmitterPosition_data

    # Listener Up
    out_var = new_sofa.createVariable('ListenerUp', 'f8', ('I', 'C'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I, C), endian='little')
    # No ncattrs
    ListenerUp_data = np.zeros((I, C))
    ListenerUp_data[0, 2] = 1
    out_var[:] = ListenerUp_data

    # Listener View
    out_var = new_sofa.createVariable('ListenerView', 'f8', ('I', 'C'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I, C), endian='little')
    out_var.Type = "cartesian".encode('utf8')
    out_var.Units = "metre".encode('utf8')
    ListenerView_data = np.zeros((I, C))
    ListenerView_data[0, 0] = 1.0
    out_var[:] = ListenerView_data

    # Data Sampling Rate
    out_var = new_sofa.createVariable('Data.SamplingRate', 'f8', ('I'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I,), endian='little')
    out_var.Units = "hertz".encode('utf8')
    Data_SamplingRate_data = np.array([sampling_rate])
    out_var[:] = Data_SamplingRate_data

    # Data Delay
    out_var = new_sofa.createVariable('Data.Delay', 'f8', ('I', 'R'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(I, R), endian='little')
    # No ncattrs
    Data_Delay_data = np.zeros((I, R))
    out_var[:] = Data_Delay_data

    # Data IR
    out_var = new_sofa.createVariable('Data.IR', 'f8', ('M', 'R', 'N'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(M, R, N), endian='little')
    # No ncattrs

    # Put the HRIR data in
    hrir_complete = np.zeros(shape=(M, R, N))

    # Resample the data, if needed
    # if sampling_rate != 44100:
    #     print("Applying sampling rate conversion in sofa_write")
    #     hrir_l = resample(hrir_l, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)
    #     hrir_r = resample(hrir_r, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=ir_length)

    # Insert the data
    hrir_complete[:, 0, :] = np.reshape(hrir_l, (hrir_l.shape[0]*hrir_l.shape[1]*hrir_l.shape[2], hrir_l.shape[3]))
    hrir_complete[:, 1, :] = np.reshape(hrir_r, (hrir_r.shape[0]*hrir_r.shape[1]*hrir_r.shape[2], hrir_r.shape[3]))

    # Insert the new data
    out_var[:] = hrir_complete

    ##############################################################################################################
    # Only process this data if it is available
    # Clear Field
    if 'cfir' in params['Data'].keys():
        print('CFIR present in keys')
        cfir = params['Data']['cfir']
        clear_field_list = params['Data']['clear_field_list']
        cfir_length = params['cfir_length']

        N_CFIR = cfir_length
        M_CF = len(clear_field_list)

        new_sofa.createDimension('N_CFIR', N_CFIR)
        new_sofa.createDimension('M_CF', M_CF)

        # Data CFIR
        out_var = new_sofa.createVariable('Data.CFIR', np.float64, ('M_CF', 'M', 'R', 'N_CFIR'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(M_CF, M, R, N_CFIR), endian='little')
        out_var.M_CF = str(M_CF).encode('utf8')
        out_var.M_CFIR = str(N_CFIR).encode('utf8')

        # Resample the data, if needed
        # if sampling_rate != 44100:
        #     print("Applying sampling rate conversion to CFIR in sofa_write")
        #     cfir = resample(cfir, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=cfir_length)

        # Insert the new data
        out_var[:] = cfir

        # Insert NF List
        out_var = new_sofa.createVariable('Data.CFlist', np.float64, ('M_CF', 'I'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(M_CF, I), endian='little')
        out_var.M_CF = str(M_CF).encode('utf8')
        out_var[:] = np.reshape(clear_field_list, (-1,1))

    # Near Field
    if 'nfir' in params['Data'].keys():
        print('NFIR present in keys')
        nfir = params['Data']['nfir']
        near_field_list = params['Data']['near_field_list']

        N_NFIR = nfir.shape[-1]
        M_NF = len(near_field_list)

        new_sofa.createDimension('M_NF', M_NF)
        new_sofa.createDimension('N_NFIR', N_NFIR)

        # NF filters
        out_var = new_sofa.createVariable('Data.NFIR', np.float64, ('M_NF', 'M', 'R', 'N_NFIR'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(M_NF, M, R, N_NFIR), endian='little')
        out_var.M_NF = str(M_NF).encode('utf8')
        out_var.M_NFIR = str(N_NFIR).encode('utf8')

        # Put the NFIR data in
        # Resample the data, if needed
        # if sampling_rate != 44100:
        #     print("Applying sampling rate conversion to NFIR in sofa_write")
        #     nfir = resample(nfir, current_samplingrate=44100, new_samplingrate=sampling_rate, ir_length=N_NFIR)

        # Insert the data
        out_var[:] = nfir

        # Insert NF List
        out_var = new_sofa.createVariable('Data.NFlist', np.float64, ('M_NF', 'I'), zlib=True, complevel=1, shuffle=True, contiguous=False, chunksizes=(M_NF, I), endian='little')
        out_var.M_NF = str(M_NF).encode('utf8')
        out_var[:] = np.reshape(near_field_list, (-1,1))

    # Close the sofa file after writing
    new_sofa.close()
