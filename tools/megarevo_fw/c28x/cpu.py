"""A TI C28x emulator: the integer core, FPU32, and the TMU instructions that the firmware uses.

It exists to run single routines and look at the result. It is not a model of the whole chip:

* no peripherals, interrupts, pipeline or timing; peripheral registers are plain memory
* no CLA, the second processor on the chip
* an operation it does not know raises EmulationError instead of being guessed

``docs/comparison.md`` describes how it was checked.
"""

import math

from .decoder import decode
from .machine import RETURN, EmulationError, Machine, bits_float, float_bits, signed

MASK32 = 0xFFFFFFFF
MASK64 = 0xFFFFFFFFFFFFFFFF
TWO_PI = 2 * math.pi
SMALLEST = 2.0 ** -126                                               # smallest float in the usual format

# Registers that an addressing-mode byte can name
REGISTERS_16 = {0: 'AH', 1: 'AL', 2: 'PH', 3: 'PL', 4: 'T', 5: 'SP'}
REGISTERS_32 = {1: 'ACC', 3: 'P', 4: 'XT'}


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v & 0x8000 else v


def s32(v):
    v &= MASK32
    return v - (1 << 32) if v >> 31 else v


def _comparable(b):
    """In comparisons, a number too small for the usual format counts as zero, and not-a-number as infinity."""
    if b & 0x7F800000 == 0: return 0.0
    if b & 0x7FFFFFFF > 0x7F800000: return -math.inf if b >> 31 else math.inf
    return bits_float(b)


def _limited(b):
    """MAXF32 and MINF32 never return a tiny number or not-a-number."""
    if b & 0x7F800000 == 0: return b if b == 0x80000000 else 0
    return 0x7F800000 if b & 0x7FFFFFFF > 0x7F800000 else b


