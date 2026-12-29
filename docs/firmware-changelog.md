# Firmware changes: April 2024 to December 2024

No official changelog was found for these builds, so this one was made by comparing the firmware files. It covers LNA models with the **text screen and buttons**, such as the EG4 8KEXP-240V and Vestwoods SK-8LNA-A.

Back to the [main parameter guide](../README.md).

> **⚠️ Think twice before installing the December 2024 build.** The owner of the [firmware archive](https://www.dth.net/solar/megarevo/) marks it "do not use", after reports of shutdowns with an over-power warning and trouble selling to the grid. Nothing in this comparison explains the shutdowns: the overload limits are the same in both builds. Update only if you need something listed here.

## Which version do you have?

On the inverter's screen, open **USER > INQUIRE > FIRMWARE** and look at the **last line**. It looks like a date, but it is the version.

| Build | Last line | ARM version | DSP version | Screen type |
| --- | --- | --- | --- | --- |
| April 2024 (`20240428`) | `240131 130336` | V1.03.24 B01 D31 | V1.4.13 B03 D36 | Text |
| December 2024 | `250102 140024` | V1.03.25 B01 D02 | V1.4.14 B00 D24 | Text |

The first number is the ARM version and the second is the DSP version, so `240131` means 24, B01, D31. The lines above it (`V1.03.06` and `V1.04.06`) are certification versions. They stay the same after an update, which makes it look as if nothing was installed.

## Before you update

- ⚠️ **Turn off every *Slot Sell Enable* switch.** In the April build the same setting controls generator charging. After the update it lets the battery sell to the grid.
- **To sell from the battery after the update**, you have to turn on the Sell switch of each slot. This is new, and it may be why some users found that selling stopped working.
- **If a script or home-automation system switches the inverter on or off**, change it first. See [Modbus changes](#modbus-changes).
- Write down your settings, and check [what a factory reset changes](../README.md#after-a-factory-reset-or-firmware-update).
- Use the ARM and DSP files from the same package, and only the files for your type of screen.

## Added

| Feature | Details |
| --- | --- |
| Selling per time slot | Each time slot has its own Sell switch. It replaces the generator charging switch for the slot |
| AC coupling control | A new menu (*17: AC COUPLE*) and a control routine in the DSP. The April DSP receives the AC coupling settings, but has no routine for them that could be found |
| External AC-coupled inverter | New setting *Ext AC-C*, with the choices *None*, *CT+Meter* and *GTI+CT* |
| External meter | *CT/METER* is now in the system menu, with CT, ACREL-L1 and ACREL-LNA |
| CT self-check | *CT SELF CHECK* and *CT CHECK RESULT* in the maintenance menu, with a pass or fail result for each CT |
| CT ratio on the screen | *CT Ratio* is now in the system menu |
| Backup clock | If the clock chip stops, the inverter notices and keeps the time in software, so schedules keep running |
| Function word 3 | The other switches in [Other Settings - 2](../README.md#34-other-settings---2) are accepted, including the ones that disable grid protection. No trace of those was found in the DSP, so whether they take effect is unconfirmed. Leave them off |

## Changed

| What | April 2024 | December 2024 |
| --- | --- | --- |
| Remote on/off and restart over Modbus | One write | Needs a second write to confirm |
| Commands between the two processors | Sent once | Judging by new fields on both sides, power-off, restart and update commands carry a confirmation, and both processors send a regular sign of life |
| Grid Set after a factory reset | Single-phase | Split-phase |
| Trip table for `CN` | Copy of the US table | Its own table |
| Highest *Grid selling current* | 55 A | 70 A |

## Removed

- Cell voltages and per-battery data of RS485 batteries over Modbus.
- A set of remote energy-management registers (`0x5000` to `0x5009`).
- Firmware updates for one brand of battery through the inverter.

## Not changed

- ⚠️ **A time slot that crosses midnight still switches off the whole schedule.** Split it into two slots.
- Trip and reconnect settings for the 18 [grid standard tables](grid-standard-defaults.md).
- Overload limits.
- The list of alarms and faults.

## Modbus changes

**Remote control.** The April build acts on the first write. The December build does nothing until the second one arrives, and a wrong confirmation cancels the command.

| Command | First write | Confirmation (December only) |
| --- | --- | --- |
| Turn off | `0xAAAA` to `0x1400` | `0xBBBB` to `0x13FE` |
| Turn on | `0x5555` to `0x1400` | `0xBBBB` to `0x13FE` |
| Restart | `0xAAAA` to `0x1401` | `0xBBBB` to `0x13FF` |

**Registers with a new meaning or range**

| Register | April 2024 | December 2024 |
| --- | --- | --- |
| `0x345F` | Generator charging per slot | Selling per slot |
| `0x3428` Grid selling current | 0–550 | 0–700 |
| `0x3479` CT/Meter | 0 only | 0–6 |
| `0x347E` AC coupling | 0–1 | Several values packed together: the terminal is in bits 0 to 2, the external inverter option in bits 3 and 4 |
| `0x3495` Function word 3 | 0–3 | 0–32767 |

**New registers**

| Register | Meaning |
| --- | --- |
| `0x1213`, `0x1214` | Extra version numbers for the ARM and DSP |
| `0x1407`, `0x1408` | DSP sign-of-life counter |
| `0x1410` to `0x1415` | Fault history. Write a block number from 1 to 16 to `0x1410`, then read the alarm code and its start and end times |
| `0x1425` to `0x142D` | Signal recording for fault finding |
| `0x3105` | An additional fault word |
| `0x314F` | Battery capacity reported by the BMS |
| `0x3183` to `0x318A` | Energy from AC-coupled solar: day, month, year and total |
| `0x318B` | Generator energy today |
| `0x31C7` | Grid voltage between L1 and L2 |
| `0x31DB`, `0x31DD` | AC coupling power |
| `0x31FD` | Countdown until the inverter reconnects to the grid |
| `0x3370` to `0x3377` | Insulation resistance of the solar inputs, and the CT self-check result (`0x3374`) |
| `0x32AA` | Details of the last shutdowns |
| `0x337A` to `0x337D` | Warnings and errors at the last shutdown |
| `0x34A0` | CAN speed factor for the BMS |
| `0x34A1` | Rated voltage for a custom grid standard, 220 to 240 V |
| `0x3510` | Clock: 0 is automatic, 1 always uses the software clock |

**Removed registers:** `0x3200` to `0x3290` (RS485 battery cells and packs) and `0x5000` to `0x5009`.

## DSP changes, by name only

The DSP controls the power stage. Its code was not decompiled. This list only shows where functions and variables were added, removed or clearly changed in size, so the effect on the inverter's behaviour is **unconfirmed**.

- **Battery current limits** were largely rewritten, with new reductions for high AC and high load conditions.
- **Generator control** has new handling for low frequency and high voltage, and adjusts the charge current. The lower voltage limit in its constants went from 84 V to 70 V per leg.
- **The zero-export control loop** is about 50 % larger.
- **Grid synchronisation** has a new routine, and parallel slaves follow the master when off-grid.
- **120/208 V three-phase systems** get automatic correction of the phase order.
- **127/220 V grids** are mentioned for the first time.
- **Grid relay checks** have new timers and status values.

## May 2025 release for color-screen models

A package in the same archive, dated August 2025, contains newer files for LNA models with the **color touch screen**. Don't install it on a text-screen model.

- ARM: `hybrid_app_ARM_LNA_R1.03.06_V20325B00D8_HMI_20250514.axf`
- DSP: `HybridInverter8KSNA_v1.4.14.B00D25fac_20250512.out`, one step after the December DSP

By name only, that DSP adds an export limit, hardware protection for the battery stage and more peak shaving logic.

A technician on the forum [reported in June 2025](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-1460173) that a bug can stop the two processors from talking to each other, which shows up as a grid relay or "cell out of balance" alarm. The fix has a release date around late May 2025 or later, so the December build should not have it.

## How this was worked out

| Method | Used for |
| --- | --- |
| Running the firmware's own code in an emulator, for both builds | Time slots, factory reset, remote on/off and restart |
| Comparing tables, menus and names in the ARM files | Settings, defaults, registers, menus and alarms |
| Reading decompiled ARM code | Backup clock |
| Comparing names, sizes and constants in the DSP files | The DSP list and the overload limits |

Nothing here was tested on a real inverter. Files compared: `hybrid_appLNAV1.03.24B01D31_20240401.axf` with `N3Hbw_24A26.axf`, and `HybridInverter8KSNA_v1.4.13.B03D36_20231212.out` with `N3H_24C05dsp.out`. The DSP part of the December version code comes from a forum user's screen after updating.
