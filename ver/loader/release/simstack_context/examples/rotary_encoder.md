---
title: Rotary Encoder Example
layer: on-demand
triggers:
  - keyword: [rotary, rotary encoder, rotenc, encoder, mcp knob, turn knob, selector knob]
  - feature: [ROTENC, ROTENC1, ROTENC2, CHECK_ROTARY_ENCODER_TIMER, UPDATE_SINGLE_ROTARIES]
weight: medium
tokens_est: 700
---

# Rotary Encoder Example

## What it demonstrates

Reading a quadrature rotary encoder (e.g., the MCP altitude knob, heading bug, course selector on the overhead panel) and reporting rotation direction to the simulator.

Rotary encoders use **two signals** (A and B) with a 90° phase offset. SimStack decodes them automatically when you declare a `ROTENC1` / `ROTENC2` entry **pair on two consecutive pins on the same chip** (`#define ROTENC` is the feature flag; there is no `ROTENC` type).

## Hardware required

- SimStack Foundation or Input board
- A rotary encoder (mechanical or optical) with at least 2 signal outputs and a ground
- Recommended: two 100 nF capacitors between each signal and ground for de-bounce

## Wiring

```
Encoder pin A ─┬── (input pin N)
               │
              ┌┴┐
              │ │ 100 nF
              └┬┘
               │
              GND

Encoder pin B ─┬── (input pin N+1)     ← consecutive pin on same chip
               │
              ┌┴┐
              │ │ 100 nF
              └┬┘
               │
              GND

Encoder common ─── GND
```

## Key classes and types

- `PSXSwitch(ROTENC1, &variable)` then `PSXSwitch(ROTENC2, &variable)` — back-to-back on two consecutive pins, same variable.
- `SETUP_SWITCH_INPUTS()` — same as any other switch setup.
- `CHECK_ROTARY_ENCODER_TIMER { UPDATE_SINGLE_ROTARIES(); }` — required in loop to dispatch rotary updates (`config.h:921`/`929`: `if(sendRotencTimer())` / `updateSingleRotencs(Inputs)`).

## Code snippet

```cpp
#define SWITCHES
#define ROTENC

PSXSwitch Inputs[] = {
  // MCP Altitude knob — two ROTENC entries on adjacent pins
  PSXSwitch(ROTENC1, &McpTurnAlt),
  PSXSwitch(ROTENC2, &McpTurnAlt),

  // MCP Heading knob — another encoder on the next pair
  PSXSwitch(ROTENC1, &McpTurnHdg),
  PSXSwitch(ROTENC2, &McpTurnHdg)
};

void setup() {
  SETUP_INIT();
  SETUP_SWITCH_INPUTS();
  SETUP_NETWORKING();
  SETUP_WATCHDOG();
}

void loop() {
  if (dataAvailable) {
    CHECK_SYSTEM_COMMANDS { UPDATE_SYSTEM(); CHECK_SIT_LOAD_AND_SEND_DIGITAL(); }
    CHECK_QS {}
    CHECK_QI {}
    CHECK_QH {}
    CHECK_ADDON_COMMANDS();
    CLEANUP_NETWORK_DATA();
  }

  CHECK_DIGITAL_INPUTS();

  CHECK_ROTARY_ENCODER_TIMER {
    UPDATE_SINGLE_ROTARIES();                 // batch send encoder deltas
  }

  UPDATE_DIGITAL_OUTPUTS();
  CHECK_FOR_NETWORK_DATA();
  RESET_WATCHDOG();
}
```

## Notes

- **Always declare `ROTENC1` / `ROTENC2` entries in pairs**, `ROTENC1` for pin A and `ROTENC2` for pin B of the same encoder, with the **same variable pointer**. Declaring only one half means SimStack has no phase reference and rotation direction is undefined.
- Pins must be **consecutive and on the same I/O chip**. The Input board's chip boundaries are 16 pins apart — don't straddle two chips.
- Without the 100 nF de-bounce capacitors, mechanical encoders can produce spurious counts. Optical encoders don't need them.
- `CHECK_ROTARY_ENCODER_TIMER` batches rotary updates so fast turns don't spam the network. Don't call `UPDATE_SINGLE_ROTARIES()` outside of this block.
- For encoders that also have a built-in push-switch, declare the switch as a **separate** `PSXSwitch(BIG, ...)` entry on its own pin — it's not part of the `ROTENC1`/`ROTENC2` pair. The bundled `MIP_Main_Instrument_Panel` example also defines `ROTENC_HALFSTEP` alongside `ROTENC` (alternative decode table; `ROTENC_DFROBOT` is the other option).
