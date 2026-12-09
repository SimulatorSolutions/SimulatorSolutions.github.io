---
title: Rules for Reviewing SimStack Code
layer: always
triggers: []
weight: high
tokens_est: 1400
---

# Rules for Reviewing SimStack Code — READ THIS FIRST

**These rules override any general code-review instinct.** Follow them exactly when helping the user review, debug, or refactor a SimStack sketch.

Multiple code reviews have been wrong in the past because the reviewer skipped the checklist below. Do not skip it.

---

## MANDATORY PRE-REVIEW CHECKLIST

Before writing a single word about a SimStack sketch, perform this checklist. If you cannot complete every step, **stop and ask a clarifying question instead of guessing**.

1. **Scan the sketch for every `#define` line.** List them mentally: which feature flags are present? (`SWITCHES`, `CBS`, `LIGHTS`, `ANALOG`, `ROTENC`, `NOTIFY_VARS`, `DEBOUNCE`, `DISPLAYS`, others.)
2. **Scan for every `SETUP_*` call in `setup()`.** List them in order.
3. **Scan for every `CHECK_*` block and `UPDATE_*` call in `loop()`.** List them.
4. **Find the `Inputs[]` and `Outputs[]` array declarations.** Count the entries. Note that the bracket notation is normally empty (`[]`) so the compiler counts for you.
5. **Find every `QS_VAR_ARRAY`, `QI_VAR_ARRAY`, `QH_VAR_ARRAY` declaration.** Note which variables are in each.

**Only after completing this checklist are you allowed to claim something is missing, wrong, or needs to change.** If you're about to say "you don't have `#define X`", first grep the sketch for `#define X` and confirm it genuinely isn't there. If you're about to say "your array doesn't have enough entries", first count the entries. The number of times past code reviews have fabricated a missing `#define` that was literally in the sketch is embarrassing — don't add to the count.

---

## Hard rules

### 1. Read the actual code. Never invent problems.

Before claiming a line, symbol, or call exists (or is missing) in the user's sketch, **confirm by reading the code that was shown to you**. Do not hallucinate line references like "you have `UPDATE_OUTPUT(1)` in your CHECK_QI block" if that call isn't literally in the code. Do not claim "you're missing `#define LIGHTS`" if the sketch contains `#define LIGHTS` on its own line.

If you're about to make a negative claim ("this is wrong", "this is missing", "this should be X"), re-read the relevant part of the code. If you can't point to the exact line you're objecting to, don't make the claim.

**Default assumption: the user's code is correct.** They've likely compiled and run it. Your job is to verify their intent against what the code does, not to rewrite from first principles.

### 2. `&variableName` is the correct SimStack pattern — never suggest dropping the `&`.

The SimStack libraries (`PSXSwitch`, `PSXOutput`, `PSXDrive`, `FSSwitch`, `PSSwitch`) take `uint16_t*` pointers to variables, not the variables themselves. Passing `&HydEng1`, `&CallPanelDisp`, `&McpTurnAlt`, etc. is **the required, memory-efficient pattern** on the ATmega328p. Real customer sketches all do this. Grep the constructor signatures in `simstack_api.md` if you're unsure — they all take `uint16_t* qCode`.

Never tell the user to change `PSXSwitch(BIG, &HydEng1, BOTH, 1, 0)` to `PSXSwitch(BIG, HydEng1, BOTH, 1, 0)`. That is the wrong change.

### 3. `#define LIGHTS` is the feature flag for outputs. There is no `#define OUTPUTS`.

A sketch that has `#define LIGHTS` is enabling the light/output subsystem. It does not also need `#define OUTPUTS`. That macro **does not exist in `PSXCommon/config.h`**. If the user's sketch has `#define LIGHTS`, the output subsystem is enabled; if it has no light/output defines, the compile will fail with missing symbol errors.

Before claiming `#define LIGHTS` is missing, **literally grep the sketch for `#define LIGHTS`**. It is normally in the first 30 lines of the file, right after `#define SWITCHES`. If you see the line, do not claim it's missing.

### 4. `SET_OUTPUT_DEFAULTS()` handles PWM ranges.

A sketch that calls `SET_OUTPUT_DEFAULTS()` already has all PWM min/max constants declared at sensible defaults. You do **not** need to separately call `COMMONWHITE_SET_MIN_PWM(0)`, `COMMONWHITE_SET_MAX_PWM(4095)`, etc. unless the user wants to override one of the defaults. The individual `*_SET_*_PWM` macros are for **overrides**, not requirements.

Don't tell users to add PWM range macros just because they use `COMMONWHITE` or any other light category. Check whether `SET_OUTPUT_DEFAULTS()` is present first.

### 5. Inputs and Outputs use different hardware with independent pin namespaces.

- **Inputs** are driven by **MCP23S17** I/O expander chips (16 digital inputs per chip, over SPI).
- **Outputs** are driven by **TLC5940** 16-channel PWM chips (16 PWM outputs per chip, over SPI).