class Cpu(Machine):

    def __init__(self, program):
        super().__init__(program)
        self._decoded = {}
        self.acc = self.p = self.xt = self.dp = 0
        self.xar = [0] * 8
        self.r = [0] * 8                                             # FPU registers, as bit patterns
        self.sp = 0x400
        self.rpc = RETURN
        self.z = self.n = self.c = self.v = self.tc = 0
        self.sxm = 1                                                 # sign extension, on in compiled code
        self.zf = self.nf = self.tf = self.stf = 0                   # FPU flags and status word
        self.sp_aligned = 0                                          # SPA bit, for ASP and NASP
        self.pass_no = 0                                             # which pass of RPT is running

    # ---- registers

    def reg(self, name):
        if name == 'ACC': return self.acc
        if name == 'AL': return self.acc & 0xFFFF
        if name == 'AH': return self.acc >> 16
        if name[:3] == 'XAR': return self.xar[int(name[3])]
        if name[:2] == 'AR': return self.xar[int(name[2])] & 0xFFFF
        if name[0] == 'R': return self.r[int(name[1])]
        if name == 'P': return self.p
        if name == 'PL': return self.p & 0xFFFF
        if name == 'PH': return self.p >> 16
        if name == 'XT': return self.xt
        if name == 'T': return self.xt >> 16
        if name == 'TL': return self.xt & 0xFFFF
        if name == 'SP': return self.sp
        if name == 'DP': return self.dp
        raise KeyError(name)

    def set_reg(self, name, v):
        if name == 'ACC': self.acc = v & MASK32
        elif name == 'AL': self.acc = self.acc & 0xFFFF0000 | v & 0xFFFF
        elif name == 'AH': self.acc = self.acc & 0xFFFF | (v & 0xFFFF) << 16
        elif name[:3] == 'XAR': self.xar[int(name[3])] = v & MASK32
        elif name[:2] == 'AR': i = int(name[2]); self.xar[i] = self.xar[i] & 0xFFFF0000 | v & 0xFFFF
        elif name[0] == 'R': self.r[int(name[1])] = v & MASK32
        elif name == 'P': self.p = v & MASK32
        elif name == 'PL': self.p = self.p & 0xFFFF0000 | v & 0xFFFF
        elif name == 'PH': self.p = self.p & 0xFFFF | (v & 0xFFFF) << 16
        elif name == 'XT': self.xt = v & MASK32
        elif name == 'T': self.xt = self.xt & 0xFFFF | (v & 0xFFFF) << 16
        elif name == 'TL': self.xt = self.xt & 0xFFFF0000 | v & 0xFFFF
        elif name == 'SP': self.sp = v & 0xFFFF
        elif name == 'DP': self.dp = v & 0xFFFF
        else: raise KeyError(name)

    # ---- addressing modes

    def place(self, operand):
        """Where an operand is: a word address, or the name of a register. Updates the pointer registers."""
        kind, b = operand
        wide = kind == 'l32'
        step = 2 if wide else 1
        n = b & 7
        if b < 0x40: return (self.dp << 6 | b) & 0x3FFFFF            # @6bit
        if b < 0x80: return self.sp - (b & 0x3F)                     # *-SP[6bit]
        if b >= 0xC0: return self.xar[n] + (b >> 3 & 7)              # *+XARn[3bit]
        mode = b >> 3
        if mode == 0x10:                                             # *XARn++
            a = self.xar[n]; self.xar[n] = a + step & MASK32; return a
        if mode == 0x11:                                             # *--XARn
            self.xar[n] = self.xar[n] - step & MASK32; return self.xar[n]
        if mode == 0x12: return self.xar[n] + (self.xar[0] & 0xFFFF)     # *+XARn[AR0]
        if mode == 0x13: return self.xar[n] + (self.xar[1] & 0xFFFF)     # *+XARn[AR1]
        if mode == 0x14: return ('XAR%d' if wide else 'AR%d') % n        # @XARn, @ARn
        if mode == 0x15: return (REGISTERS_32 if wide else REGISTERS_16)[n]
        if b == 0xBD: a = self.sp; self.sp += step; return a         # *SP++
        if b == 0xBE: self.sp -= step; return self.sp                # *--SP
        raise EmulationError('addressing mode %#04x' % b)

    def read(self, place, wide):
        if isinstance(place, str): return self.reg(place)
        return self.read32(place) if wide else self.read16(place)

    def write(self, place, wide, v):
        if isinstance(place, str): self.set_reg(place, v)
        elif wide: self.write32(place, v)
        else: self.write16(place, v)

    def load(self, operand):
        return self.read(self.place(operand), operand[0] == 'l32')

    def store(self, operand, v):
        """Write an operand. A store to AL, AH or ACC also sets the flags, like any load of them."""
        wide = operand[0] == 'l32'
        a = self.place(operand)
        self.write(a, wide, v)
        if a in ('AL', 'AH', 'ACC'): self.flags(v, 32 if wide else 16)

    # ---- arithmetic with flags

    def flags(self, v, bits):
        v &= (1 << bits) - 1
        self.z, self.n = int(v == 0), v >> bits - 1

    def set_acc(self, v):
        self.acc = v & MASK32
        self.z, self.n = int(self.acc == 0), self.acc >> 31

    def add(self, a, b, bits, carry=0):
        mask = (1 << bits) - 1
        a &= mask; b &= mask
        total = a + b + carry
        v = total & mask
        self.c = total >> bits
        self.v |= ((a ^ v) & (b ^ v)) >> bits - 1 & 1
        self.flags(v, bits)
        return v

    def sub(self, a, b, bits):
        mask = (1 << bits) - 1
        a &= mask; b &= mask
        v = a - b & mask
        self.c = int(a >= b)
        self.v |= ((a ^ b) & (a ^ v)) >> bits - 1 & 1
        self.flags(v, bits)
        return v

    def compare(self, a, b, bits):
        mask = (1 << bits) - 1
        self.z = int(a & mask == b & mask)
        self.n = int(signed(a, bits) < signed(b, bits))
        self.c = int(a & mask >= b & mask)

    def compare_float(self, a, b):
        """Flags of a comparison of two bit patterns."""
        a, b = _comparable(a), _comparable(b)
        self.zf, self.nf = int(a == b), int(a < b)

    def float_flags(self, v):
        """Flags of a loaded bit pattern."""
        self.zf = int(v & 0x7F800000 == 0)
        self.nf = int(v >> 31 and not self.zf)

    def extend(self, v):
        return s16(v) if self.sxm else v & 0xFFFF

    def condition(self, name):
        if name == 'UNC': return True
        if name == 'NEQ': return not self.z
        if name == 'EQ': return bool(self.z)
        if name == 'GT': return not self.z and not self.n
        if name == 'GEQ': return not self.n
        if name == 'LT': return bool(self.n)
        if name == 'LEQ': return bool(self.z or self.n)
        if name == 'HI': return bool(self.c and not self.z)
        if name == 'HIS': return bool(self.c)
        if name == 'LO': return not self.c
        if name == 'LOS': return bool(not self.c or self.z)
        if name == 'TC': return bool(self.tc)
        if name == 'NTC': return not self.tc
        if name in ('OV', 'NOV'):                                    # testing the flag clears it
            v, self.v = self.v, 0
            return bool(v) == (name == 'OV')
        raise EmulationError('condition ' + name)

    def float_condition(self, name):
        if name in ('UNC', 'UNCF'): return True
        if name == 'NEQ': return not self.zf
        if name == 'EQ': return bool(self.zf)
        if name == 'GT': return not self.zf and not self.nf
        if name == 'GEQ': return not self.nf
        if name == 'LT': return bool(self.nf)
        if name == 'LEQ': return bool(self.zf or self.nf)
        if name == 'TF': return bool(self.tf)
        if name == 'NTF': return not self.tf
        raise EmulationError('float condition ' + name)

    def bits(self, operand):
        """Bit pattern of a float operand: a register or a constant."""
        return self.r[int(operand[1][1])] if operand[0] == 'r' else operand[1]

    def f(self, operand):
        """Value of a float operand."""
        return bits_float(self.bits(operand))

    # ---- execution

    def decoded(self, pc):
        entry = self._decoded.get(pc)
        if entry is None:
            words, name, operands = decode(self.mem, pc)
            entry = self._decoded[pc] = words, OPERATIONS.get(name), operands, name
        return entry

    def step(self, pc):
        """Execute one instruction (with RPT and RPTB, the whole loop). Returns the next address."""
        words, operation, operands, name = self.decoded(pc)
        if operation is None:
            raise EmulationError('%s at %#07x is not supported' % (name, pc))
        self.steps += 1
        target = operation(self, operands, pc + words)
        return pc + words if target is None else target

    def push_return(self, address):
        self.write16(self.sp, self.rpc)
        self.write16(self.sp + 1, self.rpc >> 16)
        self.sp += 2
        self.rpc = address

    def pop_return(self):
        target = self.rpc
        self.sp -= 2
        self.rpc = self.read16(self.sp) | self.read16(self.sp + 1) << 16
        return target

    def _run(self, address, limit):
        self.push_return(RETURN)
        pc, last = address, self.steps + limit
        stubs, step = self.stubs, self.step
        while pc != RETURN:
            if pc in stubs:
                stubs[pc](self)
                pc = self.pop_return()
                continue
            pc = step(pc)
            if self.steps > last:
                raise EmulationError('no return after %d instructions, at %#07x' % (limit, pc))


# ======================================================================================================
# Operations. Each takes (cpu, operands, address of the next instruction) and returns the address to
# continue at, or None to go on normally.

OPERATIONS = {}


def operation(*names):
    def register(function):
        for n in names:
            OPERATIONS[n] = function
        return function
    return register


