---
title: Aerowinx Precision Simulator X (PSX)
layer: on-demand
triggers:
  - class: [PSXSwitch, PSXOutput, PSXAnalog, PSXDrive]
  - keyword: [psx, aerowinx, precision simulator, pSX]
  - feature: [PSXOutGeneral]
weight: high
tokens_est: 1500
---

# Aerowinx Precision Simulator X (PSX)

PSX is the default simulator for SimStack — most bundled examples, library classes, and variable names target it. If the user doesn't mention another simulator, assume PSX.

## Classes

| Class | Purpose |
|---|---|
| `PSXSwitch` | All digital inputs: switches, rotary encoders, fire handles |
| `PSXOutput` | All digital outputs: lamps, backlights, indicators, fire lights |
| `PSXAnalog` | Onboard analog inputs (potentiometers on A0–A7) |
| `PSXDrive` | PWM-driven analog gauges (outflow, CVR, brake pressure) |

## Variables

PSX variables are `uint16_t` globals whose **value is the Q index** (e.g. `HydEng1` = 188). You pass the variable's address (`&name`) to constructors and `Q*_VAR_ARRAY` lists, and compare `qIndex == name` in `CHECK_*` blocks. Common examples:

- `&HydEng1`, `&HydEng2` — hydraulic engine-driven pump states
- `&McpTurnAlt`, `&McpTurnSpd`, `&McpTurnHdg` — MCP (autopilot) dials
- `&LtOvhd`, `&LtDome` — overhead / dome light dimmers
- `&FireEng1`, `&FireEng2` — engine fire handles
- `&HydDem1` … `&HydDem4` — hydraulic demand pump selectors
- `dimRelayK2a`, `dimRelayK6b`, `nonDimC614` — **not** variables: Master Dim/Test power-circuit bytes (from `PSXPower.h`) passed as the `mdt` argument of `PSXOutput`

The PSX name table in `PSXCommon/config.h` is inside a comment block (not compiled), so names resolve through the Loader's Data Dictionary (`uint16_t NAME=QCODE;` injected before compile — see the "Active Data Dictionary" section when enabled) or the sketch's own `uint16_t` declarations. Don't invent variable names — if you aren't sure a variable exists, say so and suggest the user check their dictionary.

## Input declarations

```cpp
// Standard switch bound to a boolean variable
PSXSwitch Inputs[] = {
  PSXSwitch(BIG, &HydEng1, BOTH, 1, 0),     // switch -> HydEng1, activate on both edges
  PSXSwitch(ROTENC1, &McpTurnAlt),           // rotary encoder pin A
  PSXSwitch(ROTENC2, &McpTurnAlt),           // rotary encoder pin B (same variable)
  PSXSwitch(FIREHANDLE, &FireEng1, ON, 1)    // fire handle pulled (valOn is int8_t: 129/1025 rotation values don't fit — see examples/fire_panel.md)
};
```

The `BIG` type takes: `(type, &variable, edge, value_on, value_off)`. Edge is `ON`, `OFF`, or `BOTH`. `value_on` is what gets sent when the switch closes; `value_off` when it opens.

Rotary encoders: declare a **`ROTENC1` / `ROTENC2` pair**, back-to-back on two consecutive pins, bound to the same variable (there is no plain `ROTENC` type — `ROTENC` is the feature flag). SimStack uses the pair to decode rotation direction.

## Output declarations

```cpp
PSXOutput Outputs[] = {
  PSXOutput(BACKLIGHT, dimRelayK2a),             // panel backlight
  PSXOutput(LAMP, &HydEng1, dimRelayK6b),        // lamp reflecting HydEng1 state
  PSXOutput(SIMPLE, &HydDem1, dimRelayK2a),      // indicator (no INDICATOR type exists; SIMPLE uses the ind_Min/ind_Max range)
  PSXOutput(BLANKOUT, dimRelayK2a)               // placeholder: updateOutput() is a no-op (e.g. channel driven by a PSXDrive)
};
```

Output types and their processing rules are described in `hardware/io_types.md`.

## Analog inputs

```cpp
PSXAnalog onboardAnalog1(LIGHT, 0, &LtOvhd);     // analog pin 0 -> overhead dimmer
PSXAnalog onboardAnalog2(LIGHT, 1, &LtDome);     // analog pin 1 -> dome light

void setup() {
  // ...
  SETUP_ANALOG_INPUTS(7);
  analog_AntiJitter = 3;                         // noise filter (global byte, default 2), higher = smoother
  // ...
}

void loop() {
  // ...
  CHECK_ANALOG_INPUT(onboardAnalog1);            // check each one explicitly
  CHECK_ANALOG_INPUT(onboardAnalog2);
  // ...
}
```

## Q-code handling

PSX sends state updates as `Qi`, `Qh`, and `Qs` codes. Inside the `CHECK_QI` / `CHECK_QH` / `CHECK_QS` blocks, compare `qIndex` against the variable (not its address) and call `UPDATE_OUTPUT(n)` on the output you want to refresh:

```cpp
CHECK_QI {
  if (qIndex == HydEng1)   { UPDATE_OUTPUT(0); }   // Outputs[0] reflects HydEng1
  else if (qIndex == LtOvhd) { UPDATE_OUTPUT(2); }
}
```

## Minimal complete PSX sketch

```cpp
#include <Arduino.h>
#include <config.h>

SIMSTACK_CODE(DEM);
SIMSTACK_DESCRIPTION(PSX Demo);
SIMSTACK_IP(192,168,1,200);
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

PSXSwitch Inputs[] = {
  PSXSwitch(BIG, &HydEng1, BOTH, 1, 0)
};

SET_OUTPUT_DEFAULTS();   // required: PSXOutput.h declares the ind_/lamp_/backlight_/commonwhite_ Min/Max consts extern

PSXOutput Outputs[] = {
  PSXOutput(LAMP, &HydEng1, dimRelayK6b)
};

void setup() {
  SETUP_INIT();
  SETUP_SWITCH_INPUTS();
  SETUP_DIGITAL_OUTPUTS();
  SETUP_NETWORKING();
  SETUP_WATCHDOG();
}

void loop() {
  if (dataAvailable) {
    CHECK_SYSTEM_COMMANDS { UPDATE_SYSTEM(); CHECK_SIT_LOAD_AND_SEND_DIGITAL(); }
    CHECK_QS {}
    CHECK_QI {
      if (qIndex == HydEng1) { UPDATE_OUTPUT(0); }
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

- `BIG` is the workhorse input type — use it for almost all switches bound to simulator variables.
- When in doubt about a variable name, refer the user to their Data Dictionary CSV (the source of the `uint16_t NAME=QCODE;` declarations Loader injects).
- For analog gauges (outflow valve, CVR, brake pressure), use `PSXDrive` — see `macros/loop.md` for drive timer handling (`CHECK_DRIVE_TIMER { UPDATE_DRIVE(n); }`).
