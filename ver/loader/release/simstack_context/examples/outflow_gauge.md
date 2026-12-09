---
title: Outflow Valve Gauge Example (PSXDrive)
layer: on-demand
triggers:
  - class: [PSXDrive]
  - keyword: [outflow, gauge, drive, psxdrive, cvr, brake pressure, needle, analog gauge, stepper gauge]
  - feature: [PSXDrive, SETUP_DRIVE, OUTFLOW]
weight: medium
tokens_est: 700
---

# Outflow Valve Gauge Example

## What it demonstrates

Driving an analog gauge needle (e.g. outflow valve position, CVR, brake accumulator pressure) using the `PSXDrive` class. The gauge needle animates smoothly toward the simulator's target value over time rather than jumping instantly.

## Status of this example

**Verified** against the canonical library tree (`D:\code\newbuilder\Integrated\hardware\arduino\avr\libraries\`) and its bundled `PSXDrive/examples/PRS_Press` sketch (two outflow gauges). `PSXDrive` is in `PSXDrive/PSXDrive.h`. Macros in `PSXCommon/config.h`: `SETUP_DRIVE(n)` (249, `n.init()`), `ONLOAD_SET_DRIVE(n)` (404), `CHECK_OUTFLOWS` / `UPDATE_OUTFLOWS(l,r)` (453 / 455), `SET_DRIVE_TARGET(n)` (516), `SET_DRIVE_RATE(n)` (528), `CHECK_DRIVE_TIMER` / `UPDATE_DRIVE(n)` (947 / 948).

## `PSXDrive` constructor forms

From `PSXDrive.h:140-204`:

```cpp
PSXDrive(byte hwtype, byte gaugetype, byte rpin);
PSXDrive(byte hwtype, byte gaugetype, byte rpin, int min, int max);
PSXDrive(byte hwtype, byte gaugetype, uint16_t* qCode, byte rpin);
PSXDrive(byte hwtype, byte gaugetype, uint16_t* qCode, byte rpin, int min, int max);
// Stepper variants (4-pin control):
PSXDrive(byte hwtype, byte levertype, byte rpin, byte pin2, byte pin3, byte pin4);
PSXDrive(byte hwtype, byte levertype, uint16_t* qCode, byte rpin, byte pin2, byte pin3, byte pin4, int min, int max);
PSXDrive(byte hwtype, byte levertype, uint16_t* qCode, byte rpin, byte pin2, byte pin3, byte pin4, int steps, int min, int max);
```

- `hwtype` — hardware interface type: `PWM`, `SERVO`, `STEPPER4`, `TLCSTEPPER4`, `STEPPER2`, `TLCSTEPPER2`, `RESOLVER`, `RESOLVER_RAD`
- `gaugetype` — gauge category: `OUTFLOW`, `BRAKE`, `MISC`, `TRIM`, `CVR`, `PVD` (or a lever type for the stepper forms)
- `rpin` — output channel the drive writes (for `PWM`, the TLC5940 channel = its index in `Outputs[]`)
- `qCode` — pointer to the simulator variable the drive tracks (optional; without it, you drive the gauge manually)
- `min`/`max` — mapping range for the gauge's physical travel

## Hardware required

- SimStack Foundation or Output board
- An analog gauge accepting a voltage input (typically 0–5V or 0–12V)
- A low-pass filter on the SimStack PWM output (RC network) to smooth PWM → analog DC
- 12V supply within the output board's ≤32V limit

## Skeleton code (pattern from `PRS_Press`)

```cpp
#define LIGHTS

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {
  PSXOutput(BLANKOUT),   // index 0 = pin 0: placeholder, the left PSXDrive writes this channel
  PSXOutput(BLANKOUT)    // index 1 = pin 1: placeholder, the right PSXDrive writes this channel
};

// Drives on Outputs[0] / Outputs[1] (rpin 0 / 1), PWM range 0-2800 as in PRS_Press
PSXDrive outflowLeftDrive(PWM, OUTFLOW, 0, 0, 2800);
PSXDrive outflowRightDrive(PWM, OUTFLOW, 1, 0, 2800);

void setup() {
  SETUP_INIT();
  SETUP_DIGITAL_OUTPUTS();
  SETUP_DRIVE(outflowLeftDrive);   // per-drive setup
  SETUP_DRIVE(outflowRightDrive);
  SETUP_NETWORKING();
  SETUP_WATCHDOG();
}

void loop() {
  if (dataAvailable) {
    CHECK_SYSTEM_COMMANDS {
      UPDATE_SYSTEM();
      CHECK_SIT_LOAD_AND_SEND_DIGITAL();
      ONLOAD_SET_DRIVE(outflowLeftDrive);          // snap needles to target after a situation load
      ONLOAD_SET_DRIVE(outflowRightDrive);
    }
    CHECK_QS {
      CHECK_LIGHT_VOLTAGES { UPDATE_LIGHTS(); }
      CHECK_DIMTEST_VOLTAGES { UPDATE_DIMTEST(); }
      CHECK_OUTFLOWS { UPDATE_OUTFLOWS(outflowLeftDrive, outflowRightDrive); }  // OutFloCabAlt -> both targets
    }
    CHECK_QI {}
    CHECK_QH {
      CHECK_DIMTEST_SWITCH { UPDATE_DIMTEST_SWITCH(); }
      else if (qIndex == OutflowManL) { SET_DRIVE_RATE(outflowLeftDrive); }
      else if (qIndex == OutflowManR) { SET_DRIVE_RATE(outflowRightDrive); }
    }
    CHECK_ADDON_COMMANDS();
    CLEANUP_NETWORK_DATA();
  }
  CHECK_DRIVE_TIMER {
    UPDATE_DRIVE(outflowLeftDrive);              // timer-gated needle step
    UPDATE_DRIVE(outflowRightDrive);
  }
  CHECK_DIGITAL_INPUTS();
  UPDATE_DIGITAL_OUTPUTS();
  CHECK_FOR_NETWORK_DATA();
  RESET_WATCHDOG();
}
```

## Why `BLANKOUT` for the underlying output?

`BLANKOUT`'s `updateOutput()` is a no-op, so the light and Master Dim / Test sweeps (`UPDATE_LIGHTS`, `UPDATE_DIMTEST`, `UPDATE_DIMTEST_SWITCH`) never write that channel — only the `PSXDrive` does. If you used `LAMP` or another light type on the drive's channel, those sweeps would overwrite the needle position every time the lighting changes.

## Notes

- Pick `hwtype` and `gaugetype` values from the `PSXDrive.h` constants listed above.
- If the sketch has multiple gauges, declare one `PSXDrive` instance per gauge and call `SETUP_DRIVE()` once for each.
- Situation-load handling: on a `load3` event, the sim's reported value might be wildly different from the needle's current position. `ONLOAD_SET_DRIVE(n)` (`n.checkAndUpdate(1)`) snaps the drive to its target immediately instead of animating — call it per drive inside `CHECK_SYSTEM_COMMANDS`.
- `PRS_Press` does not call `SETUP_DRIVE()` for its `PWM` outflow drives; `SETUP_DRIVE(n)` just calls `n.init()`.