# ---- program flow

@operation('B', 'SB', 'BF')
def _(s, o, following):
    if s.condition(o[1][1]): return o[0][1]


@operation('LB')
def _(s, o, following): return o[0][1]


@operation('LB_XAR7')
def _(s, o, following): return s.xar[7] & 0x3FFFFF


@operation('BANZ')
def _(s, o, following):
    v = s.reg(o[1][1])
    s.set_reg(o[1][1], v - 1)
    if v: return o[0][1]


@operation('BAR')
def _(s, o, following):
    if (s.reg(o[1][1]) == s.reg(o[2][1])) == (o[3][1] == 'EQ'): return o[0][1]


@operation('LCR')
def _(s, o, following): s.push_return(following); return o[0][1]


@operation('LCR_XAR')
def _(s, o, following):
    target = s.reg(o[0][1]) & 0x3FFFFF
    s.push_return(following)
    return target


@operation('FFC')
def _(s, o, following): s.xar[7] = following; return o[0][1]


@operation('LRETR')
def _(s, o, following): return s.pop_return()


@operation('RPT')
def _(s, o, following):
    count = o[0][1] if o[0][0] == 'i' else s.load(o[0])
    words, body, operands, name = s.decoded(following)
    if body is None:
        raise EmulationError('%s at %#07x is not supported' % (name, following))
    for s.pass_no in range(count + 1):
        body(s, operands, following + words)
    s.pass_no = 0
    s.steps += count + 1
    return following + words


@operation('RPTB')
def _(s, o, following):
    count = o[1][1] if o[1][0] == 'i' else s.load(o[1])
    for _pass in range(count + 1):
        pc = following
        while pc < o[0][1]:
            pc = s.step(pc)
    return o[0][1]


# ---- status and stack

@operation('NOP')
def _(s, o, following):
    if o: s.place(o[0])                                              # may update a pointer


@operation('EALLOW', 'EDIS', 'ESTOP0', 'SETC_OBJMODE', 'CLRC_AMODE', 'CLRC_OVC', 'SETFLG', 'SAVE', 'RESTORE')
def _(s, o, following): pass                                         # no effect on what is modelled


@operation('SPM')
def _(s, o, following):
    if o[0][1]: raise EmulationError('product shift modes are not supported')


def _status_bits(value):
    def run(s, o, following):
        if o[0][1] & 0x01: s.sxm = value
        if o[0][1] & 0x02: _no_saturation(value)
        if o[0][1] & 0x04: s.tc = value
        if o[0][1] & 0x08: s.c = value
    return run


def _no_saturation(value):
    if value: raise EmulationError('saturation mode (OVM) is not supported')


OPERATIONS['SETC'], OPERATIONS['CLRC'] = _status_bits(1), _status_bits(0)


@operation('ASP')
def _(s, o, following): s.sp_aligned = s.sp & 1; s.sp += s.sp_aligned


@operation('NASP')
def _(s, o, following): s.sp -= s.sp_aligned; s.sp_aligned = 0


@operation('ADDB_SP')
def _(s, o, following): s.sp += o[0][1]


@operation('SUBB_SP')
def _(s, o, following): s.sp -= o[0][1]


@operation('PUSH')
def _(s, o, following): v = s.load(o[0]); s.write16(s.sp, v); s.sp += 1


@operation('POP')
def _(s, o, following): s.sp -= 1; s.store(o[0], s.read16(s.sp))


@operation('PUSH_P')
def _(s, o, following): s.write32(s.sp, s.p); s.sp += 2


@operation('POP_P')
def _(s, o, following): s.sp -= 2; s.p = s.read32(s.sp)


@operation('PUSH_AR1HAR0H')
def _(s, o, following): s.write32(s.sp, s.xar[1] & 0xFFFF0000 | s.xar[0] >> 16); s.sp += 2


@operation('POP_AR1HAR0H')
def _(s, o, following):
    s.sp -= 2
    v = s.read32(s.sp)
    s.xar[0] = s.xar[0] & 0xFFFF | (v & 0xFFFF) << 16
    s.xar[1] = s.xar[1] & 0xFFFF | v & 0xFFFF0000


# ---- loads of a register: operation -> (register, value). No flags unless the register is AL, AH or ACC

@operation('MOVW_DP', 'MOVZ_DP')
def _(s, o, following): s.dp = o[0][1]


@operation('MOV_DP')
def _(s, o, following): s.dp = s.dp & 0xFC00 | o[0][1]


@operation('MOVL_XARI', 'MOVB_XAR', 'MOVB_AR')
def _(s, o, following): s.set_reg(o[0][1], o[1][1])


@operation('MOVZ_AR', 'MOV_AR', 'MOVL_XAR')
def _(s, o, following): s.set_reg(o[0][1], s.load(o[1]))


@operation('ADDB_XAR')
def _(s, o, following): s.set_reg(o[0][1], s.reg(o[0][1]) + o[1][1])


@operation('SUBB_XAR')
def _(s, o, following): s.set_reg(o[0][1], s.reg(o[0][1]) - o[1][1])


@operation('MOV_AX')
def _(s, o, following): v = s.load(o[1]); s.set_reg(o[0][1], v); s.flags(v, 16)


@operation('MOVB_AX')
def _(s, o, following): s.set_reg(o[0][1], o[1][1]); s.flags(o[1][1], 16)


def _into(register, value):
    return lambda s, o, following: s.set_reg(register, value(s, o))


OPERATIONS.update({
    'MOVL_XT': _into('XT', lambda s, o: s.load(o[0])),
    'MOVL_P': _into('P', lambda s, o: s.load(o[0])),
    'MOVL_P_ACC': _into('P', lambda s, o: s.acc),
    'MOV_T': _into('T', lambda s, o: s.load(o[0])),
    'MOV_PL': _into('PL', lambda s, o: s.load(o[0])),
    'MOV_PH': _into('PH', lambda s, o: s.load(o[0])),
    'MOV_TL_0': _into('TL', lambda s, o: 0),
    'MOVX_TL': _into('XT', lambda s, o: s16(s.load(o[0]))),
})


