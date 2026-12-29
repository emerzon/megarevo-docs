# Firmware changes: April 2024 to December 2024

No official changelog was found for these builds, so this one was made by comparing the firmware files. It covers LNA models with the **text screen and buttons**, such as the EG4 8KEXP-240V and Vestwoods SK-8LNA-A.

Back to the [main parameter guide](../README.md).

> **⚠️ Think twice before installing the December 2024 build.** The owner of the [firmware archive](https://www.dth.net/solar/megarevo/) marks it "do not use", after reports of shutdowns with an over-power warning and trouble selling to the grid. Nothing in this comparison explains the shutdowns: the off-grid overload limits are the same in both builds. Update only if you need something listed here.

## Which version do you have?

On the inverter's screen, open **USER > INQUIRE > FIRMWARE** and look at the **last line**. It looks like a date, but it is the version.

| Build | Last line | ARM version | DSP version | Screen type |
| --- | --- | --- | --- | --- |
| April 2024 (`20240428`) | `240131 130336` | V1.03.24 B01 D31 | V1.4.13 B03 D36 | Text |
| December 2024 | `250102 140024` | V1.03.25 B01 D02 | V1.4.14 B00 D24 | Text |

The first number is the ARM version and the second is the DSP version, so `240131` means 24, B01, D31. The lines above it (`V1.03.06` and `V1.04.06`) are certification versions. They stay the same after an update, which makes it look as if nothing was installed.

## Before you update

- ⚠️ **Turn off every *Slot Sell Enable* switch.** In the April build the same setting controls generator charging. After the update it lets the battery sell to the grid.
- **To sell from the battery after the update**, you have to turn on the Sell switch of each slot. In April every slot sells, so this may be why some users found that selling stopped working.
- ⚠️ **If you use the *Forced Off-grid* work mode, plan for its loss.** The December build ignores it and connects to the grid.
- **If a script or home-automation system switches the inverter on or off**, change it first. See [Modbus changes](#modbus-changes).
- Write down your settings, and check [what a factory reset changes](../README.md#after-a-factory-reset-or-firmware-update).
- Use the ARM and DSP files from the same package, and only the files for your type of screen.

## Added

| Feature | Details |
| --- | --- |
| Selling per time slot | Each time slot has its own Sell switch. It replaces the generator charging switch for the slot |
| AC coupling control | A new menu (*17: AC COUPLE*) and a control routine in the DSP. In April the settings don't reach the DSP, which has no code for them |
| External AC-coupled inverter | New setting *Ext AC-C*, with the choices *None*, *CT+Meter* and *GTI+CT* |
| External meter | *CT/METER* is now in the system menu, with CT, ACREL-L1 and ACREL-LNA |
| CT self-check | *CT SELF CHECK* and *CT CHECK RESULT* in the maintenance menu, with a pass or fail result for each CT |
| CT ratio on the screen | *CT Ratio* is now in the system menu |
| Backup clock | If the clock chip stops, the inverter notices and keeps the time in software, so schedules keep running |
| Function word 3 | The other switches in [Other Settings - 2](../README.md#34-other-settings---2) are accepted. Several of them don't do anything, including the ones meant to disable grid protection. Leave those off |
| L2 current transformer | *L2 Reverse connection* reverses its direction in software. The April build can't do that |
| Lead-acid cut-off on grid, generator ramp | *Grid Support Volts*, *Eod Hyst* and *Generator ramp Enable* now work. The April build ignores them |

## Changed

| What | April 2024 | December 2024 |
| --- | --- | --- |
| Remote on/off and restart over Modbus | One write | Needs a second write to confirm |
| Commands between the two processors | Sent once | Judging by new fields on both sides, power-off, restart and update commands carry a confirmation, and both processors send a regular sign of life |
| Grid Set after a factory reset | Single-phase | Split-phase after a reset on the inverter's screen. A reset in the app keeps your setting |
| Trip table for `CN` | Copy of the US table | Its own table |
| Highest *Grid selling current* | 55 A | 70 A |
| ⚠️ *Forced Off-grid* work mode | Works | Gone. The inverter runs in Self Consume and **stays on the grid** |
| Selling in Sell First mode | Every time slot sells, down to its target | Only slots with the Sell switch on |
| *CT inversely* | Works only with the single-phase setting | Reverses the L1 CT with every setting |
| Insulation test of the solar wiring | When solar returns more than 2 hours after the last test | About every 45 days. The code intends 30 days, but receives a wrong value |
| Solar voltage while exporting is allowed | No extra limit | Limited to 425 V, because of the same wrong value |
| *Grid Over Load* warning, 8 kW models | At once above 105 % per leg | Above 150 % after 60 s, or 170 % after 20 s |
| Leaving the grid (custom standards) or the generator when it is outside Vac/Fac Min/Max | After 7 cycles | After 50 cycles |
| Frequency limits loaded by the app | `Custom` 42–58 Hz, `JPN` 48–65 Hz | `Custom` 45–55 Hz, `JPN` 55–65 Hz |
| Highest discharge current of 12 kW models | 190 A | 210 A |
| Silence until a CAN battery counts as lost | 10 s | 20 s |
| *Inv short* alarm, voltage per leg | Below 70 V | Below 34 V |

## Removed

- Cell voltages and per-battery data of RS485 batteries over Modbus.
- A set of remote energy-management registers (`0x5000` to `0x5009`).
- Firmware updates for one brand of battery through the inverter.

## Not changed

- ⚠️ **A time slot that crosses midnight still switches off the whole schedule.** Split it into two slots.
- Trip and reconnect settings for the 18 [grid standard tables](grid-standard-defaults.md).
- Off-grid overload limits.
- Most of the [settings that do nothing](firmware-behavior.md#settings-that-do-nothing).
- A 60 Hz generator [still needs a higher *Fac Max*](firmware-behavior.md#generator).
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

## Other DSP changes

The DSP controls the power stage. [What the firmware really does](firmware-behavior.md) describes how both builds behave. The changes below were only found by comparing names, sizes and constants, so their effect is **unconfirmed**.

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

By name only, that DSP adds an export limit and hardware protection for the battery stage. Running its code showed that grid peak shaving and the generator's own voltage and frequency limits now work.

The ARM file contains no menus for the text screen, so a text-screen model would most likely show nothing.

A technician on the forum [reported in June 2025](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-1460173) that a bug can stop the two processors from talking to each other, which shows up as a grid relay or "cell out of balance" alarm. The fix has a release date around late May 2025 or later, so the December build should not have it.

## How this was worked out

| Method | Used for |
| --- | --- |
| Running the ARM's code in an emulator, for both builds | Time slots, factory reset, remote on/off and restart, frequency limits |
| Running the DSP's code in an emulator, for both builds | Selling, forced off-grid, CT direction, insulation test, overload, disconnection times, current limits |
| Comparing tables, menus and names in the ARM files | Settings, defaults, registers, menus and alarms |
| Reading decompiled code | Backup clock, lead-acid cut-off, generator ramp |
| Comparing names, sizes and constants in the DSP files | The list of other DSP changes |

Nothing here was tested on a real inverter. Files compared: `hybrid_appLNAV1.03.24B01D31_20240401.axf` with `N3Hbw_24A26.axf`, and `HybridInverter8KSNA_v1.4.13.B03D36_20231212.out` with `N3H_24C05dsp.out`. The DSP part of the December version code comes from a forum user's screen after updating.
