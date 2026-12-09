---
title: SimStack Input and Output Type Enums
layer: on-demand
triggers:
  - class: [PSXSwitch, PSXOutput, FSSwitch, FSOutput, PSSwitch, PSOutput]
  - keyword: [input type, output type, general_in, general_out, blankout, firehandle, binary_in, backlight, indicator, lamp, commonwhite, pslight, firelight, firesolenoid, bmslowright, bmsupleft, mcplight, array_cp]
  - feature: [GENERAL_IN, GENERAL_OUT, BLANKOUT, PWMOUT, FIREHANDLE, BINARY_IN1, BINARY_IN2, FIRELIGHT, FIRESOLENOID, PSLIGHT, BACKLIGHT, INDICATOR, LAMP, COMMONWHITE, BMSLOWRIGHT, BMSUPLEFT, MCPLIGHT, ARRAY_CP, BIG, SIMPLE, ROTENC1, ROTENC2, CDUKEY, HEXSWITCH]
weight: medium
tokens_est: 1800
---

# SimStack Input and Output Type Enums

The first argument to every `PSXSwitch(...)` / `PSXOutput(...)` constructor is a **type constant** — not a `#define`, not a string, not an arbitrary macro. These are `const byte` values declared in `PSXSwitch.h` and `PSXOutput.h` (called "enums" below for short).

## Critical: inputs and outputs are on different hardware

Before doing anything else, internalise this: **SimStack inputs and outputs use completely separate chip families, with independent pin namespaces.**

- **Inputs** (`Inputs[]`) → driven by **MCP23S17** I/O expander chips over SPI. Each chip gives 16 digital inputs. The pin index in `Inputs[]` is an index into the MCP23S17 chip banks.
- **Outputs** (`Outputs[]`) → driven by **TLC5940** 16-channel PWM chips over SPI. Each chip gives 16 PWM outputs. The pin index in `Outputs[]` is an index into the TLC5940 output channels.

`Inputs[0]` and `Outputs[0]` are **different physical pins on different chips** driven by different SPI code paths. A sketch with switches at `Inputs[0]`–`Inputs[7]` and a backlight at `Outputs[0]` has **no pin conflict** — this is the normal, correct layout.

When reviewing sketches, never claim "Inputs[0] and Outputs[0] both use pin 0" as a problem. It isn't.

## Array sizing is automatic

Both arrays are normally declared with empty square brackets so the compiler counts elements:

```cpp
PSXSwitch Inputs[] = {
  PSXSwitch(BIG, &HydEng1, BOTH, 1, 0),
  PSXSwitch(SIMPLE, &NaiTogg4, BOTH, 1, 0)
};    // array size = 2, computed by the compiler

PSXOutput Outputs[] = {
  PSXOutput(BACKLIGHT, dimRelayK2a)
};    // array size = 1, even though TLC5940 has 16 channels
```

`SETUP_SWITCH_INPUTS()` and `SETUP_DIGITAL_OUTPUTS()` compute the array length at runtime via `sizeof(Inputs)/sizeof(Inputs[0])`. **Partial arrays are the normal case** — you only populate the slots you're actually using. Nothing forces you to fill all 16 TLC5940 channels, and doing so would waste RAM.

Never suggest a user "match array size to hardware chip count" or "add size specifier" or "you've declared `Inputs[16]` but only defined 8 elements". If the sketch writes `PSXSwitch Inputs[] = {...}`, that's auto-sized and it's correct regardless of how many entries are inside.

## Input types (`PSXSwitch`)

Defined in `PSXSwitch.h:92-122`. Numeric values shown because they surface in some doc comments; use the symbolic names in code.

