---
title: Analog Knob (potentiometer → light dimmer) Example
layer: on-demand
triggers:
  - class: [PSXAnalog]
  - keyword: [potentiometer, pot, analog knob, dimmer, dimming, overhead light, dome light, backlight knob]
  - feature: [ANALOG, SETUP_ANALOG_INPUTS, CHECK_ANALOG_INPUT, analog_AntiJitter, Analog_AntiJitter]
weight: medium
tokens_est: 600
---

# Analog Knob Example

## What it demonstrates

Reading a panel-mount potentiometer (e.g., overhead dome light knob, backlight intensity dial) through an onboard analog input and reporting the value to the simulator. Includes noise filtering via `analog_AntiJitter`.

## Hardware required

- SimStack Foundation board
- A 10 kΩ (typical) linear potentiometer
- Wires to VCC, the potentiometer wiper, and GND

## Wiring

```
 5V ──┬──────────── (pot terminal 1)
      │
      │
             wiper ── (analog pin, e.g., A0)
      │
      │
GND ──┴──────────── (pot terminal 2)
```

**Warning:** analog inputs are limited to **5V max** — do NOT wire a potentiometer to the 12V or 28V supply. Use the board's 5V rail.

## Key classes and types

- `PSXAnalog(LIGHT, <pin>, &variable)` — declares an analog input bound to a light variable.
- `SETUP_ANALOG_INPUTS(z)` — in `setup()`, where `z` is the ADC prescaler (`PS_16`/`PS_32`/`PS_64`/`PS_128`; `7` == `PS_128`; empty → `PS_64`).
- `analog_AntiJitter = n` — noise filter (global `byte`, lower-case `a`), higher is smoother but less responsive.
- `CHECK_ANALOG_INPUT(var)` — called per-analog in `loop()`; expands to `if(!blockingFlag && analogSendTime(&var)){readAnalog(&var);}`.

## Code snippet

```cpp
#define ANALOG

PSXAnalog onboardAnalog1(LIGHT, 0, &LtOvhd);   // A0 -> overhead dimmer
PSXAnalog onboardAnalog2(LIGHT, 1, &LtDome);   // A1 -> dome light dimmer

void setup() {
  SETUP_INIT();
  SETUP_ANALOG_INPUTS(7);                        // 7 = ADC prescaler (slow/stable)
  analog_AntiJitter = 3;                         // moderate noise filtering
  SETUP_NETWORKING();
  SETUP_WATCHDOG();
}

void loop() {
  if (dataAvailable) {
    CHECK_SYSTEM_COMMANDS { UPDATE_SYSTEM(); }
    CHECK_QS {}
    CHECK_QI {}
    CHECK_QH {}
    CHECK_ADDON_COMMANDS();
    CLEANUP_NETWORK_DATA();
  }

  CHECK_ANALOG_INPUT(onboardAnalog1);
  CHECK_ANALOG_INPUT(onboardAnalog2);

  CHECK_DIGITAL_INPUTS();
  UPDATE_DIGITAL_OUTPUTS();
  CHECK_FOR_NETWORK_DATA();
  RESET_WATCHDOG();
}
```

## Tuning `analog_AntiJitter`

- **0** — no filtering, every ADC count change is reported. Noisy pots will flood the network.
- **2** (default, `PSXCommon.h`) — minimal filtering.
- **3** — a good default for most potentiometers.
- **5–10** — aggressive filtering, visibly "sticky" response but very smooth. Only use for pots that are unusually noisy or where smoothness matters more than precision.

## Notes

- Each analog input must have its own `CHECK_ANALOG_INPUT(var)` call in `loop()`. Missing one means that pot's value never reaches the sim.
- `analog_AntiJitter` is **global** — it applies to all analog inputs on the board. You can't tune per-pin.
- For pots that drive gauges (not lights), see `examples/outflow_gauge.md` — the `PSXDrive` pattern is usually better.
- If the pot feels backwards (full clockwise = dark), swap the two outer terminals (5V ↔ GND) in the wiring. Don't try to reverse it in software.
