# Megarevo Inverter Setup Parameters

This repository documents the setup parameters of Megarevo R-Series hybrid inverters and their rebranded versions, such as the EG4 Electronics EG4 8KEXP-240V and the Vestwoods SK-8LNA-A. The goal is a clear explanation of each parameter and how it affects the inverter.

The parameter names are the ones shown in the SolarMan app, in Remote Control or Local Mode.

> **⚠️ Before you change anything**
>
> - Grid settings (sections 8 to 20 and 34) are usually fixed by your utility agreement. Changing them can break that agreement or make the inverter unsafe to connect. Ask your utility or installer first.
> - Settings marked ⚠️ can switch off a protection, damage a battery or export power when you don't expect it.
> - Write down or export your current values before you start. SolarMan can export them to a spreadsheet.
> - Never copy a full set of values from another inverter. Some of them depend on the hardware.

**Reference tables:** [factory defaults for each grid standard](docs/grid-standard-defaults.md) · [Modbus registers for the settings](docs/modbus-registers.md) · [firmware changelog](docs/firmware-changelog.md)

**From the firmware itself:** [what it really does, and which settings do nothing](docs/firmware-behavior.md) · [alarm messages and what triggers them](docs/alarms.md) · [tools to check a firmware file yourself](tools/README.md)

## Table of Contents