| Enum | Value | Purpose |
|---|---|---|
| `BIG` | 0 | Workhorse switch type bound to a simulator variable. Takes `(type, &var, edge, value_on, value_off)`. Edge is `ON`, `OFF`, or `BOTH`. Most panel switches use this. |
| `MCP` | 1 | MCP (autopilot) panel switch with special handling. |
| `SINGLE` | 2 | Simple momentary-contact single switch. |
| `ROTARY` | 3 | Multi-position rotary switch (non-encoder). |
| `ROTARYNULL` | 4 | Rotary with a null/center-off position. |
| `ROTENC1` | 5 | Rotary encoder — pin A. Must be paired with `ROTENC2` on the next pin. |
| `ROTENC2` | 6 | Rotary encoder — pin B. Declare on the pin after the matching `ROTENC1`. |
| `ARRAY_ROTENC1` | 7 | Rotary encoder whose value feeds into a `PSXArray`. |
| `ARRAY_ROTENC2` | 8 | Second half of an array-bound rotary encoder. |
| `INTERRUPT` | 9 | Interrupt-driven input. |
| `FCOSQUIB` | 10 | Fuel cutoff squib switch (cockpit arming lever). |
| `FIREHANDLE` | 11 | Fire handle. The 4th constructor arg (`valOn`) is an `int8_t` (−128…127), so only the small values fit — the bundled `FIR_Fire` example uses `1` (pulled) and `0` (in). The library ORs the handle's current light/solenoid bits (mask `0x85E`) into the value it sends. Rotation positions (PSX values such as `129` = pulled+left, `1025` = pulled+right) do **not** fit in `int8_t`; `FIR_Fire` declares those contacts as `GENERAL_IN` and sends the combined `Qh` value manually. |
| `GENERAL_IN` | 12 | Raw digital input with no smart processing. Use with `generalInputFlag`, `MANUAL_GET_INPUT()`, `INTERRUPT_PIN()`. Caller must reset `generalInputFlag=false` after handling. |
| `STARTSWITCH` | 13 | Engine start switch. |
| `BINARY_IN1` | 14 | First half of a binary-encoded OEM selector (e.g., IRS L/C/R). `processBinary()` reads this pin and the **next** pin on the same chip. |
| `BINARY_IN2` | 15 | Second half of a binary-encoded selector. Declare as a pair on consecutive pins, same chip. |
| `CDUKEY` | 16 | CDU keypad key. |
| `ELT` | 16 | Emergency locator transmitter switch (same value as `CDUKEY`). |
| `PROSIMSWITCH` | 17 | ProSim switch variant with a second qCode. |
| `TWOCODESWITCH` | 17 | Alias of `PROSIMSWITCH`. |
| `HEXSWITCH` | 18 | Hex-encoded multi-position switch. |
| `BLANKIN` | 20 | Placeholder input — occupies a pin index without scanning anything. |

**Binary-input aliases** (all map to `BINARY_IN1` / `BINARY_IN2`): `IRS1`/`IRS2`, `CAB_ALT_AUTO1`/`CAB_ALT_AUTO2`, `WIPER1`/`WIPER2`. They're provided for readability in sketches — no functional difference.

**Circuit breakers are NOT in this enum.** CBs use a separate `PSXCB` class with its own `CBGroup` array and `SETUP_CB_INPUTS()` macro. Do not suggest `PSXSwitch(CBS, ...)` — it doesn't exist.

## Output types (`PSXOutput`)

Defined in `PSXOutput.h:89-163`.

### Light-category outputs (respond to Master Dim / Test)

| Enum | Value | Purpose / notes |
|---|---|---|
| `BACKLIGHT` | 0 | Panel backlighting. Respects dim bus. |
| `COMMONWHITE` | 1 | Common white LEDs. Respects dim bus. Non-zero min PWM lets the LED glow even when nominally off (simulates shuttered switches). |
| `SIMPLE` | 2 | Simple on/off light. |
| `BMSUPLEFT` | 3 | Upper-left bitmask output slot (legacy panel layout). |
| `BMSLOWRIGHT` | 4 | Lower-right bitmask output slot. Used for many panel indicators. |
| `MCPLIGHT` | 5 | MCP-specific light category. |
| `ARRAY_CP` | 6 | Array-bound Call Panel or similar. |
| `LAMP` | 7 | Incandescent-style panel lamp. |
| `BINOUT` | 8 | Binary on/off output: on when bit 0 of the Q value is set (full PWM while its MDT circuit is above 100 of 1000), off when clear. `STARTSOLENOID` is the same value (8). |
| `NODIM` | 9 | Light that does NOT follow the dim bus. |
| `CALL` | 10 | Call panel indicator. |

### Fire panel outputs

| Enum | Value | Purpose |
|---|---|---|
| `FIRELIGHT` | 11 | Fire handle illumination (red "ENGINE FIRE" lamp). |
| `FCOSQUIBLIGHT` | 12 | Fuel cutoff squib lamp. |
| `FIRESOLENOID` | 21 | Solenoid lock on the fire handle — energised when bit `2048` of the Q value is set (full PWM while its MDT circuit is above 100 of 1000). |
| `EVACLIGHT` | 13 | Evacuation system light. |
| `ELTLIGHT` | 14 | ELT indicator light. |

### Raw / generic outputs

| Enum | Value | Purpose |
|---|---|---|
| `OTHER` | 15 | Generic "other" category. |
| `GENERAL_OUT` | 16 | Raw PWM output (0–4095). Set with `MANUAL_SET_OUTPUT(pin, pwm)` before `UPDATE_DIGITAL_OUTPUTS()`. No smart processing. |
| `STARTLIGHT` | 17 | Engine start indicator. |
| `PWMOUT` | 18 | Raw PWM driven by the sim: the Q value (0–4095, clamped) is written directly to the channel by `UPDATE_OUTPUT(n)`. Skipped by the light / dim-test sweeps. |
| `BLANKOUT` | 20 | **Placeholder** — `updateOutput()` is a no-op (same as `GENERAL_OUT`), so nothing in the library ever writes this channel, including the Master Dim / Test sweeps. Use it for unused channels, or to reserve a channel that something else drives (a `PSXDrive` `rpin`, `MANUAL_SET_OUTPUT`). Binding a Q variable to it does nothing. |

