# This utility is to resample hrir time domain content

# Third Party Imports
import numpy as np
import math
import scipy.signal as ss

#@profile
def resample(hrir, current_samplingrate=44100, new_samplingrate=48000, ir_length = 200):
    """Resample the hrir from current sampling rate to a new sampling rate.
    Args
    ----
    hrir : ndarray
        Head Related Impulse Response that is to be resampled.
    current_samplingrate : int
        Sampling Rate that the hrir_* arrays are in.
    new_sampling_rate : int
        Sampling Rate that the hrir_* arrays should be converted and written into the sofa file.
    ir_length : int
        Length of the final Impulse Response Sequence after sampling rate conversion. If ir_length is lesser than final output length, the output will be truncated, else will be zero-padded.

    Returns
    -------
    resampled_hrir : ndarray
        Resampled version of input HRIR.

    """

    # Raise error if ir_length < 1
    if(ir_length < 1):
        raise ValueError("IR length has to be non negative.")

    new_num_points = math.ceil((hrir.shape[-1] * new_samplingrate) / current_samplingrate)
    remaining_length = ir_length - new_num_points

    resampled_hrir = np.zeros(shape = (*(hrir.shape[:-1]), ir_length))

    # Insert the data
    if(new_samplingrate != current_samplingrate):
        if (remaining_length >= 0):
            resampled_hrir[...,0:new_num_points] = ss.resample_poly(hrir, up=new_samplingrate, down=current_samplingrate, axis=-1)
        else:
            resampled_hrir = ss.resample_poly(hrir, up=new_samplingrate, down=current_samplingrate, axis=-1)[..., 0:ir_length]

    else:
        raise ValueError('Why the f**k are you using this function if you dont want to resample!')

    return resampled_hrir

"""
# Test code for the file
hrir = np.random.rand(25,50,1,200)
import time
start_time = time.time()
hrir_resampled_iterative = resample(hrir, current_samplingrate=44100, new_samplingrate=48000, ir_length = 750)
print("Elapsed time is: ", time.time()-start_time)

hrir = np.random.rand(1250,2,1,200)
start_time = time.time()
hrir_resampled_vectorized = resample(hrir, current_samplingrate=44100, new_samplingrate=48000, ir_length = 750)
print("Elapsed time is: ", time.time()-start_time)
"""