**Start here:** [Which inverters this covers](#which-inverters-this-covers) · [Finding the settings](#finding-the-settings) · [Reading the tables](#reading-the-tables) · [How the operating modes fit together](#how-the-operating-modes-fit-together) · [After a factory reset or firmware update](#after-a-factory-reset-or-firmware-update)

1. [Basic Settings](#1-basic-settings)
2. [Basic Settings - 2](#2-basic-settings---2)
3. [Battery Settings - Normal](#3-battery-settings---normal)
4. [Battery Settings - Lithium](#4-battery-settings---lithium)
5. [Battery Settings - Lithium - 2](#5-battery-settings---lithium---2)
6. [Battery Settings - Lead-Acid](#6-battery-settings---lead-acid)
7. [Battery Settings - Lead-Acid - 2](#7-battery-settings---lead-acid---2)
8. [Grid Settings - Normal](#8-grid-settings---normal)
9. [Grid Settings - Normal 2](#9-grid-settings---normal-2)
10. [Grid Settings - Custom (When Grid Standard=Custom)](#10-grid-settings---custom-when-grid-standardcustom)
11. [Grid Settings - Connect Parameters](#11-grid-settings---connect-parameters)
12. [Grid Settings - Voltage Protect](#12-grid-settings---voltage-protect)
13. [Grid Settings - Frequency Protect](#13-grid-settings---frequency-protect)
14. [Grid Settings - PU Curve](#14-grid-settings---pu-curve)
15. [Grid Settings - PF Curve](#15-grid-settings---pf-curve)
16. [Grid Settings - Reactive Type](#16-grid-settings---reactive-type)
17. [Grid Settings - QU Curve](#17-grid-settings---qu-curve)
18. [Grid Settings - PQ Curve](#18-grid-settings---pq-curve)
19. [Grid Settings - Voltage Ride-through](#19-grid-settings---voltage-ride-through)
20. [Grid Settings - Detection Protection](#20-grid-settings---detection-protection)
21. [Other Settings](#21-other-settings)
22. [Peakshift Settings](#22-peakshift-settings)
23. [Parallel Set](#23-parallel-set)
24. [Generator Set](#24-generator-set)
25. [Generator Set - 2](#25-generator-set---2)
26. [Advanced Work Mode - Normal (L1,H1,LNA)](#26-advanced-work-mode---normal-l1h1lna)
27. [Advanced Work Mode - Normal (L1,H1,LNA) - 2](#27-advanced-work-mode---normal-l1h1lna---2)
28. [Advanced Work Mode - Normal (G2,H3)](#28-advanced-work-mode---normal-g2h3)
29. [Advanced Work Mode - Time Slot](#29-advanced-work-mode---time-slot)
30. [Advanced Work Mode - Time Slot - 2](#30-advanced-work-mode---time-slot---2)
31. [AC Couple](#31-ac-couple)
32. [Battery Energy Management (Custom)](#32-battery-energy-management-custom)
33. [Battery 485 Communication Parameter (Custom)](#33-battery-485-communication-parameter-custom)
34. [Other Settings - 2](#34-other-settings---2)
35. [Operational Modes (Custom)](#35-operational-modes-custom)
36. [Remaining App Screens](#36-remaining-app-screens)
37. [Settings Not Shown in the App](#37-settings-not-shown-in-the-app)

[Firmware Notes](#firmware-notes) · [Still Unconfirmed](#still-unconfirmed) · [Glossary](#glossary) · [Sources](#sources)

---

## Which inverters this covers

The letters at the end of the model name tell you the family. In `R8KLNA`, `8K` is the power in kW and `LNA` is the family.

| Code | Output | Battery |
| --- | --- | --- |
| `LNA` | North American split-phase (120/240 V) | Low voltage, 48 V |
| `L1` | Single-phase | Low voltage, 48 V |
| `H1` | Single-phase, or split-phase for North America | High voltage |
| `H3` | Three-phase | High voltage |
| `G2` | Not identified | |

Most of this guide was checked against the LNA family. The EG4 8KEXP-240V and Vestwoods SK-8LNA-A are LNA models. Forum users also report the same hardware under the Amensolar, Bluesun, GSL and Renogy X names.

## Finding the settings

**In the SolarMan app.** Remote Control works through the internet when the Wi-Fi logger is online. Local Mode connects by Bluetooth: open *Local mode* from the home page and scan or type the serial number printed on the logger. Local Mode works without internet.

**On the inverter's screen.** Not every setting is available there.

Some menus ask for a password. The manuals give these defaults:

| Where | Settings | Maintenance |
| --- | --- | --- |
| SK-8LNA-A and EG4 8KEXP (text screen with buttons) | `00000` | `99999` |
| Newer LNA models (touch screen) | `11111` | `12121` |
| SolarMan app, Grid Settings | `00000` | |

## Reading the tables

- **Range** is what the app offers. One app serves every model, so the range is often wider than your inverter accepts.
- **Default** is the factory value for an 8 kW LNA model in firmware build 20240428. Power defaults follow the inverter's rating.
- **⚠️** marks a setting that can switch off a protection, damage equipment or export power unexpectedly.
- **No effect** means that both 2024 builds for text-screen LNA models ignore the setting. This was found by reading and running their code, not by a test on a real inverter. [Details](docs/firmware-behavior.md#settings-that-do-nothing)
- **Unconfirmed** means no manual, protocol document or firmware evidence was found. The description is an educated guess.

## How the operating modes fit together

Two settings decide how the inverter behaves, and one overrides the other.

**Advance Work Mode** ([section 26](#26-advanced-work-mode---normal-l1h1lna)) comes first. If it is *disabled*, the basic **Work Mode** applies:

| Work Mode | What solar power does first | When the battery discharges on grid |
| --- | --- | --- |
| Self Consume | Loads, then battery, then grid | Whenever solar can't cover the loads |
| Peak Shift | Follows the charge and discharge windows in [section 22](#22-peakshift-settings) | Only in the discharge windows |
| Bat Priority | Battery, then loads, then grid | It doesn't. The grid covers the loads |

If Advance Work Mode is *anything else*, **Work Mode is ignored**:

| Advance Work Mode | Older name | Exports to the grid? | What it does |
| --- | --- | --- | --- |
| Sell First | | Always. Sell Enable is ignored | Sells solar power, and battery power too if a time slot allows it. [Which comes first](docs/firmware-behavior.md#modes-and-time-slots), the battery or the grid, depends on the slot and the firmware build |
| Limited Consumption (limit grid consumption) | `SFC SellEn` | Only if Sell Enable is on | Runs the home from solar and battery, measured by the CTs. The grid covers the first *CT Limit Power* watts |
| Zero Export | `SFC SellDis` | No. Sell Enable is ignored | Same, but limits solar production to avoid export |

Two things catch people out:

- **Turn on Time of Use when you use an Advance Work Mode.** With it off, the battery charges first and does not discharge while the grid is connected. Megarevo's manual says so, and the firmware does the same. This also applies at times that no slot covers.
- ⚠️ **Zero export is not guaranteed.** The SK-8LNA-A and EG4 manuals say some power may still reach the grid, especially during surges. If your agreement forbids any export, don't rely on this setting alone.

## After a factory reset or firmware update

A factory reset keeps the Grid Standard but changes other settings. Check these before you reconnect the grid:

- ⚠️ **Grid Set** ([section 8](#8-grid-settings---normal)). Build 20240428 resets it to *single-phase*, which is wrong for a 120/240 V home. In the December 2024 build, a reset on the inverter's screen sets split-phase, and a reset in the app keeps your setting.
- **Bat Charge Current** ([section 3](#3-battery-settings---normal)) goes back to 25 A, which makes charging very slow.
- **Fac Max** ([section 10](#10-grid-settings---custom-when-grid-standardcustom)) goes back to 60.00 Hz, which [shuts out a 60 Hz generator](#24-generator-set).
- **CT Ratio** ([section 1](#1-basic-settings)) goes back to 1000.

After a firmware update, forum users recommend a full shutdown: switch off solar, grid and battery, wait until the lights on the control board go out, then start again.

---

## 1. Basic Settings

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Work Mode | Self Consume, Peak Shift, Bat Priority | Self Consume | The basic operating mode. Ignored unless Advance Work Mode is disabled. See [operating modes](#how-the-operating-modes-fit-together) |
| PV Input Type | Independent, Parallel, CV, two pairs | Independent | How the solar inputs are tracked. See below |
| EPS/Backup Enable | on/off | On | Lets the battery supply the backup (LOAD) output when both grid and solar are down |
| ⚠️ Sell Enable | on/off | On | Allows export to the grid. *Sell First* mode overrides it to on, *Zero Export* to off. The inverter stores the opposite value, called "anti-reflux" or "anti-reverse" on its screen |
| CT Ratio | 0–30000 (inverter accepts 1000–30000) | 1000 | The turns ratio of your current transformers. Enter `1000` for the 1000:1 CTs supplied with the 8K models. The manual for the newer LNA 5–10K P5 series gives 2000:1, so check the label on yours |
| Language | | English | Language of the inverter's screen |
| Current Time | | | The inverter's clock. Peak Shift and Time of Use depend on it, so check it after daylight saving changes |
| Week | | | Day of the week, used with the time-of-use weekday setting in [section 37](#37-settings-not-shown-in-the-app) |

**PV Input Type**

- *Independent*: each solar input has its own string. This is the normal choice.
- *Parallel*: all inputs are wired to the same string or array, and the inverter treats them as one. Setting *Independent* with parallel wiring makes the inputs share power unevenly.
- *Two pairs* (`2PARAL` on screen, `PV2+2` in the protocol, LNA only): inputs work in two parallel pairs, 1+2 and 3+4.
- *CV*: for a constant-voltage source instead of solar panels.

The firmware limits each solar input to 3600 W and 14 A, on every LNA size.

## 2. Basic Settings - 2

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| CT/Meter | CT, Meter | CT | Whether grid power is measured by the current transformers or by an external meter on RS485. Megarevo's protocol lists CHINT and ACREL meters. Build 20240428 only accepts *CT*. The December 2024 build adds meters |

## 3. Battery Settings - Normal

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Bat-Type | DC Source, Lead-Acid, Lithium | Lithium | Decides which battery settings apply. *Lithium* uses state of charge (SOC) from the battery's BMS. *Lead-Acid* uses voltages, and also suits a lithium battery without BMS communication. *DC Source* is not explained in the manuals |
| BMS Host | CAN, 485 | CAN | The cable protocol between inverter and battery. It must match the battery |
| Bat Charge Current | 1–210 A | **25 A** | The most current used to charge the battery from solar and the grid. Raise it to suit your battery and model. Generator charging has its own limit in section 24 |
| Bat DisCharge Power Scale | 0–100 % | 100 % | Limits battery discharge while on grid, as a percentage of the inverter's rating. At 0 % the battery is not used on grid |

Largest battery currents. The manual and the firmware don't agree, so stay within the lower value:

| Model | Charge, manual | Discharge, manual | Charge and discharge, firmware |
| --- | --- | --- | --- |
| R5KLNA | 120 A | 120 A | 110 A |
| R6KLNA | 135 A | 135 A | 170 A |
| R7K6LNA, R8KLNA | 190 A | 190 A | 170 A. 190 A with an RS485 battery whose *485 BMS Version* is 1 |
| R10KLNA | 190 A | 210 A | 190 A |

## 4. Battery Settings - Lithium

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Bat On-Grid DOD | 10–100 % | 80 % | How much of the battery may be used while the grid is connected |
| Bat Off-Grid DOD | 10–100 % | 80 % | The same, during an outage |
| OnGrid EodHyst | 0–100 % | 5 % | How far the battery must recharge before it may discharge again, on grid |
| OffGrid EodHyst | 0–100 % | 20 % | The same, during an outage |
| Wake Up Enable | on/off | Off | Tells a battery that has shut itself off to reconnect so it can be charged. Not all batteries support it. The first attempt comes after 1 to 2 minutes, the next ones an hour apart. **Turn it off again once the battery is awake**, or it disturbs normal operation |

**DOD counts down from full.** It is the share you may *use*, not the charge that remains:

- The battery stops discharging at `100 % − DOD`.
- It may discharge again at `100 % − DOD + EodHyst`.

With an on-grid DOD of 80 % and a hysteresis of 5 %, the battery stops at 20 % SOC and resumes at 25 %.

**To keep a reserve for outages**, set the on-grid DOD lower than the off-grid DOD. For example, 60 % on grid and 90 % off grid stops at 40 % in normal use and keeps the energy between 40 % and 10 % for an outage.

## 5. Battery Settings - Lithium - 2

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| CAN_BMSID | 0–30000 | 0 | Only needed for lithium batteries with certain CAN protocols. Leave it at 0 unless the battery supplier gives you a value. [What each value changes](docs/firmware-behavior.md#batteries-over-can) |

## 6. Battery Settings - Lead-Acid

These apply when Bat-Type is *Lead-Acid*.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Lead-acid Bat Capacity | 50–2000 Ah | 100 Ah | Size of the battery bank. It also caps the charge current at 20 % of this number, so 100 Ah allows only 20 A |
| ⚠️ Lead-acid Bat Float Volts | 50–620 V | 55.0 V | Voltage that keeps a full battery topped up. Set it below the absorption voltage |
| ⚠️ Lead-acid Bat Max V | 51–620 V | 58.0 V | Over-voltage protection: charging stops here |
| ⚠️ Lead-acid Bat Min V | 40–500 V | 43.0 V | Discharge stops here |

⚠️ **The app's voltage ranges cover high-voltage models.** The 48 V LNA models, including the EG4 8KEXP and SK-8LNA-A, accept 40.0 to 59.5 V. Use the values from your battery's data sheet.

## 7. Battery Settings - Lead-Acid - 2

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| ⚠️ Lead-acid Bat Absorption V | 40–620 V | 56.0 V | The constant voltage used in the last part of charging, while the current tapers off. The 48 V limit in section 6 applies here too |

## 8. Grid Settings - Normal

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| ⚠️ Grid Standard | 25 options | US | Loads the voltage, frequency and trip settings for a country or grid code. **It overwrites the values in sections 10 to 15 and 17**, so set it first |
| ⚠️ Grid Set | Single Phase (220 V), Split Phase (120/240 V), US 208 V (120/208 V), JP 120 V | Single Phase in build 20240428, Split Phase in December 2024 | The type of grid connection. North American homes normally need *Split Phase* |
| Grid Power Scale | 0–100 % | 100 % | Limits the inverter's total output while on grid, as a percentage of its rating. At 0 % the grid feeds the loads even when the battery is charged. One forum user runs at 95 % to avoid overload shutdowns with large loads |

Some option names are not obvious:

- `SA` is **South Africa**.
- `JPN` is **not Japan** on LNA models. The firmware and Megarevo's protocol call that code "60 Hz custom".
- `Custom` is the 50 Hz custom setting.
- `THAIL` is Thailand, `PHI` the Philippines, `SLO` Slovenia, `SK` Slovakia, `JM` Jamaica.

See [what each standard loads](docs/grid-standard-defaults.md#codes-and-what-they-load).

## 9. Grid Settings - Normal 2

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| ⚠️ American Standard Classification | UL1741&IEEE1547.2020, Rule21, SRD-UL1741 1.0, UL1741 SB, UL1741 SA, Heco 2.0, Puerto Rico | UL1741&IEEE1547.2020 | Picks the US rule set. Only used when Grid Standard is `US` |

If your app shows `SDR-UL1741` or `UL1471 SB`, those are typing errors for SRD-UL1741 and UL1741 SB.

In the 2024 builds checked here, only Heco 2.0 and Puerto Rico load different trip values. The other five load the same ones.

## 10. Grid Settings - Custom (When Grid Standard=Custom)

⚠️ For the utility grid, these only take effect with a custom grid standard. Outside these limits the inverter reports a grid fault and disconnects.

**A running generator is checked against these limits with every grid standard.** See [section 24](#24-generator-set).

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Vac Min | 150–220 V | 150 V | Lowest accepted grid voltage |
| Vac Max | 220–280 V | 280 V | Highest accepted grid voltage |
| Fac Min | 40–70 Hz | 42 Hz | Lowest accepted grid frequency |
| Fac Max | 40–70 Hz | 58 Hz | Highest accepted grid frequency |

The defaults are the ones that `Custom` (50 Hz) loads. The 60 Hz custom option, shown as `JPN`, loads 180–280 V and 48–65 Hz. In the December 2024 build, the app loads [slightly different frequencies](docs/grid-standard-defaults.md#codes-and-what-they-load). An inverter with factory settings, or after a factory reset, has 176–270 V and 42–60 Hz instead.

On split-phase models the voltage is the 240 V between L1 and L2.

## 11. Grid Settings - Connect Parameters

⚠️ These control when and how the inverter returns to the grid after it has disconnected. Voltage **and** frequency must stay inside these windows for the whole reconnection time.

| Setting | Range | US default | What it does |
| --- | --- | --- | --- |
| ReconnectFreqUp | | 60.10 Hz | Upper frequency limit for reconnecting |
| ReconnectFreqLow | | 59.50 Hz | Lower frequency limit for reconnecting |
| ReconnectVoltUp | 80–120 %Un | 105.0 % | Upper voltage limit for reconnecting |
| ReconnectVoltLow | 80–120 %Un | 91.7 % | Lower voltage limit for reconnecting |
| Inv NorRampRate | 0.01–100 %Pn/s | 0.33 %/s | How fast output rises in a normal start |
| Inv SoftRampRate | 0.01–100 %Pn/s | 0.33 %/s | How fast output rises after a grid fault |
| grid reconnection time | 0.1–600 s | 300 s | How long the grid must stay normal before the inverter reconnects |

These settings never disconnect the inverter. Sections 10, 12 and 13 do that.

At 0.33 % per second, output takes about five minutes to reach full power. A slow start after an outage is normal.

## 12. Grid Settings - Voltage Protect

⚠️ These decide when an abnormal grid voltage forces the inverter to disconnect. There are three levels for high voltage (HV) and three for low voltage (LV), and each has a threshold and a time.

**The clear time (`ClrTime`) is how long the inverter may stay connected once the threshold is passed. It is not the wait before reconnecting**, which is *grid reconnection time* in section 11. Raising a clear time keeps the inverter on a faulty grid for longer.

| Level | Trip range | ClrTime range | US default | Meaning of the default |
| --- | --- | --- | --- | --- |
| Vac HV1 | 100–140 % | 0–300 s | 110 % / 13 s | Above 110 %, disconnect within 13 s |
| Vac HV2 | 10–150 % | 0–300 s | 120 % / 0.16 s | Above 120 %, disconnect almost at once |
| Vac HV3 | 100–140 % | 0–300 s | 120 % / 0.16 s | Same as HV2 |
| Vac LV1 | 1–100 % | 0–300 s | 88 % / 21 s | Below 88 %, disconnect within 21 s |
| Vac LV2 | 0.1–100 % | 0–300 s | 50 % / 2 s | Below 50 %, disconnect within 2 s |
| Vac LV3 | 0.1–100 % | 0–300 s | 50 % / 2 s | Same as LV2 |

Small deviations are tolerated for longer and large ones for a very short time. Percentages are of the nominal voltage. Some app versions spell the time `CltTime`. The odd lower limit of 10 % for HV2 is also in Megarevo's protocol, so it is not a typing error here.

Your utility may require other values, so expect yours to differ. [Defaults for the other standards](docs/grid-standard-defaults.md#voltage-trip-points)

⚠️ **On LNA models, only the `US` and `SA` standards use these levels**, and those in section 13. With the other standards the inverter stores them, but applies [limits of its own](docs/grid-standard-defaults.md#limits-the-inverter-really-uses).

## 13. Grid Settings - Frequency Protect

⚠️ These work like the voltage levels in section 12, for frequency. HF is high frequency and LF is low frequency.

| Level | Trip range | ClrTime range | US default |
| --- | --- | --- | --- |
| Fac HF1 | 40–70 Hz | 0–3000 s | 61.2 Hz / 300 s |
| Fac HF2 | 40–70 Hz | 0–300 s | 62.0 Hz / 0.16 s |
| Fac HF3 | 40–70 Hz | 0–300 s | 62.0 Hz / 0.16 s |
| Fac LF1 | 40–70 Hz | 0–3000 s | 58.5 Hz / 300 s |
| Fac LF2 | 40–70 Hz | 0–300 s | 56.5 Hz / 0.16 s |
| Fac LF3 | 40–70 Hz | 0–300 s | 56.5 Hz / 0.16 s |

[Defaults for the other standards](docs/grid-standard-defaults.md#frequency-trip-points)

## 14. Grid Settings - PU Curve

⚠️ Also called **Volt-Watt**: the inverter lowers its power (P) as grid voltage (U) rises. This helps keep the neighbourhood voltage in range.

| Setting | Range | US default | What it does |
| --- | --- | --- | --- |
| Generating Voltage Response | on/off | Off | Applies the curve to power sent to the grid |
| Charging Voltage Response | on/off | Off | Limits charging power when the voltage is abnormal |
| Vac Pwr Start | 105–115 % | 106 % | Voltage where the reduction starts |
| Vac Pwr Stop | 105–115 % | 110 % | Voltage where output reaches zero |
| Vac Pwr RspTime | 0.01–60 s | 0.5 s | How quickly the inverter follows the curve |

Between the start and stop points, power falls in a straight line.

## 15. Grid Settings - PF Curve

⚠️ Also called **Frequency-Watt**: the inverter changes its power (P) as grid frequency (F) moves away from normal. **It has nothing to do with power factor**, which is in section 16.

| Setting | Range | US default | What it does |
| --- | --- | --- | --- |
| Generating Frequency Response | on/off | Off | Applies the curve to power sent to the grid |
| Charging Frequency Response | on/off | Off | Applies it to charging power |
| Fac Pwr HFDb | 0–2 Hz | 0.036 Hz | High-frequency dead band: how far the frequency may rise before output is reduced |
| Fac Pwr HFK | 1–300 %Pn/Hz | 40 %Pn/Hz | How much power is cut for each Hz beyond the dead band |
| Fac Pwr HFRspTime | 0.05–30 s | 0.4 s | Response time for high frequency |
| Fac Pwr LFDb | 0–2 Hz | 0.036 Hz | Low-frequency dead band |
| Fac Pwr LFK | 1–200 %Pn/Hz | 40 %Pn/Hz | Change in power for each Hz below the dead band. Build 20240428 accepts up to 50 |
| Fac Pwr LFRspTime | 0.05–30 s | 0.4 s | Response time for low frequency |
| Overfrequency recovery dead band | 0–1 Hz | 0.1 Hz | Meant as how far the frequency must come back before full power is allowed again. No effect |

## 16. Grid Settings - Reactive Type

⚠️ Chooses how the inverter handles reactive power. Your utility normally tells you which mode to use. Only one is active at a time.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Reactive Type | PowerFactor, ReactPower, QUWave, QPWave | PowerFactor | The control mode |
| Power Factor | −1 to −0.8, 0.8 to 1 | 1.00 | Used in *PowerFactor* mode. A positive value injects reactive power, a negative one absorbs it. The manuals write it as L0.80–L0.99 or C0.80–C1.00 |
| Reactive Power | −65 to 65 | 0 | Used in *ReactPower* mode: a fixed amount of reactive power, in percent of the inverter's rating. Positive injects, negative absorbs |

- *PowerFactor* keeps a constant power factor. At 1.00 there is no reactive power.
- *ReactPower* keeps a constant amount of reactive power.
- *QUWave* (**Volt-VAR**) follows the grid voltage, using section 17.
- *QPWave* (**Watt-VAR**) follows the active power, using section 18.

## 17. Grid Settings - QU Curve

⚠️ Used when Reactive Type is *QUWave*. The inverter supports the grid by injecting reactive power when the voltage is low and absorbing it when the voltage is high.

| Setting | Range | US default | What it does |
| --- | --- | --- | --- |
| Vac VarV1 | 80–120 % | 92 % | At or below this voltage, inject the full Q1 |
| Vac VarV2 | 80–120 % | 98 % | Start of the neutral zone |
| Vac VarV3 | 80–120 % | 102 % | End of the neutral zone |
| Vac VarV4 | 80–120 % | 108 % | At or above this voltage, absorb the full Q4 |
| Vac VarQ1 | 10–45 % | 44 % | Reactive power injected at V1 |
| Vac VarQ2 | 0–45 % | 0 % | Reactive power at V2, normally 0 |
| Vac VarQ3 | 0–45 % | 0 % | Reactive power at V3, normally 0 |
| Vac VarQ4 | 10–45 % | 44 % | Reactive power absorbed at V4 |
| Var Var RspTime | 1–300 s | 0.5 s | Response time. The factory value is below the range the app offers |
| lockinPwr | 0–100 % | 20 % | Meant as the active power above which the function starts. No effect |
| lockoutPwr | 0–100 % | 5 % | Meant as the active power below which it stops. No effect |

The voltages must rise from V1 to V4. Between two points the value changes in a straight line. Some app versions show 10–45 % for Q2 and Q3, but the inverter accepts 0.

## 18. Grid Settings - PQ Curve

⚠️ Used when Reactive Type is *QPWave*. The reactive power depends on how much active power is flowing. P points are a percentage of rated power, and Q points run from −0.45 to 0.45.

| Point | Applies when | Default P | Default Q |
| --- | --- | --- | --- |
| PQ_P1 / PQ_Q1 | Exporting | 20 % | 0 |
| PQ_P2 / PQ_Q2 | Exporting | 50 % | 0 |
| PQ_P3 / PQ_Q3 | Exporting | 100 % | −0.44 (absorb) |
| PQ_P1' / PQ_Q1' | Charging from the grid | 20 % | 0 |
| PQ_P2' / PQ_Q2' | Charging from the grid | 50 % | 0 |
| PQ_P3' / PQ_Q3' | Charging from the grid | 100 % | +0.44 (inject) |

`PQ_response_time` (0–300 s, default 10 s) sets how quickly the inverter follows the curve.

The names and defaults match the IEEE 1547 watt-VAR curve, where the primed points are the charging side. Some models show these settings as N/A.

## 19. Grid Settings - Voltage Ride-through

⚠️ Ride-through keeps the inverter connected during short voltage dips or peaks, so that a brief disturbance doesn't switch off many inverters at once.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| LVRT enable | on/off | Off | Ride through short periods of low voltage |
| HVRT enable | on/off | Off | Ride through short periods of high voltage |

Many grid codes require both. **On LNA models these switches have no effect in the 2024 builds.** How long the inverter stays connected depends on the trip levels in section 12. Still leave them as your installer set them, because other models and later builds may use them.

## 20. Grid Settings - Detection Protection

⚠️ These are safety functions, and all three are on by default. Don't turn them off to clear a fault message. Find the cause first.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Active Island Enable | on/off | On | Anti-islanding: disconnects from a dead grid so the inverter can't feed lines that utility workers believe are off. **Never turn this off on a grid-connected system** |
| Leakage Current Detection Enable | on/off | On | Stops the inverter when current leaks to earth, which can mean damaged wiring or a shock hazard |
| Insulation Detection Enable | on/off | On | Tests the insulation between the solar wiring and earth |

**How often the insulation test runs depends on the build.** Build 20240428 repeats it when solar returns more than 2 hours after the last test, so usually every morning. The December 2024 build repeats it only about every 45 days. With the grid connected, the loads are switched to the grid during the test. **Without a grid, the backup output is off for about a minute**, so off-grid homes with the April build lose power briefly every morning. Some forum users turn the test off for that reason, and give up its protection.

## 21. Other Settings

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| ⚠️ CT inversely | on/off | Off | Reverses the reading of the **L1** current transformer only. For L2, see *L2 Reverse connection* in [section 34](#34-other-settings---2). In build 20240428 it does nothing on split-phase systems, so turn the CT around by hand. The arrow on each CT should point to the grid |
| Zero Export Power | −500 to 500 W | 0 | The grid power the inverter aims for. Positive values import a little all the time, which gives a margin against accidental export. Negative values export |
| home load enable | on/off | On | Includes loads on the grid side of the inverter, such as the main panel, in the consumption figures. It changes the statistics and does not switch an output |
| no bat func | on/off | Off | For running without a battery. Hides the "battery not connected" and BMS communication alarms |
| BMS Aux manage | on/off | Off | For RS485 batteries. Lets the inverter tell the battery to switch off its discharging when it is low, and in the December 2024 build to allow charging again. Megarevo's protocol describes it differently, as reducing charge power near the end of charging |
| BatLowCap Standby | on/off | Off | Puts the inverter in standby when the battery is low |
| ⚠️ Forced OffGrid | on/off | Off | Meant to run the loads from solar and battery with the grid disconnected. No effect, see below |
| RSD Button En | on/off | On | Makes the inverter follow its ON/OFF (rapid shutdown) button. Releasing the button stops the inverter and cuts the 12 V supply to rapid-shutdown devices on the panels |
| ⚠️ ARC Enable | on/off | Off | Asks an external arc-fault detector for its state. **No code was found that acts on the answer**, so [don't count on it](docs/firmware-behavior.md#arc-faults-and-failed-fans) if your electrical code requires arc-fault protection |
| ⚠️ Ban Fast Check of Grid Voltage | on/off | Off | Meant to turn **off** the fast check for abnormal grid voltage. No effect. Leave it off |
| 10Min Over Volt | on/off | Off | Meant to also check the 10-minute average voltage. No effect: the check is always on for `AU`, `AU-W` and `NZ`, and off for the other standards |
| Test Cmd2-Bit3 | on/off | Off | Megarevo's protocol calls it "MPPT small coefficient" (solar tracking). The DSP calls it a test mode, and does nothing with it in the December 2024 build. Leave it off |
| ⚠️ Test Cmd2-Bit5 | on/off | Depends on model | Tells the inverter which current-sensing resistors it has. The firmware turns it **on for 10 kW models and larger** and leaves it off for smaller ones. If it is wrongly on, the inverter measures twice the real load and reports *Over Load* at half of it. Never change it |
| ⚠️ Test Cmd2-Bit8 | on/off | Off | Meant to allow 2× overload. No effect. Leave it off |
| Test Cmd2-Bit9 | on/off | Off | Works backwards: **on stops** the inverter from regulating L1 and L2 separately |
| ⚠️ Cancel Battery LV alarm | on/off | Off | Hides the low battery voltage alarm |
| DSP debug 485 | on/off | Off | On LNA models this is called weak-grid mode, and has no effect. On G2 models it is a debugging output |

**Forced OffGrid.** On the SK-8LNA-A this is a fourth Work Mode called `FORC OFFGRID`. While the inverter runs normally, it stays disconnected from the grid and the loads run from solar and battery. If the inverter has a fault, it stops and the grid feeds the loads.

⚠️ **This work mode only works in build 20240428.** The December 2024 build treats it as Self Consume, so the inverter **stays connected to the grid**. The app switch does nothing in either build. To disconnect from the grid, use the grid breaker.

## 22. Peakshift Settings

Used only when Work Mode is *Peak Shift* **and** Advance Work Mode is disabled. There are three charge windows and three discharge windows, repeated every day.

| Setting | Default |
| --- | --- |
| Charge start time1 / end time1 | 00:00 – 00:02 |
| Discharge start time1 / end time1 | 00:03 – 23:59 |
| Charge and discharge times 2 and 3 | 00:00 – 00:00 (unused) |

| Window | What happens |
| --- | --- |
| Charge | Solar charges the battery first. Without solar, the grid charges the battery and feeds the loads |
| Discharge | Solar and battery feed the loads. **With Sell Enable on, the battery also exports to the grid** |
| Neither | Solar feeds the loads and the surplus goes to the grid. The battery rests |

- Windows must not overlap.
- A window can't cross midnight. To charge from 21:00 to 05:00, use two: 21:00–23:59 and 00:00–05:00.
- ⚠️ At least one forum user could not stop the battery from exporting in this mode, even with selling disabled. Check your meter.
- For more control, use Time of Use in [section 29](#29-advanced-work-mode---time-slot).

## 23. Parallel Set

For two or more inverters working together.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Parallel Enable | on/off | Off | Turns on parallel operation |
| Parallel Master/Slave | master, slave | master | Exactly one inverter must be the master |
| Common Battery Enable | on/off | On | All inverters share one battery bank. The BMS cable goes to the master only |
| Common GridCT Enable | on/off | Off | All inverters use the CTs connected to the master. When off, each needs its own CTs. Required if you use home load metering |
| 3 Phase Enable | on/off | Off | Builds a three-phase supply from single inverters |
| Phase of this machine | A, B, C | A | This inverter's phase in a three-phase setup |
| Parallel Num | 0–99 | 1 | Total number of inverters |
| Parallel Addr | 0–99 | 1 | This inverter's address. Master is 1, slaves are 2, 3 and so on. No duplicates. The SK-8LNA-A manual allows 1 to 8 |
| Parallel Charge Current | 0–1000 A | 100 A | Total charge current **for the whole system**, shared between the inverters. Set on the master |
| Parallel Discharge Current | 0–1000 A | 100 A | Total discharge current for the whole system. Set on the master |

- Use the same firmware version on every inverter.
- Keep the load cables from each inverter about the same length, and the grid cables too, so they share the load evenly.
- Connect the inverters to each other with network cables on the two CAN ports. Either port works.
- With a generator, connect the start signal to the master only, and use the same generator settings on every inverter.
- A "parallel fail" alarm usually means a wrong number, a duplicate address or a cable problem.

**Three-phase 120/208 V from three LNA units**, as described by a technician on the forum: set Grid Set to *US 208 V* and 3 Phase Enable on for all three, then give them phases A, B and C. Each unit feeds two of the three phases: A/B, B/C and C/A.

## 24. Generator Set

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| GEN Enable | on/off | Off | Turns on the generator functions |
| GEN Charge Enable | on/off | Off | Lets the generator charge the battery |
| GEN Auto Start | on/off | Off | The inverter starts and stops the generator through its two-wire contact (`DRYO_1A` and `DRYO_1B`) |
| GEN Manual Start (`GEN Manual On`) | on/off | Off | Manual control. Use either this or Auto Start, never both |
| GEN Manual CMD | on/off | Off | The run command in manual control |
| GEN Connect to Grid Input | on/off | Off | Turn on if the generator is wired to the **grid** port instead of the generator port. ⚠️ Otherwise leave it off: it replaces your grid standard's limits with those in [section 10](#10-grid-settings---custom-when-grid-standardcustom), even when GEN Enable is off |
| GEN Start SOC (Lithium) | 0–100 % | 20 % | Auto Start starts the generator below this charge |
| GEN Stop SOC (Lithium) | 0–100 % | 90 % | Auto Start stops it above this charge. Must be higher than the start value |
| GEN Charges the Battery Current | 0–200 A | 30 A | Most charge current from the generator |
| GEN Maximum Operating Time | 0–24 h | 10 h | Longest run per day. 24 h means no limit |
| GEN Cooling Time | 0–24 h | 2 h | Rest time before the generator may start again |
| GEN Power | 0–30000 W | 8000 W | The generator's rated power. Don't enter more than it can deliver |
| GEN Stop2 SOC (Day Time) (Lithium) | 0–100 % | 50 % | A lower stop value while solar is producing, so solar can finish the charge. Used only with an RS485 battery whose *485 BMS Version* is 1 |
| GEN Voltage Low / High | 0–300 V | 200 V / 260 V | Meant as the accepted generator voltage. No effect, see below |
| GEN Frequency Low / High | 40–70 Hz | 45 Hz / 55 Hz | Meant as the accepted generator frequency. No effect, see below |
| GEN Start Volt (Lead-Acid) | 40–60 V | 44.0 V | Auto Start voltage for lead-acid batteries |
| GEN Stop Volt (Lead-Acid) | 40–60 V | 54.0 V | Auto stop voltage for lead-acid batteries |

- ⚠️ **For a 60 Hz generator, raise *Fac Max* in [section 10](#10-grid-settings---custom-when-grid-standardcustom)**, for example Fac Min 57 Hz and Fac Max 63 Hz. The 2024 builds ignore the GEN limits above. They check a running generator against Vac Min/Max and Fac Min/Max, with every grid standard. The factory value of Fac Max is 60.00 Hz, and a generator at 60 Hz or more is refused. With the `US` standard, changing these four doesn't affect your grid protection. [Details](docs/firmware-behavior.md#generator)
- Newer color-screen models do use the GEN limits. There, set those to 57–63 Hz as well.
- The charge current needs power: 100 A into a 48 V battery takes more than 5 kW. One technician suggests charging with about half the generator's rated power.
- If the generator stops by itself before the battery reaches the stop value, Auto Start does not try again. Set the start value again to re-arm it.

## 25. Generator Set - 2

Megarevo's protocol marks these as "non-standard use". **LNA models with the 2024 builds ignore them:** the warm-up always takes 60 seconds, and the stop ratio is fixed at 100 %, which switches that function off.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| GEN WarmupTime | 0–10000 s | 60 s | How long the generator warms up before it is loaded |
| GEN Stop PowerRatio | 0–100 % | 0 % | Stops the generator when it delivers less than this share of *GEN Power* |
| Function Voltage Max Protection (average value at 10 minutes) | 0–10000 min | 60 min | The label looks like an app mistake. In this position the inverter has a *generator stop confirmation time*: how long the power must stay below that share |
| GEN StopTime | 0–10000 min | 60 min | How long the generator then stays off |

## 26. Advanced Work Mode - Normal (L1,H1,LNA)

Read [how the operating modes fit together](#how-the-operating-modes-fit-together) first.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Advance Work Mode | disable, sell first, limit grid consumption, zero export | disable | The advanced mode. Anything except *disable* overrides Work Mode |
| Grid Charge Enable | on/off | Off | Main switch for charging the battery from the grid. If it is off, the grid never charges the battery, whatever the time slots say |
| Bat Priority | on/off | Off | Solar charges the battery before it feeds the loads. Useful before a storm |
| Charge Solar Only | on/off | Off | Never charge from the grid. Overrides Grid Charge Enable |
| CT Limit Power | 0–30000 W | 0 W | Used in Limited Consumption mode: the grid covers this much of the load first and the battery covers the rest. At 0 the battery covers everything it can |
| Grid Capacity Power | 0–30000 W | 16000 W | Most power taken from the grid for loads and battery charging together. Keep it within what your breaker and wiring allow |

## 27. Advanced Work Mode - Normal (L1,H1,LNA) - 2

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| AdvanMode Grid EodHyst | 0–100 % | 5 % | A margin around the target charge, in time slots with Grid Charge on |

With a slot target of 50 % and a margin of 5 %, the grid starts charging below 45 % and the battery starts discharging above 55 %. Both stop at 50 %. **In slots without Grid Charge the margin is ignored**, and the battery discharges whenever it is above 50 %.

## 28. Advanced Work Mode - Normal (G2,H3)

Only for G2 and H3 models. No document describing these was found, so apart from the two shared settings they are **unconfirmed**.

| Setting | Range | What it probably does |
| --- | --- | --- |
| Advance Work Mode (PV Energy Priority) | disable (load first), sell first, preferential battery charging | Where solar power goes first |
| Grid Charge Enable | on/off | As in section 26 |
| Grid Consumption Limits Enable | on/off | Turns on a limit for power taken from the grid |
| Constant Grid Power Enable | on/off | Holds grid power at a fixed value |
| Grid Power Limit Value | 0–30000 W | The value for the two settings above |
| Grid Capacity Power | 0–30000 W | As in section 26 |

## 29. Advanced Work Mode - Time Slot

Six time slots a day, each with its own target. They work only when **Advance Work Mode is on and Time of Use is enabled**.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Time of Use Enable | on/off | Off | Turns on the time slots |
| Slot1–6 Start / Stop Time | time | See below | The slot's window |
| Slot1–6 Power | 0–30000 W | 8000 W | Most power **taken from** the battery in this slot. At 0 W it doesn't discharge. Charging ignores this value, so limit it with *Bat Charge Current* |
| Slot1–6 Bat Soc (Lithium) | 0–100 % | 50 % | Target charge. Above it the battery may discharge, below it the battery charges |
| Slot1–6 Grid Charge Enable | on/off | Off | Lets the grid charge the battery up to the target. **Grid Charge Enable in section 26 must be on too** |
| ⚠️ Slot1–6 Sell Enable | on/off | Off | In Sell First mode, exports before charging the battery, and uses battery power too, down to the target. **Needs the December 2024 build or newer**, see below |

Default slots: 00:00–05:00, 05:00–08:00, 08:00–10:00, 10:00–15:00, 15:00–18:00 and 18:00–23:59.

**Slot Sell Enable depends on the firmware.** In build 20240428, **every** slot sells in Sell First mode, down to its target. The inverter uses this switch for *generator charging* instead. From the December 2024 build on, only slots with the switch on sell. ⚠️ Turn these switches off before you update, or the battery may start selling afterwards.

- ⚠️ **No slot may cross midnight.** A single slot whose stop time is earlier than its start time switches off the **whole** schedule, without a warning. This happens in both build 20240428 and the December 2024 build. The example in the SK-8LNA-A manual has such a slot (20:00 to 01:00). Split it into 20:00–23:59 and 00:00–01:00.
- **Cover the whole day.** At times that no slot covers, the battery charges from solar but doesn't discharge while the grid is connected.
- Slots you don't need can stay at 00:00–00:00. The newer LNA manual says slot 1 must not be left that way.
- If slots overlap, the one with the lowest number applies.

**Example:** cheap power from 00:00 to 06:00, expensive power from 16:00 to 21:00, no selling from the battery. This shows how the settings combine and has not been tested on an inverter.

| Slot | Time | Power | Target | Grid charge | Result |
| --- | --- | --- | --- | --- | --- |
| 1 | 00:00–06:00 | 8000 W | 100 % | On | Charge from the grid at the cheap rate, as fast as *Bat Charge Current* allows |
| 2 | 06:00–11:00 | 8000 W | 100 % | Off | Keep the battery full, using solar only |
| 3 | 11:00–16:00 | 8000 W | 100 % | Off | Same |
| 4 | 16:00–21:00 | 8000 W | 20 % | Off | Run the home from the battery |
| 5 | 21:00–22:30 | 8000 W | 20 % | Off | Same, until 20 % |
| 6 | 22:30–23:59 | 8000 W | 20 % | Off | Same |

Set Advance Work Mode to *limit grid consumption*, and turn on Grid Charge Enable and Time of Use Enable.

**Do your panels produce more than the inverter can put out?** See [how to store only the solar power that would be lost](docs/firmware-behavior.md#storing-only-the-solar-power-that-would-be-lost).

## 30. Advanced Work Mode - Time Slot - 2

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Slot1–6 Bat Volt (Lead-acid) | 40–620 V | 44.0 V | Target voltage for each slot. It replaces the SOC target when Bat-Type is *Lead-Acid*. 48 V models accept 40.0 to 59.5 V |

## 31. AC Couple

For solar panels with their own inverters (microinverters or a string inverter) connected to the hybrid inverter's AC side.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| AC Couple ConnectTerminal | Disable, Load2, Gen | Disable | Where the other solar inverter is connected. The LNA manual uses the generator port. In build 20240428, *Gen* can be chosen on the inverter's screen, but the app's setting only accepts *Disable* and *Load2* |
| AC Couple Trip SOC | 0–100 % | 90 % | During an outage, the other solar inverter is switched off above this charge, so the battery isn't overcharged. It returns when the charge has dropped by 10 points |
| AC Couple Response Coefficient | 1–100 | 60 | How quickly the inverter steps the frequency to control the other inverter. Lower it if the solar inverter keeps dropping out |
| AC Couple Trip Frequency | 40–70 Hz | 65 Hz | Meant as the frequency used to switch the other inverter off. No effect |

- **You may need newer firmware.** In build 20240428 these settings don't reach the DSP, which has no code for AC coupling. The December 2024 build has it. Test AC coupling before you rely on it.
- These settings only act **during an outage**. With the grid present, the hybrid inverter can't control the other one, which may export freely.
- The other inverter must reduce its power when the frequency rises. Check that it supports this.
- You need a lithium battery.
- When you use the generator port for AC coupling, turn off all the switches in section 24.
- If a generator is needed, the manual says the hybrid inverter switches the AC-coupled inverter off first.

## 32. Battery Energy Management (Custom)

"Custom model available" in the app means these only work on specially made models. No document describes them. The defaults and the notes about LNA models come from the firmware. Where there is no such note, the description is **unconfirmed** and based on the name.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Grid Support SOC | 0–100 % | 10 % | By name, the charge at which the battery stops discharging on grid. No effect on LNA models |
| Grid Chg End Soc | 0–100 % | 100 % | By name, the charge at which charging from the grid stops. No effect on LNA models |
| Aux Load Soc On | 0–100 % | 0 % | LNA: the second load output turns on above this charge, with a lithium battery on CAN |
| Aux Load Soc Off | 0–100 % | 0 % | LNA: it turns off below this charge |
| Restar Soc | 0–100 % | 25 % | By name, the charge needed to restart after a low-battery shutdown. No effect on LNA models |
| BatLowRecovere SOC | 0–100 % | | Charge at which the low-battery alarm clears |
| BatLow Alarm SOC | 0–100 % | | Charge that triggers the low-battery alarm |
| Discharge End SOC | 0–100 % | | Charge at which discharging stops |
| Aux Load Vol On | 40–600 V | 44.0 V | LNA with a lead-acid battery: the second load output turns on above this voltage |
| Aux Load Vol Off | 40–600 V | 40.0 V | LNA with a lead-acid battery: it turns off below this voltage |
| Grid Support Volts | 40–600 V | 44.0 V | Lead-acid voltage at which discharging on grid stops. LNA: from the December 2024 build on |
| Eod Hyst | 0–15 V | 2.0 V | Lead-acid voltage recovery needed before discharging again. LNA: from the December 2024 build on |

## 33. Battery 485 Communication Parameter (Custom)

Used with batteries that communicate over RS485. ⚠️ Take the voltages from your battery's data sheet.

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| 485 Charge Voltage | 0.1–60 V | 56.5 V | Charging voltage |
| 485 Charge Voltage for Cur | 0.1–60 V | 55.5 V | Battery voltage at which the charge current starts to be reduced |
| 485 Max Charge Current | 0–190 A | 140 A | Most charge current **for each battery**. The inverter multiplies it by the number of batteries |
| 485 Max DisCharge Current | 0–190 A | 140 A | Most discharge current for each battery |
| 485 BMS Version | 0–10 | 1 | Protocol version of the battery |
| 485 Cell Max ChargeVoltage | 0.001–4 V | 3.65 V | Highest cell voltage |
| 485 Cell Min ChargeVoltage | 0.001–4 V | 2.65 V | Lowest cell voltage |

## 34. Other Settings - 2

This screen is in newer app versions.

> **⚠️ Keep `Test Cmd3-Bit5` to `Test Cmd3-Bit10` off.** Megarevo's protocol V2.4 describes each one as disabling a level of voltage or frequency protection. On LNA models they have no effect: build 20240428 doesn't accept them, and the December 2024 build doesn't pass them on to the DSP. Another model or a later build may use them, and then the inverter could stay connected to a dangerous grid.

| Setting | Default | What it does |
| --- | --- | --- |
| Grid Peak Shaving Enable | Off | Meant to limit the power taken from the grid during set hours. No effect in the 2024 builds. Newer color-screen models use it, with the power and times in section 37 |
| Generator ramp Enable | Off | Loads the generator gradually. No effect in build 20240428 |
| Test Cmd3-Bit2 | Off | Reserved in the protocol. The December 2024 DSP uses it to turn off the gradual increase of the generator's charge current |
| Off Grid Display Abnormal | Off | Shows grid faults while running off-grid |
| Cei Eps Mutex | Off | Meant as an interlock between the CEI function (CEI 0-21 is the Italian grid code) and the backup output. No effect |
| ⚠️ Test Cmd3-Bit5 | Off | Meant to disable level 1 **voltage** protection. No effect, see above |
| ⚠️ Test Cmd3-Bit6 | Off | Meant to disable level 2 voltage protection. No effect, see above |
| ⚠️ Test Cmd3-Bit7 | Off | Meant to disable level 3 voltage protection. No effect, see above |
| ⚠️ Test Cmd3-Bit8 | Off | Meant to disable level 1 **frequency** protection. No effect, see above |
| ⚠️ Test Cmd3-Bit9 | Off | Meant to disable level 2 frequency protection. No effect, see above |
| ⚠️ Test Cmd3-Bit10 | Off | Meant to disable level 3 frequency protection. No effect, see above |
| Test Cmd3-Bit11 | Off | Reserved in the protocol. The December 2024 DSP uses it to correct the phase order of 208 V systems |
| ⚠️ 208V 3Ph wiring check Prohibited | Off | Meant to turn off the wiring check for 208 V three-phase systems. No effect |
| L2 Reverse connection | Off | Reverses the reading of the **L2** current transformer. For L1, use *CT inversely* in [section 21](#21-other-settings) |
| CT self check | Off | Checks the direction of each current transformer, by charging the battery from the grid for about 10 seconds per CT |

Build 20240428 accepts only the first two. The December 2024 build accepts them all.

## 35. Operational Modes (Custom)

| Setting | Range | Default | What it does |
| --- | --- | --- | --- |
| Work Mode | As in section 1 | Self Consume | Same setting as in section 1 |
| Grid Export Limit | 1–16000 W | The inverter's rating | Most power exported to the grid. When a slot sells, it also decides [how much solar goes to the battery](docs/firmware-behavior.md#storing-only-the-solar-power-that-would-be-lost) |
| Export Options | | disable | Reserved in the protocol |

When a selling current is also set, the lower of the two limits applies. The LNA manual says so, and the firmware does the same.

## 36. Remaining App Screens

These appear in a parameter export from an R10KLNA, but have no useful effect on most LNA models.

- **OffGridWorkMode (Off-grid machine):** work mode for off-grid-only models.
- **Grid Settings - cosφ(P) Curve (EU):** `P/Pemax_a` to `P/Pemax_c` and `cosφ_a` to `cosφ_c` set three points where the power factor changes with output, as some European grid codes require.
- **Grid Settings - Custom model available:** `10 minute OV protection threshold`, its protection time, `Initial start and restart after voltage interruption RED`, `HVRT value` and `LVRT value`. Megarevo's protocol lists these for three-phase models only.

## 37. Settings Not Shown in the App

These exist in the inverter, but may be missing from your app. Some are on the inverter's screen, and all can be read over [Modbus](docs/modbus-registers.md).

| Setting | Default | What it does |
| --- | --- | --- |
| Time-of-use weekdays | Every day | Chooses the days on which the time slots apply, according to the protocol |
| Slot generator charging | Off | Lets the generator charge the battery, for each time slot. In build 20240428 only: later builds use the same setting for [selling per slot](#29-advanced-work-mode---time-slot) |
| Grid peak shaving power | 8000 W | Most power taken from the grid while peak shaving is active. No effect in the 2024 builds |
| Grid peak shaving start / stop | 00:00 / 23:59 | Hours when peak shaving is active. No effect in the 2024 builds |
| Grid selling current | About 35 A | Another export limit, as a current. The default matches the inverter's rating |
| AC charge power | 8000 W | Most grid power used to charge the battery. Build 20240428 ignores it. The December 2024 build uses it only with some RS485 batteries |
| RS485 battery: cell voltage for reduced charging | 3.45 V | Charging slows when any cell goes above this |
| RS485 battery: largest cell difference | 0.4 V | Allowed difference between the highest and lowest cell |
| RS485 battery: temperature limits | 0, 10, 45 and 50 °C | Charging is reduced between 0 and 10 °C and between 45 and 50 °C |

---

## Firmware Notes

The inverter has two processors, and each has its own firmware file:

| File | Processor | What it does |
| --- | --- | --- |
| `.axf` | ARM (STM32F103) | Screen, app, Modbus and stored settings |
| `.out` | TI DSP (TMS320F280049) | Power conversion and grid monitoring |

- **To see your version**, open USER > INQUIRE > FIRMWARE on the inverter's screen and read the last line. `240131 130336` is build 20240428. The `V1.03.06` and `V1.04.06` above it are certification versions, which stay the same after an update.
- See the [firmware changelog](docs/firmware-changelog.md) for what changed between April and December 2024, and [what the firmware really does](docs/firmware-behavior.md) for how both builds behave.
- Install the ARM and DSP files that belong together.
- Updates often come without a changelog. A forum member keeps an [archive of firmware, manuals and notes](https://www.dth.net/solar/megarevo/). It is a private website and may go offline.
- In that archive, the build of 2024-03-01 is described as the most stable. The build of 2024-12-05 has a warning not to use it, after reports of shutdowns with an over-power message.
- ⚠️ A failed update or the wrong file can leave the inverter unusable. Files for color-screen models contain no menus for the text screen, so an older model would most likely show nothing. Read the [recovery notes](https://www.dth.net/solar/megarevo/firmware/8k/recover_from_failed_firmware_update.txt) before you start.
- After an update, go through [the checks above](#after-a-factory-reset-or-firmware-update).

## Still Unconfirmed

Help with these is welcome, ideally with a manual page or a test on a real inverter:

- Everything this guide takes [from the firmware](docs/firmware-behavior.md). None of it was tested on a real inverter.
- All of section 28 (G2 and H3 modes), and the settings in section 32 without a note about LNA models.
- How well AC coupling works in the December 2024 build.
- What the battery type *DC Source* is for.
- What `G2` stands for.

## Glossary

| Term | Meaning |
| --- | --- |
| Absorption voltage | The constant voltage in the last part of charging a lead-acid battery, while the current tapers off |
| Anti-islanding | Disconnecting when the grid fails, so the inverter doesn't feed a dead line |
| ARC, AFCI | Detection of electrical arcs, which can start fires |
| BMS | Battery management system: the electronics that protect a lithium battery and report its state |
| CAN, RS485 | Two kinds of data cable connection between inverter, battery and meter |
| Clear time (`ClrTime`) | The longest time the inverter may stay connected after a grid limit is passed |
| CT | Current transformer: a clamp around a cable that measures current. The CT ratio is the relation between the real current and the CT's output |
| DOD | Depth of discharge: how much of the battery has been used. 80 % DOD leaves 20 % |
| EPS, backup, LOAD | The output that keeps working during an outage |
| Float voltage | A lower voltage that keeps a full lead-acid battery topped up |
| Hysteresis (`Hyst`) | A gap between the switch-off and switch-on points, which prevents rapid switching |
| LVRT, HVRT | Low and high voltage ride-through: staying connected during short voltage dips or peaks |
| MPPT | A solar input that finds the panels' best working point |
| PF, PU, QU, PQ curves | Power against frequency, power against voltage, reactive power against voltage, reactive power against power |
| Pn, Pmax | The inverter's rated and maximum power |
| Reactive power, VAR | Power that flows back and forth without doing work. Utilities use it to control voltage |
| RSD | Rapid shutdown: makes the solar wiring safe for firefighters |
| SOC | State of charge: how full the battery is |
| TOU | Time of use: settings that depend on the time of day |
| Un, Vn | The nominal grid voltage |

## Sources

**Megarevo and rebrand documents**

- [Vestwoods SK-8LNA-A user manual, version 5.0](https://www.signaturesolar.com/content/documents/EG4/Vestwoods-SK-8LNA-A-240-Manual%20-%201-25-24.pdf)
- [Megarevo LNA 5–10K P5 series full user manual, May 2025](https://d2n7pqrvwkn1wt.cloudfront.net/public/LNA5-10K-P5+series+%28Colorscreen%29+hybrid+inverter+Full+user+manual-A4-20250523-EN.pdf)
- "Hybrid Inverter Modbus Protocol V2.4" and "8KLNA Advanced Mode Instructions", both in the [dth.net manual archive](https://www.dth.net/solar/megarevo/manual/)

**Firmware**

- ARM images `hybrid_appLNAV1.03.24B01D31_20240401.axf` (build 20240428) and `N3Hbw_24A26.axf` (December 2024), for defaults, write limits and setting names
- The matching DSP images, for the [firmware changelog](docs/firmware-changelog.md)
- The code of both processors, decompiled and run in an emulator, for [what the firmware really does](docs/firmware-behavior.md), [the alarms](docs/alarms.md) and every *no effect* in this guide

**DIY Solar Forum**

- [Megarevo RxLNA Discussion](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/). Particular thanks to WrenchLight, whose [review of an earlier version of this list](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-1300202) corrected several entries. Their notes on [CT Limit Power](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-1364573), [generators](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-1529400), [three-phase setups](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-1556112) and [battery charging limits](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-1745080) are used here too
- An EG4 representative on [why zero export can't be guaranteed](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-809296)
- Megarevo's explanation of [the morning insulation test](https://diysolarforum.com/threads/megarevo-rxlna-discussion.36290/post-554729)

**Grid standards**

- [PNNL overview of IEEE 1547-2018](https://nelha.hawaii.gov/wp-content/uploads/2018/12/20.-Charlie-Vartanian_PNNL.pdf), for the meaning of clearing times
- [IEEE 1547 watt-VAR and volt-watt curves](https://www.osti.gov/servlets/purl/2337858), figure 1

---

[Back to Top](#table-of-contents)
