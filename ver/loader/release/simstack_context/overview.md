---
title: SimStack Overview
layer: always
triggers: []
weight: high
tokens_est: 3700
---

# SimStack Overview

SimStack is an Arduino-based hardware/software platform for connecting flight-simulator cockpit hardware to simulator software over TCP/IP. A SimStack installation consists of:

- **Hardware boards** (Foundation, Output, Input) — stacked together; Foundation v1–v4 / Digital v1 use an ATmega328p with W5100/W5500 Ethernet, Foundation v6+ uses an STM32F411 (see the board types in `boardtype.json`). See `hardware/boards.json` for the current board's specs.
- **SimStack Loader** — the IDE the user is writing code in. It edits sketches, compiles via a remote build server, and uploads firmware to boards (serial or over-network).
- **SimStack Switch** — a software router that connects cockpit boards to simulator software.
- **SimStack libraries** — Arduino libraries shipped with the system. Users include these in their sketches; full class references are in the auto-generated `simstack_api.md`.

This overview covers everything Claude needs to know to help a user write a **custom SimStack sketch**. For help with the TCP wire protocol (an alternative to writing sketches), see `wire_api.md` — it loads on demand when the user mentions it.

---

## Sketch structure — three parts

Every SimStack sketch is divided into three sections in this exact order:

### 1. Definitions

- Panel identity and network config (Loader-provided macros):
  - `SIMSTACK_CODE(XXX)` — 3-character unique panel ID (used for MAC generation).
  - `SIMSTACK_DESCRIPTION(text)` — short description shown in SimStack Switch's monitor.
  - `SIMSTACK_IP(a,b,c,d)` — this board's static IP address.
  - `SERVER_IP(a,b,c,d)` — IP of the machine running SimStack Switch.
  - `SERVER_PORT(n)` — Switch port, usually `10748`.
  - `SIMSTACK_ADDON_INPUT_BOARDS(n)` — number of stacked Input boards (0–4).
  - `SIMSTACK_ADDON_OUTPUT_BOARDS(n)` — number of stacked Output boards (0–7).
- **Feature flags** — enable only the subsystems the sketch uses (RAM is tight on ATmega328p, ~2 KB total):
  - `#define SWITCHES` — digital switch inputs (gates switch scanning / interrupt handling)
  - `#define ROTENC` — rotary encoders (gates quadrature decoding)
  - `#define ANALOG` — analog inputs (potentiometers)
  - `#define LIGHTS` — dimmable lights AND digital outputs (gates `updateAllLights()` / `updateLightDimTst()`)
  - `#define NOTIFY_VARS` — enables the `QS_VAR_ARRAY` / `QI_VAR_ARRAY` / `QH_VAR_ARRAY` auto-notify mechanism
  - `#define DEBOUNCE` — enables software debouncing on switch inputs

There is **no** `#define OUTPUTS` flag — outputs are gated by `#define LIGHTS`. Circuit breakers **do** have a flag: `#define CBS` enables the `PSXCB CBGroup[]` code paths in `PSXCommon.h` (the CB overload of `processInterrupts()` and `scanAllCBs()`), used with `SETUP_CB_INPUTS()`, `CHECK_CB_INPUTS()` and `CHECK_SIT_LOAD_AND_SEND_CBS()`. `LED_SEGMENTS` and `SERVOS` do not exist as feature flags (no `#ifdef` anywhere in the libraries); 7-segment displays and servos are handled via dedicated setup macros (`SETUP_7SEGMENT_DISPLAY`, `SETUP_DRIVE`) that don't need a gating `#define`.
- **Board type lock** — prevents compiling code meant for one board type onto another:
  - `#define SIMSTACKTYPE <board type name>` — the value must match the board type selected in the Loader's Board Manager (comparison is case-insensitive, whitespace-normalized). If they don't match, compile is blocked with an error dialog. Valid board type names are listed in the `## Current Board` section below (loaded live from `boardtype.json`). Place this in the Definitions section alongside other `#define` directives. Omitting it is allowed (no check is performed), but recommended for multi-board projects to prevent accidental cross-compilation.
