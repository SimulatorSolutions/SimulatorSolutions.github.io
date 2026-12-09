---
title: SimStack TCP Wire Protocol (API sketch)
layer: on-demand
triggers:
  - keyword: [wire protocol, external api, api sketch, api.ino, external control, control from python, control from c#, tcp protocol, 0x30, 0x11, 0x12, 0x20, 0x31, 0x110, 0x120, 0x200, 0x530, qt128, qf128, qt1, qf1]
weight: medium
tokens_est: 1500
---

# SimStack TCP Wire Protocol

This is an alternative integration surface: a **text-based TCP protocol** for controlling SimStack boards over the network instead of (or alongside) writing a custom sketch. Simulator Solutions ships a prebuilt API sketch (current version `SimStack_APIv3.ino`, in `C:\fslib\git\Core\General\SimStack_API\APIv3\`) that runs on a Foundation board and responds to these commands.

**This is complementary to custom sketches, not a replacement.** It's useful when:

- You want to control boards from Simulator Solutions' own applications.
- You're integrating from Python, C#, Node, or any other language with TCP sockets.
- You want a mixed deployment where some boards run custom sketches and others run the API sketch.
- You're prototyping or testing board hardware without wanting to flash custom firmware.

Custom sketches and the API sketch can coexist in the same stack — each board runs whichever firmware fits its role.

## Dependencies

- **SimStack Switch** — must be running on the server. All API clients connect through Switch, not directly to the boards.
- **SimStack Loader** — used once to configure the board's static IP and upload the `API.ino` sketch.
- Each board needs a unique IPv4 static IP on the same subnet as the Switch server.

## Setup

### On the server PC

1. Launch SimStack Switch.
2. Configuration tab → select "API" option → optionally change the listen port → click Start.

### On the board

1. In Loader → Setup tab → enter the SimStack Switch IP/port.
2. File → Open → open the `API` sketch.
3. Edit `SERVER_IP`, `SERVER_PORT`, and `SIMSTACK_IP` for this board.
4. Set a unique 3-char `SIMSTACK_CODE` and description.
5. Save, Compile, Upload (serial or network).

Once the board restarts, it connects to Switch and shows up in Switch's Monitoring tab.

## Protocol format

Every message is a single text string of the form:

```
Q<direction><address>=<command>,<subcommand>,<data>
```

| Field | Values | Meaning |
|---|---|---|
| `<direction>` | `f` or `t` | `f` = command **to** the board (from Switch / your client), `t` = report **from** the board. (Mnemonic from the board's view: `f`rom server, `t`o server.) |
| `<address>` | byte | Last octet of the board's IP (e.g., for `192.168.1.128`, this is `128`) |
| `<command>` | hex | Command code (see table below). The board prints its replies with a `0x` prefix. |
| `<subcommand>` | byte / empty | Depends on command |
| `<data>` | value / empty | Depends on command |

**The payload must always have exactly two commas** even if subcommand or data are empty:

```
Qf128=0x03,,         ← OK (Reboot, no subcommand, no data)
Qf128=0x03           ← BAD SYNTAX (missing commas)
```

## Command reference

| Command | Direction | Description | Subcommand | Data | Example |
|---|---|---|---|---|---|
| `0x01` sub 6 | to board | Set analog tolerance (global) | `6` | byte 1–127 | `Qf128=0x01,6,2` |
| `0x01` sub 7 | to board | Set analog pins bitmask (which pins to sample) | `7` | byte 0–255 | `Qf128=0x01,7,65` |
| `0x03` | to board | Reboot the board | — | — | `Qf128=0x03,,` |
| `0x05` | to board | Re-send every input pin state (one `0x110` per pin, 16 per fitted chip — same burst as on connect) | — | — | `Qf128=0x05,,` |
| `0x11` | to board | Request state of one digital input pin — **defined but not implemented** in APIv3 (`getMcpPin()` is empty, no reply). Use `0x12` or `0x05`. | byte 0–127 | — | `Qf128=0x11,6,` |
| `0x12` | to board | Request state of all 16 pins on one chip (no reply if the chip is not fitted) | byte 0–7 | — | `Qf128=0x12,0,` |
| `0x20` | to board | Request value of one analog pin. APIv3 reads the pin given in **data** and labels the reply with **subcommand**, so send the pin in both. Reply is `0x530`. | byte 0–7 | byte 0–7 | `Qf128=0x20,1,1` |
| `0x30` | to board | Set one output (TLC5940 channel) to a PWM value. APIv3 remaps 8–15 → 16–23, then ignores the write if the channel is 9–16. | byte channel | uint16 PWM 0–4095 | `Qf128=0x30,4,2048` |
| `0x31` | to board | Set **all** outputs to the same PWM value (channel 9, the hardware-reset line, is forced back to 0) | — | uint16 PWM 0–4095 | `Qf128=0x31,,360` |
| `0x50` | from board | On connect: bitmap of fitted MCP23S17 input chips (`mcp` subcommand) | `mcp` | uint8 bitmap | `Qt128=0x50,mcp,1` |
| `0x110` | from board | Report one digital pin value | pin index `chip*16+pin`, 0–127 | `0` (open) or `1` (ground) | `Qt128=0x110,6,1` |
| `0x120` | from board | Report all 16 pin states of one chip (reply to `0x12`) | byte chip 0–7 | uint16 bitmask | `Qt128=0x120,0,21390` |
| `0x530` | from board | Report one analog pin value (auto-report and reply to `0x20`) | byte pin 0–7 | uint16 0–1023 | `Qt128=0x530,2,1020` |

`0x200` (`RETANLOG`) is still defined in the sketch, but APIv3 never sends it — analog values arrive as `0x530`.

## Behaviour on connection

When the API sketch connects to Switch it **automatically dumps** (`ApiSendInitData()`):

1. The fitted-chip bitmap (`0x50,mcp,<bitmap>`).
2. Every pin of every fitted input chip, one `0x110` message per pin (16 per chip).
3. Every enabled analog value (via `0x530` messages).

This gives the client an initial snapshot without having to poll. After that, changed pins are reported as `0x110` (interrupt path plus a 200 ms backstop poll), and enabled analogs as `0x530` when they move more than the tolerance.

## Settings are persistent

Settings sent via `0x01` (analog tolerance, analog pin enables) are stored in the board's EEPROM (byte 523 = tolerance, byte 524 = analog pin mask) and persist across reboots. You only need to configure them once per board.

## Analog tolerance

The analog tolerance (`0x01` subcommand 6) sets how much an analog reading must change before it is reported. It's a global setting for the board's analog subsystem. If it was never set (EEPROM byte reads `0xFF`), APIv3 uses `4` (`ANALOG_JITTER_DEFAULT`). Higher values reduce network chatter from noisy potentiometers but lose fine-grained resolution.

## Worked examples

### Python — set output pin 4 to half brightness

```python
import socket

s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect(('192.168.1.149', 10748))   # Switch host + port
s.sendall(b'Qf128=0x30,4,2048\r\n')
```

### Reading all pins on chip 0

```python
s.sendall(b'Qf128=0x12,0,\r\n')
# Response on the same socket:
# Qt128=0x120,0,<16-bit bitmask>
```

### Reset a board

```python
s.sendall(b'Qf128=0x03,,\r\n')
```

## Notes

- The API doc mentions analog values are 12-bit, but the reported range is `0–1023` (10-bit ADC). If you need the 12-bit resolution, use a custom sketch with `PSXAnalog`.
- The wire protocol **cannot** do everything a custom sketch can — it handles only the generic digital-in / analog-in / digital-out primitives. For light-category PWM ranges, PSXDrive animations, fire handles, binary selectors, or any simulator-specific variable binding, you need a sketch.
- Both approaches can coexist: one Foundation board running a custom sketch for a fire panel, another running the API sketch for generic I/O controlled from your own software. Both show up in SimStack Switch's monitor.
- For the full protocol reference (subcommand details, edge cases), see `SimStack APIv2.pdf` in the General Customer Documentation folder.
- `PSXCommon/API.h` was an unused 2017-era copy of the API code that used the opposite prefixes (`Qt` to the board); it was **retired in October 2026 (#686)** and removed from the AVR and STM32 PSXCommon libraries (vendored SAMD/Mechaduino copies remain but are not the API). If you meet an old copy, or the 2018 *SimStack API v2* PDF, ignore its direction letters. `Qf` = to board, `Qt` = from board is the only convention (APIv3, WTR, SimControl WTR and Lab, and SimStack Switch, which auto-subscribes API boards to `Qf<n>` from 9.138).
