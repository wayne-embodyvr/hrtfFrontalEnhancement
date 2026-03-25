#pragma once

/*
 * "TDR Library"
 */

#ifndef TDR_LIBRARY
# define TDR_LIBRARY
#endif

#if 1
// TODO: use some include:
#include <stddef.h>     // size_t

typedef void* (*CustomMemory_Malloc)(size_t size);
typedef void* (*CustomMemory_Calloc)(size_t num, size_t size);
typedef void* (*CustomMemory_Realloc)(void* ptr, size_t new_size);
typedef void (*CustomMemory_Free)(void* ptr);

struct CustomMemoryInterface {
    CustomMemory_Malloc Malloc;
    CustomMemory_Calloc Calloc;
    CustomMemory_Realloc Realloc;
    CustomMemory_Free Free;
};
#endif

// library memory interface
TDR_LIBRARY int     TDR_SetMemoryInterface(const CustomMemoryInterface* inMemoryInterface);

// opaque pointer to specify limiter instance
struct TDR_Limiter;

/*
 * TDR_Limiter_Create -- creates an instance of the limiter
 */
TDR_LIBRARY TDR_Limiter     *TDR_Limiter_Create();

/*
 * TDR_Limiter_Destroy -- destroys the instance of the limiter
 */
TDR_LIBRARY void    TDR_Limiter_Destroy(TDR_Limiter *instance);

enum {
    TDR_LIMITER_MODE_1,     // peak limiting
    TDR_LIMITER_MODE_2,     // single-band, multi-stage detector
    TDR_LIMITER_MODE_3      // multi-band, multi-stage detector
};

/*
 * TDR_Limiter_setSampleRate -- sets the sample rate of the processing (the function must be called before the processing!)
 */
TDR_LIBRARY void    TDR_Limiter_setSampleRate(TDR_Limiter* instance, double sample_rate);

enum TDR_Limiter_Param {
    TLP_LIMITER_MODE,                   // see TDR_LIMITER_MODE_xxx
    TLP_THRESHOLD_DB,                   // 0..-100 dB
    TLP_KNEE_DB,                        // 0..24 dB
    TLP_LOOKAHEAD_MULTIPLIER,           // 1..30 (multiply internal lookahead to the value given)
    TLP_RELEASE_MS,                     // 0..1000 ms release time (ignored in MODE_1)
    TLP_FOCUS_DB,                       // mid range weighting -12..+12 dB (used only in MODE_3)
    TLP_IS_BRICKWALL,                   // brickwall mode (on/off)
    TLP_IS_MS_MODE,                     // is Mid/Side mode?
    TLP_WIDTH_THRESHOLD_DB,             // side threshold = threshold_dB + width_threshold_dB
    TLP_DRY_MIX_K,                      // 0.0 is 100% wet and 0% dry, 1.0 is 0% wet and 100% dry
    TLP_OVERSAMPLING                    // 1, 2 or 4 (each mode has its own latency)
};

/*
 * TDR_Limiter_setParamValue -- sets limiter's parameter
 */
TDR_LIBRARY void    TDR_Limiter_setParamValue(TDR_Limiter* instance,
    TDR_Limiter_Param param,            // see TLP_xxx
    double value);

/*
 * TDR_Limiter_reset -- resets the state of the processing (the function must be called before the processing!)
 */
TDR_LIBRARY void    TDR_Limiter_reset(TDR_Limiter *instance);

/*
 * TDR_Limiter_getLatency -- returns the latency of the processing in samples
 */
TDR_LIBRARY unsigned int    TDR_Limiter_getLatency(const TDR_Limiter *instance);

/* 
 * TDR_Limiter_processSamplesStereo -- processes the stereo input
 */
TDR_LIBRARY void    TDR_Limiter_processSamplesStereo(TDR_Limiter *instance,
    const double *left_in, const double *right_in,
    double *left_out, double *right_out,
    unsigned int n_samples,
    bool no_denormals);

TDR_LIBRARY void    TDR_Limiter_processSamplesStereo_float(TDR_Limiter* instance,
    const float* left_in, const float* right_in,
    float* left_out, float* right_out,
    unsigned int n_samples,
    bool no_denormals);

/*
 * TDR_Limiter_processSamplesMono -- processes the mono input
 */
TDR_LIBRARY void    TDR_Limiter_processSamplesMono(TDR_Limiter* instance,
    const double* in,
    double* out,
    unsigned int n_samples,
    bool no_denormals);

TDR_LIBRARY void    TDR_Limiter_processSamplesMono_float(TDR_Limiter* instance,
    const float* in,
    float* out,
    unsigned int n_samples,
    bool no_denormals);

// get limiter's gain reduction in dB
TDR_LIBRARY double  TDR_Limiter_getGR_dB(TDR_Limiter* instance);

// opaque pointer to specify output limiter instance
struct TDR_OutputLimiter;

/*
 * TDR_OutputLimiter_Create -- creates an instance of the output limiter
 */
TDR_LIBRARY TDR_OutputLimiter* TDR_OutputLimiter_Create();

/*
 * TDR_OutputLimiter_Destroy -- destroys the instance of the limiter
 */
TDR_LIBRARY void    TDR_OutputLimiter_Destroy(TDR_OutputLimiter* instance);

/*
 * TDR_OutputLimiter_setSampleRate -- sets the sample rate of the processing (the function must be called before the processing!)
 */
TDR_LIBRARY void    TDR_OutputLimiter_setSampleRate(TDR_OutputLimiter* instance, double sample_rate);


enum TDR_OutputLimiter_Param {
    TOLP_INPUT_GAIN_DB,
    TOLP_USE_TRUE_PEAK,
    TOLP_THRESHOLD_DB
};

/*
 * TDR_OutputLimiter_setParamValue -- sets limiter's parameter
 */
TDR_LIBRARY void    TDR_OutputLimiter_setParamValue(TDR_OutputLimiter* instance,
    TDR_OutputLimiter_Param param,            // see TOLP_xxx
    double value);

/*
 * TDR_OutputLimiter_reset -- resets the state of the processing (the function must be called before the processing!)
 */
TDR_LIBRARY void    TDR_OutputLimiter_reset(TDR_OutputLimiter* instance);

/*
 * TDR_OutputLimiter_getLatency -- returns the latency of the processing in samples
 */
TDR_LIBRARY unsigned int    TDR_OutputLimiter_getLatency(const TDR_OutputLimiter* instance);

/*
 * TDR_OutputLimiter_processSamplesStereo -- processes the stereo input
 */
TDR_LIBRARY void    TDR_OutputLimiter_processSamplesStereo(TDR_OutputLimiter* instance,
    const double* left_in, const double* right_in,
    double* left_out, double* right_out,
    unsigned int n_samples,
    bool no_denormals);

TDR_LIBRARY void    TDR_OutputLimiter_processSamplesStereo_float(TDR_OutputLimiter* instance,
    const float* left_in, const float* right_in,
    float* left_out, float* right_out,
    unsigned int n_samples,
    bool no_denormals);

/*
 * TDR_OutputLimiter_processSamplesMono -- processes the mono input
 */
TDR_LIBRARY void    TDR_OutputLimiter_processSamplesMono(TDR_OutputLimiter* instance,
    const double* in,
    double* out,
    unsigned int n_samples,
    bool no_denormals);

TDR_LIBRARY void    TDR_OutputLimiter_processSamplesMono_float(TDR_OutputLimiter* instance,
    const float* in,
    float* out,
    unsigned int n_samples,
    bool no_denormals);


// get output limiter's gain reduction in dB
double  TDR_OutputLimiter_getGR_dB(TDR_OutputLimiter* instance);
