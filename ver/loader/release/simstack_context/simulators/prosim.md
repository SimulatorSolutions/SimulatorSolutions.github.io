---
title: ProSim 737 / A320
layer: on-demand
triggers:
  - class: [PSSwitch, PSOutput, PSLIGHT]
  - keyword: [prosim, 737, a320, pro sim]
  - feature: [QS_VAR_ARRAY, QI_VAR_ARRAY, QH_VAR_ARRAY]
weight: high
tokens_est: 1200
---

# ProSim 737 / A320

ProSim is a simulator platform focused on 737 and A320 airliners. SimStack targets ProSim using the `PSSwitch` / `PSOutput` class family and a **named variable** convention (not hex offsets like FSUIPC).

## Classes — preprocessor aliases for `PSXSwitch` / `PSXOutput`

Like FSUIPC, ProSim sketches use aliased class names (`PSSwitch`, `PSOutput`) for readability. They're `#define` aliases for `PSXSwitch` / `PSXOutput` — same class, same constructors, same type enums. The only things that change are the variable names and a few ProSim-specific output type enums.

| Name | Kind | Purpose |
|---|---|---|
| `PSSwitch` | class alias | Digital inputs targeting ProSim variables |
| `PSOutput` | class alias | Digital outputs reflecting ProSim variable state |
| `PSLIGHT` | output type enum (25) | ProSim-categorised light |
| `PSLIGHT_DUAL` | output type enum (98) | Dual-state ProSim light |
| `PSLIGHT_NODIM` | output type enum (99) | ProSim light that ignores the dim bus |

## Variables

ProSim state uses **named identifiers** (`uint16_t` globals whose value is the Q index). A ProSim name table exists in `PSXCommon/config.h`, but it is inside a comment block (not compiled), so names resolve through the Loader Data Dictionary (`uint16_t NAME=QCODE;`) or the sketch's own declarations. Unlike PSX (which also uses names) and FSUIPC (which uses offsets), ProSim names are long and descriptive. Examples from that table:

- `Autobrake_RTO`, `Autobrake_Off`, `Autobrake_1`, `Autobrake_2`, `Autobrake_3`, `Autobrake_Max`
- `IRS_left_DC_Fail`, `IRS_right_DC_Fail`
- `Fire_handle_pull_Engine_1_Pull`, `Fire_handle_pull_Engine_2_Pull`, `Fire_handle_pull_APU_Pull`
- `Hyd_ENG1_LP`, `Hyd_ENG2_LP`

Real customer ProSim sketches often use dictionary names instead (e.g. `I_MIP_GPWS_VISUAL_ALERT_CAPT_L`). The user's Data Dictionary is the authoritative set.

## QS/QI/QH notify variable arrays

ProSim sketches — like PSX, FSUIPC, and other sims — use the **generic** `QS_VAR_ARRAY` / `QI_VAR_ARRAY` / `QH_VAR_ARRAY` notify macros to tell the library which simulator variables they care about. These macros are **not** ProSim-specific; they're defined in `PSXCommon/config.h` and work for any simulator. You enable them with `#define NOTIFY_VARS`.

```cpp
#define NOTIFY_VARS

QS_VAR_ARRAY {&Autobrake_RTO, &Autobrake_Off, &Autobrake_1};
QI_VAR_ARRAY {&IRS_left_DC_Fail, &IRS_right_DC_Fail};
QH_VAR_ARRAY {&Hyd_ENG1_LP, &Hyd_ENG2_LP};
```

Then call `SETUP_NOTIFY();` in `setup()` so the library knows the array sizes. This is the same pattern used across all simulators — see `overview.md` for the general description.

## Input declarations

```cpp
PSSwitch Inputs[] = {
  PSSwitch(SIMPLE, &Autobrake_RTO, ON, 1),         // RTO position switch
  PSSwitch(SIMPLE, &Autobrake_Off, ON, 1),
  PSSwitch(SIMPLE, &Autobrake_1, ON, 1)
};
```