- **Required includes** (order matters — defines must come *before* these):
  ```cpp
  #include <Arduino.h>
  #include <config.h>
  // feature flags here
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
  // other library headers (PSXAnalog.h, PSXDrive.h, ...)
  ```
  This is the core block every bundled example uses (e.g. `PSXOutput/examples/FIR_Fire`). `PSXOutGeneral.h` is a deprecated, empty header — its contents now live inline in `PSXCommon.h`.

- **Hardware note before reading the next two bullets:** inputs are driven by **MCP23S17** chips (SPI, 16 digital inputs per chip) and outputs are driven by **TLC5940** chips (SPI, 16 PWM channels per chip). They are separate device families with **independent pin namespaces** — `Inputs[0]` and `Outputs[0]` are different physical pins on different chips and do not conflict.
- **Input array** — all digital inputs live in ONE global array named `Inputs[]`. Array index = MCP23S17 pin position. Variables are passed **by pointer** (`&variableName`) so the library can both read and notify on changes. Declare with empty brackets so the compiler auto-sizes:
  ```cpp
  PSXSwitch Inputs[] = {
    PSXSwitch(BIG, &HydEng1, BOTH, 1, 0),     // type, qCode ptr, edge, value-on, value-off
    PSXSwitch(ROTENC1, &var1),                 // rotary encoder pin A
    PSXSwitch(ROTENC2, &var1)                  // rotary encoder pin B (same variable)
  };
  ```
  - **Light category PWM ranges** — set globally for each category:
  - `INDICATOR_SET_MIN_PWM(n)` / `INDICATOR_SET_MAX_PWM(n)` — small indicator lamps
  - `LAMP_SET_MIN_PWM(n)` / `LAMP_SET_MAX_PWM(n)` — incandescent lamps (typically cap at 1000 to prevent burnout)
  - `BACKLIGHT_SET_MIN_PWM(n)` / `BACKLIGHT_SET_MAX_PWM(n)` — panel backlights (usually 0–4095)
  - `COMMONWHITE_SET_MIN_PWM(n)` / `COMMONWHITE_SET_MAX_PWM(n)` — common-white LEDs
  - Non-zero min can simulate shuttered switches or minimum-brightness standby.
  ```
- **Output array** — same auto-sized pattern. The array must be named `Outputs[]`. Array index = TLC5940 channel position. **Partial arrays are normal:** a sketch with a single `PSXOutput` entry is perfectly valid — you don't have to fill all 16 TLC5940 channels. Two constructor forms:
  - `PSXOutput(byte type, byte mdt=0)` — used for outputs that don't bind to a sim variable (e.g. `BACKLIGHT`, `BLANKOUT`).
  - `PSXOutput(byte type, uint16_t* qCode, byte mdt=0)` — used for outputs bound to a sim variable.

  There is **no three-argument `(type, variable, pinLabel)` constructor**. The third argument, when present, is the `mdt` byte — a Master-Dim/Test circuit identifier from the MDT wiring (e.g. `dimRelayK2a`, `nonDimC614`), **not** a pin label. The pin number is simply the element's position in the `Outputs[]` array.
  ```cpp
  PSXOutput Outputs[] = {
    PSXOutput(BACKLIGHT,  dimRelayK2a),                // index 0 = pin 0: backlight on dim circuit K2a
    PSXOutput(BLANKOUT),                                // index 1 = pin 1: blank output, no sim binding
    PSXOutput(LAMP,       &HydEng1, dimRelayK6b),      // index 2 = pin 2: lamp for HydEng1 on dim circuit K6b
    PSXOutput(GENERAL_OUT)                              // index 3 = pin 3: raw PWM output
  };
  ```

Class names `PSXSwitch`/`PSXOutput` are the stock classes used for Aerowinx PSX and for most other simulators via aliases in `PSXCommon/config.h`: `FSSwitch`/`FSOutput` (FSUIPC), `PSSwitch`/`PSOutput` (ProSim), `DSixSwitch`/`DSixOutput` (DSix), `XPSwitch`/`XPOutput` (X-Plane), plus `FSAnalog`/`PSAnalog`/`DSixAnalog`/`XPAnalog` for `PSXAnalog`. They are literally the same class — the different names exist only as a readability convention in sketches for non-PSX sims.

### 2. `setup()` — runs once

```cpp
void setup() {
  SETUP_INIT();              // essential: stop watchdog, begin SPI, load IP/MAC from EEPROM
  SETUP_NOTIFY();            // required if the sketch uses QS_VAR_ARRAY / QI_VAR_ARRAY / QH_VAR_ARRAY
  SETUP_SWITCH_INPUTS();     // if SWITCHES defined (counts Inputs[] array)
  SETUP_DIGITAL_OUTPUTS();   // if LIGHTS defined (counts Outputs[] array)
  SETUP_ANALOG_INPUTS(z);    // if ANALOG defined — z is the ADC prescaler value
  SETUP_NETWORKING();        // start the Ethernet client
  SETUP_WATCHDOG();          // enable hang detection (must be LAST)
}
```

The optional `SET_OUTPUT_DEFAULTS();` macro goes in the **Definitions** section (before `setup()`), not in `setup()`. It declares default PWM ranges for all light categories (`ind_Min=0`, `ind_Max=4095`, `lamp_Min=0`, `lamp_Max=4095`, `backlight_Min=0`, `backlight_Max=4095`, `commonwhite_Min=0`, `commonwhite_Max=4095`). Most sketches call this once and never bother with individual `COMMONWHITE_SET_MIN_PWM(0)` / `LAMP_SET_MAX_PWM(1000)` / etc. overrides — those are only needed to change one of the defaults.

`SETUP_ANALOG_INPUTS(z)` expands to `setPrescaler(z)`; `z` is the ADC prescaler bit pattern — `PS_16`, `PS_32`, `PS_64` or `PS_128` (`PSXCommon.h`). `setPrescaler()` defaults to `PS_64`, so `SETUP_ANALOG_INPUTS();` with an empty argument is also valid (the bundled `PRS_Press` example uses it).

### 3. `loop()` — runs continuously

```cpp
void loop() {
  if (dataAvailable) {                  // flag set when network data arrives
    CHECK_SYSTEM_COMMANDS {              // non-Q strings (load1, id, etc.)
      UPDATE_SYSTEM();
      CHECK_SIT_LOAD_AND_SEND_DIGITAL(); // handle situation load
    }
    CHECK_QS {                           // Q-code type 's' (system)
      CHECK_LIGHT_VOLTAGES { UPDATE_LIGHTS(); }
      CHECK_DIMTEST_VOLTAGES { UPDATE_DIMTEST(); }
    }
    CHECK_QI {                           // Q-code type 'i' (integer)
      // if (qIndex == MyVar) { UPDATE_OUTPUT(0); }
    }
    CHECK_QH {                           // Q-code type 'h' (hex/bitfield)
      CHECK_DIMTEST_SWITCH { UPDATE_DIMTEST_SWITCH(); }
    }
    CHECK_ADDON_COMMANDS();              // process `addon=` strings
    CLEANUP_NETWORK_DATA();              // release the network buffer
  }

  CHECK_DIGITAL_INPUTS();                // poll and report switch/rotary changes

  // === your custom code goes HERE (after inputs, before outputs) ===

  UPDATE_DIGITAL_OUTPUTS();              // write pending output changes to hardware
  CHECK_FOR_NETWORK_DATA();              // pull next TCP chunk
  RESET_WATCHDOG();                      // pat the dog
}
```

The `if (dataAvailable)` block only runs when the sim sends data, so code inside it is gated automatically. Code outside that block runs every loop iteration — put hardware polling there.

**`CHECK_LIGHT_VOLTAGES` / `CHECK_DIMTEST_VOLTAGES` are conditional gates, not wrapper blocks.** They expand to `if(qIndex==LtVoltages)` / `else if(qIndex==MdtVoltages)`. `UPDATE_LIGHTS()` and `UPDATE_DIMTEST()` are the function calls you put inside them. Real usage is always `CHECK_LIGHT_VOLTAGES { UPDATE_LIGHTS(); }`.

**Situation-load handling comes in several variants.** Pick the one matching what should happen when PSX sends `load3`:

- `CHECK_SIT_LOAD()` — updates cached switch positions on the board; does NOT send them to the network.
- `CHECK_SIT_LOAD_BASIC()` — resets the `loadComplete` flag and does nothing else.
- `CHECK_SIT_LOAD_AND_SEND_DIGITAL()` — scans all inputs and sends states to the network.
- `CHECK_SIT_LOAD_AND_SEND_CBS()` — same, but for circuit breakers (scans `CBGroup` instead of `Inputs`).
- `CHECK_SIT_LOAD_AND_SEND_DIGITAL_AND_ANALOG()` — also sends all analog input values.

All five go inside the `CHECK_SYSTEM_COMMANDS { ... }` block.

---

## Notify variable arrays — `QS_VAR_ARRAY` / `QI_VAR_ARRAY` / `QH_VAR_ARRAY`

When `#define NOTIFY_VARS` is enabled, the sketch declares three pointer arrays in the **Definitions** section listing which simulator variables it cares about. The library uses these to auto-send updates via `notify=...` messages and to size the notify tables at startup.

