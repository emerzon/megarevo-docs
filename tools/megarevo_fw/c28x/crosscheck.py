"""Compares ``cpu.Cpu`` with ``pcode.PcodeCpu``, one instruction at a time.

Every distinct instruction of a firmware file runs in both engines, from the same random states.
Afterwards all registers, flags, memory writes and the next address have to agree. Difficult values
are common in these states: zero, the largest and smallest numbers, infinity and not-a-number.
"""

import random
from collections import Counter, defaultdict

from .cpu import Cpu
from .decoder import decode
from .machine import EmulationError, bits_float
from .pcode import PcodeCpu

REGISTERS = ('ACC', 'P', 'XT', 'SP', 'DP', *('XAR%d' % i for i in range(8)), *('R%d' % i for i in range(8)))
FLAGS = ('Z', 'N', 'C', 'V', 'TC', 'SXM', 'ZF', 'NF', 'TF')
RAM_END = 0x10000
LOOP_LIMIT = 40

INTEGERS = (0, 1, 2, 0x7FFF, 0x8000, 0xFFFF, 0x10000, 0x7FFFFFFF, 0x80000000, 0x80000001, 0xFFFFFFFF, 0xFFFF0000)
FLOATS = (0x00000000, 0x80000000, 0x3F800000, 0xBF800000, 0x3F000000, 0x40200000, 0x42C80000, 0x4F000000, 0xCF000000)
SPECIAL_FLOATS = (0x7F800000, 0xFF800000, 0x7FC00000, 0x00000001, 0x807FFFFF)


class _Recorder:
    """Remembers what a step wrote, so that it can be compared and undone."""

    def __init__(self, *arguments):
        self.old = {}
        super().__init__(*arguments)

    def write16(self, a, v):
        a &= 0xFFFFF
        self.old.setdefault(a, self.mem[a])
        self.mem[a] = v & 0xFFFF

    def write32(self, a, v):
        a &= 0xFFFFE
        self.write16(a, v)
        self.write16(a + 1, v >> 16)

    def take_writes(self):
        """Memory changes since the last call. Puts the old values back."""
        changed = {a: self.mem[a] for a, v in self.old.items() if self.mem[a] != v}
        for a, v in self.old.items():
            self.mem[a] = v
        self.old.clear()
        return changed


class _OwnEngine(_Recorder, Cpu):

    def get_state(self):
        flags = (self.z, self.n, self.c, self.v, self.tc, self.sxm, self.zf, self.nf, self.tf)
        return dict(zip(REGISTERS, map(self.reg, REGISTERS))) | dict(zip(FLAGS, map(int, flags)))

    def set_state(self, state):
        for r in REGISTERS:
            self.set_reg(r, state[r])
        self.z, self.n, self.c, self.v, self.tc, self.sxm, self.zf, self.nf, self.tf = (state[f] for f in FLAGS)


class _OtherEngine(_Recorder, PcodeCpu):

    def get_state(self):
        return {r: self.reg(r) for r in REGISTERS + FLAGS}

    def set_state(self, state):
        for r in REGISTERS + FLAGS:
            self.set_reg(r, state[r])
        for r in ('NI', 'ZI'):                                       # not in this project's engine, see docs/comparison.md
            self.set_reg(r, 0)


def is_c28x(function):
    """The CLA, a second processor on the chip, has its own instruction set."""
    return not (function.source.endswith(('.cla', '.asm')) or function.source.startswith('CLA')
                or function.name.startswith('CLA'))


def distinct_instructions(program):
    """Address of one occurrence of each instruction. Occurrences right after RPT are avoided."""
    found = {}
    for f in filter(is_c28x, program.functions):
        pc, after_repeat = f.start, False
        while pc < f.end:
            words, name, _ = decode(program.image, pc)
            key = tuple(program.image[pc:pc + words])
            if key not in found and not after_repeat:
                found[key] = pc, name
            elif name == 'RPT':
                following = decode(program.image, pc + words)[0]
                key = tuple(program.image[pc:pc + words + following])
                found.setdefault(key, (pc, name))
            after_repeat = name == 'RPT'
            pc += words
    return [v for v in found.values() if v[1] != 'RPTB']             # loops are covered by whole routines


