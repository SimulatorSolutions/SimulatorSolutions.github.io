---
title: Custom code patterns — blockingFlag, millis, manual pins
layer: on-demand
triggers:
  - keyword: [custom code, blockingflag, blocking flag, millis, delay, manual, general_in, general_out, manual_get_input, manual_set_output, interrupt_pin, timer, noisy pot, flood network]
  - feature: [blockingFlag, MANUAL_GET_INPUT, MANUAL_SET_OUTPUT, INTERRUPT_PIN, generalInputFlag, GENERAL_IN, GENERAL_OUT]
weight: medium
tokens_est: 1200
---

# Custom Code Patterns

SimStack handles most hardware automatically. You write custom code when you need to:

- React to a pin change that SimStack's standard types don't support
- Drive an output from custom logic (e.g., sensor fusion)
- Throttle sim-bound writes (noisy potentiometer, fast-changing sensor)
- Bridge SimStack to a third-party library (I2C device, RTC, etc.)

## Hard rules

### 1. Gate with `blockingFlag`

SimStack sets `blockingFlag = true` whenever it's mid-way through a network operation. Touching hardware or the network at that moment collides with SimStack's own access. Any custom code that reads inputs or writes to the network **must** be inside:

```cpp
if (blockingFlag == false) {
  // safe to do work here
}
```

**Exception:** code inside `CHECK_QI` / `CHECK_QS` / `CHECK_QH` / `CHECK_SYSTEM_COMMANDS` blocks is already gated by SimStack. No extra check needed there.

### 2. Never use `delay()`

`delay()` stalls the entire loop. SimStack can't respond to network data, `CHECK_DIGITAL_INPUTS()` doesn't run, keep-alives are missed, and a long enough stall times out the watchdog (8 s, `WDTO_8S`) and resets the board.

Use `millis()`-based timers instead:

```cpp
long myTimer = millis();

void loop() {
  // ...
  if (millis() - myTimer > 50) {      // every 50 ms
    // do periodic work
    myTimer = millis();
  }
  // ...
}
```

### 3. Don't flood the network

The classic bug is a noisy potentiometer that sends thousands of updates per second, locking up simulator software. **Always throttle outbound writes** with a timer:

```cpp
long potTimer = millis();
int lastValue = -1;

void loop() {
  // ...
  if (blockingFlag == false && millis() - potTimer > 100) {
    int current = analogRead(A6);
    if (abs(current - lastValue) > 4) {     // hysteresis
      client.println("somevar=" + String(current));
      lastValue = current;
    }
    potTimer = millis();
  }
  // ...
}
```

The exact throttle and hysteresis values depend on how responsive the control needs to feel — 100 ms / 4 ADC counts is a reasonable default.

### 4. Custom code placement

Inside `loop()`, custom code goes **after `CHECK_DIGITAL_INPUTS()`** and **before `UPDATE_DIGITAL_OUTPUTS()`**:

```cpp
void loop() {
  // ... CHECK_* blocks ...

  CHECK_DIGITAL_INPUTS();

  // === custom code here ===
  if (blockingFlag == false) {
    // your stuff
  }

  UPDATE_DIGITAL_OUTPUTS();
  CHECK_FOR_NETWORK_DATA();
  RESET_WATCHDOG();
}
```

Code inside the `if (dataAvailable)` block is for reacting to received data — not for general custom work.

### 5. Reserved pins

**Analog pins `A0`–`A5` and digital pin `D6`** are free for stand-alone Arduino use. You can call `analogRead(A5)`, `pinMode(6, OUTPUT)`, `digitalWrite(6, HIGH)` directly — unless the sketch already uses them: `HARD_RESET_D6` / `HARD_RESET_A0` drive D6 / A0 as a reset line, `DISPLAYS` uses A0–A5 for the 16×2 LCD, and onboard `PSXAnalog` inputs read the analog pins. **Do NOT add them to the `Inputs[]` / `Outputs[]` / analog arrays** — that bypasses SimStack's pin handling and breaks both systems.

## Manual pin control — `GENERAL_IN` and `GENERAL_OUT`

When you need raw access to a pin but still want it registered with SimStack (for tracking, for network reporting), use the manual types.

### `GENERAL_IN` — raw digital input

```cpp
PSXSwitch Inputs[] = {
  PSXSwitch(GENERAL_IN, &HydDem1)    // declare on the pin index you want
};

void loop() {
  // ...
  CHECK_DIGITAL_INPUTS();

  if (blockingFlag == false) {
    if (generalInputFlag == true) {
      int myState = MANUAL_GET_INPUT();         // current pin state: 0 or 1
      int whichPin = INTERRUPT_PIN();            // which pin changed

      if (whichPin == 5) {
        if (myState == 1) {
          // pin 5 went high
        } else {
          // pin 5 went low
        }
      }

      generalInputFlag = false;                  // MUST reset the flag
    }
  }
  // ...
}
```

**Critical:** `generalInputFlag` stays true until you reset it. Forget this and every loop iteration thinks a new edge just happened.

### `GENERAL_OUT` — raw PWM output

```cpp
PSXOutput Outputs[] = {
  PSXOutput(GENERAL_OUT, dimRelayK2a)    // index 0 in Outputs[]
};

void loop() {
  // ...
  CHECK_DIGITAL_INPUTS();

  if (blockingFlag == false) {
    // Set output 0 to half PWM (range 0-4095)
    MANUAL_SET_OUTPUT(0, 2048);
  }

  UPDATE_DIGITAL_OUTPUTS();     // MANUAL_SET_OUTPUT must be called BEFORE this
  // ...
}
```

PWM range is **0–4095** (12-bit). `MANUAL_SET_OUTPUT()` must be called before `UPDATE_DIGITAL_OUTPUTS()` to take effect on the current loop iteration.

## Common patterns

### Periodic task

```cpp
long periodicTimer = millis();

void loop() {
  // ...
  if (blockingFlag == false && millis() - periodicTimer > 500) {
    // every 500 ms
    periodicTimer = millis();
  }
  // ...
}
```

### Edge detection on a `GENERAL_IN`

```cpp
if (generalInputFlag == true) {
  if (INTERRUPT_PIN() == yourPin) {
    // do thing
  }
  generalInputFlag = false;
}
```

### Report a sensor over the network with hysteresis

```cpp
long sensorTimer = millis();
int lastReading = -999;

if (blockingFlag == false && millis() - sensorTimer > 250) {
  int reading = analogRead(A6);
  if (abs(reading - lastReading) > 5) {
    client.println("MyVar=" + String(reading));
    lastReading = reading;
  }
  sensorTimer = millis();
}
```

## Don't do this

- `delay(100);` — stalls the loop; long stalls trip the 8 s watchdog.
- Calling `MANUAL_SET_OUTPUT(pin, val)` without `GENERAL_OUT` — it fights with SimStack's processing.
- Forgetting `generalInputFlag = false;` — infinite edge detection.
- Writing to `client` or `Serial` without a `millis()` throttle — network flood.
- Including `A0`–`A5` or `D6` in SimStack arrays — they're reserved for stand-alone Arduino use.
- Custom third-party Arduino libraries without testing them in isolation first — subtle conflicts with SimStack's interrupt handling.