```cpp
#define NOTIFY_VARS

QS_VAR_ARRAY {&MdtVoltages, &LtVoltages, &CallPanelDisp};
QI_VAR_ARRAY {&IndicatorsRcpL, &IndicatorsRcpC, &IndicatorsRcpR};
QH_VAR_ARRAY {&FireEng1, &FireEng2};
```

Any of the arrays can be empty (`{}`), but **all three must be declared** whenever `NOTIFY_VARS` is defined — `SETUP_NOTIFY()` and `sendNotifyList()` reference all three, so omitting one is a compile error (`config.h` note above the `QS_VAR_ARRAY` define). The macro already contains the `=` (`const uint16_t *qsVarArray[]=`), so write `QS_VAR_ARRAY {...};`, never `QS_VAR_ARRAY = {...};`. `SETUP_NOTIFY()` must be called in `setup()` to compute the array sizes at startup — forgetting this means the notify system doesn't know how many variables to iterate.

These arrays are **not simulator-specific**. They're used by PSX, ProSim, FSUIPC, and other simulators interchangeably — any simulator the library supports can populate them with its own variables.

## Q-code protocol

The simulator sends state updates as Q-codes. Inside `CHECK_QI` / `CHECK_QS` / `CHECK_QH` blocks, these variables are available:

