# How the emulator was checked

The DSP in these inverters is a Texas Instruments C28x. No ready-made emulator for it was found, so this project has its own ([`cpu.py`](../megarevo_fw/c28x/cpu.py)). A mistake in it could make a documented result wrong. This page describes how it was compared with other people's work, and what that doesn't prove.

Back to the [README](../README.md).

## What it was compared with

Two modules for the reverse engineering tool Ghidra describe what each C28x instruction does:

| | Module | Version | Independent? |
| --- | --- | --- | --- |
| A | [mwdmwd/ghidra-c28x](https://github.com/mwdmwd/ghidra-c28x) | `7fee548`, November 2026 | Yes |
| B | [outlandnish/ghidra-tms320c28x](https://github.com/outlandnish/ghidra-tms320c28x) | `381191e`, November 2026 | Partly. Some of it is adapted from A, and its authors say that an AI wrote most of it and ask readers to verify it |

[pypcode](https://github.com/angr/pypcode) turns these descriptions into simple steps, and [`pcode.py`](../megarevo_fw/c28x/pcode.py) runs those steps. This gives two more emulators whose knowledge of the processor doesn't come from this project. Where they disagreed, TI's manuals SPRU430 and SPRUHS1 decided.

## Results

**All documented results are the same on all three.** For the main module A, every measured value is identical to the last digit.

| | December 2024 | April 2024 |
| --- | --- | --- |
| This project | 68 of 68 as documented | 61 of 61 |
| Module A | 68 of 68 | 61 of 61 |
| Module B | 68 of 68 | 61 of 61 |

**Single instructions.** Every distinct instruction in a firmware file was run from random states, including difficult values such as infinity, not-a-number and the largest and smallest numbers. Afterwards all registers, flags and memory changes were compared with module A:

| | April 2024 | December 2024 | May 2025 |
| --- | --- | --- | --- |
| Distinct instructions | 12,962 | 13,484 | 13,673 |
| Comparisons | 2.6 million | 2.7 million | 2.7 million |
| Kinds of operations | 192 | 193 | 192 |
| Kinds that always agree | 191 | 192 | 191 |

The one that differs is `ADD loc16,#16bit`. TI's manual says that it sets the carry and overflow flags. Module A leaves them alone.

Module B differs in more operations. The one that matters most is `MOVIZ`: TI's manual says that it clears the lower half of the register, and module B doesn't. This makes some constants up to 0.8 % too large. For example, the rated battery current comes out as 110.27 A instead of 110 A.

**Decoding.** The length and kind of all 201,798 instructions in the three files agree with both modules. Only `SINPUF32` is missing from module A.

## Mistakes this uncovered

In the first version of the emulator, 30 of 193 kinds of operations deviated from TI's manuals, mostly in flags and in special values:

- carry, overflow, zero or negative flags of some shifts, minimum and maximum, negation, absolute value and repeated subtraction
- flags after a load that runs in parallel with a calculation
- tiny numbers and not-a-number in comparisons, minimum, maximum and the trigonometric instructions
- the sign of zero, and rounding of numbers exactly in the middle

All of them are corrected. None had changed a documented result: the 123 test runs behind the documentation gave identical output before and after the correction, and with module A.

## What this doesn't prove

- **The questions can still be wrong.** All three emulators run the same checks. If a check sets up an unrealistic situation, or calls the wrong routine, they all agree on the same wrong answer. When the checks were rewritten for this repository, a few statements in the documentation turned out to be incomplete or wrong for that reason, although the emulator had been right. They have been corrected.
- **None of this was compared with a real chip.**
- **Some parts are shared.** All three use the same file reader and the same basic arithmetic. The modules leave the sine and cosine, and the handling of special values in some instructions, to the program that uses them. Those come from this project, written from TI's manuals.
- **Some results are undefined.** TI doesn't say what the conversions `F32TOI16`, `F32TOI16R`, `F32TOI32` and `F32TOUI32` return for a number that doesn't fit, or `FRACF32` for infinity. Such cases were left out.

Not supported by this project's emulator: the interrupt registers and `IRET`, `PUSH RB`, `POP RB`, `PUSH ST1`, and the product shift modes. The code uses them for interrupts, start-up and writing the flash memory. A routine that reaches one of them stops with an error, so it can't give a wrong result. The flags `NI` and `ZI` in the floating-point status word are not kept either. In the three files, only interrupt routines store that word.

## Repeat it

You need Python 3.12 or newer, a firmware file, and a copy of a module:

```
pip install .[compare]
git clone https://github.com/mwdmwd/ghidra-c28x
python -m megarevo_fw crosscheck N3H_24C05dsp.out --module ghidra-c28x --samples 100
python -m megarevo_fw check N3H_24C05dsp.out --arm N3Hbw_24A26.axf --module ghidra-c28x
```

The first run compiles the module into a cache folder, `.cache/megarevo_fw` in your home folder. The environment variable `MEGAREVO_FW_CACHE` sets another place. Two names in the modules clash with words that the compiler in pypcode reserves, so the copy in the cache uses other names for them.
