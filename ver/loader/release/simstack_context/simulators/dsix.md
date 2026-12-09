---
title: DSix
layer: on-demand
triggers:
  - class: [DSixSwitch, DSixOutput, DSixAnalog]
  - keyword: [dsix, d-six]
weight: medium
tokens_est: 300
---

# DSix

> **Stub — needs to be filled in.** SimStack supports DSix but the variable naming convention and example patterns are not yet captured in this reference.
>
> **Verified class names** (`PSXCommon/config.h`): `DSixSwitch`, `DSixOutput`, `DSixAnalog` — `#define` aliases of `PSXSwitch` / `PSXOutput` / `PSXAnalog`. DSix light output type: `DSIXLIGHT` (= 24, same handling as `FSLIGHT`: binary 0 / 4095).
>
> **To fill this in:** follow the template in `simulators/psx.md`. Replace class names, document DSix's variable convention, and provide a minimal complete sketch.

## What Claude should do in the meantime

If a user asks about DSix support:

1. Confirm which DSix version/build they're using.
2. Recommend the SimStack DSix library headers as the authoritative source — use the TokenMaker Generator app to enumerate available variables.
3. Sketch structure (Definitions / setup / loop) matches PSX / FSUIPC / ProSim — only class names and variable naming differ.
4. Do **not** guess at variable names. If you're unsure, say so and point the user at their Data Dictionary.

Additional simulators also known to be supported but not yet documented here: **Simvionics**, **LevelD 767**. Same advice applies.