# ---- results in ACC that set N and Z only

def _acc(value):
    return lambda s, o, following: s.set_acc(value(s, o))


OPERATIONS.update({
    'MOVL_ACC': _acc(lambda s, o: s.load(o[0])),
    'MOVB_ACC': _acc(lambda s, o: o[0][1]),
    'MOVU_ACC': _acc(lambda s, o: s.load(o[0])),
    'MOV_ACC': _acc(lambda s, o: s.extend(s.load(o[0]))),
    'MOV_ACC16': _acc(lambda s, o: s.load(o[0]) << 16),
    'MOV_ACC_SH': _acc(lambda s, o: s.extend(s.load(o[0])) << o[1][1]),
    'MOV_ACC_T': _acc(lambda s, o: s.extend(s.load(o[0])) << (s.xt >> 16 & 15)),
    'MOV_ACCI': _acc(lambda s, o: s.extend(o[0][1]) << o[1][1]),
    'MOVL_ACC_P': _acc(lambda s, o: s.p),
    'AND_ACC': _acc(lambda s, o: s.acc & s.load(o[0])),
    'OR_ACC': _acc(lambda s, o: s.acc | s.load(o[0])),
    'XOR_ACC': _acc(lambda s, o: s.acc ^ s.load(o[0])),
    'AND_ACCI': _acc(lambda s, o: s.acc & o[0][1] << o[1][1]),
    'OR_ACCI': _acc(lambda s, o: s.acc | o[0][1] << o[1][1]),
    'XOR_ACCI': _acc(lambda s, o: s.acc ^ o[0][1] << o[1][1]),
    'NOT_ACC': _acc(lambda s, o: ~s.acc),
    'TEST_ACC': _acc(lambda s, o: s.acc),
    'MPY_ACC': _acc(lambda s, o: s16(s.xt >> 16) * s16(s.load(o[0]))),
    'MPYU_ACC': _acc(lambda s, o: (s.xt >> 16) * s.load(o[0])),
    'MPYXU_ACC': _acc(lambda s, o: s16(s.xt >> 16) * s.load(o[0])),
    'MPYB_ACC': _acc(lambda s, o: s16(s.xt >> 16) * o[0][1]),
    'IMPYL_ACC': _acc(lambda s, o: s.xt * s.load(o[0])),
})

OPERATIONS.update({
    'MPY_P': _into('P', lambda s, o: s16(s.xt >> 16) * s16(s.load(o[0]))),
    'MPYU_P': _into('P', lambda s, o: (s.xt >> 16) * s.load(o[0])),
    'MPYXU_P': _into('P', lambda s, o: s16(s.xt >> 16) * s.load(o[0])),
    'MPYB_P': _into('P', lambda s, o: s16(s.xt >> 16) * o[0][1]),
    'MPY_PI': _into('P', lambda s, o: s16(s.load(o[0])) * s16(o[1][1])),
    'IMPYL_P': _into('P', lambda s, o: s.xt * s.load(o[0])),
    'IMPYXUL_P': _into('P', lambda s, o: s.xt * s.load(o[0])),        # the low half is the same for signed XT
})


@operation('MPY_ACCI')
def _(s, o, following): v = s.load(o[0]); s.set_reg('T', v); s.set_acc(s16(v) * s16(o[1][1]))


# ---- sums and differences in ACC and P

def _sum(register, value):
    return lambda s, o, following: s.set_reg(register, s.add(s.reg(register), value(s, o), 32))


def _difference(register, value):
    return lambda s, o, following: s.set_reg(register, s.sub(s.reg(register), value(s, o), 32))


OPERATIONS.update({
    'ADD_ACC': _sum('ACC', lambda s, o: s.extend(s.load(o[0]))),
    'ADD_ACC_SH': _sum('ACC', lambda s, o: s.extend(s.load(o[0])) << o[1][1]),
    'ADD_ACC16': _sum('ACC', lambda s, o: s.load(o[0]) << 16),
    'ADD_ACCI': _sum('ACC', lambda s, o: s.extend(o[0][1]) << o[1][1]),
    'ADDU_ACC': _sum('ACC', lambda s, o: s.load(o[0])),
    'ADDL_ACC': _sum('ACC', lambda s, o: s.load(o[0])),
    'ADDUL_ACC': _sum('ACC', lambda s, o: s.load(o[0])),
    'ADDB_ACC': _sum('ACC', lambda s, o: o[0][1]),
    'ADDL_ACC_P': _sum('ACC', lambda s, o: s.p),
    'ADDUL_P': _sum('P', lambda s, o: s.load(o[0])),
    'SUB_ACC': _difference('ACC', lambda s, o: s.extend(s.load(o[0]))),
    'SUB_ACC16': _difference('ACC', lambda s, o: s.load(o[0]) << 16),
    'SUB_ACCI': _difference('ACC', lambda s, o: s.extend(o[0][1]) << o[1][1]),
    'SUBU_ACC': _difference('ACC', lambda s, o: s.load(o[0])),
    'SUBL_ACC': _difference('ACC', lambda s, o: s.load(o[0])),
    'SUBUL_ACC': _difference('ACC', lambda s, o: s.load(o[0])),
    'SUBB_ACC': _difference('ACC', lambda s, o: o[0][1]),
    'SUBL_ACC_P': _difference('ACC', lambda s, o: s.p),
    'SUBUL_P': _difference('P', lambda s, o: s.load(o[0])),
})


