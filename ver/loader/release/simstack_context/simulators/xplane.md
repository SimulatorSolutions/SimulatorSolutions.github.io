---
title: X-Plane (SimStack Switch - X-Plane Direct or SimData plugin)
layer: on-demand
triggers:
  - class: [XPSwitch, XPOutput, XPAnalog, XPLIGHT]
  - keyword: [xplane, x-plane, extplane, dataref, simdata, xplaneconnect, laminar]
  - feature: [CMD_BEGIN, CMD_END, CMD_ON]
weight: medium
tokens_est: 2100
---

# X-Plane (SimStack Switch - X-Plane Direct or SimData plugin)

X-Plane 11 / 12 talks to SimStack boards through the **SimStack Switch**. The board sketch is a normal SimStack sketch; the Switch translates Q codes to X-Plane datarefs and commands using its **X-Plane dictionary** (CSV). ExtPlane, which earlier Switch versions used, is **retired** - don't tell users to install it.

## The two Switch interfaces

| Switch type | Connects with | Port | Commands |
|---|---|---|---|
| **X-Plane Direct** (simType 22) | X-Plane's own UDP protocol - no plugin | 49000 | Execute **once** only. A command can **not** be held. |
| **X-Plane Plugin** (simType 21) | The **SimData** plugin (a modified NASA XPlaneConnect; latest release OneDrive `Simulator Solutions\SimStack Software\XPlane\SimData\Release\SimDatav<version>.zip`) | 49009 | Execute once, **begin** and **end** - a command can be held. |

Stock NASA XPlaneConnect cannot hold commands either - only SimData can.

## Classes

`XPSwitch`, `XPOutput`, `XPAnalog` are `#define` aliases of `PSXSwitch` / `PSXOutput` / `PSXAnalog` (`PSXCommon/config.h`) - the same classes, same constructors and input/output types as PSX. Lamp type **`XPLIGHT`** (= 25, same encoding as `PSLIGHT`): lit when the value is non-zero.

## Variables and the dictionary

- Names come **only** from the Switch X-Plane dictionary: with **Use Dictionary** ticked the Loader prepends `uint16_t <name>=<number>;` for every row. **Never declare them in the sketch** (redefinition). The X-Plane name table in `config.h` is a legacy, commented-out block - not used.
- Dictionary row (9 columns): `<dataref or command path>,<name>,<Q code>,<Type>,<units>,<resolution>,USER,<notes>,<formula>`. Full maps name rows `x_` + the path with `/` -> `_` (e.g. `x_sim_lights_beacon_lights_on`).
- **Type `command`** = an X-Plane command; **any other Type** = a dataref write.
- **Board switches always send `Qh<n>=v`**, and the Switch matches the full code incl. prefix, so every X-Plane switch row must be a **`Qh`** row. (Old X-Plane 11 dictionaries used `Qi` for commands - presses were silently dropped.)
- **Arrays:** one row per element (`.../generator_off[0]`, `[1]`). An un-indexed array row only carries element 0 on Direct.
- A sketch with outputs also needs dictionary rows `MdtVoltages`, `LtVoltages`, `LtIndTest` (Switch-only placeholders, path column without `/`) - otherwise **link error** "undefined reference to `LtVoltages`".
- Don't invent names. If unsure a row exists, tell the user to check their dictionary.

## Input declarations

```cpp
XPSwitch Inputs[] = {
  XPSwitch(&x_sim_lights_beacon_lights_on, &x_sim_lights_beacon_lights_off), // ON -> one command, OFF -> the other (one-shot each)
  XPSwitch(SINGLE, &x_sim_annunciator_clear_master_caution, ON, CMD_ON),     // push button: one-shot command on press
  XPSwitch(SINGLE, &x_kingair_annunciator_test, BOTH, 1, 0),                 // dataref write 1 / 0 (here a 'timeout' row - see below)
  XPSwitch(SINGLE, &x_sim_annunciator_test_all_annunciators, BOTH, CMD_BEGIN, CMD_END) // HOLD a command - X-Plane PLUGIN ONLY
};
```

Switch values (`value_on` / `value_off`) are `int8_t`: -128...127.

## Commands: once, begin, end

| Value | Constant | Action | X-Plane Direct | X-Plane Plugin |
|---|---|---|---|---|
| 1 | `CMD_ON` | execute once | yes | yes |
| 2 | `CMD_BEGIN` | begin (hold until end) | **ignored** | yes |
| 0 | `CMD_END` | end (release) | **ignored** | yes |

**Never** suggest repeating `CMD_ON` to fake a hold - the action flickers. To hold a control on **X-Plane Direct**, in order of preference:

