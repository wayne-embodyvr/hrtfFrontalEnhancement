# MatlabGTRenderer — HRTF Front-Enhancement Workflow

MATLAB tooling for loading Embody-format SOFA HRTFs and applying a frontal
(front/back) magnitude enhancement derived from a population-average reference.

## Workflow

### 1. Build the front/back reference (one-time)

Run `HRTF_FBdiff_avg_hutubs.m` to set the frontal parameters and generate the
reference SOFA:

- **Output:** `HUTUBS_FBdiff_avg_minphase.sofa`

The reference is a set of min-phase filters whose magnitude spectra encode the
front/back log-magnitude ratio of the HUTUBS population average. This file is
the input to the enhancement step below and only needs to be regenerated when
the frontal parameters change.

### 2. Load an input HRTF

From this `MatlabRenderer` folder, run [loadEmbodySOFA.m](loadEmbodySOFA.m) to
load an input HRTF (set `PersSofafile` at the top of the script, e.g.
`wayne+reference.sofa`).

- **Output:** extracted IRs written to the [sofaOut/](sofaOut/) folder.

### 3. Apply the frontal modification

From [sofaOut/](sofaOut/), run
[frontEnhance_manipulation_reference.m](sofaOut/frontEnhance_manipulation_reference.m).

- Loads the reference `HUTUBS_FBdiff_avg_minphase.sofa`.
- Interpolates the diff IR onto each frontal data position and uses
  `|H_diff(f)|` as the per-bin magnitude boost (phase preserved, per-ear energy
  rescaled). With `FB_both_enhance = 1`, the back mirror gets the inverse boost.
- Processes every `*.sofa` under `sofaOut/CLEAN/` **and saves over the
  original** (same filename in place).

Key parameters are at the top of the script (`g`, `max_boost_db`,
`hi_split_hz`, `directional_enhancement`, `FB_both_enhance`, `HF_cutOff`).

### 4. Pick the result

Use the **`CF17`** HRTF from the folder, e.g.
[sofaOut/CLEAN/wayne+reference_CF17.sofa](sofaOut/CLEAN/wayne+reference_CF17.sofa).
