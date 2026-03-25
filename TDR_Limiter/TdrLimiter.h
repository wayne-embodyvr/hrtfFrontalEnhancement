/*
  ==============================================================================

   Copyright (c) 2024 Embody - All Rights Reserved

   Unauthorized copying of this file via any medium is strictly prohibited
   Proprietary and confidential

  ==============================================================================
*/

#ifndef TDR_LIMITER_WRAPPER_H_
#define TDR_LIMITER_WRAPPER_H_

#include "../../../External/TDR/include/TDRLibrary.h"
#include "../../../External/EmbodyCoreUtilities/Embody_Memory.h"

#include "Impl/Constants.h"

#include "utils/planar_interleaved_conversion.h"

#include <atomic>
#include <mutex>

namespace vraudio {
class AudioBuffer;
}

namespace embody {

constexpr bool kNoDenormals{ true };
constexpr float kInputGainDB { 2 };
const float kInputGainFactor { std::pow(10.0f, kInputGainDB / 20.0f) };

class TdrLimiter {

    enum class LimiterMode {
        PEAK_LIMITING = TDR_LIMITER_MODE_1,
        SINGLE_BAND = TDR_LIMITER_MODE_2,
        MULTI_BAND = TDR_LIMITER_MODE_3
    };

    struct LimiterParams {
        LimiterMode mode { LimiterMode::SINGLE_BAND };
        double thresholdDB { -0.1 };        // 0..-100 dB
        double kneeDB { 2.0 };              // 0..24 dB
        double lookaheadMultiplier { 1.0 }; // 1..30
        double releaseMS { 50.0 };          // 0..1000 ms
        double focusDB { 0.0 };             // -12..+12 dB (MODE_3 only)
        bool isBrickwall { true };
        bool isMSMode { false };
        double widthThresholdDB { 0.0 };
        double dryMixK { 0.0 };            // 0.0 = 100% wet, 1.0 = 100% dry
        int oversampling { 1 } ;            // 1, 2 or 4
    };

public:

    TdrLimiter(int sampleRate, size_t frameCount);
    ~TdrLimiter();

    bool Init();
    void Destroy();

    template <typename T>
    bool Process(const T inputData, T outputData, size_t frameCount);

private:

    vraudio::AudioBuffer* mInputBuffer{ nullptr };
    vraudio::AudioBuffer* mOutputBuffer{ nullptr };
    TDR_Limiter* mLimiter{ nullptr };
    const int mSampleRate;

    bool SetLimiterParams(const LimiterParams& params);
};

template <typename T>
bool TdrLimiter::Process(const T inputData, T outputData, size_t frameCount) {
    FillAudioBuffer(inputData, frameCount, kStereoChannelCount, mInputBuffer);
    mOutputBuffer->Clear();
    bool success{ false };
    if (mLimiter != nullptr) {
        vraudio::ScalarMultiply(frameCount, kInputGainFactor, (*mInputBuffer)[0].begin(), (*mInputBuffer)[0].begin());
        vraudio::ScalarMultiply(frameCount, kInputGainFactor, (*mInputBuffer)[1].begin(), (*mInputBuffer)[1].begin());
        TDR_Limiter_processSamplesStereo_float(mLimiter,
                                              (*mInputBuffer)[0].begin(),
                                              (*mInputBuffer)[1].begin(),
                                              (*mOutputBuffer)[0].begin(),
                                              (*mOutputBuffer)[1].begin(),
                                              (int)frameCount, kNoDenormals);
        success = true;
    }
    FillExternalBuffer(*mOutputBuffer, outputData, frameCount, kStereoChannelCount);
    return success;
}

} // namespace embody

#endif // TDR_LIMITER_WRAPPER_H_ 