@operation('ADDCU_ACC', 'ADDCL')
def _(s, o, following): v = s.load(o[0]); s.acc = s.add(s.acc, v, 32, s.c)


@operation('MOVP_T')
def _(s, o, following): s.set_reg('T', s.load(o[0])); s.set_acc(s.p)


@operation('MOVA_T')
def _(s, o, following): s.set_reg('T', s.load(o[0])); s.acc = s.add(s.acc, s.p, 32)


@operation('NEG_ACC')
def _(s, o, following):
    s.v |= int(s.acc == 0x80000000)
    s.set_acc(-s.acc)
    s.c = s.z


@operation('ABS_ACC')
def _(s, o, following):
    s.v |= int(s.acc == 0x80000000)
    s.set_acc(abs(s32(s.acc)))
    s.c = 0


# ---- arithmetic with AL and AH

@operation('ADD_AX')
def _(s, o, following): v = s.load(o[1]); s.set_reg(o[0][1], s.add(s.reg(o[0][1]), v, 16))


@operation('SUB_AX')
def _(s, o, following): v = s.load(o[1]); s.set_reg(o[0][1], s.sub(s.reg(o[0][1]), v, 16))


@operation('ADDB_AX')
def _(s, o, following): s.set_reg(o[0][1], s.add(s.reg(o[0][1]), o[1][1], 16))


def _ax(value):
    def run(s, o, following):
        v = value(s, o) & 0xFFFF
        s.set_reg(o[0][1], v)
        s.flags(v, 16)
    return run


def _left(v, n, bits):
    """Shift left. Returns the result and the last bit shifted out, which becomes the carry flag."""
    return v << n, (v >> bits - n & 1 if n else 0)


def _right(v, n, bits):
    return v >> n, (v >> n - 1 & 1 if n else 0)


def _ax_shift(shift, arithmetic=False, by_t=None):
    def run(s, o, following):
        a = s.reg(o[0][1])
        v, s.c = shift(s16(a) if arithmetic else a, s.xt >> 16 & by_t if by_t else o[1][1], 16)
        s.set_reg(o[0][1], v)
        s.flags(v, 16)
    return run


OPERATIONS.update({
    'AND_AX': _ax(lambda s, o: s.load(o[1]) & s.reg(o[0][1])),
    'OR_AX': _ax(lambda s, o: s.load(o[1]) | s.reg(o[0][1])),
    'XOR_AX': _ax(lambda s, o: s.load(o[1]) ^ s.reg(o[0][1])),
    'ANDB': _ax(lambda s, o: s.reg(o[0][1]) & o[1][1]),
    'ORB': _ax(lambda s, o: s.reg(o[0][1]) | o[1][1]),
    'XORB': _ax(lambda s, o: s.reg(o[0][1]) ^ o[1][1]),
    'AND_AXI': _ax(lambda s, o: s.load(o[1]) & o[2][1]),
    'NOT_AX': _ax(lambda s, o: ~s.reg(o[0][1])),
    'LSL_AX': _ax_shift(_left),
    'LSR_AX': _ax_shift(_right),
    'ASR_AX': _ax_shift(_right, arithmetic=True),
    'LSL_AX_T': _ax_shift(_left, by_t=15),
    'LSR_AX_T': _ax_shift(_right, by_t=15),
})


@operation('NEG_AX')
def _(s, o, following):
    v = s.reg(o[0][1])
    s.v |= int(v == 0x8000)
    s.set_reg(o[0][1], -v)
    s.flags(-v, 16)
    s.c = s.z


# ---- shifts of ACC and of ACC:P

def _acc_shift(shift, arithmetic, by_t=None):
    def run(s, o, following):
        a = s32(s.acc) if arithmetic(s) else s.acc
        v, s.c = shift(a, s.xt >> 16 & by_t if by_t else o[0][1], 32)
        s.set_acc(v)
    return run


def _never(s): return False
def _always(s): return True
def _by_mode(s): return s.sxm


OPERATIONS.update({
    'LSL_ACC': _acc_shift(_left, _never),
    'SFR_ACC': _acc_shift(_right, _by_mode),
    'LSL_ACC_T': _acc_shift(_left, _never, by_t=15),
    'SFR_ACC_T': _acc_shift(_right, _by_mode, by_t=15),
    'LSLL_T': _acc_shift(_left, _never, by_t=31),
    'LSRL_T': _acc_shift(_right, _never, by_t=31),
    'ASRL_T': _acc_shift(_right, _always, by_t=31),
})


def _wide_shift(shift, arithmetic=False):
    def run(s, o, following):
        v = s.acc << 32 | s.p
        v, s.c = shift(signed(v, 64) if arithmetic else v, o[0][1], 64)
        v &= MASK64
        s.acc, s.p = v >> 32, v & MASK32
        s.z, s.n = int(v == 0), v >> 63
    return run


OPERATIONS.update({
    'LSL64': _wide_shift(_left), 'LSR64': _wide_shift(_right), 'ASR64': _wide_shift(_right, arithmetic=True),
})


@operation('NORM')
def _(s, o, following):
    if s.acc and not (s.acc >> 31 ^ s.acc >> 30 & 1):
        s.acc = s.acc << 1 & MASK32
        s.set_reg(o[0][1], s.reg(o[0][1]) + o[1][1])
        s.tc = 0
    else:
        s.tc = 1


# ---- division steps

@operation('SUBCU')
def _(s, o, following):
    rest = (s.acc << 1) - (s.load(o[0]) << 16)
    s.set_acc(rest + 1 if rest >= 0 else s.acc << 1)
    s.c = int(rest >= 0)


@operation('SUBCUL')
def _(s, o, following):
    d = s.load(o[0])
    rest = s.acc << 1 | s.p >> 31
    s.p = s.p << 1 & MASK32
    s.c = int(rest >= d)
    if rest >= d: rest -= d; s.p |= 1
    s.set_acc(rest)


