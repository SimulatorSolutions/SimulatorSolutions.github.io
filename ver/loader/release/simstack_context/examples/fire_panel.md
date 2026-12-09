---
title: Fire Panel Example
layer: on-demand
triggers:
  - keyword: [fire, fire panel, fire handle, engine fire, firelight, firesolenoid]
  - feature: [FIREHANDLE, FIRELIGHT, FIRESOLENOID]
weight: medium
tokens_est: 900
---

# Fire Panel Example

## What it demonstrates

Driving a multi-position fire handle with:

- **Input**: the handle itself — pulled / in as `FIREHANDLE` inputs, left/right rotation as `GENERAL_IN` inputs sent manually (the rotation values don't fit `FIREHANDLE`'s `int8_t` argument). Pattern from the bundled `PSXOutput/examples/FIR_Fire` sketch.
- **Output 1**: the red "ENGINE FIRE" lamp inside the handle (`FIRELIGHT`).
- **Output 2**: a solenoid that locks the handle in its normal position until a fire is detected (`FIRESOLENOID`).

## Hardware required

- SimStack Foundation board
- One fire handle assembly with:
  - 4 internal contacts (pulled + right, pulled + left, pulled, in — as wired in `FIR_Fire`) wired to 4 inputs + ground
  - 1 red lamp or LED inside the handle
  - 1 solenoid with a suitable driver
- 12V supply for the solenoid (within the output board's ≤32V limit)

## Key classes and types

- `PSXSwitch(FIREHANDLE, &FireEng1, ON, 1)` / `(…, ON, 0)` — handle pulled / handle in. The library ORs the handle's current light and solenoid bits (mask `0x85E`) into the value it sends.
- `PSXSwitch(GENERAL_IN, &FireEng1, ON, …)` — the rotate-left / rotate-right contacts, handled in `loop()` with `generalInputFlag` / `INTERRUPT_PIN()` / `MANUAL_GET_INPUT()`.
- `PSXOutput(FIRELIGHT, &FireEng1, nonDimC358)` — the fire handle lamp.
- `PSXOutput(FIRESOLENOID, &FireEng1, nonDimC358)` — the solenoid lock (energised when bit `2048` of the value is set).

## Fire handle values

The `valOn` / `valOff` constructor arguments are `int8_t` (−128…127), so `FIREHANDLE` entries can only carry the small values (`1` = pulled, `0` = in). The rotation values that `FIR_Fire` sends are:

| Contact | Value sent when made | Value sent when released |
|---|---|---|
| Pulled + rotated RIGHT | `1025` | `513` |
| Pulled + rotated LEFT | `129` | `257` |

These exceed `int8_t`, so `FIR_Fire` declares those contacts as `GENERAL_IN` and its `manualFireHandles()` helper ORs in the cached light bits (`value | (cachedHandle & 0x85E)`) and sends `Qh<FireEng1>=<value>` itself.

## Code snippet

```cpp
#define SWITCHES
#define LIGHTS
#define LIGHTS

uint16_t cachedHandle = 0;            // last FireEng1 value from PSX (light/solenoid bits)

PSXSwitch Inputs[] = {
  // Four contacts on the fire handle, all mapping to FireEng1 (as in FIR_Fire)
  PSXSwitch(GENERAL_IN, &FireEng1, ON, 1025),  // pin 0: pulled + right - sent manually
  PSXSwitch(GENERAL_IN, &FireEng1, ON, 129),   // pin 1: pulled + left  - sent manually
  PSXSwitch(FIREHANDLE, &FireEng1, ON, 1),     // pin 2: pulled
  PSXSwitch(FIREHANDLE, &FireEng1, ON, 0)      // pin 3: in
};

SET_OUTPUT_DEFAULTS();

PSXOutput Outputs[] = {
  PSXOutput(FIRELIGHT,     &FireEng1, nonDimC358),    // red lamp in handle
  PSXOutput(FIRESOLENOID,  &FireEng1, nonDimC358)     // solenoid lock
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
    CHECK_QS {
      CHECK_LIGHT_VOLTAGES { UPDATE_LIGHTS(); }
      CHECK_DIMTEST_VOLTAGES { UPDATE_DIMTEST(); }
    }
    CHECK_QI {}
    CHECK_QH {                         // FireEng1 is handled in CHECK_QH in FIR_Fire
      CHECK_DIMTEST_SWITCH { UPDATE_DIMTEST_SWITCH(); }
      else if (qIndex == FireEng1) {
        cachedHandle = atoi(qChars);   // keep the light bits for the manual send
        UPDATE_OUTPUT(0);    // fire lamp
        UPDATE_OUTPUT(1);    // solenoid
      }
    }
    CHECK_ADDON_COMMANDS();
    CLEANUP_NETWORK_DATA();
  }
  CHECK_DIGITAL_INPUTS();
  if (blockingFlag == false && generalInputFlag) {
    int myState = MANUAL_GET_INPUT();
    if (INTERRUPT_PIN() == 0)      { sendHandle(myState == 1 ? 1025 : 513); }
    else if (INTERRUPT_PIN() == 1) { sendHandle(myState == 1 ? 129 : 257); }
    generalInputFlag = false;
  }
  UPDATE_DIGITAL_OUTPUTS();
  CHECK_FOR_NETWORK_DATA();
  RESET_WATCHDOG();
}

void sendHandle(uint16_t value) {      // as manualFireHandles() in FIR_Fire
  char buf[20];
  sprintf_P(buf, PSTR("Qh%d=%d"), FireEng1, value | (cachedHandle & 0x85E));
  client.println(buf);
}
```

## Notes

- **Declare one `Inputs[]` entry per physical contact**, each on its own pin, all bound to the same variable.
- `FIREHANDLE` `valOn` is `int8_t`: values like `128` or `1024` overflow silently. Use `GENERAL_IN` plus a manual send for the rotation positions.
- The `FIRESOLENOID` output follows bit `2048` of the `FireEng1` value sent by the simulator — it is driven by `UPDATE_OUTPUT(n)` like any other output.
- For a multi-engine aircraft, declare `FireEng2`, `FireEng3` etc. as separate variables with their own Input/Output entries.