def random_state(rng, special):
    def integer():
        k = rng.random()
        return rng.choice(INTEGERS) if k < .3 else rng.getrandbits(8) if k < .45 else rng.getrandbits(32)

    def number():
        k = rng.random()
        if k < .3: return rng.choice(FLOATS)
        if special and k < .5: return rng.choice(SPECIAL_FLOATS)
        return rng.getrandbits(1) << 31 | rng.randrange(97, 158) << 23 | rng.getrandbits(23)

    state = {r: integer() for r in ('ACC', 'P', 'XT')}
    state.update({'XAR%d' % i: rng.randrange(0x100, 0xFF00) & ~1 if rng.random() < .8 else integer() for i in range(8)})
    state.update({'R%d' % i: number() for i in range(8)})
    state.update({f: rng.getrandbits(1) for f in FLAGS})
    state.update(SP=rng.randrange(0x200, 0x700) & ~1, DP=rng.randrange(0x3FF))
    if rng.random() < .5: state['AR0'] = None                        # a small index is more typical
    if state.pop('AR0', 0) is None:
        state['XAR0'], state['XAR1'] = rng.randrange(16), rng.randrange(16)
    return state


def same(name, a, b):
    if a == b: return True
    if name[0] == 'R':                                               # all not-a-number patterns are equal
        return a & 0x7FFFFFFF > 0x7F800000 and b & 0x7FFFFFFF > 0x7F800000
    return False


def undefined(name, operands, state):
    """TI does not say what these conversions return for a number that does not fit."""
    limits = {'F32TOI16': (-0x8000, 0x8000), 'F32TOI16R': (-0x8000, 0x7FFF), 'F32TOI32': (-2.0 ** 31, 2.0 ** 31),
              'F32TOUI32': (0, 2.0 ** 32), 'FRACF32': (-1e30, 1e30)}.get(name)
    if limits is None: return False
    x = bits_float(state[operands[1][1]])
    return not limits[0] <= x < limits[1]


class Result:

    def __init__(self):
        self.instructions = 0
        self.compared = Counter()                                    # operation -> number of comparisons
        self.differences = defaultdict(Counter)                      # operation -> fields that differ
        self.examples = {}
        self.unsupported = Counter()                                 # (which engine, message) -> count
        self.undefined = Counter()                                   # operation -> samples not compared

    def add(self, other):
        self.instructions += other.instructions
        self.compared += other.compared
        self.unsupported += other.unsupported
        self.undefined += other.undefined
        for name, fields in other.differences.items():
            self.differences[name] += fields
        for key, example in other.examples.items():
            self.examples.setdefault(key, example)


def _follow(engine, pc, name, loop):
    """One instruction. RPT belongs together with the instruction that it repeats."""
    pc = engine.step(pc)
    if name == 'RPT' and isinstance(engine, PcodeCpu):
        while pc == loop:
            pc = engine.step(pc)
    return pc


def compare(program, ldefs, samples=12, part=0, parts=1, special=False, seed=1):
    """Run the comparison. ``part`` and ``parts`` split the work between processes."""
    own, other, result = _OwnEngine(program), _OtherEngine(program, ldefs), Result()
    fill = random.Random(seed)
    code = {a for f in program.functions if f.start < RAM_END for a in range(f.start, f.end)}
    for a in range(RAM_END):
        if a not in code:
            own.mem[a] = other.mem[a] = fill.getrandbits(16)
    own.old.clear(); other.old.clear()
    work = distinct_instructions(program)[part::parts]
    for pc, name in sorted(work, key=lambda w: w[1] == 'RPT'):       # RPT last: it marks the next instruction
        result.instructions += 1
        rng = random.Random('%d %d' % (seed, pc))
        words, _, operands = decode(program.image, pc)
        for _ in range(samples):
            state = random_state(rng, special)
            if undefined(name, operands, state): result.undefined[name] += 1; continue
            if name == 'RPT' and not _short_loop(own, pc, state): continue
            own.set_state(state); other.set_state(state)
            own.rpc = 0x81234; other.set_reg('RPC', 0x81234)
            try:
                a = _follow(own, pc, name, pc + words)
            except EmulationError as e:
                result.unsupported['this project', '%s: %s' % (name, e)] += 1; own.take_writes(); break
            try:
                b = _follow(other, pc, name, pc + words)
            except EmulationError as e:
                result.unsupported['the module', '%s: %s' % (name, e)] += 1; own.take_writes(); other.take_writes(); break
            if pc in other.supplied:                                 # comparing it with itself proves nothing
                result.unsupported['the module', '%s is missing' % name] += 1; own.take_writes(); other.take_writes(); break
            after, reference = own.get_state(), other.get_state()
            after.update({'memory': own.take_writes(), 'next address': a})
            reference.update({'memory': other.take_writes(), 'next address': b})
            fields = [f for f in after if not same(f, after[f], reference[f])]
            result.compared[name] += 1
            for f in fields:
                field = f if not f.startswith(('XAR', 'R')) else f[:-1] + 'n'
                result.differences[name][field] += 1
                result.examples.setdefault((name, field), (pc, f, after[f], reference[f]))
    return result


def _short_loop(engine, pc, state):
    kind, value = decode(engine.mem, pc)[2][0]
    if kind == 'i': return True
    engine.set_state(state)
    return engine.load((kind, value)) <= LOOP_LIMIT
