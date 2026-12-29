# Megarevo firmware tools

Runs parts of the firmware of Megarevo LNA hybrid inverters on a PC, to find out what a setting, a limit or an alarm really does. The [Megarevo documentation](https://github.com/emerzon/megarevo-docs) used this method for everything it marks as *run*.

With it you can:

- **Repeat the documented results.** One command reruns them on a firmware file and shows which ones hold.
- **Look at a firmware version that nobody has documented.** For each check, you see which known version it behaves like, or that its behavior is new.
- **Ask your own questions** with a few lines of Python.

> **Good to know first**
>
> - It only reads firmware files on your PC. It doesn't connect to an inverter and can't change a firmware.
> - Nothing here was tested on a real inverter. It shows what the code does with the inputs it is given, not what a whole inverter does in a home.
> - No firmware is included, because it belongs to Megarevo. You need your own files.
> - This is not a Megarevo or Texas Instruments project.

## Install

You need Python 3.10 or newer.

```
git clone https://github.com/emerzon/megarevo-firmware-tools
cd megarevo-firmware-tools
pip install .
```

You also need the two firmware files of one version: the DSP file (`.out`) and the ARM file (`.axf`). The documentation [lists the files it is based on](https://github.com/emerzon/megarevo-docs/blob/main/docs/firmware-behavior.md#how-this-was-worked-out).

## Check a firmware version

```
python -m megarevo_fw check N3H_24C05dsp.out --arm N3Hbw_24A26.axf
```

This takes less than half a minute on a fast PC:

```
DSP file: December 2024
  ok  Which settings the ARM or the DSP drops on the way
  ok  Work Mode 3, Forced Off-grid, while grid, sun and battery are there
  ok  Grid Peak Shaving: 5 kW load during its hours, battery below the target of the time slot
  ...
68 as documented
```

| Mark | Meaning |
| --- | --- |
| `ok` | The result is the documented one. Numbers may differ by 3 %, or by 0.3 for small ones |
| `DIFFERENT` | The result is not the documented one. Both are shown |
| `like December 2024` | For a version without documentation: it behaves like that one |
| `new behavior` | It behaves like none of the documented versions, or the check doesn't fit this version. The measured values are shown. Look at the code before you draw a conclusion |
| `--` | The documentation says nothing about this point for this version |

Useful options: `-v` shows all measured values, and `--only overload fans` runs only the checks with these words in their names. Without `--arm`, the checks that need the ARM file are left out.

## Ask your own questions

```python
from megarevo_fw import Firmware

fw = Firmware('N3H_24C05dsp.out', 'N3Hbw_24A26.axf')

# The DSP of a 10 kW inverter that has just been switched on
d = fw.dsp.boot(kw=10)
d.call('App_BatParaConfig')
print(d['st_BatCapacity.f32_RatedCurr'])           # 190.0 A

# Which messages to the DSP change when the app sets the charge current to 50 A?
before = fw.arm.messages()
fw.arm.app_write(BatChgCurr=50)
after = fw.arm.messages()
print([number for number in after if after[number] != before[number]])    # [4]
```

Megarevo's files contain the names of routines and variables. `fw.dsp.program.functions`, `fw.dsp.program.variables` and `fw.arm.settings` list them. The files in [`megarevo_fw/claims`](megarevo_fw/claims) are good examples: each check sets the measurements it needs, runs one or more routines and reads the result.

## Can you trust the results?

The emulator for the DSP was written for this project, so it was compared with two descriptions of the same processor that other people wrote. All documented results are the same with each of them. [How the emulator was checked](docs/comparison.md) has the details, the mistakes this uncovered, and what is still not covered.

The larger risk is a wrong question. A check calls single routines with chosen measurements, and if a real inverter never gets into that state, the answer is worthless. So read a check before you rely on it. In particular, there is no model of:

- interrupts, timing and the second processor core (CLA) inside the DSP
- the power electronics, relays and sensors
- parallel operation of several inverters

It covers LNA models. G2 and H3 models use other firmware.

## What is in here

| Path | Contents |
| --- | --- |
| `megarevo_fw/c28x/` | For the DSP, a TI C28x: file reader, decoder, emulator, and the comparison with other descriptions |
| `megarevo_fw/arm.py` | For the ARM: changes settings like the app or the screen does, and collects the messages for the DSP |
| `megarevo_fw/dsp.py`, `plant.py` | The DSP firmware as an inverter that has just started, and a very simple home around it |
| `megarevo_fw/claims/` | The checks, with a link to the documentation for each |
| `tests/` | Tests that need no firmware: `python -m unittest` |

## Licence and credits

This project is under the [MIT licence](LICENSE). It contains no Megarevo code. The checks only refer to routines and variables by their names.

It uses [pyelftools](https://github.com/eliben/pyelftools) (public domain) and [Unicorn](https://github.com/unicorn-engine/unicorn) (GPL-2.0), which runs the ARM code. The comparison uses [pypcode](https://github.com/angr/pypcode) with the Ghidra modules [ghidra-c28x](https://github.com/mwdmwd/ghidra-c28x) and [ghidra-tms320c28x](https://github.com/outlandnish/ghidra-tms320c28x) (both Apache-2.0). None of them is included.

Most of the code was written by an AI, Claude.
