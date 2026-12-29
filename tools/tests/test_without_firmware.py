"""Tests that need no firmware file. Run them with ``python -m unittest``.

The code in these tests is assembled by hand from the encodings in TI's instruction set manuals,
SPRU430 (integer core) and SPRUHS1 (floating point).
"""

import math
import unittest
from array import array
from types import SimpleNamespace

from megarevo_fw import claims, cli
from megarevo_fw.c28x.cpu import Cpu
from megarevo_fw.c28x.decoder import decode
from megarevo_fw.c28x.machine import EmulationError, bits_float, float_bits

START, SUBROUTINE = 0x8000, 0x8100
AL, AH, AR0, XAR0 = 0xA9, 0xA8, 0xA0, 0xA0                           # addressing-mode bytes for registers
LRETR = 0x0006
INFINITY, NOT_A_NUMBER, TINY = 0x7F800000, 0x7FC00000, 0x00000001


class HandAssembled:
    """Stands in for a firmware file."""

    def __init__(self, *words, subroutine=()):
        self.image = array('H', bytes(2 << 20))
        self.image[START:START + len(words)] = array('H', words)
        self.image[SUBROUTINE:SUBROUTINE + len(subroutine)] = array('H', subroutine)
        self.initial = {}

    def function(self, name): return SimpleNamespace(start=START)


def run(*words, subroutine=(), **registers):
    cpu = Cpu(HandAssembled(*words, LRETR, subroutine=subroutine))
    cpu.call('code', **registers)
    return cpu


def moviz(register, upper): return 0xE800 | upper >> 13, (upper << 3 | register) & 0xFFFF
def three(opcode, a, b, c): return opcode, c << 6 | b << 3 | a


class Decoder(unittest.TestCase):

    def check(self, words, length, operation, *operands):
        self.assertEqual(decode(array('H', words + (0, 0, 0)), 0), (length, operation, operands))

    def test_one_and_two_words(self):
        self.check((0x0205,), 1, 'MOVB_ACC', ('i', 5))
        self.check((LRETR,), 1, 'LRETR')
        self.check((0x0800 | AL, 0x1234), 2, 'ADD_MI', ('l16', AL), ('i', 0x1234))

    def test_long_call(self):
        self.check((0x7648, 0x1234), 2, 'LCR', ('a', 0x81234))

    def test_unknown_word(self):
        length, operation, _ = decode(array('H', (0x3EFF, 0)), 0)
        self.assertEqual((length, operation), (1, '??'))


class IntegerCore(unittest.TestCase):

    def test_result_and_return(self):
        self.assertEqual(run(0x0205, 0x0903).acc, 8)                 # MOVB ACC,#5  ADDB ACC,#3

    def test_call_and_return_address(self):
        cpu = run(0x0205, 0x7640, SUBROUTINE, 0x0901, subroutine=(0x0903, LRETR))
        self.assertEqual(cpu.acc, 9)
        self.assertEqual(cpu.sp, 0x400)                              # the stack is balanced

    def test_add_to_a_location_sets_carry_and_overflow(self):
        cpu = run(0x0800 | AL, 1, AL=0x7FFF)                         # ADD AL,#1
        self.assertEqual((cpu.reg('AL'), cpu.c, cpu.v, cpu.n, cpu.z), (0x8000, 0, 1, 1, 0))
        cpu = run(0x0800 | AL, 1, AL=0xFFFF)
        self.assertEqual((cpu.reg('AL'), cpu.c, cpu.v, cpu.n, cpu.z), (0, 1, 0, 0, 1))

    def test_repeated_shift(self):
        self.assertEqual(run(0xF603, 0xFF30, ACC=3).acc, 48)         # RPT #3 || LSL ACC,#1

    def test_division_by_repeated_subtraction(self):
        cpu = run(0xF60F, 0x1F00 | AR0, ACC=100, XAR0=7)             # RPT #15 || SUBCU ACC,AR0
        self.assertEqual((cpu.reg('AL'), cpu.reg('AH')), (14, 2))    # quotient and remainder

    def test_memory_through_a_pointer(self):
        cpu = Cpu(HandAssembled(0x1EC4, 0x0200, 0x06C4, LRETR))      # MOVL *+XAR4[0],ACC  MOVB ACC,#0  MOVL ACC,*+XAR4[0]
        cpu.call('code', ACC=0x12345678, XAR4=0x9000)
        self.assertEqual((cpu.acc, cpu.mem[0x9000], cpu.mem[0x9001]), (0x12345678, 0x5678, 0x1234))

    def test_unknown_instruction_is_an_error(self):
        with self.assertRaises(EmulationError): run(0x3EFF)

    def test_endless_loop_is_an_error(self):
        cpu = Cpu(HandAssembled(0x6F00))                             # SB 0,UNC jumps to itself
        with self.assertRaises(EmulationError): cpu.call('code', limit=1000)


