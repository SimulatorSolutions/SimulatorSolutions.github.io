---
title: CHECK_*, UPDATE_*, ONLOAD_* loop macros
layer: on-demand
triggers:
  - class: [PSXDrive]
  - keyword: [loop, macro, check_qs, check_qi, check_qh, update_output, onload, outflow, drive_timer, gauge]
  - feature: [CHECK_QS, CHECK_QI, CHECK_QH, CHECK_SYSTEM_COMMANDS, CHECK_DIGITAL_INPUTS, UPDATE_DIGITAL_OUTPUTS, CHECK_DRIVE_TIMER, UPDATE_DRIVE, ONLOAD_SET_DRIVE, CHECK_LIGHT_VOLTAGES, UPDATE_LIGHTS, CHECK_DIMTEST_VOLTAGES, UPDATE_DIMTEST]
weight: medium
tokens_est: 1600
---

# Loop macros — `CHECK_*`, `UPDATE_*`, `ONLOAD_*`

These macros structure the main `loop()`. They come in three families:

- **`CHECK_*` blocks** — act like `if` statements that only execute when SimStack has relevant data.
- **`UPDATE_*` calls** — actually write to hardware or process queued state.
- **`ONLOAD_*` calls** — situation-load helpers (re-read / re-send inputs, snap drives). They are not gated by the load flag themselves; place them inside `CHECK_SYSTEM_COMMANDS`.

## Canonical `loop()` skeleton

```cpp
void loop() {
  if (dataAvailable) {                       // network data just arrived
    CHECK_SYSTEM_COMMANDS {
      UPDATE_SYSTEM();
      CHECK_SIT_LOAD_AND_SEND_DIGITAL();     // handle situation load
      // ONLOAD_SET_DRIVE(myDrive);          // optional, per PSXDrive: snap needle to target
    }
    CHECK_QS {                               // Q-code type 's' (system)
      CHECK_LIGHT_VOLTAGES { UPDATE_LIGHTS(); }
      CHECK_DIMTEST_VOLTAGES { UPDATE_DIMTEST(); }
      // else if (qIndex == MySysVar) { ... }
    }
    CHECK_QI {                               // Q-code type 'i' (integer)
      // if (qIndex == MyVar) { UPDATE_OUTPUT(0); }
    }
    CHECK_QH {                               // Q-code type 'h' (hex)
      CHECK_DIMTEST_SWITCH { UPDATE_DIMTEST_SWITCH(); }
      // else if (qIndex == MyHexVar) { UPDATE_OUTPUT(2); }
    }
    CHECK_ADDON_COMMANDS();                  // process addon= strings
    CLEANUP_NETWORK_DATA();                  // release the buffer
  }

  CHECK_DIGITAL_INPUTS();                    // poll switches/rotaries, send changes

  // ==== custom code goes here (if blockingFlag == false) ====

  // For sketches using PSXDrive gauges, a timer-gated drive update goes here:
  // CHECK_DRIVE_TIMER { UPDATE_DRIVE(myDrive); }   — see the PSXDrive section below.

  UPDATE_DIGITAL_OUTPUTS();                  // flush pending output changes
  CHECK_FOR_NETWORK_DATA();                  // pull next TCP chunk
  RESET_WATCHDOG();                          // pat the dog
}
```

## `CHECK_*` block reference

### `CHECK_SYSTEM_COMMANDS { ... }`

Fires for **non-Q** strings from the simulator (system-level messages like `load1`, `id`, simulator connect/disconnect). Inside the block:

- `UPDATE_SYSTEM()` — process built-in system commands. Always call this first.
- `CHECK_SIT_LOAD_AND_SEND_DIGITAL()` — if a situation load just completed, re-reports the current switch states to the simulator so it syncs up.
- `qChars` holds the entire received string — you can match against it for custom handling.

### `CHECK_QS { ... }`

Fires for Q-codes of type `'s'` (system state, usually voltage readings and light-bus updates). Standard contents:

- `CHECK_LIGHT_VOLTAGES { UPDATE_LIGHTS(); }` — handles dim-bus voltage → light brightness conversion.
- `CHECK_DIMTEST_VOLTAGES { UPDATE_DIMTEST(); }` — handles Master Dim/Test analog voltage.
- Custom: `else if (qIndex == MySysVar) { ... }` for any system-type variable you care about.

### `CHECK_QI { ... }`

Fires for Q-codes of type `'i'` (integer state — most variables land here). Typical contents:

```cpp
CHECK_QI {
  if      (qIndex == HydEng1)  { UPDATE_OUTPUT(0); }
  else if (qIndex == HydEng2)  { UPDATE_OUTPUT(1); }
  else if (qIndex == LtOvhd)   { UPDATE_OUTPUT(2); }
}
```

