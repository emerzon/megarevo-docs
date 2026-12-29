# Modbus registers for the settings

Register addresses behind the settings in the [main parameter guide](../README.md), for reading values with a script or home-automation system.

> **Reading is safe. Writing is not.** A wrong write can switch off grid protection, overcharge a battery or break your utility agreement, and the inverter saves it. Use function code `0x03` to read, and change settings in the app unless you know exactly what you are doing.

## Connection

- RS485, 9600 baud, 8 data bits, no parity, 1 stop bit. The default slave address is 1.
- Read with function `0x03`. Single writes use `0x06`; the clock and time windows also accept `0x10`.
- A SolarMan Wi-Fi logger can relay the same registers over the network, for example with [pysolarmanv5](https://github.com/jmccrohan/pysolarmanv5). For live readings such as power and SOC (`0x3100` and up), see the [ha-solarman definition](https://github.com/davidrapan/ha-solarman/blob/main/custom_components/solarman/inverter_definitions/megarevo_r-3h.yaml).

Raw ranges are the write limits in firmware build 20240428, and factory values are for an 8 kW LNA model. Other models and builds differ, especially in battery voltages and currents. For registers that changed in the December 2024 build, and for remote on/off, see the [firmware changelog](firmware-changelog.md#modbus-changes).

⚠️ **Write a value only when it has to change.** Settings are saved to a memory chip that wears out. Most of those from `0x3400` to `0x342B` are saved on every write, [even if the value stays the same](firmware-behavior.md#saving-settings-over-modbus).

*No effect* below means that the LNA firmware of both 2024 builds ignores the setting, unless a build is named. [Details](firmware-behavior.md#settings-that-do-nothing)

## Main settings (`0x3400`–`0x3498`)

| Register | Setting | Raw range | Unit per count | Factory raw value | Value |
| --- | --- | --- | --- | --- | --- |
| `0x3400` | Work Mode: 0 Self Consume, 1 Peak Shift, 2 Bat Priority, 3 Forced Off-grid (April only; December runs Self Consume instead) | 0–3 | — | 0 | — |
| `0x3401` | Bat On-Grid DOD | 0–100 | 1 % | 80 | 80 % |
| `0x3402` | Bat Charge Current | 1–210 | 1 A | 25 | 25 A |
| `0x3403` | Grid Power Scale | 0–100 | 1 % | 100 | 100 % |
| `0x3404` | Bat DisCharge Power Scale | 0–100 | 1 % | 100 | 100 % |
| `0x3405` | Power Factor | -99 to 100 | 0.01 | 100 | 1.00 |
| `0x3406` | Reactive Power | -65 to 65 | 1 % | 0 | 0 % |
| `0x3407` | Vac Min, for custom standards and a running [generator](firmware-behavior.md#generator) | 900–2800 | 0.1 V | 1760 | 176.0 V |
| `0x3408` | Vac Max, for custom standards and a running [generator](firmware-behavior.md#generator) | 900–2800 | 0.1 V | 2700 | 270.0 V |
| `0x3409` | Fac Min, for custom standards and a running [generator](firmware-behavior.md#generator) | 4000–7000 | 0.01 Hz | 4200 | 42.00 Hz |
| `0x340A` | Fac Max, for custom standards and a running [generator](firmware-behavior.md#generator) | 4000–7000 | 0.01 Hz | 6000 | 60.00 Hz |
| `0x340B` | BMS Host: 1 CAN, 2 RS485 | 1–2 | — | 1 | — |
| `0x340C` | Language: 5137 (`0x1411`) Chinese, 5154 (`0x1422`) English | 5137–5154 | — | — | — |
| `0x340D` | Anti-reflux: 0 selling allowed, 1 not allowed (**inverse** of Sell Enable) | 0–1 | — | 0 | — |
| `0x340E` | PV Input Type: 0 independent, 1 parallel, 2 constant voltage, 3 two pairs (LNA only) | 0–3 | — | 0 | — |
| `0x340F` | Bat-Type: 0 DC source, 1 lead-acid, 2 lithium | 0–2 | — | 2 | — |
| `0x3410` | Lead-acid Bat Float Volts | 400–595 | 0.1 V | 550 | 55.0 V |
| `0x3411` | Grid Export Limit | 1–16000 | 1 W | 8000 | 8000 W |
| `0x3412` | Lead-acid Bat Max V | 400–595 | 0.1 V | 580 | 58.0 V |
| `0x3413` | Grid Standard ([codes](grid-standard-defaults.md#codes-and-what-they-load)) | 0–24 | — | 8 | — |
| `0x3414` | [Function word 1](#function-word-1-0x3414) | 0–32767 | — | 1136 | — |
| `0x3415` | EPS/Backup Enable | 0–1 | — | 1 | — |
| `0x3416` | Factory reset: write 1 | 0–1 | — | — | — |
| `0x3417` | Clear history: write 1 | 0–1 | — | — | — |
| `0x3418` | OffGrid EodHyst | 0–100 | 1 % | 20 | 20 % |
| `0x3419` | Wake Up Enable | 0–1 | — | 0 | — |
| `0x341A` | Reactive Type: 0 PowerFactor, 1 ReactPower, 2 QUWave, 3 QPWave | 0–3 | — | 0 | — |
| `0x341B` | Lead-acid Bat Capacity | 50–2000 | 1 Ah | 100 | 100 Ah |
| `0x341C` | Lead-acid Bat Min V | 400–595 | 0.1 V | 430 | 43.0 V |
| `0x341D` | Clear energy totals: write 1 | 0–1 | — | — | — |
| `0x341E` | Bat Off-Grid DOD | 0–100 | 1 % | 80 | 80 % |
| `0x341F` | ARC Enable | 0–1 | — | 0 | — |
| `0x3420` | 485 Charge Voltage | 0–650 | 0.1 V | 565 | 56.5 V |
| `0x3421` | 485 Charge Voltage For Cur | 0–650 | 0.1 V | 555 | 55.5 V |
| `0x3422` | 485 Max Charge Current (per battery) | 0–190 | 1 A | 140 | 140 A |
| `0x3423` | 485 Max DisCharge Current (per battery) | 0–190 | 1 A | 140 | 140 A |
| `0x3424` | 485 BMS Version | 0–100 | — | 1 | — |
| `0x3425` | Grid Set: 0 single-phase, 1 split-phase 120/240 V, 2 US 208 V, 3 JP 120 V | 0–3 | — | 0 | — |
| `0x3426` | RSD Button En | 0–1 | — | 1 | — |
| `0x3427` | American Standard Classification | 0–6 | — | 0 | — |
| `0x3428` | Grid Selling Current | 0–550 | 0.1 A | 348 | 34.8 A |
| `0x342A` | 485 Cell Max ChargeVoltage | 0–4000 | 0.001 V | 3650 | 3.650 V |
| `0x342B` | 485 Cell Min ChargeVoltage | 0–4000 | 0.001 V | 2650 | 2.650 V |
| `0x342C` | Lithium charge voltage, meant for use without BMS communication (no effect) | 0–32767 | 0.1 V | 530 | 53.0 V |
| `0x342D` | Lithium discharge cut-off, meant for use without BMS communication (no effect) | 0–32767 | 0.1 V | 448 | 44.8 V |
| `0x342E` | Lithium over-voltage protection, meant for use without BMS communication (no effect) | 0–32767 | 0.1 V | 580 | 58.0 V |
| `0x342F` | Lithium capacity, meant for use without BMS communication (no effect) | 0–32767 | 1 Ah | 100 | 100 Ah |
| `0x3430` | CT Ratio | 1000–30000 | 1 | 1000 | 1000 |
| `0x3431` | GEN Start SOC | 0–100 | 1 % | 20 | 20 % |
| `0x3432` | GEN Stop SOC | 0–100 | 1 % | 90 | 90 % |
| `0x3433` | GEN Charges the Battery Current | 0–1000 | 1 A | 30 | 30 A |
| `0x3434` | GEN Maximum Operating Time | 0–240 | 0.1 h | 100 | 10.0 h |
| `0x3435` | GEN Cooling Time | 0–240 | 0.1 h | 20 | 2.0 h |
| `0x3436` | [Generator control word](#generator-control-word-0x3436) | 0–32767 | — | 0 | — |
| `0x3437` | Fault reset time | 0–1000 | 1 s | 300 | 300 s |
| `0x343A` | Parallel Charge Current (whole system) | 0–1000 | 1 A | 100 | 100 A |
| `0x343B` | Parallel Discharge Current (whole system) | 0–1000 | 1 A | 100 | 100 A |
| `0x343C` | [Parallel control word](#parallel-control-word-0x343c) | 0–32767 | — | 4 | — |
| `0x343D` | Parallel Num | 0–32767 | — | 1 | — |
| `0x343E` | Parallel Addr | 0–32767 | — | 1 | — |
| `0x343F` | RS485 battery: cell voltage where charging starts to be reduced | 0–4000 | 0.001 V | 3450 | 3.450 V |
| `0x3440` | RS485 battery: largest allowed cell voltage difference | 0–4000 | 0.001 V | 400 | 0.400 V |
| `0x3441` | GEN Power | 0–30000 | 1 W | 8000 | 8000 W |
| `0x3442` | CT Limit Power | 0–30000 | 1 W | 0 | 0 W |
| `0x3443` | Advance Work Mode: 0 disabled, 1 sell first, 2 limited consumption, 3 zero export | 0–4 | — | 0 | — |
| `0x3444` | Grid Capacity Power | 0–30000 | 1 W | 16000 | 16000 W |
| `0x3445` | [Function word 2](#function-word-2-0x3445) | 0–32767 | — | 0 | — |
| `0x3446` | Slot1 Start Time (HHMM) | 0–2359 | — | 0 | — |
| `0x3447` | Slot1 Stop Time (HHMM) | 0–2359 | — | 500 | — |
| `0x3448` | Slot1 Power | 0–30000 | 1 W | 8000 | 8000 W |
| `0x3449` | Slot1 Bat Soc | 0–100 | 1 % | 50 | 50 % |
| `0x344A` | Slot2 Start Time (HHMM) | 0–2359 | — | 500 | — |
| `0x344B` | Slot2 Stop Time (HHMM) | 0–2359 | — | 800 | — |
| `0x344C` | Slot2 Power | 0–30000 | 1 W | 8000 | 8000 W |
| `0x344D` | Slot2 Bat Soc | 0–100 | 1 % | 50 | 50 % |
| `0x344E` | Slot3 Start Time (HHMM) | 0–2359 | — | 800 | — |
| `0x344F` | Slot3 Stop Time (HHMM) | 0–2359 | — | 1000 | — |
| `0x3450` | Slot3 Power | 0–30000 | 1 W | 8000 | 8000 W |
| `0x3451` | Slot3 Bat Soc | 0–100 | 1 % | 50 | 50 % |
| `0x3452` | Slot4 Start Time (HHMM) | 0–2359 | — | 1000 | — |
| `0x3453` | Slot4 Stop Time (HHMM) | 0–2359 | — | 1500 | — |
| `0x3454` | Slot4 Power | 0–30000 | 1 W | 8000 | 8000 W |
| `0x3455` | Slot4 Bat Soc | 0–100 | 1 % | 50 | 50 % |
| `0x3456` | Slot5 Start Time (HHMM) | 0–2359 | — | 1500 | — |
| `0x3457` | Slot5 Stop Time (HHMM) | 0–2359 | — | 1800 | — |
| `0x3458` | Slot5 Power | 0–30000 | 1 W | 8000 | 8000 W |
| `0x3459` | Slot5 Bat Soc | 0–100 | 1 % | 50 | 50 % |
| `0x345A` | Slot6 Start Time (HHMM) | 0–2359 | — | 1800 | — |
| `0x345B` | Slot6 Stop Time (HHMM) | 0–2359 | — | 2359 | — |
| `0x345C` | Slot6 Power | 0–30000 | 1 W | 8000 | 8000 W |
| `0x345D` | Slot6 Bat Soc | 0–100 | 1 % | 50 | 50 % |
| `0x345E` | Slot Grid Charge Enable: bit 0 is slot 1, bit 5 is slot 6 | 0–32767 | — | 0 | — |
| `0x345F` | Per slot, bit 0 is slot 1 and bit 5 is slot 6. Build 20240428: generator charging. December 2024: Slot Sell Enable | 0–32767 | — | 0 | — |
| `0x3460` | RS485 battery: cold-weather charge reduction, lower end | -100 to 100 | 1 °C | 0 | 0 °C |
| `0x3461` | RS485 battery: cold-weather charge reduction, upper end | -100 to 100 | 1 °C | 10 | 10 °C |
| `0x3462` | RS485 battery: hot-weather charge reduction, lower end | -100 to 100 | 1 °C | 45 | 45 °C |
| `0x3463` | RS485 battery: hot-weather charge reduction, upper end | -100 to 100 | 1 °C | 50 | 50 °C |
| `0x3466` | Zero Export Power | -500 to 500 | 1 W | 0 | 0 W |
| `0x3467` | AdvanMode Grid EodHyst | 0–100 | 1 % | 5 | 5 % |
| `0x3469` | GEN Stop2 SOC (Day Time) | 0–100 | 1 % | 50 | 50 % |
| `0x346A` | GEN Voltage Low (no effect) | 0–3000 | 0.1 V | 2000 | 200.0 V |
| `0x346B` | GEN Voltage High (no effect) | 0–3000 | 0.1 V | 2600 | 260.0 V |
| `0x346C` | GEN Frequency Low (no effect) | 4000–7000 | 0.01 Hz | 4500 | 45.00 Hz |
| `0x346D` | GEN Frequency High (no effect) | 4000–7000 | 0.01 Hz | 5500 | 55.00 Hz |
| `0x3470` | Lead-acid Bat Absorption V | 400–595 | 0.1 V | 560 | 56.0 V |
| `0x3476` | Lead-acid on-grid discharge cut-off (probably Grid Support Volts) | 400–595 | 0.1 V | 440 | 44.0 V |
| `0x3477` | Lead-acid discharge hysteresis (probably Eod Hyst) | 0–100 | 0.1 V | 20 | 2.0 V |
| `0x3479` | CT/Meter: 0 CT, 1 CHINT, 2 ACREL three-phase, 3 ACREL single-phase, 4 ACREL split-phase | 0–0 | — | 0 | — |
| `0x347A` | GEN Start Volt (Lead-Acid) | 400–595 | 0.1 V | 440 | 44.0 V |
| `0x347B` | GEN Stop Volt (Lead-Acid) | 400–595 | 0.1 V | 540 | 54.0 V |
| `0x347C` | Time-of-use weekdays: bit 0 Sunday to bit 6 Saturday | 0–32767 | — | 127 | — |
| `0x347E` | AC Couple ConnectTerminal: 0 disabled, 1 Load2, 2 Gen | 0–1 | — | 0 | — |
| `0x347F` | AC Couple Trip SOC | 0–100 | 1 % | 90 | 90 % |
| `0x3480` | AC Couple Response Coefficient | 1–100 | — | 60 | — |
| `0x3481` | AC Couple Trip Frequency (no effect) | 4000–7000 | 0.01 Hz | 6500 | 65.00 Hz |
| `0x3482` | CAN_BMSID | 0–32767 | — | 0 | — |
| `0x3484` | GEN WarmupTime (no effect) | 0–32767 | 1 s | 60 | 60 s |
| `0x3485` | GEN Stop PowerRatio (no effect) | 0–100 | 1 % | 0 | 0 % |
| `0x3486` | GEN stop confirmation time (no effect) | 0–32767 | 1 min | 60 | 60 min |
| `0x3487` | GEN StopTime (no effect) | 0–32767 | 1 min | 60 | 60 min |
| `0x348C` | AC charge power: most grid power used to charge the battery | 0–32767 | 1 W | 8000 | 8000 W |
| `0x348D` | Slot1 Bat Volt (Lead-acid) | 400–595 | 0.1 V | 440 | 44.0 V |
| `0x348E` | Slot2 Bat Volt (Lead-acid) | 400–595 | 0.1 V | 440 | 44.0 V |
| `0x348F` | Slot3 Bat Volt (Lead-acid) | 400–595 | 0.1 V | 440 | 44.0 V |
| `0x3490` | Slot4 Bat Volt (Lead-acid) | 400–595 | 0.1 V | 440 | 44.0 V |
| `0x3491` | Slot5 Bat Volt (Lead-acid) | 400–595 | 0.1 V | 440 | 44.0 V |
| `0x3492` | Slot6 Bat Volt (Lead-acid) | 400–595 | 0.1 V | 440 | 44.0 V |
| `0x3493` | OnGrid EodHyst | 0–100 | 1 % | 5 | 5 % |
| `0x3494` | Grid peak shaving power (no effect) | 0–30000 | 1 W | 8000 | 8000 W |
| `0x3495` | [Function word 3](#function-word-3-0x3495) | 0–3 | — | 0 | — |
| `0x3497` | Grid peak shaving start (HHMM, no effect) | 0–2359 | — | 0 | — |
| `0x3498` | Grid peak shaving stop (HHMM, no effect) | 0–2359 | — | 2359 | — |

Times are stored as HHMM in decimal, so 1530 is 15:30.

## Clock and Peak Shift (`0x3500`–`0x350F`)

| Register | Setting |
| --- | --- |
| `0x3500` | Year minus 2000 (high byte), month (low byte) |
| `0x3501` | Day (high byte) |
| `0x3502` | Hour (high byte), minute (low byte) |
| `0x3503` | Second (high byte), weekday (low byte, Sunday 0 to Saturday 6) |
| `0x3504` | Charge start time1 (HHMM) |
| `0x3505` | Charge end time1 (HHMM) |
| `0x3506` | Discharge start time1 (HHMM) |
| `0x3507` | Discharge end time1 (HHMM) |
| `0x3508` | Charge start time2 (HHMM) |
| `0x3509` | Charge end time2 (HHMM) |
| `0x350A` | Discharge start time2 (HHMM) |
| `0x350B` | Discharge end time2 (HHMM) |
| `0x350C` | Charge start time3 (HHMM) |
| `0x350D` | Charge end time3 (HHMM) |
| `0x350E` | Discharge start time3 (HHMM) |
| `0x350F` | Discharge end time3 (HHMM) |

## Grid protection and response (`0x2200`–`0x2243`, `0x231C`–`0x2323`)

Factory values are for the US standard. For other standards see [factory defaults for each grid standard](grid-standard-defaults.md).

| Register | Setting | Raw range | Unit per count | Factory raw value | Value |
| --- | --- | --- | --- | --- | --- |
| `0x2200` | Vac VarV1 | 800–1200 | 0.1 % | 920 | 92.0 % |
| `0x2201` | Vac VarV2 | 800–1200 | 0.1 % | 980 | 98.0 % |
| `0x2202` | Vac VarV3 | 800–1200 | 0.1 % | 1020 | 102.0 % |
| `0x2203` | Vac VarV4 | 800–1200 | 0.1 % | 1080 | 108.0 % |
| `0x2204` | Vac VarQ1 | 100–700 | 0.1 % | 440 | 44.0 % |
| `0x2205` | Vac VarQ2 | 0–700 | 0.1 % | 0 | 0.0 % |
| `0x2206` | Vac VarQ3 | 0–700 | 0.1 % | 0 | 0.0 % |
| `0x2207` | Vac VarQ4 | 100–700 | 0.1 % | 440 | 44.0 % |
| `0x2208` | Var Var RspTime | 1–9000 | 0.01 s | 50 | 0.50 s |
| `0x2209` | Inv NorRampRate | 1–10000 | 0.01 %Pn/s | 33 | 0.33 %Pn/s |
| `0x220A` | Inv SoftRampRate | 1–10000 | 0.01 %Pn/s | 33 | 0.33 %Pn/s |
| `0x220B` | Vac Pwr Start | 105–109 | 1 % | 106 | 106 % |
| `0x220C` | Vac Pwr Stop | 106–115 | 1 % | 110 | 110 % |
| `0x220D` | Vac Pwr RspTime | 50–6000 | 0.01 s | 50 | 0.50 s |
| `0x220E` | Fac HF2 Trip | 4000–7000 | 0.01 Hz | 6200 | 62.00 Hz |
| `0x220F` | Fac HF1 Trip | 4000–7000 | 0.01 Hz | 6120 | 61.20 Hz |
| `0x2210` | Fac LF1 Trip | 4000–7000 | 0.01 Hz | 5850 | 58.50 Hz |
| `0x2211` | Fac LF2 Trip | 4000–7000 | 0.01 Hz | 5650 | 56.50 Hz |
| `0x2212` | Fac HF2 ClrTime | 1–32767 | 0.01 s | 16 | 0.16 s |
| `0x2213` | Fac HF1 ClrTime | 1–32000 | 0.1 s | 3000 | 300.0 s |
| `0x2214` | Fac LF1 ClrTime | 1–32000 | 0.1 s | 3000 | 300.0 s |
| `0x2215` | Fac LF2 ClrTime | 1–32767 | 0.01 s | 16 | 0.16 s |
| `0x2216` | Vac HV2 Trip | 110–1400 | 0.1 % | 1200 | 120.0 % |
| `0x2217` | Vac LV2 Trip | 1–1000 | 0.1 % | 500 | 50.0 % |
| `0x2218` | Vac LV3 Trip | 1–1000 | 0.1 % | 500 | 50.0 % |
| `0x2219` | Vac HV1 ClrTime | 1–6000 | 0.1 s | 130 | 13.0 s |
| `0x221A` | Vac LV1 ClrTime | 1–6000 | 0.1 s | 210 | 21.0 s |
| `0x221B` | Vac LV2 ClrTime | 1–32767 | 0.01 s | 200 | 2.00 s |
| `0x221C` | Vac LV3 ClrTime | 1–32767 | 0.01 s | 200 | 2.00 s |
| `0x221D` | grid reconnection time | 1–6000 | 0.1 s | 3000 | 300.0 s |
| `0x221E` | Fac Pwr HFDb | 0–2000 | 0.001 Hz | 36 | 0.036 Hz |
| `0x221F` | Fac Pwr HFK | 1–300 | 1 %Pn/Hz | 40 | 40 %Pn/Hz |
| `0x2220` | Fac Pwr HFRspTime | 5–3000 | 0.01 s | 40 | 0.40 s |
| `0x2221` | Fac Pwr LFDb | 0–2000 | 0.001 Hz | 36 | 0.036 Hz |
| `0x2222` | Fac Pwr LFK | 1–50 | 1 %Pn/Hz | 40 | 40 %Pn/Hz |
| `0x2223` | Fac Pwr LFRspTime | 5–3000 | 0.01 s | 40 | 0.40 s |
| `0x2224` | Fac HF3 ClrTime | 1–32767 | 0.01 s | 16 | 0.16 s |
| `0x2225` | Fac LF3 ClrTime | 1–32767 | 0.01 s | 16 | 0.16 s |
| `0x2226` | Vac HV1 Trip | 1000–1400 | 0.1 % | 1100 | 110.0 % |
| `0x2227` | Vac LV1 Trip | 10–1000 | 0.1 % | 880 | 88.0 % |
| `0x2228` | Fac HF3 Trip | 4000–7000 | 0.01 Hz | 6200 | 62.00 Hz |
| `0x2229` | Fac LF3 Trip | 4000–7000 | 0.01 Hz | 5650 | 56.50 Hz |
| `0x222A` | Vac HV2 ClrTime | 1–32767 | 0.01 s | 16 | 0.16 s |
| `0x222B` | Vac HV3 Trip | 1000–1400 | 0.1 % | 1200 | 120.0 % |
| `0x222C` | Vac HV3 ClrTime | 1–6000 | 0.01 s | 16 | 0.16 s |
| `0x2233` | PQ_P1 | 0–100 | 1 % | 20 | 20 % |
| `0x2234` | PQ_P2 | 0–100 | 1 % | 50 | 50 % |
| `0x2235` | PQ_P3 | 0–100 | 1 % | 100 | 100 % |
| `0x2236` | PQ_P1' | 0–100 | 1 % | 20 | 20 % |
| `0x2237` | PQ_P2' | 0–100 | 1 % | 50 | 50 % |
| `0x2238` | PQ_P3' | 0–100 | 1 % | 100 | 100 % |
| `0x2239` | PQ_Q1 | -450 to 450 | 0.001 | 0 | 0.000 |
| `0x223A` | PQ_Q2 | -450 to 450 | 0.001 | 0 | 0.000 |
| `0x223B` | PQ_Q3 | -450 to 450 | 0.001 | -440 | -0.440 |
| `0x223C` | PQ_Q1' | -450 to 450 | 0.001 | 0 | 0.000 |
| `0x223D` | PQ_Q2' | -450 to 450 | 0.001 | 0 | 0.000 |
| `0x223E` | PQ_Q3' | -450 to 450 | 0.001 | 440 | 0.440 |
| `0x231C` | lockinPwr (no effect) | 0–32767 | 0.1 % | 200 | 20.0 % |
| `0x231D` | lockoutPwr (no effect) | 0–32767 | 0.1 % | 50 | 5.0 % |
| `0x231E` | PQ_response_time | 0–32767 | 0.1 s | 100 | 10.0 s |
| `0x231F` | Overfrequency recovery dead band (no effect) | 0–32767 | 0.001 Hz | 100 | 0.100 Hz |
| `0x2320` | ReconnectFreqUp | 0–32767 | 0.01 Hz | 6010 | 60.10 Hz |
| `0x2321` | ReconnectFreqLow | 0–32767 | 0.01 Hz | 5950 | 59.50 Hz |
| `0x2322` | ReconnectVoltUp | 0–32767 | 0.1 % | 1050 | 105.0 % |
| `0x2323` | ReconnectVoltLow | 0–32767 | 0.1 % | 917 | 91.7 % |

The slopes at `0x221F` and `0x2222` are listed here in whole %Pn/Hz because that matches the app and a working inverter. Megarevo's protocol gives 0.1 %Pn/Hz.

## Control words

Each bit is one on/off setting. To change one, read the word, change that bit only, and write the whole word back.

### Function word 1 (`0x3414`)

The factory value 1136 (`0x0470`) means bits 4, 5, 6 and 10 are on.

| Bit | App name | Effect when 1 |
| --- | --- | --- |
| 0 | Generating Voltage Response | On |
| 1 | Generating Frequency Response | On |
| 2 | Charging Voltage Response | On |
| 3 | Charging Frequency Response | On |
| 4 | Active Island Enable | Anti-islanding on |
| 5 | Leakage Current Detection Enable | On |
| 6 | Insulation Detection Enable | On |
| 7 | LVRT enable | No effect |
| 8 | HVRT enable | No effect |
| 9 | CT inversely | Direction of the L1 CT reversed. April: only with the single-phase setting |
| 10 | home load enable | Home load metering on |
| 11 | no bat func | Runs without a battery; battery-missing and BMS alarms suppressed |
| 12 | BMS Aux manage | The inverter may switch the charging and discharging of an RS485 battery |
| 13 | BatLowCap Standby | On |
| 14 | Forced OffGrid | No effect (listed for three-phase models) |

### Function word 2 (`0x3445`)

| Bit | App name | Effect when 1 |
| --- | --- | --- |
| 0 | Ban Fast Check of Grid Voltage | Meant: fast check **off**. No effect |
| 1 | 10Min Over Volt | No effect |
| 2 | Grid Charge Enable | Grid may charge the battery |
| 3 | Test Cmd2-Bit3 | "MPPT small coefficient" (protocol) or test mode (DSP). No effect in the December build |
| 4 | Time of Use Enable | On |
| 5 | Test Cmd2-Bit5 | Scaling for a different current-sense resistor: doubles the measured load current. Set by the firmware on units of 10 kW and up |
| 6 | Bat Priority | Battery charges before loads are supplied |
| 7 | Charge Solar Only | Grid never charges the battery |
| 8 | Test Cmd2-Bit8 | Meant: 2× overload. No effect |
| 9 | Test Cmd2-Bit9 | Independent L1/L2 regulation **off** |
| 10 | Cancel Battery LV alarm | Low battery voltage alarm **off** |
| 11 | DSP debug 485 | On LNA models meant as weak-grid mode. No effect |
| 12 | — | Relay check while running **off** |
| 13 | — | Sell First mode: solar charges the battery before it is exported |

### Function word 3 (`0x3495`)

Build 20240428 only accepts values 0–3 here. The December 2024 build accepts all bits, but doesn't pass bits 4 to 10 on to the DSP, so they do nothing. Leave bits 5 to 10 at 0 anyway: according to Megarevo's protocol V2.4 they switch off grid protection, and another build may do that.

| Bit | App name | Effect when 1 |
| --- | --- | --- |
| 0 | Grid Peak Shaving Enable | No effect |
| 1 | Generator ramp Enable | On. April: no effect |
| 2 | Test Cmd3-Bit2 | Gradual increase of the generator's charge current **off** |
| 3 | Off Grid Display Abnormal | Show grid faults while off-grid |
| 4 | Cei Eps Mutex | Meant: CEI and EPS functions exclude each other. No effect |
| 5 | Test Cmd3-Bit5 | Meant: level 1 voltage protection **off**. No effect |
| 6 | Test Cmd3-Bit6 | Meant: level 2 voltage protection **off**. No effect |
| 7 | Test Cmd3-Bit7 | Meant: level 3 voltage protection **off**. No effect |
| 8 | Test Cmd3-Bit8 | Meant: level 1 frequency protection **off**. No effect |
| 9 | Test Cmd3-Bit9 | Meant: level 2 frequency protection **off**. No effect |
| 10 | Test Cmd3-Bit10 | Meant: level 3 frequency protection **off**. No effect |
| 11 | Test Cmd3-Bit11 | Corrects the phase order of 208 V systems |
| 12 | 208V 3Ph wiring check Prohibited | Meant: wiring check **off**. No effect |
| 13 | L2 Reverse connection | Direction of the L2 CT reversed |
| 14 | CT self check | On |

### Generator control word (`0x3436`)

| Bit | App name | Effect when 1 |
| --- | --- | --- |
| 0 | GEN Enable | On |
| 1 | GEN Charge Enable | On |
| 2 | GEN Auto Start | On |
| 3 | GEN Manual Start / GEN Manual On | Manual mode |
| 4 | GEN Manual CMD | Generator told to run |
| 5 | GEN Connect to Grid Input | Generator is wired to the grid port. ⚠️ Replaces the grid standard's limits with `0x3407`–`0x340A`, even if bit 0 is off |
| 6 | — | Where generator power is displayed |
| 7 | — | Generator input used as a second load output |

### Parallel control word (`0x343C`)

The factory value 4 means only the common battery is on.

| Bit | App name | Effect when 1 |
| --- | --- | --- |
| 0 | Parallel Enable | On |
| 1 | Parallel Master/Slave | Slave (0 is master) |
| 2 | Common Battery Enable | On |
| 3 | Common GridCT Enable | On |
| 4 | 3 Phase Enable | On |
| 5–6 | Phase of this machine | 0 A, 1 B, 2 C |

## Sources

- Addresses, write limits and factory values: ARM firmware image `hybrid_appLNAV1.03.24B01D31_20240401.axf` (build 20240428), compared with `N3Hbw_24A26.axf` (December 2024).
- What the settings do: the code of both processors, see [what the firmware really does](firmware-behavior.md#how-this-was-worked-out).
- Names, units and bit meanings: Megarevo's "Hybrid Inverter Modbus Protocol V2.4", from the [dth.net archive](https://www.dth.net/solar/megarevo/manual/).