| Variable | Type | Description |
|---|---|---|
| `qCategory` | `char` | `'i'`, `'h'`, `'s'` (also `'a'`, `'c'`, `'e'`) — the letter after `Q`; this is what `CHECK_QI` / `CHECK_QH` / `CHECK_QS` test. There is no `qType` variable. |
| `qIndex` | `int` | The numeric index of this Q code. Compare it against the variable itself (`qIndex == HydEng1`), **not** its address — `&HydEng1` is only for constructors and the `Q*_VAR_ARRAY` lists. |
| `qCode` | `char[]` | The token left of the `=` |
| `qChars` | `char[]` | The value right of the `=`. Convert to int with `atoi(qChars)`. (Library comments call this the "QValue"; there is no `QValue` variable.) |

System strings (non-Q) arrive as whole strings in `qChars` inside `CHECK_SYSTEM_COMMANDS`.

`CHECK_QS` / `CHECK_QI` / `CHECK_QH` (and `CHECK_QA` / `CHECK_QC` / `CHECK_QE`) expand to `else if (qCategory=='…')`, so they must follow the `CHECK_SYSTEM_COMMANDS` `if` block. `CHECK_QI` also sets `pauseFlag` when `Qi129` (sim pause) arrives.

Example: `Qi123=1004` arrives as `qCategory='i'`, `qIndex=123`, `qChars="1004"`.

---

## Custom-code rules — hard constraints

Claude must always respect these when suggesting custom code:

1. **Gate hardware reads/writes with `blockingFlag`:**
   ```cpp
   if (blockingFlag == false) {
     // safe to read custom pins, write to network, etc.
   }
   ```
   Inside `CHECK_QI` / `CHECK_QS` / `CHECK_QH` / `CHECK_SYSTEM_COMMANDS` the check is unnecessary — SimStack has already gated execution.

2. **Never call `delay()`.** It stalls the loop, breaks networking, and a long enough stall trips the watchdog (8 s, `WDTO_8S`). Use `millis()`-based timers:
   ```cpp
   long myTimer = millis();
   // ...
   if (millis() - myTimer > 50) {
     // do work every 50 ms
     myTimer = millis();
   }
   ```