1. **The aircraft's own latching up/down commands** - one on ON, one on OFF (dual `XPSwitch(&up,&dn)`). Laminar C90: `laminar/c90/electrical/switch/generatorN_up/_dn`, `inverter_selector_up/_dn`, `laminar/c90/powerplant/switch/ign_start_up_L/_dn_L` (and `_R`).
2. **A timeout dataref** - writable "action ends at this sim time". Write a far-future time to hold, 0 to release. Board sends 1 / 0, dictionary formula scales it: `sim/cockpit/warnings/annunciator_test_timeout,x_kingair_annunciator_test,Qh9504,float,seconds,,USER,hold,C;DEFAULT;x*10000000`. Known: `annunciator_test_timeout`, `sim/cockpit/engine/starter_duration[n]`.
3. Otherwise the user needs the **X-Plane Plugin** interface (held trim, slewing knobs, spring-loaded positions).

## Aircraft with their own switches

Some aircraft (e.g. the default Laminar King Air C90B) animate cockpit switches from their own datarefs: a generic `sim/...` command changes the **system** but the **3D switch does not move**. Use the aircraft's commands - listed in its cockpit `.obj` (`ATTR_manip_command_switch_up_down <up> <dn>`; the `ANIM_rotate_begin` line before it names the read-only position dataref).

## Outputs and Q-code handling

X-Plane values arrive as `Qs` with a decimal point (`Qs912=1.0`). List every `Qs` an output uses in `QS_VAR_ARRAY` (the Switch only asks X-Plane for notified datarefs), then:

```cpp
XPOutput Outputs[] = {
  XPOutput(XPLIGHT, &x_sim_cockpit_warnings_annunciators_master_caution)
};
// ...
CHECK_QS {
  if (qIndex == x_sim_cockpit_warnings_annunciators_master_caution) { UPDATE_OUTPUT(0); }
}
```

`GENERAL_OUT` / `BLANKOUT` outputs are **ignored** by `UPDATE_OUTPUT` - use `XPLIGHT` for lamps (or `MANUAL_SET_OUTPUT` for `GENERAL_OUT`). While the Switch shows **No Data** for X-Plane, it does not send board writes to X-Plane.

## Minimal complete X-Plane sketch

```cpp
#include <Arduino.h>
#include <config.h>

SIMSTACK_CODE(XPD);
SIMSTACK_DESCRIPTION(XPlane Demo);
SIMSTACK_IP(192,168,1,128);
SERVER_IP(192,168,1,10);
SERVER_PORT(10748);
SIMSTACK_ADDON_INPUT_BOARDS(0);
SIMSTACK_ADDON_OUTPUT_BOARDS(0);

#define SWITCHES
#define LIGHTS
#define NOTIFY_VARS

#include <SPI.h>
#include <Ethernet.h>
#include <EthernetClient.h>
#include <EEPROM.h>
#include <utility/w5100.h>
#include <PSXCommon.h>
#include <PSXPower.h>
#include <PSXMCP23S17.h>
#include <PSXSwitch.h>
#include <PSXInput.h>
#include <PSXOutput.h>
#include <Tlc5940.h>

QS_VAR_ARRAY { &x_sim_cockpit_warnings_annunciators_master_caution };
QI_VAR_ARRAY {};
QH_VAR_ARRAY {};

XPSwitch Inputs[] = {
  XPSwitch(&x_sim_lights_beacon_lights_on, &x_sim_lights_beacon_lights_off),
  XPSwitch(SINGLE, &x_sim_annunciator_clear_master_caution, ON, CMD_ON)
};

SET_OUTPUT_DEFAULTS();

XPOutput Outputs[] = {
  XPOutput(XPLIGHT, &x_sim_cockpit_warnings_annunciators_master_caution)
};

void setup() {
  SETUP_INIT();
  SETUP_NOTIFY();
  SETUP_SWITCH_INPUTS();
  SETUP_DIGITAL_OUTPUTS();
  SETUP_NETWORKING();
  SETUP_WATCHDOG();
}

void loop() {
  if (dataAvailable) {
    CHECK_SYSTEM_COMMANDS { UPDATE_SYSTEM(); CHECK_SIT_LOAD(); ONLOAD_RESET_DIGITAL(); }
    CHECK_QS {
      if (qIndex == x_sim_cockpit_warnings_annunciators_master_caution) { UPDATE_OUTPUT(0); }
    }
    CHECK_QI {}
    CHECK_QH {}
    CHECK_ADDON_COMMANDS();
    CLEANUP_NETWORK_DATA();
  }
  CHECK_DIGITAL_INPUTS();
  UPDATE_DIGITAL_OUTPUTS();
  CHECK_FOR_NETWORK_DATA();
  RESET_WATCHDOG();
}
```

The dictionary must contain the four `x_...` rows above (beacon on/off and clear master caution as `Qh` + `command`; master caution as `Qs`) plus the `MdtVoltages` / `LtVoltages` / `LtIndTest` placeholder rows.

## Notes

- Full worked example (sketch + dictionary + README, both interfaces): fslib `Core\General\Demo\XPlane_KingAirC90\` (X-Plane Direct) and `XPlane_KingAirC90_Plugin\` (holds a command via the plugin).
- Dictionary column reference: the Switch's *Dictionary Field Guide* (§8 commands, §8.4 holding on Direct).
- Same dictionary file in the Switch **and** the Loader; after editing it, reload it in the Switch.