# ---- comparisons and bit tests

@operation('CMPL_ACC')
def _(s, o, following): s.compare(s.acc, s.load(o[0]), 32)


@operation('CMPL_ACC_P')
def _(s, o, following): s.compare(s.acc, s.p, 32)


@operation('CMP_AX')
def _(s, o, following): s.compare(s.reg(o[0][1]), s.load(o[1]), 16)


@operation('CMPB')
def _(s, o, following): s.compare(s.reg(o[0][1]), o[1][1], 16)


@operation('CMP_MI')
def _(s, o, following): s.compare(s.load(o[0]), o[1][1], 16)


def _larger_or_smaller(bits, take_larger):
    def run(s, o, following):
        register = o[0][1] if bits == 16 else 'ACC'
        a, b = s.reg(register), s.load(o[-1])
        s.compare(a, b, bits)
        if not s.z and s.n == take_larger: s.set_reg(register, b); s.v = 1
    return run


OPERATIONS.update({
    'MAX_AX': _larger_or_smaller(16, 1), 'MIN_AX': _larger_or_smaller(16, 0),
    'MAXL': _larger_or_smaller(32, 1), 'MINL': _larger_or_smaller(32, 0),
})


@operation('TBIT')
def _(s, o, following): s.tc = s.load(o[0]) >> o[1][1] & 1


@operation('TBIT_T')
def _(s, o, following): s.tc = s.load(o[0]) >> 15 - (s.xt >> 16 & 15) & 1


# ---- stores

@operation('MOV_M_AR', 'MOVL_M_XAR', 'MOV_M_AX')
def _(s, o, following): s.store(o[0], s.reg(o[1][1]))


@operation('MOV_MI')
def _(s, o, following): s.store(o[0], o[1][1])


@operation('MOV_M_0')
def _(s, o, following): s.store(o[0], 0)


@operation('MOVL_M_ACC')
def _(s, o, following): s.write(s.place(o[0]), True, s.acc)


@operation('MOVL_M_P')
def _(s, o, following): s.store(o[0], s.p)


@operation('MOVL_M_XT')
def _(s, o, following): s.store(o[0], s.xt)


@operation('MOV_M_T')
def _(s, o, following): s.store(o[0], s.xt >> 16)


@operation('MOV_M_P')
def _(s, o, following): s.store(o[0], s.p & 0xFFFF)


@operation('MOVH_M_P')
def _(s, o, following): s.store(o[0], s.p >> 16)


@operation('MOVDL_XT')
def _(s, o, following): a = s.place(o[0]); s.xt = s.read(a, True); s.write(a + 2, True, s.xt)


@operation('MOV_ABS_M')
def _(s, o, following): s.write16(o[1][1], s.load(o[0]))


@operation('MOV_M_ABS')
def _(s, o, following): s.store(o[0], s.read16(o[1][1]))


@operation('PREAD')
def _(s, o, following): s.write(s.place(o[0]), False, s.read16(s.xar[7] + s.pass_no))


@operation('MOVB_M_CC')
def _(s, o, following):
    if s.condition(o[2][1]): s.store(o[0], o[1][1])
    else: s.place(o[0])


@operation('MOV_M_AX_CC')
def _(s, o, following):
    v = s.reg(o[1][1])
    if s.condition(o[2][1]): s.store(o[0], v)
    else: s.place(o[0])


@operation('MOVL_M_ACC_CC')
def _(s, o, following):
    if s.condition(o[1][1]): s.write(s.place(o[0]), True, s.acc)
    else: s.place(o[0])


# ---- read, change and write back

def _update(change, bits=16, only_result=True):
    """change(cpu, old value, operands) -> new value. Logic operations still need their flags set."""
    def run(s, o, following):
        a = s.place(o[0])
        v = change(s, s.read(a, bits == 32), o)
        s.write(a, bits == 32, v)
        if not only_result: s.flags(v, bits)
    return run


OPERATIONS.update({
    'ADDL_M': _update(lambda s, v, o: s.add(v, s.acc, 32), 32),
    'SUBL_M': _update(lambda s, v, o: s.sub(v, s.acc, 32), 32),
    'SUBRL_M': _update(lambda s, v, o: s.sub(s.acc, v, 32), 32),
    'ADD_M_AX': _update(lambda s, v, o: s.add(v, s.reg(o[1][1]), 16)),
    'SUB_M_AX': _update(lambda s, v, o: s.sub(v, s.reg(o[1][1]), 16)),
    'SUBR_M_AX': _update(lambda s, v, o: s.sub(s.reg(o[1][1]), v, 16)),
    'INC': _update(lambda s, v, o: s.add(v, 1, 16)),
    'DEC': _update(lambda s, v, o: s.sub(v, 1, 16)),
    'AND_M_AX': _update(lambda s, v, o: v & s.reg(o[1][1]), 16, False),
    'OR_M_AX': _update(lambda s, v, o: v | s.reg(o[1][1]), 16, False),
    'XOR_M_AX': _update(lambda s, v, o: v ^ s.reg(o[1][1]), 16, False),
    'AND_MI': _update(lambda s, v, o: v & o[1][1], 16, False),
    'OR_MI': _update(lambda s, v, o: v | o[1][1], 16, False),
    'XOR_MI': _update(lambda s, v, o: v ^ o[1][1], 16, False),
})


@operation('ADD_MI')
def _(s, o, following):
    a = s.place(o[0])
    s.v = 0                                                          # unlike other sums, this one can clear V
    s.write(a, False, s.add(s.read(a, False), o[1][1], 16))


@operation('TSET')
def _(s, o, following): a = s.place(o[0]); v = s.read(a, False); s.tc = v >> o[1][1] & 1; s.write(a, False, v | 1 << o[1][1])