3. **Do not flood the network.** Throttle outbound writes with a timer. A classic bug: a noisy potentiometer sends thousands of updates per second and locks up sim software.

4. **Custom code placement in `loop()`:** put it **after** `CHECK_DIGITAL_INPUTS()` and **before** `UPDATE_DIGITAL_OUTPUTS()`. Not inside the `if (dataAvailable)` block unless you're only reacting to received data.

5. **Reserved pins are off-limits to SimStack arrays.** Analog pins `A0`–`A5` and digital pin `D6` are free for standalone Arduino use (`analogRead`, `pinMode`, `digitalWrite`) — unless the sketch already uses them: `HARD_RESET_D6` drives D6 and `HARD_RESET_A0` drives A0 as a reset line, `DISPLAYS` uses A0–A5 for the 16×2 LCD, and onboard `PSXAnalog` inputs read the analog pins. **Do NOT add them to the `Inputs[]` / `Outputs[]` / analog arrays** — they bypass SimStack's pin handling.

6. **Third-party Arduino libraries may clash with SimStack.** Warn the user before suggesting one; recommend testing in isolation first.

---

## Manual pin control — `GENERAL_IN` / `GENERAL_OUT`

For cases where SimStack's smart processing gets in the way, you can declare pins as raw types:

### Raw digital input — `GENERAL_IN`

```cpp
PSXSwitch Inputs[] = {
  PSXSwitch(GENERAL_IN, &HydDem1)
};

// In loop() (after CHECK_DIGITAL_INPUTS):
if (blockingFlag == false) {
  if (generalInputFlag == true) {
    int myState = MANUAL_GET_INPUT();        // 0 or 1
    if (INTERRUPT_PIN() == 5) {              // compare to your pin number
      // react to pin 5 changing
    }
    generalInputFlag = false;                // MUST reset
  }
}
```

SimStack does **no** smart processing on `GENERAL_IN` — no debouncing, no rotary decoding. You get raw edge notifications and must handle everything yourself.

### Raw PWM output — `GENERAL_OUT`

```cpp
PSXOutput Outputs[] = {
  PSXOutput(GENERAL_OUT, dimRelayK2a)
};

// In loop(), BEFORE UPDATE_DIGITAL_OUTPUTS():
MANUAL_SET_OUTPUT(0, 2048);   // pin index 0, PWM value (0–4095)
```

PWM range is 0–4095 (12-bit). `0` is full off, `4095` is full on. Must be called before `UPDATE_DIGITAL_OUTPUTS()` to take effect this loop iteration.

---

## Loader-specific features — not part of the Arduino libraries

These are conventions added by the SimStack Loader IDE (the app the user is working in). They don't exist in stock Arduino and won't work outside the Loader.

### `#includelocal "name.h"` — project-local libraries

Loader's non-standard directive for shipping helper libraries that aren't installed as Arduino libraries:

```cpp
#includelocal "my_helpers.h"
```

At compile time, Loader's `LibraryEmbedder` flattens the sketch and every project-local file it reaches into one source file, because the build server accepts only a single file. Headers are inlined where they are referenced; implementations are appended after the sketch body so all declarations come first.

A trailing comment on the directive line is fine:

```cpp
#includelocal "my_helpers.h"     // shared across the panel sketches
```

What gets picked up:

- **Header extensions:** `.h`, `.hpp`, `.hh`, `.hxx`. **Implementation extensions:** `.cpp`, `.c`, `.cc`, `.cxx`. Referencing either kind pulls in its counterpart automatically, so `#includelocal "my_helpers.cpp"` also brings in `my_helpers.h`.
- **Companion files travel with their header** however the header was reached — including headers reached indirectly.
- **Inside an embedded file**, a quoted `#include "other.h"` that names a local file is embedded too, recursively. This is why a companion header can include its siblings the normal C++ way and still work. `#include <SPI.h>` and any quoted include that isn't a local file are left alone as real libraries.
- **In the sketch itself**, a plain `#include` always means a server-side library — `#includelocal` is the explicit opt-in. Keep it that way so the companion files still build in a stock Arduino IDE.
- **Each file is embedded exactly once**, no matter how many paths reach it.

