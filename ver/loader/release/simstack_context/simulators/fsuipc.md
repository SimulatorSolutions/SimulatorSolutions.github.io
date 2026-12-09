---
title: FSUIPC (FSX / Prepar3D)
layer: on-demand
triggers:
  - class: [FSSwitch, FSOutput, FSAnalog]
  - keyword: [fsuipc, fsx, prepar3d, p3d, microsoft flight simulator, flight sim]
  - feature: [FS0x*]
weight: high
tokens_est: 1100
---

# FSUIPC (FSX / Prepar3D)

FSUIPC is the Peter Dowson bridge that exposes FSX / Prepar3D / MSFS2020 simulator state via named memory offsets. SimStack targets FSUIPC using the `FSSwitch` / `FSOutput` class family.

## Classes — identical to PSX

```c
// From PSXCommon/config.h
#define FSSwitch PSXSwitch
#define FSOutput PSXOutput
```

`FSSwitch` and `FSOutput` are **literal preprocessor aliases** for `PSXSwitch` and `PSXOutput` — the same classes, with the same constructor signatures and the same type enums. Using the `FS*` names is purely a readability convention so FSUIPC sketches visually signal which simulator they target.

Every constructor pattern, type enum, and macro that works with `PSXSwitch`/`PSXOutput` works identically here. The only thing that changes between PSX and FSUIPC sketches is the **variable naming** (hex offsets instead of descriptive names).

## Variables — FSUIPC offsets

FSUIPC identifies simulator state by hex offset. SimStack names each offset `FS0x<offset>` — a `uint16_t` whose value is the offset in decimal (e.g. `FS0x0024=36`, `FS0x07BC=1980`, `FS0x0BC8=3016`). The `FS0x…` table in `PSXCommon/config.h` is inside a comment block (not compiled), so the names resolve through the Loader Data Dictionary (`uint16_t NAME=QCODE;`) or the sketch's own declarations. Look up what each offset means in the FSUIPC offset documentation (e.g. `0x0BC8` parking brake, `0x07BC` autopilot master).

The user's Data Dictionary is the authoritative list of names available to the sketch.

**Important:** don't invent offset names. If the user needs an offset that's not in the library, they must either:
1. Request it be added to the SimStack FSUIPC library, or
2. Use the TCP wire protocol (see `wire_api.md`) with external software that knows how to talk FSUIPC.

## Input declarations

```cpp
FSSwitch Inputs[] = {
  FSSwitch(SINGLE, &FS0x0BC8, ON, 1),            // parking brake switch (GENERAL_IN would send nothing by itself)
  FSSwitch(BIG, &FS0x0028, BOTH, 100, 0),        // switch sending 100 / 0 (valOn/valOff are int8_t)
  FSSwitch(ROTENC1, &FS0x07BC),                  // rotary encoder pin A
  FSSwitch(ROTENC2, &FS0x07BC)                   // rotary encoder pin B
};
```

The type constants (`GENERAL_IN`, `BIG`, `ROTENC1`/`ROTENC2`, etc.) are the same as PSX. See `hardware/io_types.md`.

## Output declarations

```cpp
FSOutput Outputs[] = {
  FSOutput(LAMP, &FS0x0BC8, dimRelayK2a),         // parking brake indicator lamp
  FSOutput(GENERAL_OUT)                           // raw PWM: library never writes it; set with MANUAL_SET_OUTPUT(1, pwm)
};
```

## Minimal FSUIPC sketch

```cpp
#include <Arduino.h>
#include <config.h>

SIMSTACK_CODE(FSI);
SIMSTACK_DESCRIPTION(FSUIPC Demo);
SIMSTACK_IP(192,168,1,201);
SERVER_IP(192,168,1,149);
SERVER_PORT(10748);
SIMSTACK_ADDON_INPUT_BOARDS(0);
SIMSTACK_ADDON_OUTPUT_BOARDS(0);

#define SWITCHES
#define LIGHTS
#define LIGHTS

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

FSSwitch Inputs[] = {
  FSSwitch(SINGLE, &FS0x0BC8, ON, 1)
};

SET_OUTPUT_DEFAULTS();

FSOutput Outputs[] = {
  FSOutput(LAMP, &FS0x0BC8, dimRelayK2a)
};

void setup() {
  SETUP_INIT();
  SETUP_SWITCH_INPUTS();
  SETUP_DIGITAL_OUTPUTS();
  SETUP_NETWORKING();
  SETUP_WATCHDOG();
}

void loop() {
  // same structure as PSX — only the class and variable names differ
  if (dataAvailable) {
    CHECK_SYSTEM_COMMANDS { UPDATE_SYSTEM(); }
    CHECK_QS {}
    CHECK_QI {
      if (qIndex == FS0x0BC8) { UPDATE_OUTPUT(0); }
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

- Sketch structure (Definitions / setup / loop), feature flags, macros, and custom-code rules are **identical to PSX**. Only the class names (`FSSwitch`/`FSOutput` vs `PSXSwitch`/`PSXOutput`) and variable naming (`FS0x####` vs `HydEng1`) differ. FSUIPC-specific output types: `FSLIGHT` (binary 0 / 4095; `Outputs[n].updateOutput(n, bit)` can test a single bit of the value) and `FMGSLIGHT`.
- Offsets are sized (byte / word / dword). Check the FSUIPC offset documentation to understand what data type each offset exposes, then pick type constants that match (e.g., an on/off offset uses `BIG` or `GENERAL_IN`, an analog offset uses `PSXAnalog` or `GENERAL_OUT`).
- If the user needs an offset that isn't already in the SimStack FSUIPC library, they'll need to add it — don't fake a variable name that doesn't exist.
