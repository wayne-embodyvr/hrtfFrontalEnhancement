/*
  ==============================================================================

   Copyright (c) 2024 Embody - All Rights Reserved

   Unauthorized copying of this file via any medium is strictly prohibited
   Proprietary and confidential

  ==============================================================================
*/

#include "TdrLimiter.h"
#include "../../../External/EmbodyCoreUtilities/Embody_Logger.h"
#include "../../../External/EmbodyCoreUtilities/Embody_Allocator.h"
#include "../../../External/resonance-audio/resonance_audio/base/audio_buffer.h"
#include <algorithm>
#include <cstring>
#include <cmath>

namespace embody {

TdrLimiter::TdrLimiter(int sampleRate, size_t frameCount)
: mInputBuffer(EMBODY_NEW(vraudio::AudioBuffer, kStereoChannelCount, frameCount))
, mOutputBuffer(EMBODY_NEW(vraudio::AudioBuffer, kStereoChannelCount, frameCount))
, mSampleRate(sampleRate) {}

TdrLimiter::~TdrLimiter() {
    EMBODY_DELETE(vraudio::AudioBuffer, mInputBuffer);
    EMBODY_DELETE(vraudio::AudioBuffer, mOutputBuffer);
}

bool TdrLimiter::Init() {    
    if (mLimiter != nullptr) {
        // EM_LOG("TdrLimiter::Init() - Already initialized");
        return false;
    }

    CustomMemoryInterface tdrMemInterface;
    tdrMemInterface.Malloc = Get_Embody_MemoryInterface().Malloc;
    tdrMemInterface.Calloc = Get_Embody_MemoryInterface().Calloc;
    tdrMemInterface.Realloc = Get_Embody_MemoryInterface().Realloc;
    tdrMemInterface.Free = Get_Embody_MemoryInterface().Free;
    const int result = TDR_SetMemoryInterface(&tdrMemInterface);
    if (result == 0) {
        // EM_LOG("TdrLimiter::Init() - " 
        //        "TDR Library memory interface successfully set with Embody allocator");
    } else {
        // EM_LOG("TdrLimiter::Init() - " 
        //        "Failed to set TDR Library memory interface, error code: %d", result);
    }

    mLimiter = TDR_Limiter_Create();
    if (!mLimiter) {
        // EM_LOG("TdrLimiter::Init() - Failed to create limiter");
        return false;
    }

    TDR_Limiter_setSampleRate(mLimiter, mSampleRate);
    LimiterParams defaultParams{};
    SetLimiterParams(defaultParams);
    TDR_Limiter_reset(mLimiter);
    return true;
}

void TdrLimiter::Destroy() { 
    if (mLimiter) {
        TDR_Limiter_Destroy(mLimiter);
        mLimiter = nullptr;
    }
}

bool TdrLimiter::SetLimiterParams(const LimiterParams& params) {
    if (!mLimiter) {
        // EM_LOG("TdrLimiter::SetLimiterParams() - Limiter not initialized");
        return false;
    }

    TDR_Limiter_setParamValue(mLimiter, TLP_LIMITER_MODE, static_cast<double>(params.mode));
    TDR_Limiter_setParamValue(mLimiter, TLP_THRESHOLD_DB, params.thresholdDB);
    TDR_Limiter_setParamValue(mLimiter, TLP_KNEE_DB, params.kneeDB);
    TDR_Limiter_setParamValue(mLimiter, TLP_LOOKAHEAD_MULTIPLIER, params.lookaheadMultiplier);
    TDR_Limiter_setParamValue(mLimiter, TLP_RELEASE_MS, params.releaseMS);
    TDR_Limiter_setParamValue(mLimiter, TLP_FOCUS_DB, params.focusDB);
    TDR_Limiter_setParamValue(mLimiter, TLP_IS_BRICKWALL, params.isBrickwall);
    TDR_Limiter_setParamValue(mLimiter, TLP_IS_MS_MODE, params.isMSMode);
    TDR_Limiter_setParamValue(mLimiter, TLP_WIDTH_THRESHOLD_DB, params.widthThresholdDB);
    TDR_Limiter_setParamValue(mLimiter, TLP_DRY_MIX_K, params.dryMixK);
    TDR_Limiter_setParamValue(mLimiter, TLP_OVERSAMPLING, params.oversampling);

    return true;
}

} // namespace embody
