/*
      ==============================================================================

       Copyright (c) 2025 Embody - All Rights Reserved

       Unauthorized copying of this file via any medium is strictly prohibited
       Proprietary and confidential

      ==============================================================================
    */


#ifndef AUDIOCOMPONENTPROCESSOR_H
#define AUDIOCOMPONENTPROCESSOR_H

#include "Impl/AudioComponents/Hpeq/ImmerseHpeq.h"
#include "Impl/AudioComponents/TdrLimiter/TdrLimiter.h"
#include "Impl/AudioComponents/PostCompensationFilter/PostCompensationFilter.h"

#include "Impl/Types.h"

#include "Impl/Utils/FftManager.h"

#include <cassert>

namespace embody {

class AudioComponentProcessor {
public:

  enum class Component {
    PostCompensationFilter = 0,
    Hpeq,
    TdrLimiter,
    NumComponents
  };

  struct ComponentKernels {
    SharedFIRKernelChannel* postCompensationKernel;
    SharedFIRKernelChannel* hpeqKernel;
  };

  struct ProcOptions {
    bool enablePostCompensationFilter{ false };
    bool enableHpeq{ false };
    bool enableTdrLimiter{ false };
  };

  void Init(const ImmerseSTL<Component>::Vector& audioComponentList,
            const ComponentKernels& kernels, size_t numFrames, int sampleRate) {
    auto componentRequested = [audioComponentList](Component audioComponent) -> bool {
      return std::find(
        audioComponentList.begin(), audioComponentList.end(), audioComponent)
        != audioComponentList.end();
    };
    assert(audioComponentList.size() <= (size_t)Component::NumComponents);

    mFftManager = EMBODY_NEW(FftManager, numFrames);

    if (componentRequested(Component::PostCompensationFilter)) {
      mPostCompFilter = EMBODY_NEW(PostCompensationFilter, numFrames);
      if (mPostCompFilter == nullptr) {
        EM_LOG("AudioComponentProcessor::Init() - failed to init mPostCompFilter!");
        return;
      }
      if (kernels.postCompensationKernel == nullptr) {
        EM_LOG("AudioComponentProcessor::Init() - kernels.postCompensationKernel is invalid (nullptr)!");
        return;
      }
      mPostCompFilter->InitFilter(kernels.postCompensationKernel,
                                  kernels.postCompensationKernel,
                                  numFrames, mFftManager);
    }

    if (componentRequested(Component::Hpeq)) {
      mHpeqProcessor = EMBODY_NEW(ImmerseHPEQ, numFrames);
      if (mHpeqProcessor == nullptr) {
        EM_LOG("AudioComponentProcessor::Init() - failed to init mHpeqProcessor!");
        return;
      }
      if (kernels.hpeqKernel== nullptr) {
        EM_LOG("AudioComponentProcessor::Init() - kernels.hpeqKernel is invalid (nullptr)!");
        return;
      }
      mHpeqProcessor->InitFilter(numFrames, kernels.hpeqKernel, mFftManager);
    }

    if (componentRequested(Component::TdrLimiter)) {
      mTdrLimiter = EMBODY_NEW(TdrLimiter, sampleRate, numFrames);
      if (mTdrLimiter == nullptr) {
        // EM_LOG("AudioComponentProcessor::Init() - failed to init mTdrLimiter!");
        return;
      }
      if (!mTdrLimiter->Init()) {
        // EM_LOG("AudioComponentProcessor::Init() - failed to initialize TDR Limiter!");
        EMBODY_DELETE(TdrLimiter, mTdrLimiter);
        mTdrLimiter = nullptr;
        return;
      }
    }
  }

  void Destroy() {
    if (mFftManager != nullptr) {
      EMBODY_DELETE(FftManager, mFftManager);
      mFftManager = nullptr;
    }
    if (mPostCompFilter != nullptr) {
      mPostCompFilter->DestroyFilter();
      EMBODY_DELETE(PostCompensationFilter, mPostCompFilter);
      mPostCompFilter = nullptr;
    }
    if (mHpeqProcessor != nullptr) {
      mHpeqProcessor->DestroyFilter();
      EMBODY_DELETE(ImmerseHPEQ, mHpeqProcessor);
      mHpeqProcessor = nullptr;
    }
    if (mTdrLimiter != nullptr) {
      mTdrLimiter->Destroy();
      EMBODY_DELETE(TdrLimiter, mTdrLimiter);
      mTdrLimiter = nullptr;
    }
  }

  template <typename T>
  bool Process(const T inputData, T outputData, size_t frameCount, const ProcOptions& opts) {
    bool success{ true };

    if ((opts.enableHpeq && mHpeqProcessor == nullptr) 
        || (opts.enableTdrLimiter && mTdrLimiter == nullptr)
        || (opts.enablePostCompensationFilter && mPostCompFilter == nullptr)) {
      success = false;
    }
    else {
      bool didProcess{ false };
      auto getInputBuffer = [inputData, outputData](bool didProcess) -> auto* {
        return didProcess ? outputData : inputData;
      };

      // Order is fixed:
      // PostComp -> Hpeq -> Limiter
      if (opts.enablePostCompensationFilter) {
        success &= mPostCompFilter->Process(getInputBuffer(didProcess), outputData, frameCount);
        didProcess = true;
      }
      if (opts.enableHpeq) {
        success &= mHpeqProcessor->Process(getInputBuffer(didProcess), outputData, frameCount);
        didProcess = true;
      }
      if (opts.enableTdrLimiter) {
        success &= mTdrLimiter->Process(getInputBuffer(didProcess), outputData, frameCount);
        didProcess = true;
      }
    }

    return success;
  }

  bool UpdateHpeqKernel(SharedFIRKernelChannel* kernel) {
    bool success{ false };
    if (mHpeqProcessor != nullptr) {
      mHpeqProcessor->UpdateKernel(kernel);
      success = true;
    }
    else {
      EM_LOG("AudioComponentProcessor::UpdateHpeqKernel() - mHpeqProcessor is invalid (nullptr)!");
    }
    return success;
  }

private:

  FftManager* mFftManager{ nullptr };
  PostCompensationFilter* mPostCompFilter{ nullptr };
  ImmerseHPEQ* mHpeqProcessor{ nullptr };
  TdrLimiter* mTdrLimiter{ nullptr };

};

} // namespace embody

#endif // AUDIOCOMPONENTPROCESSOR_H