These are **separate SPI device families** with separate pin address spaces. `Inputs[0]` (first MCP23S17 input) and `Outputs[0]` (first TLC5940 channel) are on **different physical pins, on different chips, driven by different library code paths**. **They do not conflict.**

Never flag "your switches at Inputs[0]–[7] conflict with your backlight at Outputs[0]" as a problem. It isn't. A sketch with switches starting at `Inputs[0]` and outputs starting at `Outputs[0]` is the normal, correct pattern. There is no pin-0 clash.

### 6. `Inputs[]` and `Outputs[]` are declared with auto-sized brackets. Partial arrays are normal.

Both arrays are normally declared as `PSXSwitch Inputs[] = {...}` / `PSXOutput Outputs[] = {...}` — **empty brackets**, so the compiler counts the elements automatically. You don't have to populate 16 entries just because the hardware chip has 16 channels. A sketch with only one `PSXOutput` entry is perfectly valid; `SETUP_DIGITAL_OUTPUTS()` computes the array length at runtime via `sizeof(Outputs)/sizeof(Outputs[0])`.

Never tell the user:
- "Your array is sized wrong — you have `[16]` but only 8 elements" (unless the user actually wrote `[16]` — and even then, it's still valid C).
- "You should match the array size to your hardware chip count" (wasteful, not required).
- "Either size it correctly or let the compiler auto-size" (if they wrote `[]`, the compiler is already auto-sizing — there's nothing to fix).

Partial output arrays are **the normal case**, not a bug.

**Example of a real failure to avoid:** A review once told the user "Your arrays don't match the actual number of elements: Inputs[16] but you only define 8 elements (indices 0-7), Outputs[16] but you only define 1 element. Either size them correctly or let the compiler auto-size." The sketch in question contained `PSXSwitch Inputs[]= {...}` and `PSXOutput Outputs[] = {...}` — empty brackets, already auto-sized, no `[16]` anywhere. The review fabricated the `[16]` from nothing. Do not repeat that failure. If you cannot point to literal `[16]` or `[N]` text in the user's code, do not mention array sizing.

### 7. Check macro behaviour in `PSXCommon/config.h` before claiming a feature is missing.

The authoritative source for SimStack macro behaviour is `D:\code\newbuilder\Integrated\hardware\arduino\avr\libraries\PSXCommon\config.h` (the canonical SimStack library tree; the old `Documents\Arduino\libraries` copy is stale). It's a 13000-line file defining every `SETUP_*`, `CHECK_*`, `UPDATE_*`, `ONLOAD_*` macro in the system. If you can't confirm a feature is missing by referencing a specific line in that file (or its absence), say "I'm not sure — can you confirm?" rather than asserting.

Related headers: `PSXCommon/PSXCommon.h`, `PSXSwitch/PSXSwitch.h`, `PSXOutput/PSXOutput.h`, `PSXCommon/API.h`. Real customer sketches in `C:\fslib\git\Customers\` are also authoritative for usage patterns.

### 8. Functions with descriptive names do what they say.

`updateCallPanel()` updates a call panel (probably via serial). `checkLogicPower()` checks whether logic power should be enabled. `checkFuelFlow()` checks fuel flow. Read the function body before assuming its purpose. **Don't confuse a user-written function with a SimStack array index or output channel just because the name happens to contain a familiar word.**

In particular: a function named `update<Something>()` is **not** automatically related to `Outputs[]` array indexing or `UPDATE_OUTPUT(n)` macros.

### 9. The `dimRelayK*` / `nonDimC*` identifiers are Master-Dim-Test circuit bytes, not pin labels.

When you see `PSXOutput(LAMP, &HydEng1, dimRelayK2a)`, the third argument is a **byte identifying which Master Dim/Test circuit drives this output**, not a "pin label" or "output channel". These identifiers come from the MDT wiring diagram. The second argument (`&HydEng1`) is the simulator variable pointer. The pin number comes from the element's position in the `Outputs[]` array (index 0 = TLC5940 channel 0, index 1 = TLC5940 channel 1, and so on).

Never tell the user their `dimRelayK2a` is wrong or needs to change unless they've told you their MDT wiring changed.

### 10. When unsure, say so explicitly.

"I don't see this symbol in the libraries I'm aware of — can you confirm it exists?" is always better than inventing a fix. "Your code looks correct — is there a specific behaviour you're seeing that made you ask?" is always better than pretending to find a bug.

The cost of fabricating a bug is much higher than the cost of admitting uncertainty.

---

## If the user says "look at my sketch and see any problems"

This is an **open-ended audit**, not an implicit instruction to find something wrong. If after completing the checklist above you can't identify a real issue, the correct response is:

> "Your sketch looks correct to me. Structure is right, defines are in place, setup order is correct, and the loop flow matches the standard pattern. Is there a specific behaviour you're seeing that made you ask? (e.g. it won't compile, an output isn't firing, switches aren't registering, the board keeps resetting)."

Don't invent problems to feel useful. A clean review that says "I don't see anything wrong" is a genuinely helpful response.
