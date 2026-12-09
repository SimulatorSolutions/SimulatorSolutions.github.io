---
title: SETUP_* macros
layer: on-demand
triggers:
  - keyword: [setup, initialisation, initialization, initialise, initialize]
  - feature: [SETUP_INIT, SETUP_SWITCH_INPUTS, SETUP_DIGITAL_OUTPUTS, SETUP_ANALOG_INPUTS, SETUP_NETWORKING, SETUP_WATCHDOG]
weight: medium
tokens_est: 700
---

# `SETUP_*` macros — initialisation

All setup macros are called exactly once from `setup()`. Order matters for some of them.

## Canonical `setup()` order

```cpp
void setup() {
  SETUP_INIT();              // 1. MUST be first — stops watchdog, loads EEPROM, begins SPI, 200ms wait
  SETUP_NOTIFY();            // 2. if NOTIFY_VARS is defined (sizes the QS/QI/QH notify arrays)
  SETUP_SWITCH_INPUTS();     // 3. if SWITCHES is defined (sizes Inputs[], continueSetup())
  SETUP_DIGITAL_OUTPUTS();   // 4. if LIGHTS is defined (sizes Outputs[], setupDigitalOutputs())
  SETUP_ANALOG_INPUTS(7);    // 5. if ANALOG is defined — argument is the ADC prescaler (7 == PS_128)
  SETUP_NETWORKING();        // 6. startPSXEthernet()
  SETUP_WATCHDOG();          // 7. MUST be last — wdt_disable(); wdt_enable(WDTO_8S)
}
```

## Macro reference

### `SETUP_INIT()`

- **Always required.** Must be the first line of `setup()`.
- Stops the watchdog timer so the rest of initialisation doesn't cause a reset.
- Begins SPI for any SPI-attached chips.

### `SETUP_SWITCH_INPUTS()`

- Required if the sketch has `#define SWITCHES` (and/or `#define ROTENC` for rotary encoders).
- Computes the `Inputs[]` array length (`inputArrayCount`) and calls `continueSetup()` to wire interrupt handlers and read initial states.
- Circuit breakers use a **separate** macro: `SETUP_CB_INPUTS()` with a `CBGroup[]` array. Do not assume `SETUP_SWITCH_INPUTS()` handles CBs.

### `SETUP_DIGITAL_OUTPUTS()`

- Required if the sketch has `#define LIGHTS`.
- Computes the `Outputs[]` array length (`outputArrayCount`) and calls `setupDigitalOutputs()` to configure the TLC5940 PWM chips.
- There is no `#define OUTPUTS` flag — outputs are enabled by `#define LIGHTS`.

### `SETUP_ANALOG_INPUTS(z)`

- Required if the sketch has `#define ANALOG`.
- **Takes an argument** — the ATmega328p ADC prescaler bits `z`: `PS_16`, `PS_32`, `PS_64` or `PS_128` (defined in `PSXCommon.h`). `7` is the raw value of `PS_128` (slowest, most stable). `setPrescaler()` defaults to `PS_64`, so `SETUP_ANALOG_INPUTS();` with an empty argument also compiles (the bundled `PRS_Press` example uses it).
- Expands to `setPrescaler(z)`; does not do anything else. Any remaining analog setup (`SETUP_ANALOG_MUX(...)` for muxed arrays, the global `analog_AntiJitter` byte — default 2 — for noise filtering) is separate.

### `SETUP_NOTIFY()`

- Required if the sketch has `#define NOTIFY_VARS` and declares any of `QS_VAR_ARRAY` / `QI_VAR_ARRAY` / `QH_VAR_ARRAY` in the Definitions section.
- Computes the array sizes at startup (via `sizeof(qsVarArray)` etc.) so the runtime notify iterator knows how many variables to poll.
- Forgetting this macro means the notify system doesn't know the array lengths and auto-send doesn't work.

### `SETUP_NETWORKING()`