The type constants (`SIMPLE`, `BIG`, `ROTENC1`/`ROTENC2`, `PROSIMSWITCH`, etc.) are shared with PSX/FSUIPC. See `hardware/io_types.md`.

## Output declarations

```cpp
PSOutput Outputs[] = {
  PSOutput(PSLIGHT, &IRS_left_DC_Fail),            // IRS DC Fail lamp
  PSOutput(PSLIGHT, &IRS_right_DC_Fail),
  PSOutput(LAMP, &Hyd_ENG1_LP, dimRelayK6b)        // hydraulic low-pressure lamp (uses generic LAMP)
};
```

`PSLIGHT` is the ProSim-specific light category (Q value 0 = off, non-zero = on; dims to half when the `mdt` byte has bit 64 set). Generic types like `LAMP`, `BACKLIGHT`, `SIMPLE`, `GENERAL_OUT` and `BLANKOUT` (a no-op placeholder) also work and follow the same rules as other simulators (see `hardware/io_types.md`). There is no `INDICATOR` output type. For ProSim dimming of all lights at once, `config.h` provides `UPDATE_PROSIM_DIM(p)`.

## Minimal ProSim sketch

```cpp
#include <Arduino.h>
#include <config.h>

SIMSTACK_CODE(PRO);
SIMSTACK_DESCRIPTION(ProSim Demo);
SIMSTACK_IP(192,168,1,202);
SERVER_IP(192,168,1,149);
SERVER_PORT(10748);
SIMSTACK_ADDON_INPUT_BOARDS(0);
SIMSTACK_ADDON_OUTPUT_BOARDS(0);

#define SWITCHES
#define LIGHTS
#define NOTIFY_VARS

#include <SPI.h>
#include <Ethernet.h>
#include <EthernetClient.h>
#include <EEPROM.h>
#include <utility/w5100.h>
#include <PSXCommon.h>
#include <PSXPower.h>
#include <PSXMCP23S17.h>
#include <PSXSwitch.h>
#include <PSXArray.h>
#include <PSXInput.h>
#include <PSXOutput.h>
#include <Tlc5940.h>

QS_VAR_ARRAY { &Autobrake_RTO };       // macro already contains '=' - no '=' here
QI_VAR_ARRAY { &IRS_left_DC_Fail };
QH_VAR_ARRAY {};                       // all three must be declared when NOTIFY_VARS is defined

PSSwitch Inputs[] = {
  PSSwitch(SIMPLE, &Autobrake_RTO, ON, 1)
};

SET_OUTPUT_DEFAULTS();

PSOutput Outputs[] = {
  PSOutput(PSLIGHT, &IRS_left_DC_Fail)
};

void setup() {
  SETUP_INIT();
  SETUP_NOTIFY();
  SETUP_SWITCH_INPUTS();
  SETUP_DIGITAL_OUTPUTS();
  SETUP_NETWORKING();
  SETUP_WATCHDOG();
}

void loop() {
  if (dataAvailable) {
    CHECK_SYSTEM_COMMANDS { UPDATE_SYSTEM(); }
    CHECK_QS {}
    CHECK_QI {
      if (qIndex == IRS_left_DC_Fail) { UPDATE_OUTPUT(0); }
    }
    CHECK_QH {}
    CHECK_ADDON_COMMANDS();
    CLEANUP_NETWORK_DATA();
  }
  CHECK_DIGITAL_INPUTS();
  UPDATE_DIGITAL_OUTPUTS();
  CHECK_FOR_NETWORK_DATA();
  RESET_WATCHDOG();
}
```

## Notes

- Remember to declare `QS_VAR_ARRAY` / `QI_VAR_ARRAY` / `QH_VAR_ARRAY` — without them, the sketch doesn't subscribe to variable updates and nothing will appear to work.
- Variable names are long and must match exactly (case-sensitive). Don't shorten or paraphrase them.
- Sketch structure (setup / loop / Q-code handling) is identical to PSX and FSUIPC — only class names and variable names differ.