Compare `qIndex` against each variable you care about (the variable's value is its Q index — `qIndex == HydEng1`, **not** `&HydEng1`; `qIndex` is an `int`, so comparing it with a pointer does not compile), then call `UPDATE_OUTPUT(n)` where `n` is the index in the `Outputs[]` array.

### `CHECK_QH { ... }`

Fires for Q-codes of type `'h'` (hex / bitfield state, typically system control flags). Standard contents:

- `CHECK_DIMTEST_SWITCH { UPDATE_DIMTEST_SWITCH(); }` — handles Master Dim/Test switch state.
- Custom `else if (qIndex == MyHexVar) { UPDATE_OUTPUT(n); }` for bitfield variables.

### `CHECK_DIGITAL_INPUTS()`

Called unconditionally every loop iteration. Expands to `if((PIND&4)==0){processInterrupts(Inputs);}` — it checks the MCP23S17 interrupt line (D2) and, when asserted, processes the changed pin and sends the state change to the simulator. Already handles debouncing (if `DEBOUNCE`) and rotary decoding for standard types. Circuit-breaker sketches use `CHECK_CB_INPUTS()` (same check on `CBGroup`).

## `UPDATE_*` reference

| Macro | Purpose |
|---|---|
| `UPDATE_SYSTEM()` | Process built-in system commands (required in `CHECK_SYSTEM_COMMANDS`). |
| `UPDATE_LIGHTS()` | Apply the current dim-bus voltage to all light-category outputs. |
| `UPDATE_DIMTEST()` | Apply the Master Dim/Test voltage override. |
| `UPDATE_DIMTEST_SWITCH()` | Apply the Master Dim/Test switch state. |
| `UPDATE_DIGITAL_OUTPUTS()` | Flush all pending output changes to hardware. Must be called once per loop, near the end. |
| `UPDATE_OUTPUT(n)` | Update `Outputs[n]` to match the simulator's current state of the bound variable. Defined in `config.h:563` as `Outputs[n].updateOutput(n)`. |

## `PSXDrive` gauges

Analog gauges (outflow valve, CVR, brake pressure) are driven by the `PSXDrive` class. The needle animates toward its target value over time rather than jumping instantly.

**Verified against `PSXCommon/config.h`, `PSXDrive.h` and the bundled `PSXDrive/examples/PRS_Press` sketch:**
- `PSXDrive` class exists in `PSXDrive.h`. `hwtype` constants: `PWM`, `SERVO`, `STEPPER4`, `TLCSTEPPER4`, `STEPPER2`, `TLCSTEPPER2`, `RESOLVER`, `RESOLVER_RAD`. Gauge types: `OUTFLOW`, `BRAKE`, `MISC`, `TRIM`, `CVR`, `PVD`.
- `SETUP_DRIVE(n)` (`config.h:249`) expands to `n.init();` — one call per drive from `setup()`.
- Constructor signatures require `hwtype`, `gaugetype`, and one of: a raw pin + optional min/max, a qCode pointer + pin + optional min/max, or a stepper-style multi-pin form. Example: `PSXDrive OutflowL=PSXDrive(PWM,OUTFLOW,4,0,2800);`
- Loop-side macros (all exist):
  - `CHECK_DRIVE_TIMER { UPDATE_DRIVE(n); }` — `config.h:947-948`; `CHECK_DRIVE_TIMER` is `if(servoUpdateTimer())`, `UPDATE_DRIVE(n)` is `n.checkAndUpdate()`. Put it in the main loop, outside `if (dataAvailable)`.
  - `CHECK_OUTFLOWS { UPDATE_OUTFLOWS(left, right); }` — inside `CHECK_QS` (`config.h:453-455`; `CHECK_OUTFLOWS` is `else if(qIndex==OutFloCabAlt)`). Note the plural `UPDATE_OUTFLOWS`.
  - `SET_DRIVE_RATE(n)` / `SET_DRIVE_TARGET(n)` — `n.setMode(atoi(qChars))` / `n.setTarget(atoi(qChars))` (`config.h:528` / `516`). `PRS_Press` calls `SET_DRIVE_RATE` in `CHECK_QH` for `OutflowManL` / `OutflowManR`.
  - `ONLOAD_SET_DRIVE(n)` — `n.checkAndUpdate(1)` (`config.h:404`), inside `CHECK_SYSTEM_COMMANDS` after `CHECK_SIT_LOAD()`.

See `examples/outflow_gauge.md` for the skeleton pattern.

## `ONLOAD_*` reference

| Macro | Purpose | Expands to (`config.h`) |
|---|---|---|
| `ONLOAD_UPDATE_SYSTEM()` | Reset the load-complete flag only. | `loadComplete=false;` (350) |
| `ONLOAD_RESET_DIGITAL()` | Re-read all digital **inputs** into the board's cache **without** sending them (e.g. so a cold-and-dark switch position is not pushed to an airborne situation). Does not touch outputs. | `scanAllInputs(Inputs, false);` (366) |
| `ONLOAD_SEND_DIGITAL()` | Re-read all digital inputs **and** send their states. | `scanAllInputs(Inputs, true);` (374) |
| `ONLOAD_SEND_ANALOG_ARRAY()` | Send every `AnalogInput[]` value. | `sendStates(AnalogInput);` (381) |
| `ONLOAD_SEND_ANALOG(z)` | Send one analog (`z` is a pointer, e.g. `&myOvhdBrt`). | `sendOneState(z);` (390) |
| `ONLOAD_SET_DRIVE(z)` | Snap a `PSXDrive` to its target. | `z.checkAndUpdate(1);` (404) |

There is **no** `ONLOAD_SCAN_DIGITAL()`. Unlike the `CHECK_SIT_LOAD*` variants, the `ONLOAD_*` macros are **not** gated by `loadComplete` — they run every time execution reaches them, so put them where they only run when wanted (typically inside the `CHECK_SYSTEM_COMMANDS` block).

## Rules

- **`UPDATE_DIGITAL_OUTPUTS()` must be called once per loop iteration**, near the end, or outputs won't actually reach hardware.
- **`CHECK_FOR_NETWORK_DATA()` and `RESET_WATCHDOG()`** must be the final two calls in every `loop()`.
- **Custom code** goes **after `CHECK_DIGITAL_INPUTS()`** and **before `UPDATE_DIGITAL_OUTPUTS()`**, gated by `if (blockingFlag == false)` unless you're only reacting to incoming network data.
- **Drive animation must not be called every loop iteration unconditionally** — gate it with `CHECK_DRIVE_TIMER { UPDATE_DRIVE(n); }`. Don't block the main loop doing needle stepping.