### Simulator-specific light variants

| Enum | Value | Simulator |
|---|---|---|
| `FSLIGHT` | 24 | FSUIPC / Microsoft Flight Simulator |
| `DSIXLIGHT` | 24 | DSix (same numeric value as FSLIGHT) |
| `XPLIGHT` | 25 | X-Plane |
| `PSLIGHT` | 25 | ProSim 737/A320 (same numeric value as XPLIGHT) |
| `PSLIGHT_DUAL` | 98 | ProSim dual-state light |
| `PSLIGHT_NODIM` | 99 | ProSim light that ignores dim bus |
| `FMGSLIGHT` | 23 | FMGS light |

### ACP and CDU bitmask variants

| Enum group | Values | Purpose |
|---|---|---|
| `ACP_SEL_*` | 32–44 | Audio Control Panel selector bitmask slots |
| `ACP_MIC_*` | 64–73 | ACP microphone bitmask slots |
| `CDU_*` | 128–132 | CDU display bitmask outputs |

## `PSXOutput` constructor forms

Only **two** main constructor signatures exist (plus default and destructor):

```cpp
PSXOutput(byte type, byte mdt = 0);                     // outputs with no sim variable binding
PSXOutput(byte type, uint16_t* qCode, byte mdt = 0);    // outputs bound to a sim variable
```

The `mdt` byte identifies the Master Dim/Test circuit driving this output (e.g. `dimRelayK2a`, `dimRelayK6b`, `nonDimC614`). It's a circuit identifier from the MDT wiring diagram, **not** a pin label and **not** an output-channel number. The pin number is the element's index in the `Outputs[]` array.

```cpp
PSXOutput Outputs[] = {
  PSXOutput(BACKLIGHT,  dimRelayK2a),                  // (type, mdt)    — pin 0, no sim binding
  PSXOutput(BLANKOUT),                                  // (type)         — pin 1, no sim binding, no dim
  PSXOutput(LAMP,       &HydEng1, dimRelayK6b),        // (type, qCode, mdt) — pin 2, bound to HydEng1
  PSXOutput(GENERAL_OUT)                                // (type)         — pin 3, raw PWM
};
```

There is **no three-argument `(type, variable, pinLabel)` constructor**. Every `dimRelayK*` / `nonDimC*` / etc. identifier seen in real sketches is the MDT byte.

## `PSXSwitch` constructor forms

Eight constructor overloads, listed in `PSXSwitch.h:146-204`:

```cpp
PSXSwitch();                                                        // default
PSXSwitch(byte type, uint16_t* qCode = &BlankVar);                 // simple switch bound to a variable
PSXSwitch(byte type, PSXArray* array, byte index);                 // array-bound (no individual qCode)
PSXSwitch(byte type, uint16_t* qCode, byte edge, int8_t valOn);    // 4-arg variant
PSXSwitch(byte type, uint16_t* qCode, byte edge, int8_t valOn, int8_t valOff);  // 5-arg BIG/SIMPLE
PSXSwitch(uint16_t* qCode1, uint16_t* qCode2);                     // PROSIMSWITCH 2-code variant
PSXSwitch(byte type, PSXArray* array, byte index,
          uint16_t* qCode, byte edge, int8_t valOn);
PSXSwitch(byte type, PSXArray* array, byte index,
          uint16_t* qCode, byte edge, int8_t valOn, int8_t valOff);
```

The 5-arg form (`type, &var, edge, valOn, valOff`) is the most common — used for any `BIG` or `SIMPLE` switch bound to a sim variable.

## Picking the right type — quick decision tree

1. **Driving an analog gauge or needle?** → `PSXDrive` for needle animation, with a `BLANKOUT` placeholder on its channel in `Outputs[]` so the light sweeps don't overwrite it; or `PWMOUT` to write a 0–4095 Q value straight to the channel.
2. **Incandescent panel lamp?** → `LAMP` (optionally override `LAMP_SET_MAX_PWM(1000)` to protect bulbs).
3. **Panel backlighting?** → `BACKLIGHT`.
4. **Small indicator LED/lamp?** → there is no `INDICATOR` output type. Use `SIMPLE` / `BMSUPLEFT` / `BMSLOWRIGHT` / `MCPLIGHT` — these are the types scaled by the indicator range (`ind_Min` / `ind_Max`, set by `INDICATOR_SET_*_PWM`).
5. **Need raw PWM with no SimStack processing?** → `GENERAL_OUT` + `MANUAL_SET_OUTPUT(pin, pwm)`.
6. **Fire panel lamp?** → `FIRELIGHT` (pair with `FIRESOLENOID` for the lock).
7. **Simple on/off switch?** → `BIG` (if bound to a variable) or `SIMPLE` (rare).
8. **Rotary encoder?** → `ROTENC1` + `ROTENC2` pair on consecutive pins.

Wrong choices rarely cause compile errors — they just produce wrong behaviour at runtime. If the hardware "isn't responding correctly", double-check the output type first.