Where files are looked for, in order: the folder of the file doing the referencing, the sketch folder, the shared libraries folder, then by filename anywhere in a **subfolder of the sketch folder**. So companions do not have to sit beside the `.ino` — `lib/`, `inc/` + `src/`, and similar layouts all work, and `#includelocal "sub/foo.h"` with an explicit subpath works too. If the same filename appears in two subfolders at the same depth, the compile stops and asks for an explicit subpath rather than guessing.

Use this for: small utility functions, project-specific constants, helper classes that don't warrant a full Arduino library install.

**Note:** if a referenced file cannot be found, is ambiguous, or the directive is malformed, the Loader stops before contacting the build server and reports it. Compiler errors inside an embedded file are reported against that file and its real line number, not against the flattened sketch.

### Data Dictionary — friendly variable names

If the user has a Data Dictionary CSV configured in Loader (`Loader.ini` → `useDictionary=true`), Loader prepends `uint16_t NAME=QCODE;` declarations to the sketch before sending it to the build server. This lets the sketch reference variables by human-readable names instead of raw Q-codes:

```cpp
// Without dictionary:
if (qIndex == 123) { /* HydEng1 */ }

// With dictionary (HydEng1 defined in CSV):
if (qIndex == HydEng1) { /* clearer */ }
```

The dictionary maps `Sim Variable → SimStack Name → QCode → Type → Units → Resolution → Object → Notes → Evaluation`. The SimStack Name is what you reference in code.

When this feature is enabled for the current project, the active dictionary's variables are injected into Claude's context as a compact reference list — check the "Active Data Dictionary" section later in the system prompt.

**Where variable names come from:** the built-in name tables in `PSXCommon/config.h` (PSX names like `HydEng1`, ProSim names, FSUIPC `FS0x…`, X-Plane names) sit inside a comment block, so they are **not** compiled. Only `BlankVar` / `blankvariable` are live. A name like `HydEng1` resolves only through the Data Dictionary injection or the sketch's own `uint16_t HydEng1=188;` declaration.

---

## Compile and upload

1. Loader saves the `.ino` file.
2. If `useDictionary` is enabled, `DataDictionary.readDictionary()` prepends variable declarations.
3. `LibraryEmbedder` flattens any `#includelocal` files, then `CompileClient` checks `SIMSTACKTYPE` against the selected board type, opens a TCP socket to `build.simulatorsolutions.com.au:7444` (default; fallback `build2.simulatorsolutions.com.au`), sends the source, receives the compiled `.hex`.
4. If upload is requested, `FirmwareUploader` runs the board type's `uploadType` tool over USB/serial (`avrdude` for AVR, `dfu-util` for STM32, `bossac` for SAMD, or a `cli` loader), or `FirmwareNetUploader` sends a reboot command to the board through SimStack Switch (`addon=SSX;…;RST`), then sends the image (hex converted to `.bin`) by **TFTP directly to the board's IP** for the network bootloader.

Important: only `.ino` files can be compiled. `.cpp` / `.h` / `.ini` / `.txt` files are plain-text only in the editor.

---

## When helping the user

- The user works in the SimStack Loader IDE. You see their active editor content in the `## User's Current Code` section below.
- Board hardware specs and limitations are in the `## Current Board` section (loaded from `hardware/boards.json`).
- If the user's sketch uses simulator-specific classes (PSXSwitch/FSSwitch/PSSwitch), the corresponding simulator file from `simulators/` is injected automatically.
- If their sketch uses `PSXDrive` (gauges) or `FIREHANDLE` (fire panels) or similar specialized types, those reference sections get loaded on demand.
- If they ask about macros, the `macros/` reference gets injected.
- The full per-class API reference lives in `simstack_api.md` — classes actually referenced in the active sketch get injected from it automatically.
- When in doubt about whether a class or macro exists, check `simstack_index.md` (the always-loaded class index).

**Do not invent class names, macros, or variables.** If you're unsure, say so and suggest the user check the `TokenMaker Generator` app or the full library reference. SimStack has a specific vocabulary; wrong names will fail to compile.
