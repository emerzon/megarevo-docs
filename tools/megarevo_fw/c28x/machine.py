"""What every execution engine shares: memory, access to variables by name, and calls.

An engine adds registers and the execution of instructions. There are two: ``cpu.Cpu`` is this
project's own, ``pcode.PcodeCpu`` takes its instruction semantics from a Ghidra module.
"""

import struct
from array import array

RETURN = 0x3FFFFF           # return address of a routine started by call(); reaching it ends the run
ADDRESS_MASK = 0xFFFFF      # the emulated memory has 2^20 words, enough for the F28004x
START_OF_STACK = 0x400


class EmulationError(Exception):
    """The emulator met something it does not support, or a routine did not return."""


def float_bits(x):
    """Bit pattern of a number as a 32-bit float."""
    try:
        return struct.unpack('<I', struct.pack('<f', x))[0]
    except OverflowError:
        return 0x7F800000 if x > 0 else 0xFF800000


def bits_float(b):
    """The number that a 32-bit float pattern stands for."""
    return struct.unpack('<f', struct.pack('<I', b & 0xFFFFFFFF))[0]


def signed(value, bits):
    value &= (1 << bits) - 1
    return value - (1 << bits) if value >> (bits - 1) else value


class Machine:
    """Runs single routines of a program, on a memory that keeps its contents between calls."""

    def __init__(self, program):
        self.program = program
        self.mem = array('H', program.image)
        for address, value in program.initial.items():
            self.mem[address] = value
        self.stubs = {}         # start address -> Python function that replaces the routine
        self.steps = 0          # instructions executed so far

    # ---- memory, by word address

    def read16(self, a):
        return self.mem[a & ADDRESS_MASK]

    def read32(self, a):
        a &= ADDRESS_MASK - 1                     # the hardware ignores the lowest address bit
        return self.mem[a] | self.mem[a + 1] << 16

    def write16(self, a, v):
        self.mem[a & ADDRESS_MASK] = v & 0xFFFF

    def write32(self, a, v):
        a &= ADDRESS_MASK - 1
        self.mem[a] = v & 0xFFFF
        self.mem[a + 1] = v >> 16 & 0xFFFF

    # ---- variables, by name

    def __getitem__(self, name):
        address, bits, words, t = self.program.locate(name)
        if bits is not None:
            return self.mem[address] >> bits[0] & (1 << len(bits)) - 1
        if words == 2:
            v = self.read32(address)
            return bits_float(v) if t.is_float else signed(v, 32) if t.is_signed else v
        v = self.mem[address]
        return signed(v, 16) if t.is_signed else v

    def __setitem__(self, name, value):
        address, bits, words, t = self.program.locate(name)
        if bits is not None:
            mask = (1 << len(bits)) - 1
            self.mem[address] = self.mem[address] & ~(mask << bits[0]) & 0xFFFF | (int(value) & mask) << bits[0]
        elif words == 2:
            self.write32(address, float_bits(value) if t.is_float else int(value) & 0xFFFFFFFF)
        else:
            self.write16(address, int(value))

    def has(self, name):
        return self.program.has(name)

    def set(self, values=None, optional=None):
        """Set several variables. Names in ``optional`` are skipped if this firmware lacks them."""
        for name, value in (values or {}).items():
            self[name] = value
        for name, value in (optional or {}).items():
            if self.has(name):
                self[name] = value

    def address(self, name):
        return self.program.locate(name).address

    # ---- registers: provided by the engine

    def reg(self, name):
        raise NotImplementedError

    def set_reg(self, name, value):
        raise NotImplementedError

    def _run(self, address, limit):
        raise NotImplementedError

    # ---- calls

    def reset_registers(self):
        """The state in which the compiler expects a routine to start."""
        for r in ('ACC', 'P', 'XT', *('XAR%d' % i for i in range(8)), *('R%d' % i for i in range(8)), 'DP'):
            self.set_reg(r, 0)
        self.set_reg('SP', START_OF_STACK)

    def call(self, name, limit=400_000, **registers):
        """Run a routine until it returns. Arguments go into registers, as the compiler does it."""
        for r, v in registers.items():
            self.set_reg(r, float_bits(v) if isinstance(v, float) else v)
        self._run(self.program.function(name).start, limit)

    def stub(self, name, function):
        """Replace a routine, for example a hardware driver, by ``function(machine)``."""
        self.stubs[self.program.function(name).start] = function
