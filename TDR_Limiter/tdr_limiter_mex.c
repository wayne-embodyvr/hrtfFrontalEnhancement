/*
 * tdr_limiter_mex.c
 *
 * MATLAB MEX wrapper for TDR Limiter library.
 * Matches the Immerse plugin signal flow exactly:
 *   +2 dB input gain -> TDR Limiter (SINGLE_BAND, threshold=-0.1dB, etc.)
 *
 * Usage:
 *   output = tdr_limiter_mex(input_audio, sample_rate)
 *
 *   input_audio:  Nx2 double matrix (stereo, N samples)
 *   sample_rate:  scalar double (e.g. 48000)
 *   output:       Nx2 double matrix (limited stereo audio)
 */

#include "mex.h"
#include "TDRLibrary.h"
#include <math.h>
#include <string.h>
#include <stdlib.h>

/* Match Immerse: +2 dB input gain (from TdrLimiter.h:32-33) */
#define INPUT_GAIN_DB  2.0
#define BLOCK_SIZE     512

void mexFunction(int nlhs, mxArray *plhs[], int nrhs, const mxArray *prhs[])
{
    double *inputAudio, *outputAudio;
    double sampleRate;
    mwSize numSamples, numChannels;
    double inputGainFactor;
    unsigned int latency;
    mwSize i;

    /* Validate inputs */
    if (nrhs != 2) {
        mexErrMsgIdAndTxt("TDRLimiter:nrhs", "Two inputs required: audio (Nx2) and sample_rate.");
    }
    if (nlhs > 1) {
        mexErrMsgIdAndTxt("TDRLimiter:nlhs", "One output required.");
    }
    if (!mxIsDouble(prhs[0]) || mxIsComplex(prhs[0])) {
        mexErrMsgIdAndTxt("TDRLimiter:inputType", "Input audio must be real double.");
    }
    if (!mxIsDouble(prhs[1]) || mxGetNumberOfElements(prhs[1]) != 1) {
        mexErrMsgIdAndTxt("TDRLimiter:srType", "Sample rate must be a scalar double.");
    }

    numSamples = mxGetM(prhs[0]);
    numChannels = mxGetN(prhs[0]);

    if (numChannels != 2) {
        mexErrMsgIdAndTxt("TDRLimiter:channels", "Input audio must be Nx2 (stereo).");
    }

    inputAudio = mxGetPr(prhs[0]);
    sampleRate = mxGetScalar(prhs[1]);
    inputGainFactor = pow(10.0, INPUT_GAIN_DB / 20.0);

    /* Create TDR Limiter */
    TDR_Limiter *limiter = TDR_Limiter_Create();
    if (!limiter) {
        mexErrMsgIdAndTxt("TDRLimiter:create", "Failed to create TDR Limiter instance.");
    }

    /* Configure to match Immerse defaults (from TdrLimiter.h:43-55, TdrLimiter.cpp:59-60) */
    TDR_Limiter_setSampleRate(limiter, sampleRate);
    TDR_Limiter_setParamValue(limiter, TLP_LIMITER_MODE, (double)TDR_LIMITER_MODE_2);  /* SINGLE_BAND */
    TDR_Limiter_setParamValue(limiter, TLP_THRESHOLD_DB, -0.1);
    TDR_Limiter_setParamValue(limiter, TLP_KNEE_DB, 2.0);
    TDR_Limiter_setParamValue(limiter, TLP_LOOKAHEAD_MULTIPLIER, 1.0);
    TDR_Limiter_setParamValue(limiter, TLP_RELEASE_MS, 50.0);
    TDR_Limiter_setParamValue(limiter, TLP_FOCUS_DB, 0.0);
    TDR_Limiter_setParamValue(limiter, TLP_IS_BRICKWALL, 1.0);
    TDR_Limiter_setParamValue(limiter, TLP_IS_MS_MODE, 0.0);
    TDR_Limiter_setParamValue(limiter, TLP_WIDTH_THRESHOLD_DB, 0.0);
    TDR_Limiter_setParamValue(limiter, TLP_DRY_MIX_K, 0.0);
    TDR_Limiter_setParamValue(limiter, TLP_OVERSAMPLING, 1.0);
    TDR_Limiter_reset(limiter);

    /* Query latency for compensation */
    latency = TDR_Limiter_getLatency(limiter);

    /* Allocate working buffers for block processing */
    mwSize totalWithPadding = numSamples + latency;
    double *leftIn  = (double *)mxCalloc(BLOCK_SIZE, sizeof(double));
    double *rightIn = (double *)mxCalloc(BLOCK_SIZE, sizeof(double));
    double *leftOut  = (double *)mxCalloc(BLOCK_SIZE, sizeof(double));
    double *rightOut = (double *)mxCalloc(BLOCK_SIZE, sizeof(double));

    /* Allocate full output buffer (with extra room for latency flush) */
    double *fullLeftOut  = (double *)mxCalloc(totalWithPadding, sizeof(double));
    double *fullRightOut = (double *)mxCalloc(totalWithPadding, sizeof(double));

    /* MATLAB stores column-major: column 0 = left (indices 0..N-1), column 1 = right (indices N..2N-1) */
    double *leftChannel  = inputAudio;
    double *rightChannel = inputAudio + numSamples;

    /* Process audio in blocks */
    mwSize samplesWritten = 0;
    mwSize inputPos = 0;

    while (samplesWritten < totalWithPadding) {
        mwSize blockLen = BLOCK_SIZE;
        if (samplesWritten + blockLen > totalWithPadding) {
            blockLen = totalWithPadding - samplesWritten;
        }

        /* Fill input block: use actual audio or zeros (for flushing latency tail) */
        for (i = 0; i < blockLen; i++) {
            if (inputPos + i < numSamples) {
                leftIn[i]  = leftChannel[inputPos + i]  * inputGainFactor;
                rightIn[i] = rightChannel[inputPos + i] * inputGainFactor;
            } else {
                leftIn[i]  = 0.0;
                rightIn[i] = 0.0;
            }
        }
        /* Zero-pad remainder of block if blockLen < BLOCK_SIZE */
        for (i = blockLen; i < BLOCK_SIZE; i++) {
            leftIn[i]  = 0.0;
            rightIn[i] = 0.0;
        }

        /* Process block */
        TDR_Limiter_processSamplesStereo(limiter,
            leftIn, rightIn,
            leftOut, rightOut,
            (unsigned int)((blockLen < BLOCK_SIZE) ? BLOCK_SIZE : blockLen),
            1 /* no_denormals = true */);

        /* Copy output */
        for (i = 0; i < blockLen; i++) {
            fullLeftOut[samplesWritten + i]  = leftOut[i];
            fullRightOut[samplesWritten + i] = rightOut[i];
        }

        inputPos += blockLen;
        samplesWritten += blockLen;
    }

    /* Create output matrix Nx2 (compensate for latency by trimming first 'latency' samples) */
    plhs[0] = mxCreateDoubleMatrix(numSamples, 2, mxREAL);
    outputAudio = mxGetPr(plhs[0]);

    for (i = 0; i < numSamples; i++) {
        outputAudio[i]              = fullLeftOut[i + latency];   /* left column */
        outputAudio[i + numSamples] = fullRightOut[i + latency];  /* right column */
    }

    /* Cleanup */
    TDR_Limiter_Destroy(limiter);
    mxFree(leftIn);
    mxFree(rightIn);
    mxFree(leftOut);
    mxFree(rightOut);
    mxFree(fullLeftOut);
    mxFree(fullRightOut);
}