@operation('TCLR')
def _(s, o, following): a = s.place(o[0]); v = s.read(a, False); s.tc = v >> o[1][1] & 1; s.write(a, False, v & ~(1 << o[1][1]))


# ---- bytes. With an index, the offset counts bytes; without one, the low byte of the location is used

def _byte_place(s, b):
    mode = b >> 3
    if mode == 0x12: offset = s.xar[0] & 0xFFFF
    elif mode == 0x13: offset = s.xar[1] & 0xFFFF
    elif b >= 0xC0: offset = mode & 7
    else: return s.place(('l16', b)), 0
    return s.xar[b & 7] + (offset >> 1), 8 * (offset & 1)


@operation('MOVB_AXLSB')
def _(s, o, following):
    a, shift = _byte_place(s, o[1][1])
    v = s.read(a, False) >> shift & 0xFF
    s.set_reg(o[0][1], v)
    s.flags(v, 16)


@operation('MOVB_AXMSB')
def _(s, o, following):
    a, shift = _byte_place(s, o[1][1])
    v = s.reg(o[0][1]) & 0xFF | (s.read(a, False) >> shift & 0xFF) << 8
    s.set_reg(o[0][1], v)
    s.flags(v, 16)


def _store_byte(source_shift):
    def run(s, o, following):
        v = s.reg(o[1][1]) >> source_shift & 0xFF
        a, shift = _byte_place(s, o[0][1])
        s.write(a, False, s.read(a, False) & ~(0xFF << shift) | v << shift)
    return run


OPERATIONS['MOVB_M_AXLSB'], OPERATIONS['MOVB_M_AXMSB'] = _store_byte(0), _store_byte(8)


# ---- floating point: moves

@operation('MOV32_R_M')
def _(s, o, following): _float_move(s, o, s.load(o[1]))


@operation('MOV32_R_R')
def _(s, o, following): _float_move(s, o, s.reg(o[1][1]))


def _float_move(s, o, v):
    if s.float_condition(o[2][1]):
        s.set_reg(o[0][1], v)
        if o[2][1] == 'UNCF': s.float_flags(v)


@operation('NEGF32')
def _(s, o, following):
    if s.float_condition(o[2][1]):
        v = s.reg(o[1][1]) ^ 0x80000000
        s.set_reg(o[0][1], v)
        if o[2][1] == 'UNCF': s.float_flags(v)


@operation('SWAPF')
def _(s, o, following):
    if s.float_condition(o[2][1]):
        a, b = s.reg(o[0][1]), s.reg(o[1][1])
        s.set_reg(o[0][1], b); s.set_reg(o[1][1], a)


@operation('MOV32_M_R', 'MOV16_M_R', 'MOV32_L_R')
def _(s, o, following): s.store(o[0], s.reg(o[1][1]))


@operation('MOV32_R_L')
def _(s, o, following): s.set_reg(o[0][1], s.load(o[1]))


@operation('MOVD32')
def _(s, o, following): a = s.place(o[1]); v = s.read(a, True); s.set_reg(o[0][1], v); s.write(a + 2, True, v)


@operation('MOV32_ABS_L')
def _(s, o, following): s.write32(o[1][1], s.load(o[0]))


@operation('MOV32_L_ABS')
def _(s, o, following): s.store(o[0], s.read32(o[1][1]))


@operation('MOVIZ')
def _(s, o, following): s.set_reg(o[0][1], o[1][1])


@operation('MOVXI')
def _(s, o, following): s.set_reg(o[0][1], s.reg(o[0][1]) & 0xFFFF0000 | o[1][1])


@operation('ZERO')
def _(s, o, following): s.set_reg(o[0][1], 0)


@operation('ZEROA')
def _(s, o, following): s.r = [0] * 8


# The FPU status word: only the flags NF, ZF and TF are modelled, the rest is kept as it was loaded

@operation('MOV32_M_STF')
def _(s, o, following): s.store(o[0], s.stf & ~0x4C | s.nf << 2 | s.zf << 3 | s.tf << 6)


@operation('MOV32_STF_M')
def _(s, o, following): v = s.stf = s.load(o[0]); s.nf, s.zf, s.tf = v >> 2 & 1, v >> 3 & 1, v >> 6 & 1


@operation('MOVST0')
def _(s, o, following):
    if o[0][1] != 0x14: raise EmulationError('MOVST0 with other flags than ZF and NF')
    s.z, s.n = s.zf, s.nf


@operation('TESTTF')
def _(s, o, following): s.tf = int(s.float_condition(o[0][1]))


# ---- floating point: arithmetic. Results are rounded to the nearest 32-bit float, as the C start-up code sets it

def _tmu_input(b):
    """The TMU takes tiny numbers and negative zero as zero, and not-a-number as infinity."""
    return _comparable(b) or 0.0


def _divide(a, b):
    """TI lists 0/0 = 0 and infinity/infinity = infinity. A result of zero is always positive."""
    if a == 0: return 0.0
    sign = math.copysign(1.0, a) * math.copysign(1.0, b)
    if b == 0 or math.isinf(a): return sign * math.inf
    v = a / b
    return v if abs(v) >= SMALLEST else 0.0


SUMS = {'ADDF32': lambda a, b: a + b, 'SUBF32': lambda a, b: a - b, 'MPYF32': lambda a, b: a * b}


def _three_registers(f):
    return lambda s, o, following: s.set_reg(o[0][1], float_bits(f(s.f(o[1]), s.f(o[2]))))


def _with_load(f):
    def run(s, o, following):
        v = float_bits(f(s.f(o[1]), s.f(o[2])))
        loaded = s.load(o[3])
        s.set_reg(o[0][1], v); s.set_reg(o[4][1], loaded)
        s.float_flags(loaded)
    return run


