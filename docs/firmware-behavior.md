# What the firmware really does

The manuals leave many questions open. This page answers some of them from the firmware itself. It covers LNA models with the **text screen and buttons**, such as the EG4 8KEXP-240V and Vestwoods SK-8LNA-A, in two builds: **April 2024** (`20240428`) and **December 2024**. [Which build do you have?](firmware-changelog.md#which-version-do-you-have)

Back to the [main parameter guide](../README.md). See also [alarm messages and what triggers them](alarms.md).

> **⚠️ Nothing here was tested on a real inverter.** Other models and builds can behave differently. Don't rely on this page for safety or for your utility agreement.

Each statement is marked with how it was checked:

- **Run**: the firmware's own code was executed in an emulator with these inputs.
- **Read**: taken from the decompiled code, but not executed.

**On this page:** [Settings that do nothing](#settings-that-do-nothing) · [Settings that surprise](#settings-that-surprise) · [Modes and time slots](#modes-and-time-slots) · [Generator](#generator) · [Limits and timing](#limits-and-timing) · [Batteries over CAN](#batteries-over-can) · [Arc faults and failed fans](#arc-faults-and-failed-fans) · [Saving settings over Modbus](#saving-settings-over-modbus) · [Still open](#still-open) · [How this was worked out](#how-this-was-worked-out)

## Settings that do nothing

The inverter shows and stores these settings, but they change nothing. Leave them at their defaults, because a later build may start to use them.

| Setting | April 2024 | December 2024 | Checked |
| --- | --- | --- | --- |
| ⚠️ Work Mode 3, *Forced Off-grid* | Works | **Becomes Self Consume, so the inverter stays on the grid** | Run |
| Forced OffGrid (app switch) | No effect | No effect | Run, read |
| LVRT enable, HVRT enable | No effect | No effect | Run |
| Ban Fast Check of Grid Voltage | No effect | No effect | Read |
| 10Min Over Volt | No effect. With `AU`, `AU-W` and `NZ` the check is always on | Same | Read |
| lockinPwr, lockoutPwr | No effect | No effect | Run |
| Overfrequency recovery dead band | No effect | No effect | Read |
| GEN Voltage Low/High, GEN Frequency Low/High | No effect. [Other limits apply](#generator) | Same | Run |
| GEN WarmupTime | Always 60 s | Always 60 s | Run |
| GEN Stop PowerRatio, and its confirmation and stop times | Always 100 %, which switches the function off | Same | Run, read |
| Generator ramp Enable | No effect | Works | Read |
| Grid Peak Shaving: switch, power and hours | No effect | No effect | Read |
| AC Couple settings | No effect | Work, except *AC Couple Trip Frequency* | Run, read |
| Grid Support SOC, Grid Chg End Soc | No effect | No effect | Read |
| Restar Soc | No effect | No effect | Run |
| Grid Support Volts, Eod Hyst (lead-acid) | No effect | Work | Read |
| AC charge power (`0x348C`) | No effect | Only with an RS485 battery that uses protocol version 1, in Bat Priority or a Peak Shift charge window | Read |
| Lithium charge voltage, cut-off, over-voltage and capacity for use without a BMS (`0x342C`–`0x342F`) | No effect | No effect | Run |
| DSP debug 485 (weak-grid mode) | No effect | No effect | Run, read |
| Test Cmd2-Bit3 | Goes to a part of the DSP that was not analysed | No effect | Read |
| Test Cmd2-Bit8 (2× overload) | No effect | No effect | Run |
| Cei Eps Mutex | Not accepted | No effect | Run |
| 208V 3Ph wiring check Prohibited | Not accepted | No effect | Read |
| Test Cmd3-Bit5 to Bit10 | Not accepted | No effect: they don't switch off any grid protection | Run |

In the May 2025 build for color-screen models, the peak shaving switch and the generator limits do have an effect (run).

⚠️ **To take the inverter off the grid, use the grid breaker**, not a setting.

## Settings that surprise

| Setting | What it really does | Checked |
| --- | --- | --- |
| ⚠️ CT inversely | **April:** works only when Grid Set is *Single Phase*, and only for L1. On a split-phase system it does nothing, so turn the CT around by hand. **December:** reverses the L1 CT only | Run |
| L2 Reverse connection | December only: reverses the L2 CT | Run |
| CT self check | December only: charges the battery from the grid at 20 A for 10 s per CT, and looks at the direction of the current | Read |
| Slot Power | Limits only **discharging**. Charging from solar or the grid ignores it, so use *Bat Charge Current* for that. At 0 W the battery doesn't discharge | Run |
| Vac Min/Max, Fac Min/Max | Also the limits for a running [generator](#generator), with every grid standard | Run |
| GEN Stop2 SOC | Stops the generator at this charge while solar is producing. Used only with an RS485 battery whose *485 BMS Version* is 1 | Run |
| ⚠️ Test Cmd2-Bit5 | Doubles the scale of the measured load current. If it is on by mistake, the inverter reports *Over Load* at half the real load | Run |
| BMS Aux manage | For RS485 batteries. Lets the inverter tell the battery to switch off its discharging, when the battery is low and there is no grid or solar. In December also to allow charging again | Read |
| Aux Load Soc On/Off, Aux Load Vol On/Off | Switch the second load output (`Load2`): on above the first value, off below the second. SOC with a lithium battery on CAN, voltage with lead-acid | Read |
| Power Factor | A positive value injects reactive power, as the Volt-VAR curve does at low voltage. A negative value absorbs it | Run |
| Reactive Power | Percent of the inverter's rated power | Run |
| PV Input Type, *two pairs* | Inputs 1 and 2 are one pair, 3 and 4 the other | Run |
| American Standard Classification | Only chooses which trip settings are loaded. The DSP never learns the class | Run |

## Modes and time slots

| Situation | April 2024 | December 2024 | Checked |
| --- | --- | --- | --- |
| Sell First, slot's Sell switch off | No such switch, see next row | The battery charges first. Only the rest is exported | Run |
| Sell First, slot's Sell switch on, charge above the target | **Every slot does this:** exports up to *Grid Export Limit*, with battery power if solar isn't enough | Same, in slots with Sell on | Run |
| Same, charge at or below the target | The battery charges first | Same | Run |
| Outside every slot, or Time of Use off | The battery charges from solar, but never discharges while the grid is up | Same | Run |
| Lithium battery without a BMS connection | The battery never discharges while the grid is up | Same | Run |
| Slot with Grid Charge on, target 50 %, margin 5 % | Grid charging starts below 45 % and stops at 50 %. Discharging starts above 55 % and stops at 50 % | Same | Run |
| Slot with Grid Charge off, target 50 % | The margin is ignored: discharges down to 50 % and starts again above it | Same | Run |

Exporting depends on the mode in the same way in both builds (run): *Sell First* always may, *Zero Export* never does, and *Limited Consumption* and the basic work modes follow *Sell Enable*.

### Storing only the solar power that would be lost

This is for a solar array that can produce more than the inverter can put out, for example 11 kW of sunshine on an 8 kW inverter. The goal is to export first and charge the battery only with the excess. It **needs the December 2024 build**, because in April every slot also sells from the battery at night.

- Advance Work Mode: *sell first*. Time of Use Enable: on.
- Grid Charge Enable and Bat Priority: off.
- Bat Charge Current: high enough for the excess, for example 100 A for about 5 kW. Check your battery's limit.
- **Grid Export Limit: a little less than the inverter's rating minus your home's midday load.** For example 7000 W on an 8 kW model, if the home uses less than 1000 W at midday.

| Slot | Time | Target | Power | Sell | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | 00:00–06:00 | 25 % | 3000 W | Off | The battery runs the home |
| 2 | 06:00–17:00 | 20 % | **0 W** | **On** | Exports first. The battery takes only the excess |
| 3 | 17:00–23:59 | 25 % | 4000 W | Off | The battery runs the home |

The export limit is what makes this work. The battery only gets power when *Grid Export Limit* plus the home's load is **below** the inverter's rating. At or above it, the inverter cuts solar production instead (run).

Passing these settings through both processors was run. A simple model of one sunny day, with 12 kW peak and the firmware's own code in control, gave these losses:

| Battery | Sell First without time slots | With this setup |
| --- | --- | --- |
| 20 kWh | 17.7 kWh lost | 6.9 kWh lost |
| 40 kWh | 17.7 kWh lost | 0.6 kWh lost |

## Generator

⚠️ **For a 60 Hz generator, raise *Fac Max* above 60 Hz**, for example Fac Min 57 Hz and Fac Max 63 Hz ([section 10](../README.md#10-grid-settings---custom-when-grid-standardcustom)). This is why (run, both builds):

1. The inverter first waits until the generator port has shown a normal voltage for 60 seconds. Normal means 140–320 V between L1 and L2 (168–320 V in April).
2. From then on, it checks the generator against **Vac Min, Vac Max, Fac Min and Fac Max**, whatever the grid standard is. It ignores the GEN voltage and frequency limits in section 24.
3. **The factory value of Fac Max is 60.00 Hz, and a generator at 60.00 Hz or more is refused.** Many generators run a little faster than that with a light load.

More details:

- **A factory reset brings back 60.00 Hz** (run). Selecting `US` again while it is already selected changes nothing.
- With the `US` and `SA` standards, these four settings don't affect the utility grid, which uses the trip settings in sections 12 and 13. **With `Custom` or `JPN` they do**, so don't widen them there without your utility's approval (run).
- ⚠️ **GEN Connect to Grid Input replaces your grid standard's limits** with these four settings, even when GEN Enable is off (run). Turn it on only if the generator really is on the grid port.
- The inverter leaves the generator after 50 cycles outside the limits (0.8 s), or 7 cycles in April (0.1 s). To be accepted again, the generator has to come 0.5 Hz and 10 V inside them (run).
- The December build also gives up the generator below 52 Hz on 60 Hz systems, or 43 Hz on 50 Hz systems. That is a sign of overload (run, read).
- The May 2025 build for color-screen models works the other way round: it uses the GEN limits (run). Setting both does no harm.

## Limits and timing

### Overload

Off-grid, in percent of **each leg's** share: 4 kW per leg on an 8 kW model. One overloaded leg is enough. Same in both builds (run).

| Load on a leg | Time until it switches off |
| --- | --- |
| Up to 105 % | No limit |
| 105–110 % | 60 s |
| 110–120 % | 30 s |
| 120–160 % | 10 s |
| Above 160 % | 0.8 s |

- **The battery current can also cause *Over Load* off-grid:** above 221 A after 30 s, 272 A after 10 s and 340 A after 0.7 s on an 8 kW model (run, both builds).
- **Loads fed through from the grid (*Grid Over Load*):** the December build warns above 150 % after 60 s and above 170 % after 20 s. On 10 kW models the limits are 120 % and 140 %. The April build warns at once above 105 % (run). It is only a warning, and the DSP doesn't disconnect because of it (read).

### Battery

Highest battery current the DSP allows. The manual [lists more](../README.md#3-battery-settings---normal) for some models. Your battery and settings can lower it further.

| Model | Charge | Discharge | Checked |
| --- | --- | --- | --- |
| 5 kW | 110 A | 110 A | Run |
| 6, 7.6 and 8 kW | 170 A | 170 A | Run |
| 8 kW, RS485 battery with *485 BMS Version* 1 | 190 A | 190 A | Read |
| 10 kW | 190 A | 190 A | Run |
| 12 kW | 190 A | 210 A (April: 190 A) | Run |

- **A lithium battery counts as full** after 20 minutes within 0.5 V of the charge voltage and below 0.5 A. Charging starts again after it has been 2.5 V below the charge voltage for 60 seconds (run).
- **Wake Up** starts when the battery reads below 39 V (read). The inverter waits 60 seconds, or 120 seconds when there is solar too, and then tries for about a minute and a half. The next attempt comes an hour later (run).

### Solar

- **Each MPPT delivers at most 3600 W and 14 A**, on every LNA size (run). By the inverter's own measurement, two inputs together give about 7.2 kW and all four up to 14.4 kW. One forum user reported about 7.5 kW from two.
- An input counts as lost below 80 V and comes back at 120 V (run).
- **There is no scan for partial shading.** With a shaded string that had a small peak of 1500 W and a larger one of 2300 W, the tracking stayed at the small one (run), and the code contains no search for other peaks (read).
- An input that gives less than 150 W for 30 seconds restarts its tracking. This is normal at dawn and dusk (run).
- **Insulation test:** the April build repeats it when solar returns more than 2 hours after the last test, so usually every morning. Without a grid, 24 hours must have passed. The December build waits about **45 days** (run). The code intends 30 days, but the ARM sends an unrelated value where the DSP expects the interval.
- The same mix-up in the December build limits the panel voltage to 425 V while the inverter may export (run).

### Temperature

- Power goes down from 75 °C at the heatsink, by 7.5 % for each degree. The inverter stops at 80 °C on the inverter side or 85 °C on the battery side, and starts again 10 °C lower (run).
- The fans speed up with battery and inverter current. They run at full speed from 70 °C on the battery side, 68 °C on the inverter side or 65 °C inside the case (run).

## Batteries over CAN

The inverter tries five protocols in turn, 5 seconds each: Pylontech, Alpha ESS, DLG, Fortress and WECO (run).

For **Pylontech**, the most common one, the battery must send all of `0x351`, `0x355`, `0x356`, `0x359` and `0x35C`. If one of them is missing, the inverter never accepts the battery. `0x373` is optional. The link is accepted after 5 seconds. It is lost after 20 seconds of silence, or after 10 seconds in the April build (run).

`CAN_BMSID` changes details of that protocol (run):

| CAN_BMSID | Difference |
| --- | --- |
| 0 | None. Permission to charge and discharge comes from `0x35C` |
| 1 | Needs only `0x351`, `0x355` and `0x356`. A current limit of 0 blocks that direction. Reads the battery voltage in steps of 0.1 V instead of 0.01 V |
| 2 | Reads the battery voltage in steps of 0.1 V |
| 3 | A current limit of 0 blocks that direction. Charging is allowed again only at 98 % or less |
| 4 | Charging stops only when the inverter measures too high a voltage at 95 % or more. A discharge limit of 0 blocks discharging |
| 5 | December only. Charging stops at 100 % or at a charge limit of 0, and is allowed again 2 points lower. A discharge limit of 0 blocks discharging |
| 6 | December only. Like 5, but discharging is always allowed |

In the April build, 5 and 6 behave like 0.

## Arc faults and failed fans

⚠️ **Don't count on the inverter to report either of these.** Both were read from the code, and the effect on the DSP was also run:

- **Arc fault:** *ARC Enable* makes the inverter ask an external arc detector over a serial line. If the detector reports an arc, the ARM passes it on and the DSP stores it, but no code was found that stops the inverter or shows an alarm. If your electrical code requires arc-fault protection, use a certified device that disconnects by itself.
- **Failed fan:** the ARM passes the fan's fault signal to the DSP, which ignores it. No alarm appears. The inverter only gets hotter and reduces its power, so check the fans from time to time.

The DSP of the May 2025 build for color-screen models does the same.

## Saving settings over Modbus

- ⚠️ **Many settings are saved to the memory chip on every write, even if the value stays the same** (run). This applies to function word 2 (`0x3445`) and to the settings from `0x3400` to `0x342B`, except `0x340C`, `0x3427` and `0x3428`. *Work Mode*, *Bat Charge Current* and *Grid Export Limit* are among them.
- The other settings, such as the time slots, are saved only if the value changes. The May 2025 build for color-screen models treats all settings this way (run).
- There is no way to change a setting without saving it (read). Memory chips wear out, so an automation should write a value only when it has to change, and not every few seconds.

## Still open

The firmware doesn't answer these:

- Why some users see over-power shutdowns with the December 2024 build. The off-grid overload limits are the same as in April. *Test Cmd2-Bit5* switched on by mistake would cause them.
- The short export bursts that some users report in *Limited Consumption*.
- How well AC coupling works in practice.
- The modes of G2 and H3 models, which use other firmware.

## How this was worked out

Megarevo ships its firmware files with function and variable names. The ARM code was read with [zword](https://github.com/sai2fast/zword). For the DSP, a decompiler and an emulator were written for this project and checked against the files: every instruction was recognized, and every branch leads to the start of an instruction. The emulator was also [compared with two other descriptions of the processor](../tools/docs/comparison.md).

For **Run** results, the original code was executed with chosen inputs, and for settings the whole way from the ARM's memory to the DSP. For the settings that do nothing, every DSP function was also searched for code that reads them.

The [firmware tools](../tools/README.md) repeat the **Run** results with one command. You can also use them on a firmware version that isn't covered here.

| Processor | April 2024 | December 2024 |
| --- | --- | --- |
| ARM | `hybrid_appLNAV1.03.24B01D31_20240401.axf` | `N3Hbw_24A26.axf` |
| DSP | `HybridInverter8KSNA_v1.4.13.B03D36_20231212.out` | `N3H_24C05dsp.out` |

Some points were also checked in the May 2025 build: `HybridInverter8KSNA_v1.4.14.B00D25fac_20250512.out` for the DSP and `hybrid_app_ARM_LNA_R1.03.06_V20325B00D8_HMI_20250514.axf` for the ARM. No Megarevo code is reproduced here.
