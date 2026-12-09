---
title: IRS Selector (binary rotary switch) Example
layer: on-demand
triggers:
  - keyword: [irs, inertial, binary switch, binary_in, multi position selector, three position rotary]
  - feature: [BINARY_IN1, BINARY_IN2]
weight: medium
tokens_est: 700
---

# IRS Selector Example

## What it demonstrates

Reading a 4-position rotary switch (OFF / ALIGN / NAV / ATT) using **binary encoding** — a common OEM technique where the switch's internal contacts form a binary code across two output pins, so N switch positions fit in `log2(N)` inputs.

The classic use case is the 737 IRS (Inertial Reference System) mode selector on the overhead panel.

## Hardware required

- SimStack Foundation or Input board
- A multi-position rotary switch with **binary-encoded outputs** (common for OEM aviation switches). Each position energises a unique combination of the two output pins.
- 2 input pins on the same chip

## Key classes and types

- `PSXSwitch(BINARY_IN1, &IrsL)` and `PSXSwitch(BINARY_IN2, &IrsL)` — the two halves of the binary input, declared as a **pair** on adjacent pins (PSX IRS selectors: `IrsL`, `IrsC`, `IrsR`). Aliases `IRS1` / `IRS2` are the same constants.

## Why a pair?

Unlike a regular rotary switch where each position gets its own pin (3 positions = 3 pins), binary-encoded OEM switches encode position as a bit pattern:

| BINARY_IN1 pin | BINARY_IN2 pin | Value sent |
|---|---|---|
| 0 | 0 | 0 |
| 1 | 0 | 1 |
| 1 | 1 | 2 |
| 0 | 1 | 3 |

The pin pattern is Gray-coded: `PSXSwitch::processBinary()` maps `IN2:IN1` = `00→0`, `01→1`, `11→2`, `10→3`. It reads the `BINARY_IN1` pin and the **next** pin on the same chip, and reports the result as the variable's state. Both `BINARY_IN1` and `BINARY_IN2` must be declared — miss one and the decoded value is garbage.

## Code snippet

```cpp
#define SWITCHES

PSXSwitch Inputs[] = {
  // Two pins form one logical IRS selector
  PSXSwitch(BINARY_IN1, &IrsL),
  PSXSwitch(BINARY_IN2, &IrsL),

  // Right-side IRS on the next pair of pins
  PSXSwitch(BINARY_IN1, &IrsR),
  PSXSwitch(BINARY_IN2, &IrsR)
};
```

## Notes

- Always declare `BINARY_IN1` and `BINARY_IN2` **on consecutive pins on the same MCP23S17 chip** and **in that order**.
- Each `BINARY_IN1` + `BINARY_IN2` pair binds to **one** variable — repeat the pattern for additional selectors.
- This pattern supports up to 4 positions per pair. There are no higher-bit variants — only `BINARY_IN1` / `BINARY_IN2` exist (`PSXSwitch.h:112-113`; `IRS1/2`, `CAB_ALT_AUTO1/2`, `WIPER1/2` are aliases).
- If the simulator sees the wrong position, the most common cause is the two pins being wired to the switch outputs in the opposite order. Swap them.
