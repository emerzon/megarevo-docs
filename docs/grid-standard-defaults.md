# Factory defaults for each grid standard

What the inverter loads when you pick a **Grid Standard**, read from the ARM firmware image `hybrid_appLNAV1.03.24B01D31_20240401.axf` (build 20240428). The tables below are unchanged in the December 2024 build (`N3Hbw_24A26.axf`), except for two frequency limits noted there. That build also adds a separate table for `CN`, which is not shown here.

> **These are factory defaults, not advice.** Your utility or installer may have set other values, and other models or firmware builds can differ. Read the values on your own inverter before relying on this page, and do not change them without your utility's approval.

Back to the [main parameter guide](../README.md).

## Codes and what they load

Choosing a standard overwrites the voltage and frequency limits, the start delay and the whole trip table, so set the standard first and adjust anything else afterwards. Choosing the one that is already selected changes nothing.

⚠️ **These are the values the inverter stores, not always the ones it uses.** See [limits the inverter really uses](#limits-the-inverter-really-uses).

| Code | App | Inverter menu | Meaning | Voltage limits | Frequency limits | Start delay | Trip table loaded |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | `AU` | `AU` | Australia | 150–280 V | 47.00–53.00 Hz | 60 s | US (fallback) |
| 1 | `AU-W` | `AU_W` | Western Australia | 180–260 V | 45.00–52.50 Hz | 50 s | US (fallback) |
| 2 | `NZ` | `NZ` | New Zealand | 180–260 V | 45.00–52.00 Hz | 50 s | US (fallback) |
| 3 | `UK` | `UK` | United Kingdom | 184–264 V | 47.00–52.00 Hz | 50 s | UK |
| 4 | `PK` | `PK` | Pakistan | 184–264 V | 47.50–51.50 Hz | 50 s | PK |
| 5 | `KR` | `KR` | South Korea | 150–280 V | 55.00–65.00 Hz | 300 s | US (fallback) |
| 6 | `PHI` | `PHI` | Philippines | 150–280 V | 55.00–65.00 Hz | 300 s | US (fallback) |
| 7 | `CN` | `CN` | China | 150–280 V | 45.00–55.00 Hz | 60 s | US (fallback) |
| 8 | `US` | `US_CA` | United States | 150–280 V | 55.00–65.00 Hz | 60 s | US |
| 9 | `THAIL` | `THAIL` | Thailand (PEA) | 150–280 V | 57.00–63.00 Hz | 60 s | THAIL |
| 10 | `SA` | `ZA` | South Africa | 150–280 V | 47.00–53.00 Hz | 60 s | SA |
| 11 | `Custom` | `50HzCustom` | Custom, 50 Hz | 150–280 V | 42.00–58.00 Hz | 60 s | US (fallback) |
| 12 | `POL` | `POL` | Poland | 150–280 V | 47.00–53.00 Hz | 60 s | POL |
| 13 | `EN50549` | `EN50549` | EN 50549 (EU) | 150–280 V | 47.00–53.00 Hz | 60 s | EN50549 |
| 14 | `VDE4105` | `GER` | Germany | 150–280 V | 47.00–53.00 Hz | 60 s | VDE4105 |
| 15 | `JPN` | `60HzCustom` | **Custom, 60 Hz** (not a Japanese standard) | 180–280 V | 48.00–65.00 Hz | 60 s | US (fallback) |
| 16 | `ITA` | `ITA` | Italy | 150–280 V | 47.00–53.00 Hz | 60 s | ITA |
| 17 | `SLO` | `SLO` | Slovenia | 150–280 V | 47.00–53.00 Hz | 60 s | SLO |
| 18 | `CZE` | `CZE` | Czech Republic | 150–280 V | 47.00–53.00 Hz | 60 s | CZE |
| 19 | `SWE` | `SWE` | Sweden | 150–280 V | 47.00–53.00 Hz | 60 s | SWE |
| 20 | `HU` | `HU` | Hungary | 150–280 V | 47.00–53.00 Hz | 60 s | HU |
| 21 | `SK` | `SK` | Slovakia | 150–280 V | 47.00–53.00 Hz | 60 s | SK |
| 22 | `AT` | `AT` | Austria | 150–280 V | 47.00–53.00 Hz | 60 s | AT |
| 23 | `BE` | `BE` | Belgium | 150–280 V | 47.00–53.00 Hz | 60 s | BE |
| 24 | `JM` | `JM` | Jamaica | 150–280 V | 47.00–53.00 Hz | 60 s | US (fallback) |

Notes:

- **US (fallback):** this build has no table of its own for these codes and copies the US one into the trip registers. The DSP doesn't use them there, so do not read them as the limits in force.
- **Code 0 (Australia)** gets 180–260 V, 47–52 Hz and a start delay of 50 s when you choose it in the app, in both builds. The inverter's screen loads the values in the table. The DSP uses its own limits for the grid, so this only matters for a generator.
- **Code 9 (Thailand)** gets 57–63 Hz limits in this build, although its trip table is for a 50 Hz grid. This looks like a firmware mistake. The DSP uses its own 50 Hz limits for the grid, but [a running generator](firmware-behavior.md#generator) is checked against the stored ones.
- **December 2024 build:** through the app, code 11 (`Custom`) loads 45.00–55.00 Hz and code 15 (`JPN`) loads 55.00–65.00 Hz. On the inverter's own screen, both load the values in the table.
- **Code 10 (South Africa)** gets 57–63 Hz when you choose it on the inverter's screen, in both builds. The app loads the 47–53 Hz in the table. The DSP uses the trip table for the grid, so again this only matters for a generator.
- **A factory reset** keeps the standard, but sets 176–270 V, 42.00–60.00 Hz and a start delay of 30 s, whatever the standard is.
- **Start delay:** stored, but not used by the DSP. The reconnection time in the [reconnecting table](#reconnecting) is what counts.
- **`JPN` in the SolarMan app** is code 15, which both the firmware menu and Megarevo's protocol call 60 Hz custom.
- Megarevo's protocol V2.4 adds codes 25–32 (Ireland, Kuwait, Romania, France, Netherlands, Switzerland, Spain, Thailand MEA). Neither 2024 build checked here accepts them.

### American Standard Classification

Only used when the Grid Standard is `US`.

| Code | Class | Trip table loaded |
| --- | --- | --- |
| 0 | UL1741 & IEEE 1547-2020 | US |
| 1 | Rule 21 | US |
| 2 | SRD-UL1741 1.0 | US |
| 3 | UL1741 SB | US |
| 4 | UL1741 SA | US |
| 5 | HECO 2.0 | US: HECO 2.0 |
| 6 | Puerto Rico | US: Puerto Rico |

The first five classes load the same values in these builds. The DSP never receives the class, so there is no other difference.

## Limits the inverter really uses

On **LNA models**, the DSP decides which limits apply on the grid. This was found by running the code of both processors for every code, and is the same in the April and December 2024 builds. It was not tested on a real inverter.

| Standard | Limits in use | Can you change them? |
| --- | --- | --- |
| `US` | The trip settings below | Yes, in sections 12 and 13 of the guide |
| `SA` | The trip settings below | Yes, in sections 12 and 13 |
| `Custom`, `JPN` | Vac Min/Max and Fac Min/Max. Disconnects after 50 cycles outside them, or 7 cycles in the April build | Yes, in section 10 |
| `AU` | 180–260 V, 47–52 Hz | No |
| `AU-W`, `NZ` | 180–260 V, 45–52 Hz | No |
| `UK` | 184–264 V, 47–52 Hz | No |
| `PK` | 184–264 V, 47.5–51.5 Hz | No |
| `KR` | 184–264 V, 55–65 Hz | No |
| `PHI` | 150–280 V, 55–65 Hz | No |
| `CN` | 150–280 V, 47–53 Hz | No |
| `THAIL` | 198–240 V, 46.9–52.1 Hz | No |
| ⚠️ `POL`, `EN50549`, `VDE4105`, `JM` | **150–280 V, 40–70 Hz** | No |
| ⚠️ `ITA`, `SLO`, `CZE`, `SWE`, `HU`, `SK`, `AT`, `BE` | The ARM reports them to the DSP as `EN50549`: **150–280 V, 40–70 Hz** | No |

⚠️ The limits in the last two rows are much wider than those grid codes allow, and changing the trip settings doesn't help. LNA models are made for North America. Don't use one on a European grid without your utility's approval.

While a generator runs, [Vac Min/Max and Fac Min/Max apply](firmware-behavior.md#generator) with every standard.

## Voltage trip points

On LNA models, only `US` and `SA` [use these](#limits-the-inverter-really-uses).

Each cell is *threshold / clear time*: how far the voltage can go, and how long it may stay there before the inverter must disconnect. Thresholds are percentages of nominal voltage.

| Standard | HV1 | HV2 | HV3 | LV1 | LV2 | LV3 |
| --- | --- | --- | --- | --- | --- | --- |
| US | 110.0% / 13.0 s | 120.0% / 0.16 s | 120.0% / 0.16 s | 88.0% / 21.0 s | 50.0% / 2.00 s | 50.0% / 2.00 s |
| US: HECO 2.0 | 110.0% / 13.0 s | 120.0% / 0.16 s | 120.0% / 0.16 s | 88.0% / 21.0 s | 50.0% / 2.00 s | 50.0% / 2.00 s |
| US: Puerto Rico | 110.0% / 1.0 s | 120.0% / 0.16 s | 120.0% / 0.16 s | 88.0% / 2.0 s | 60.0% / 1.00 s | 45.0% / 0.16 s |
| SA | 110.0% / 40.0 s | 115.0% / 2.00 s | 120.0% / 0.16 s | 85.0% / 10.0 s | 50.0% / 0.20 s | 50.0% / 0.20 s |
| POL | 110.0% / 3.0 s | 115.0% / 0.10 s | 120.0% / 0.10 s | 85.0% / 1.4 s | 50.0% / 0.10 s | 40.0% / 0.10 s |
| EN50549 | 115.0% / 100.0 s | 118.0% / 0.10 s | 120.0% / 0.10 s | 85.0% / 100.0 s | 80.0% / 0.10 s | 80.0% / 0.10 s |
| VDE4105 | 110.0% / 0.1 s | 125.0% / 0.10 s | 125.0% / 0.10 s | 80.0% / 3.0 s | 45.0% / 0.30 s | 40.0% / 0.10 s |
| ITA | 110.0% / 3.0 s | 115.0% / 0.20 s | 115.0% / 0.20 s | 85.0% / 1.5 s | 15.0% / 0.20 s | 15.0% / 0.20 s |
| UK | 114.0% / 1.0 s | 119.0% / 0.50 s | 119.0% / 0.50 s | 80.0% / 2.5 s | 80.0% / 2.50 s | 80.0% / 2.50 s |
| THAIL | 109.0% / 1.5 s | 120.0% / 0.10 s | 130.0% / 0.10 s | 91.0% / 1.5 s | 50.0% / 2.00 s | 50.0% / 0.10 s |
| PK | 110.0% / 1.9 s | 120.0% / 0.10 s | 120.0% / 0.10 s | 85.0% / 1.9 s | 50.0% / 0.10 s | 50.0% / 0.10 s |
| HU | 110.0% / 60.0 s | 110.0% / 60.00 s | 110.0% / 60.00 s | 80.0% / 300.0 s | 80.0% / 300.00 s | 80.0% / 300.00 s |
| SK | 110.0% / 0.1 s | 115.0% / 0.10 s | 110.0% / 0.10 s | 85.0% / 0.1 s | 50.0% / 0.10 s | 80.0% / 0.10 s |
| BE | 115.0% / 0.2 s | 115.0% / 0.20 s | 115.0% / 0.20 s | 80.0% / 0.2 s | 80.0% / 0.20 s | 80.0% / 0.20 s |
| CZE | 115.0% / 1.4 s | 120.0% / 0.10 s | 120.0% / 0.10 s | 85.0% / 1.4 s | 50.0% / 1.00 s | 50.0% / 1.00 s |
| SWE | 111.0% / 60.0 s | 115.0% / 0.20 s | 115.0% / 0.20 s | 85.0% / 0.2 s | 76.0% / 0.10 s | 76.0% / 0.10 s |
| AT | 115.0% / 1.0 s | 118.0% / 0.10 s | 120.0% / 0.10 s | 85.0% / 1.2 s | 76.0% / 0.10 s | 76.0% / 0.10 s |
| SLO | 111.0% / 1.9 s | 115.0% / 0.10 s | 115.0% / 0.10 s | 85.0% / 1.9 s | 70.0% / 0.10 s | 70.0% / 0.10 s |

## Frequency trip points

On LNA models, only `US` and `SA` [use these](#limits-the-inverter-really-uses).

| Standard | HF1 | HF2 | HF3 | LF1 | LF2 | LF3 |
| --- | --- | --- | --- | --- | --- | --- |
| US | 61.20 Hz / 300.0 s | 62.00 Hz / 0.16 s | 62.00 Hz / 0.16 s | 58.50 Hz / 300.0 s | 56.50 Hz / 0.16 s | 56.50 Hz / 0.16 s |
| US: HECO 2.0 | 63.00 Hz / 299.0 s | 65.00 Hz / 0.16 s | 65.00 Hz / 0.16 s | 57.00 Hz / 299.0 s | 50.00 Hz / 0.16 s | 50.00 Hz / 0.16 s |
| US: Puerto Rico | 60.50 Hz / 300.0 s | 61.50 Hz / 10.00 s | 61.50 Hz / 10.00 s | 59.20 Hz / 300.0 s | 57.50 Hz / 10.00 s | 57.50 Hz / 10.00 s |
| SA | 52.00 Hz / 0.4 s | 52.00 Hz / 0.40 s | 52.00 Hz / 0.40 s | 47.50 Hz / 0.4 s | 47.50 Hz / 0.40 s | 47.50 Hz / 0.40 s |
| POL | 52.00 Hz / 0.4 s | 53.00 Hz / 0.10 s | 62.00 Hz / 0.10 s | 47.50 Hz / 0.4 s | 45.00 Hz / 0.10 s | 45.00 Hz / 0.10 s |
| EN50549 | 51.50 Hz / 100.0 s | 52.00 Hz / 0.10 s | 62.00 Hz / 0.10 s | 47.50 Hz / 100.0 s | 47.00 Hz / 0.10 s | 45.00 Hz / 0.10 s |
| VDE4105 | 51.50 Hz / 0.1 s | 52.00 Hz / 0.10 s | 62.00 Hz / 0.10 s | 47.50 Hz / 0.1 s | 47.50 Hz / 0.10 s | 45.00 Hz / 0.10 s |
| ITA | 50.20 Hz / 0.1 s | 51.50 Hz / 0.10 s | 51.50 Hz / 0.10 s | 49.80 Hz / 0.1 s | 47.50 Hz / 0.10 s | 47.50 Hz / 0.10 s |
| UK | 52.00 Hz / 0.5 s | 52.00 Hz / 0.50 s | 52.00 Hz / 0.50 s | 47.50 Hz / 20.0 s | 47.00 Hz / 0.50 s | 47.00 Hz / 0.50 s |
| THAIL | 52.10 Hz / 1.5 s | 62.00 Hz / 0.10 s | 67.00 Hz / 4.00 s | 46.90 Hz / 1.5 s | 46.50 Hz / 300.00 s | 45.00 Hz / 3.00 s |
| PK | 51.00 Hz / 0.1 s | 51.00 Hz / 0.10 s | 52.00 Hz / 0.10 s | 49.00 Hz / 0.1 s | 49.00 Hz / 0.10 s | 45.00 Hz / 0.10 s |
| HU | 51.50 Hz / 10.0 s | 51.50 Hz / 10.00 s | 51.50 Hz / 10.00 s | 47.50 Hz / 10.0 s | 47.50 Hz / 10.00 s | 47.50 Hz / 10.00 s |
| SK | 51.50 Hz / 0.1 s | 51.50 Hz / 0.10 s | 52.50 Hz / 0.10 s | 47.50 Hz / 0.1 s | 47.00 Hz / 0.10 s | 45.00 Hz / 0.10 s |
| BE | 51.50 Hz / 0.2 s | 51.50 Hz / 0.20 s | 51.50 Hz / 0.20 s | 47.50 Hz / 0.2 s | 47.50 Hz / 0.20 s | 47.50 Hz / 0.20 s |
| CZE | 52.00 Hz / 0.4 s | 52.50 Hz / 0.40 s | 53.00 Hz / 0.40 s | 47.50 Hz / 0.4 s | 47.00 Hz / 0.40 s | 46.50 Hz / 0.40 s |
| SWE | 51.00 Hz / 0.5 s | 52.00 Hz / 0.10 s | 52.00 Hz / 0.10 s | 47.00 Hz / 0.5 s | 47.00 Hz / 0.50 s | 45.00 Hz / 0.10 s |
| AT | 52.00 Hz / 0.1 s | 52.00 Hz / 0.10 s | 62.00 Hz / 0.10 s | 47.00 Hz / 0.4 s | 45.00 Hz / 0.10 s | 45.00 Hz / 0.10 s |
| SLO | 52.00 Hz / 0.1 s | 52.50 Hz / 0.10 s | 53.00 Hz / 0.10 s | 47.00 Hz / 0.1 s | 46.50 Hz / 0.10 s | 46.50 Hz / 0.10 s |

## Reconnecting

Voltage and frequency must both be inside the window for the whole reconnection time.

| Standard | Voltage window | Frequency window | Reconnection time | Normal ramp | Ramp after a grid fault |
| --- | --- | --- | --- | --- | --- |
| US | 91.7%–105.0% | 59.50–60.10 Hz | 300.0 s | 0.33 %Pn/s | 0.33 %Pn/s |
| US: HECO 2.0 | 91.7%–105.0% | 59.50–60.10 Hz | 300.0 s | 0.33 %Pn/s | 0.33 %Pn/s |
| US: Puerto Rico | 88.0%–105.0% | 59.50–60.10 Hz | 300.0 s | 0.25 %Pn/s | 0.25 %Pn/s |
| SA | 85.0%–110.0% | 47.00–50.50 Hz | 60.0 s | 0.14 %Pn/s | 0.14 %Pn/s |
| POL | 85.0%–110.0% | 49.00–50.10 Hz | 60.0 s | 0.14 %Pn/s | 0.14 %Pn/s |
| EN50549 | 85.0%–110.0% | 49.50–50.10 Hz | 60.0 s | 0.30 %Pn/s | 0.30 %Pn/s |
| VDE4105 | 85.0%–110.0% | 47.50–50.10 Hz | 60.0 s | 0.14 %Pn/s | 0.14 %Pn/s |
| ITA | 86.0%–109.0% | 49.90–50.10 Hz | 300.0 s | 0.30 %Pn/s | 0.30 %Pn/s |
| UK | 87.0%–114.0% | 47.50–52.00 Hz | 60.0 s | 10.00 %Pn/s | 10.00 %Pn/s |
| THAIL | 85.0%–110.0% | 47.00–50.50 Hz | 120.0 s | 1.60 %Pn/s | 1.60 %Pn/s |
| PK | 85.0%–110.0% | 49.00–51.00 Hz | 60.0 s | 1.00 %Pn/s | 1.00 %Pn/s |
| HU | 80.0%–110.0% | 47.50–51.50 Hz | 300.0 s | 1.00 %Pn/s | 1.00 %Pn/s |
| SK | 85.0%–110.0% | 47.50–51.50 Hz | 60.0 s | 1.00 %Pn/s | 1.00 %Pn/s |
| BE | 85.0%–110.0% | 49.90–50.10 Hz | 60.0 s | 0.16 %Pn/s | 0.16 %Pn/s |
| CZE | 85.0%–110.0% | 49.50–50.10 Hz | 60.0 s | 0.09 %Pn/s | 0.09 %Pn/s |
| SWE | 85.0%–111.0% | 47.00–51.00 Hz | 60.0 s | 0.09 %Pn/s | 0.09 %Pn/s |
| AT | 85.0%–110.0% | 47.50–50.10 Hz | 60.0 s | 1.00 %Pn/s | 1.00 %Pn/s |
| SLO | 86.0%–110.0% | 49.90–51.00 Hz | 60.0 s | 0.09 %Pn/s | 0.09 %Pn/s |

## Volt-VAR curve (QU)

Used only when Reactive Type is `QUWave`.

| Standard | V1 | V2 | V3 | V4 | Q1 | Q2 | Q3 | Q4 | Response time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| US | 92.0% | 98.0% | 102.0% | 108.0% | 44.0% | 0.0% | 0.0% | 44.0% | 0.50 s |
| US: HECO 2.0 | 92.0% | 98.0% | 102.0% | 108.0% | 44.0% | 0.0% | 0.0% | 44.0% | 0.50 s |
| US: Puerto Rico | 92.0% | 98.0% | 100.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 0.50 s |
| SA | 94.0% | 97.0% | 103.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 10.00 s |
| POL | 92.0% | 94.0% | 106.0% | 108.0% | 44.0% | 0.0% | 0.0% | 44.0% | 0.50 s |
| EN50549 | 93.0% | 97.0% | 103.0% | 107.0% | 44.0% | 0.0% | 0.0% | 44.0% | 3.00 s |
| VDE4105 | 93.0% | 97.0% | 103.0% | 107.0% | 44.0% | 0.0% | 0.0% | 44.0% | 1.00 s |
| ITA | 90.0% | 92.0% | 108.0% | 110.0% | 44.0% | 0.0% | 0.0% | 44.0% | 3.00 s |
| UK | 93.0% | 97.0% | 103.0% | 107.0% | 44.0% | 0.0% | 0.0% | 44.0% | 3.00 s |
| THAIL | 94.0% | 97.0% | 103.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 10.00 s |
| PK | 94.0% | 97.0% | 103.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 3.00 s |
| HU | 94.0% | 97.0% | 103.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 10.00 s |
| SK | 94.0% | 97.0% | 103.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 10.00 s |
| BE | 94.0% | 97.0% | 103.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 10.00 s |
| CZE | 94.0% | 97.0% | 105.0% | 108.0% | 44.0% | 0.0% | 0.0% | 44.0% | 3.00 s |
| SWE | 94.0% | 97.0% | 103.0% | 106.0% | 60.0% | 0.0% | 0.0% | 60.0% | 3.00 s |
| AT | 94.0% | 97.0% | 103.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 10.00 s |
| SLO | 94.0% | 97.0% | 103.0% | 106.0% | 44.0% | 0.0% | 0.0% | 44.0% | 3.00 s |

## Volt-Watt (PU) and Frequency-Watt (PF) curves

Each curve only acts if its response switch is on. All four switches are off in the factory settings.

| Standard | Volt-Watt start–stop | Volt-Watt response | High-frequency dead band | High-frequency slope | Low-frequency dead band | Low-frequency slope |
| --- | --- | --- | --- | --- | --- | --- |
| US | 106–110% | 0.50 s | 0.036 Hz | 40 %Pn/Hz | 0.036 Hz | 40 %Pn/Hz |
| US: HECO 2.0 | 106–110% | 0.50 s | 0.036 Hz | 40 %Pn/Hz | 0.036 Hz | 40 %Pn/Hz |
| US: Puerto Rico | 106–110% | 0.50 s | 0.036 Hz | 40 %Pn/Hz | 0.036 Hz | 40 %Pn/Hz |
| SA | 106–110% | 10.00 s | 0.500 Hz | 45 %Pn/Hz | 0.250 Hz | 45 %Pn/Hz |
| POL | 110–113% | 6.00 s | 0.200 Hz | 45 %Pn/Hz | 1.000 Hz | 45 %Pn/Hz |
| EN50549 | 108–112% | 6.00 s | 0.200 Hz | 45 %Pn/Hz | 0.250 Hz | 45 %Pn/Hz |
| VDE4105 | 108–112% | 6.00 s | 0.500 Hz | 45 %Pn/Hz | 0.000 Hz | 45 %Pn/Hz |
| ITA | 108–112% | 30.00 s | 0.200 Hz | 25 %Pn/Hz | 0.200 Hz | 45 %Pn/Hz |
| UK | 108–112% | 6.00 s | 0.400 Hz | 20 %Pn/Hz | 0.200 Hz | 45 %Pn/Hz |
| THAIL | 106–110% | 10.00 s | 0.500 Hz | 50 %Pn/Hz | 0.250 Hz | 50 %Pn/Hz |
| PK | 108–112% | 6.00 s | 0.500 Hz | 45 %Pn/Hz | 0.000 Hz | 45 %Pn/Hz |
| HU | 106–110% | 10.00 s | 0.200 Hz | 4 %Pn/Hz | 0.500 Hz | 45 %Pn/Hz |
| SK | 110–113% | 10.00 s | 0.200 Hz | 45 %Pn/Hz | 0.250 Hz | 45 %Pn/Hz |
| BE | 106–110% | 10.00 s | 0.200 Hz | 45 %Pn/Hz | 0.250 Hz | 45 %Pn/Hz |
| CZE | 106–110% | 6.00 s | 0.200 Hz | 50 %Pn/Hz | 0.500 Hz | 45 %Pn/Hz |
| SWE | 106–110% | 6.00 s | 0.500 Hz | 45 %Pn/Hz | 0.250 Hz | 45 %Pn/Hz |
| AT | 110–113% | 6.00 s | 0.500 Hz | 45 %Pn/Hz | 0.250 Hz | 45 %Pn/Hz |
| SLO | 106–110% | 6.00 s | 0.200 Hz | 45 %Pn/Hz | 1.000 Hz | 45 %Pn/Hz |

The frequency response time is 0.50 s for every table except US and HECO 2.0 (0.40 s).

## Watt-VAR curve (PQ)

One set for all standards. Used only when Reactive Type is `QPWave`. Unprimed points apply when exporting, primed points when charging from the grid.

| Point | Active power (% of rated) | Reactive power (per unit) |
| --- | --- | --- |
| 1 | 20% | 0 |
| 2 | 50% | 0 |
| 3 | 100% | -0.44 |
| 1' | 20% | 0 |
| 2' | 50% | 0 |
| 3' | 100% | +0.44 |

## How these values were obtained

Megarevo ships the ARM image with its symbol names and debug information intact. The startup code was run in a CPU emulator to unpack the default tables, and the firmware's own routines were run once per code to see which table and limits each one loads. To find the limits in use, the result was passed on to the DSP's code, which was run in an [emulator of its own](firmware-behavior.md#how-this-was-worked-out). Units come from Megarevo's Modbus protocol V2.4 and were cross-checked against a parameter export from a working R10KLNA. No Megarevo code is reproduced here.
