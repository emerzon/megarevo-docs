# Alarm messages and what triggers them

What makes each alarm appear, according to the DSP firmware of the **December 2024** build. The April 2024 build has the same alarm list, and mostly the same limits. This is for LNA models with the text screen, such as the EG4 8KEXP-240V and Vestwoods SK-8LNA-A.

Back to the [main parameter guide](../README.md). See also [what the firmware really does](firmware-behavior.md).

> **⚠️ An alarm protects you and your equipment.** Find the cause before you reset it or change a limit. Nothing here was tested on a real inverter.

**Run** means the firmware's own code was executed with these values. **Read** means the condition was taken from the decompiled code. Currents and voltages are for 8 kW models unless the table says otherwise.

## Battery

| Message | What triggers it | Checked |
| --- | --- | --- |
| DischgOverCur | The battery discharges at more than twice its rated current (340 A) for 10 s | Run |
| BatDisconnect | Battery below 35 V. Clears at 40 V | Run |
| Bat Under Vol | Below the discharge cut-off voltage, below the lower of the two DOD limits, or the BMS forbids discharging | Read |
| Bat LowCapacity (lithium), Bat Low Vol (lead-acid) | Below the higher of the two DOD limits, or close to the cut-off voltage. A warning | Read |
| Bat over vol | Lead-acid: at *Lead-acid Bat Max V*, clears 3 V lower. Lithium with a BMS: 2.5 V above the charge voltage | Lead-acid run, lithium read |
| Chg over cur | Charging at 1.5 times the current limit for 4 s | Run |
| Bat over temp, Bat UnderTemp | Reported by the BMS | Read |
| Bat Reverse | Battery connected the wrong way round: below −5 V | Read |
| BMS Comm.fail | No messages from a CAN battery for 20 s (April: 10 s) | Run |

## Grid

| Message | What triggers it | Checked |
| --- | --- | --- |
| Grid low vol, Grid over vol, Grid low freq, Grid overFreq | Outside the limits in use. Which limits those are [depends on the grid standard](grid-standard-defaults.md#limits-the-inverter-really-uses) | Run |
| Grid Phase Err | Wrong phase order | Read |
| Grid Over Load | Loads fed through from the grid are too high. A warning only. [Limits](firmware-behavior.md#overload) | Run |
| **Relay OC**, or **BatCellUnball** with a lead-acid battery type | The grid and the inverter differ by more than 20 V for 1 s while connected, so a grid relay probably didn't close. **It has nothing to do with the battery's cells** | Run |
| GridRlyFault, BusRelayFault | A relay failed its self-test | Read |
| MeterCom.fail | No answer from the external meter | Read |

## Inverter and loads

| Message | What triggers it | Checked |
| --- | --- | --- |
| Over Load | Too much load on one leg, or too much battery current, while off-grid. [Limits and times](firmware-behavior.md#overload) | Run |
| Inv over cur | Peak current above 100 A (115 A on 10 kW models). **After the fifth time in 24 hours it stays until you restart the inverter** | Run |
| Inv short | A leg below 34 V (April: 70 V) and above 22 A for 0.2 s | Run |
| Inv under vol, Inv over vol, InvFreqAbnor | Off-grid output outside 60–140 V per leg, or outside 40–70 Hz | Run |
| IgbtTemp high | 80 °C on the inverter side or 85 °C on the battery side. Clears 10 °C lower | Run |
| Bus over vol | Internal DC bus above 560 V | Read |
| Bus under vol | Internal DC bus too low | Read |
| Load Ct fault | A current sensor shows more than 5 A while nothing is running | Run |
| Parallel fail | Problem on the connection between parallel inverters | Read |
| System fault | Internal fault | Read |

## Solar and leakage

| Message | What triggers it | Checked |
| --- | --- | --- |
| Pviso low | The insulation test of the solar wiring failed five times | Read |
| Gfci over | The leakage current jumps by 40 mA, 70 mA or 150 mA (tolerated for 10 cycles, 4 cycles or 1 cycle), or reaches 300 mA. Clears after 50 s below 15 mA | Jumps run, the rest read |
| Gfci fault | The leakage sensor failed its self-test | Read |

## Messages the DSP never sends

The texts below exist on the ARM, but no code was found in the DSP that raises them, in either build (read):

GridCtReverse · Bms sys fault · **Fan Fail** · **Arc Fault** · Bus soft fail · Inv soft fail · Bus short · **Fan fault** · EPS rly fault · Pv short · Byp rly fault · Current Dcover · Voltage Dcover

The April build never sends *MeterCom.fail* either, because it doesn't support an external meter.

⚠️ So the inverter most likely [won't tell you about a failed fan or an arc](firmware-behavior.md#arc-faults-and-failed-fans).