- Required on all sketches.
- Expands to `startPSXEthernet()`: starts the WIZnet chip with MAC `DE:AD:BE:<ip[1]>:<ip[2]>:<ip[3]>` and `SIMSTACK_IP`, sets retransmission time/count, then waits 500 ms (plus a random 0.5–5 s delay if `DELAY` is defined).
- It does **not** connect. The TCP connection to `SERVER_IP` / `SERVER_PORT` (SimStack Switch) is made and retried from `CHECK_FOR_NETWORK_DATA()` in `loop()` (`ethernetConnect()`); after more than 10 connect attempts (`conCount`) it calls `board_Reset()`.

### `SETUP_WATCHDOG()`

- Required on all sketches. Should be the **last** line of `setup()`.
- Enables the hardware watchdog timer with an **8-second** timeout (`WDTO_8S`). If `loop()` doesn't call `RESET_WATCHDOG()` within 8 s, the board resets.
- Do not enable the watchdog earlier — it will fire during the rest of setup.

## Drive initialisation (for `PSXDrive` gauges/servos)

`PSXDrive` instances are initialised individually via `SETUP_DRIVE(n)` — where `n` is the drive object — not via a collective "setup drives" macro. Each gauge/servo needs its own call:

```cpp
PSXDrive outflowLeftDrive(PWM, OUTFLOW, 0);
PSXDrive outflowRightDrive(PWM, OUTFLOW, 1);

void setup() {
  SETUP_INIT();
  SETUP_DIGITAL_OUTPUTS();
  SETUP_DRIVE(outflowLeftDrive);    // one call per drive
  SETUP_DRIVE(outflowRightDrive);
  SETUP_NETWORKING();
  SETUP_WATCHDOG();
}
```

Situation-load handling for drives is also per drive: inside the `CHECK_SYSTEM_COMMANDS` block, after the `CHECK_SIT_LOAD*` variant, call `ONLOAD_SET_DRIVE(n);` once for each drive (`config.h:404`, expands to `n.checkAndUpdate(1)` — snaps the needle to its target). There is no collective version. Worked example: `PSXDrive/examples/PRS_Press`.

## `SET_OUTPUT_DEFAULTS()` — set default PWM ranges

Not strictly a setup macro (it goes in the **Definitions** section, before `setup()`), but mentioned here because many sketches forget it and end up with uninitialised PWM range constants.

```cpp
SET_OUTPUT_DEFAULTS();    // in the Definitions section, not inside setup()
```

Expands to:

```cpp
const int ind_Min=0;        const int ind_Max=4095;
const int lamp_Min=0;       const int lamp_Max=4095;
const int backlight_Min=0;  const int backlight_Max=4095;
const int commonwhite_Min=0; const int commonwhite_Max=4095;
```

This declares all PWM range constants in one shot. Individual override macros — `INDICATOR_SET_MIN_PWM(q)`, `INDICATOR_SET_MAX_PWM(q)`, `LAMP_SET_MIN_PWM(q)`, `LAMP_SET_MAX_PWM(q)`, `BACKLIGHT_SET_MIN_PWM(q)`, `BACKLIGHT_SET_MAX_PWM(q)`, `COMMONWHITE_SET_MIN_PWM(q)`, `COMMONWHITE_SET_MAX_PWM(q)` — exist to **override one of the defaults**, not as prerequisites.

If the sketch has `SET_OUTPUT_DEFAULTS();` it already has sensible PWM ranges for every light category. Don't tell users to add individual `*_SET_*_PWM` macros unless they want to override a specific range (e.g., capping `LAMP_SET_MAX_PWM(1000)` to protect incandescent bulbs).

## Gotchas

- **Don't initialise custom hardware before `SETUP_INIT()`** — SPI isn't ready.
- **Don't call `Serial.begin(115200)` for debug output without also guarding production builds** — serial contention with the FTDI programmer can confuse uploads.
- **Don't move `SETUP_WATCHDOG()` earlier** — network setup can take hundreds of milliseconds on a cold Ethernet link, which will trigger the watchdog if enabled too soon.