def _with_store(f):
    def run(s, o, following):
        v = float_bits(f(s.f(o[1]), s.f(o[2])))
        s.write(s.place(o[3]), True, s.reg(o[4][1]))
        s.set_reg(o[0][1], v)
    return run


for _name, _f in SUMS.items():
    OPERATIONS[_name] = OPERATIONS[_name + 'I'] = _three_registers(_f)
    OPERATIONS[_name + '_LD'], OPERATIONS[_name + '_ST'] = _with_load(_f), _with_store(_f)


@operation('DIVF32')
def _(s, o, following): s.set_reg(o[0][1], float_bits(_divide(_tmu_input(s.bits(o[1])), _tmu_input(s.bits(o[2])))))


def _multiply_and(f):
    def run(s, o, following):
        a, b = float_bits(s.f(o[1]) * s.f(o[2])), float_bits(f(s.f(o[4]), s.f(o[5])))
        s.set_reg(o[0][1], a); s.set_reg(o[3][1], b)
    return run


OPERATIONS['MPYF32_ADD'], OPERATIONS['MPYF32_SUB'] = _multiply_and(SUMS['ADDF32']), _multiply_and(SUMS['SUBF32'])


def _accumulate(total, addend):
    def run(s, o, following):
        t = float_bits(bits_float(s.r[total]) + bits_float(s.r[addend]))
        v = float_bits(s.f(o[1]) * s.f(o[2]))
        loaded = s.load(o[3])
        s.r[total] = t; s.set_reg(o[0][1], v); s.set_reg(o[4][1], loaded)
        s.float_flags(loaded)
    return run


OPERATIONS['MACF32_32_LD'], OPERATIONS['MACF32_76_LD'] = _accumulate(3, 2), _accumulate(7, 6)


@operation('ABSF32')
def _(s, o, following): v = s.bits(o[1]) & 0x7FFFFFFF; s.set_reg(o[0][1], v); s.float_flags(v)


@operation('CMPF32', 'CMPF32I')
def _(s, o, following): s.compare_float(s.bits(o[0]), s.bits(o[1]))


def _float_limit(take_larger):
    def run(s, o, following):
        a, b = s.bits(o[0]), s.bits(o[1])
        s.compare_float(a, b)
        replace = not s.zf and s.nf == take_larger
        if replace and len(o) == 4: s.set_reg(o[2][1], s.reg(o[3][1]))
        s.set_reg(o[0][1], _limited(b if replace else a))
    return run


for _suffix in ('', 'I', '_MV'):
    OPERATIONS['MAXF32' + _suffix], OPERATIONS['MINF32' + _suffix] = _float_limit(1), _float_limit(0)


# ---- floating point: conversions

def _whole(x):
    """Integer part, with infinity as a very large number and not-a-number as 0."""
    if x != x: return 0
    return int(x) if abs(x) < 1e30 else int(math.copysign(1 << 40, x))


def _nearest(x):
    return _whole(x) if x != x or abs(x) > 1e9 else round(x)          # halves go to the even neighbour


def _to_integer(low, high, whole=_whole):
    return lambda s, o, following: s.set_reg(o[0][1], max(low, min(high, whole(s.f(o[1])))))


OPERATIONS.update({
    'F32TOI32': _to_integer(-(1 << 31), (1 << 31) - 1),
    'F32TOUI32': _to_integer(0, MASK32),
    'F32TOI16': _to_integer(-0x8000, 0x7FFF),
    'F32TOI16R': _to_integer(-0x8000, 0x7FFF, _nearest),
    'F32TOUI16': _to_integer(0, 0xFFFF),
    'F32TOUI16R': _to_integer(0, 0xFFFF, _nearest),
})


def _to_float(value):
    return lambda s, o, following: s.set_reg(o[0][1], float_bits(float(value(s, o))))


def _source(s, o): return s.reg(o[1][1]) if o[1][0] == 'r' else s.load(o[1])


for _suffix in ('', '_M'):
    OPERATIONS['I32TOF32' + _suffix] = _to_float(lambda s, o: s32(_source(s, o)))
    OPERATIONS['UI32TOF32' + _suffix] = _to_float(_source)
    OPERATIONS['I16TOF32' + _suffix] = _to_float(lambda s, o: s16(_source(s, o)))
    OPERATIONS['UI16TOF32' + _suffix] = _to_float(lambda s, o: _source(s, o) & 0xFFFF)


def _tmu(f):
    """A TMU function of one number. As a result, a tiny number becomes zero."""
    def run(s, o, following):
        v = f(_tmu_input(s.bits(o[1])))
        s.set_reg(o[0][1], float_bits(v if abs(v) >= SMALLEST else 0.0))
    return run


def _per_unit(f, outside):
    """Sine and cosine take turns, not radians. TI gives a fixed result for very small and very large inputs."""
    def run(x):
        return f(TWO_PI * math.fmod(x, 1.0)) if 2.0 ** -33 < abs(x) < 2.0 ** 22 else outside
    return run


ONE_BY_TWO_PI, TWO_PI_32 = bits_float(0x3E22F983), bits_float(0x40C90FDB)       # the constants in TI's manual

OPERATIONS.update({
    'SQRTF32': _tmu(lambda x: math.sqrt(x) if x > 0 else 0.0),
    'SINPUF32': _tmu(_per_unit(math.sin, 0.0)),
    'COSPUF32': _tmu(_per_unit(math.cos, 1.0)),
    'DIV2PIF32': _tmu(lambda x: x * ONE_BY_TWO_PI),
    'MPY2PIF32': _tmu(lambda x: x * TWO_PI_32),
})


@operation('FRACF32')
def _(s, o, following):
    x = s.f(o[1])
    s.set_reg(o[0][1], float_bits(math.fmod(x, 1.0) if abs(x) < math.inf else 0.0))