class FloatingPoint(unittest.TestCase):

    def test_immediate_clears_the_lower_half(self):
        self.assertEqual(run(*moviz(0, 0x3FC0), R0=0xFFFFFFFF).r[0], float_bits(1.5))

    def test_rounding_to_even(self):
        for added, expected in ((2.0 ** -24, 1.0), (3 * 2.0 ** -24, 1 + 2.0 ** -22)):
            cpu = run(*three(0xE710, 0, 1, 2), R1=1.0, R2=added)     # ADDF32 R0H,R1H,R2H
            self.assertEqual(bits_float(cpu.r[0]), expected)

    def test_tiny_results_become_zero(self):
        cpu = run(*three(0xE700, 0, 1, 2), R1=1e-30, R2=1e-30)       # MPYF32 R0H,R1H,R2H
        self.assertEqual(cpu.r[0], 0)

    def test_comparison(self):
        def flags(a, b):
            cpu = run(0xE694, 1 << 3, R0=a, R1=b)                    # CMPF32 R0H,R1H
            return cpu.zf, cpu.nf
        self.assertEqual(flags(1.0, 2.0), (0, 1))
        self.assertEqual(flags(2.0, 2.0), (1, 0))
        self.assertEqual(flags(TINY, 0.0), (1, 0))                   # a tiny number counts as zero
        self.assertEqual(flags(NOT_A_NUMBER, INFINITY), (1, 0))      # not-a-number counts as infinity

    def test_sine_of_a_part_of_a_turn(self):
        cpu = run(0xE278, 1 << 3, R1=1 / 12)                         # SINPUF32 R0H,R1H
        self.assertAlmostEqual(bits_float(cpu.r[0]), math.sin(math.pi / 6), 6)


class Claims(unittest.TestCase):

    def test_tolerance(self):
        self.assertTrue(claims.agrees(101, 100))
        self.assertTrue(claims.agrees(0.82, 0.8))
        self.assertFalse(claims.agrees(110, 100))
        self.assertFalse(claims.agrees(None, 60))
        self.assertFalse(claims.agrees(60, None))
        self.assertFalse(claims.agrees({'a': 1}, {'a': 1, 'b': 2}))
        self.assertEqual(claims.differences({'a': 1, 'b': 5}, {'a': 1, 'b': 9, 'c': 3}), ['b', 'c'])

    def test_every_check_is_described(self):
        found = claims.load()
        self.assertGreater(len(found), 60)
        self.assertEqual(len({c.name for c in found}), len(found))
        for c in found:
            self.assertRegex(c.page, r'^[a-z-]+\.md#[a-z0-9-]+$')
            self.assertTrue(c.expected, c.name)
            self.assertLessEqual(set(c.expected), set(claims.BUILDS), c.name)

    def test_selection_by_a_word_in_the_title(self):
        self.assertEqual([c.name for c in cli.select(['Memory chip'])], ['what_is_saved'])
        self.assertEqual(len(cli.select(None)), len(claims.load()))
        with self.assertRaises(ValueError): cli.select(['no such check'])


if __name__ == '__main__':
    unittest.main()
