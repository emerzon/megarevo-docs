"""A second execution engine, with instruction semantics written by somebody else.

Ghidra processor modules describe every instruction in a language called SLEIGH. The ``pypcode``
library (from the angr project) translates machine code with such a description into simple steps
called p-code. This engine turns those steps into Python functions and runs them.

It shares nothing with ``cpu.Cpu`` but the memory and the variable names, so a mistake in one of
them shows up as a difference between the two. Modules known to work:

* https://github.com/mwdmwd/ghidra-c28x
* https://github.com/outlandnish/ghidra-tms320c28x

They are not part of this repository. ``prepare_module`` compiles a copy that you downloaded.
"""

import hashlib
import math
import re
import shutil
import struct
import subprocess
from pathlib import Path

import pypcode
from pypcode import OpCode

from .machine import RETURN, EmulationError, Machine, bits_float, float_bits

SPACE = 1 << 22                                                      # size of the buffer for temporaries
TWO_PI = 2 * math.pi


def prepare_module(source, cache):
    """Compile the language of a Ghidra module. ``source`` is the module's folder. Returns the .ldefs file."""
    source = Path(source)
    languages = sorted(source.glob('**/*.ldefs'))
    if not languages:
        raise FileNotFoundError('no Ghidra language definition (.ldefs) below %s' % source)
    folder = languages[0].parent
    files = sorted(f for f in folder.iterdir() if f.suffix in ('.ldefs', '.slaspec', '.sinc', '.pspec', '.cspec'))
    digest = hashlib.sha256(b''.join(f.name.encode() + f.read_bytes() for f in files)).hexdigest()[:16]
    target = Path(cache) / ('sleigh-' + digest)
    ldefs = target / languages[0].name
    slafile = re.search(r'slafile="([^"]+)"', languages[0].read_text(encoding='utf-8')).group(1)
    if (target / slafile).exists():
        return ldefs
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    for f in files:
        text = f.read_text(encoding='utf-8')
        if f.suffix in ('.sinc', '.slaspec'):
            # pypcode uses Ghidra's C++ compiler, which reserves two names that these modules use for
            # local variables. The function round(...) keeps its name.
            text = re.sub(r'\bborrow\b', 'borrow_', text)
            text = re.sub(r'\bround\b(?!\s*\()', 'round_', text)
        (target / f.name).write_text(text, encoding='utf-8', newline='\n')
    compiler = next((Path(pypcode.__file__).parent / 'bin').glob('sleigh*'))
    spec = target / (Path(slafile).stem + '.slaspec')
    run = subprocess.run([str(compiler), str(spec), str(target / slafile)], capture_output=True, text=True)
    if not (target / slafile).exists():
        shutil.rmtree(target, ignore_errors=True)
        raise RuntimeError('the SLEIGH compiler failed:\n' + run.stdout + run.stderr)
    return ldefs


# ---- operations that the modules leave to the user of the p-code. Arguments and results are bit patterns

def _is_nan(b): return b & 0x7FFFFFFF > 0x7F800000
def _is_tiny(b): return b & 0x7F800000 == 0


def _per_unit(f, outside):
    def run(b):
        x = bits_float(b)
        return float_bits(f(TWO_PI * math.fmod(x, 1.0)) if 2.0 ** -33 < abs(x) < 2.0 ** 22 else outside)
    return run


USER_OPERATIONS = {
    'cospu_f32': _per_unit(math.cos, 1.0),
    'COSPUF32': _per_unit(math.cos, 1.0),
    'SINPUF32': _per_unit(math.sin, 0.0),
    'TMU_COND_OPERAND': lambda b: 0 if _is_tiny(b) else b & 0x80000000 | 0x7F800000 if _is_nan(b) else b,
    'FPU_MINMAX_FLUSH': lambda b: b & 0x80000000 if _is_tiny(b) else 0x7F800000 if _is_nan(b) else b,
    'FPU_UNDERFLOW': lambda kind, a, b, flag: flag,                  # the overflow and underflow flags
    'FPU_OVERFLOW': lambda kind, a, b, flag: flag,                   # are not compared
    'breakpoint': lambda: None,                                      # ESTOP0 does nothing without a debugger
    'claDebugStop': lambda: None,
}

# Instructions of the form Ra, Rb that a module may lack: first word -> name of the user operation
MISSING_INSTRUCTIONS = {0xE278: 'SINPUF32'}


# ---- p-code to Python

def _signed(expression, size):
    half = 1 << size * 8 - 1
    return '((%s ^ %d) - %d)' % (expression, half, half)


def _float_of(size):
    return ('F4(%s)' if size == 4 else 'F8(%s)')


def _bits_of(size):
    return ('B4(%s)' if size == 4 else 'B8(%s)')


def _f8(b): return struct.unpack('<d', struct.pack('<Q', b))[0]
def _b8(x): return struct.unpack('<Q', struct.pack('<d', x))[0]


def _divide(a, b):
    if b: return a / b
    if a == 0 or a != a: return math.nan
    return math.copysign(math.inf, a) * math.copysign(1.0, b)


def _truncate(x, bits):
    """Float to signed integer. Out of range gives the pattern that most processors return."""
    if x != x or abs(x) >= 2.0 ** (bits - 1): return 1 << bits - 1
    return int(x) & (1 << bits) - 1


def _round(x): return x if x != x or math.isinf(x) else float(math.floor(x + 0.5))
def _floor(x): return x if x != x or math.isinf(x) else float(math.floor(x))
def _ceil(x): return x if x != x or math.isinf(x) else float(math.ceil(x))
def _square_root(x): return math.sqrt(x) if x >= 0 else math.nan


COMPARE = {'INT_EQUAL': '==', 'INT_NOTEQUAL': '!=', 'INT_LESS': '<', 'INT_LESSEQUAL': '<='}
COMPARE_SIGNED = {'INT_SLESS': '<', 'INT_SLESSEQUAL': '<='}
COMPARE_FLOAT = {'FLOAT_EQUAL': '==', 'FLOAT_NOTEQUAL': '!=', 'FLOAT_LESS': '<', 'FLOAT_LESSEQUAL': '<='}
ARITHMETIC = {'INT_ADD': '+', 'INT_SUB': '-', 'INT_MULT': '*', 'INT_XOR': '^', 'INT_AND': '&', 'INT_OR': '|',
              'BOOL_XOR': '^', 'BOOL_AND': '&', 'BOOL_OR': '|'}
FLOAT_ARITHMETIC = {'FLOAT_ADD': '{} + {}', 'FLOAT_SUB': '{} - {}', 'FLOAT_MULT': '{} * {}', 'FLOAT_DIV': 'fdiv({}, {})'}
FLOAT_FUNCTIONS = {'FLOAT_SQRT': 'fsqrt', 'FLOAT_CEIL': 'fceil', 'FLOAT_FLOOR': 'ffloor', 'FLOAT_ROUND': 'fround'}


class _Writer:
    """Writes the Python function for one instruction."""

    def __init__(self, ops, following):
        self.ops, self.following = ops, following

    def value(self, v):
        kind, size, offset = v.space.name, v.size, v.offset
        if kind == 'const':
            return str(offset & (1 << size * 8) - 1)
        if kind == 'ram':
            return 'load(%d, %d)' % (offset, size)
        name = 'R' if kind == 'register' else 'U'
        if size in (1, 2, 4, 8) and offset % size == 0:
            return '%s%d[%d]' % (name, size, offset // size)
        return 'int.from_bytes(%s1[%d:%d], "little")' % (name, offset, offset + size)

    def assign(self, v, expression):
        kind, size, offset = v.space.name, v.size, v.offset
        if kind == 'ram':
            return 'store(%d, %d, %s)' % (offset, size, expression)
        name = 'R' if kind == 'register' else 'U'
        if size in (1, 2, 4, 8) and offset % size == 0:
            return '%s%d[%d] = %s' % (name, size, offset // size, expression)
        return '%s1[%d:%d] = (%s).to_bytes(%d, "little")' % (name, offset, offset + size, expression, size)

    def jump(self, index, v):
        """Statement for a jump: inside the instruction, or to a program address."""
        if v.space.name == 'const':
            bits = v.size * 8
            distance = v.offset - (1 << bits) if v.offset >> bits - 1 else v.offset
            target = index + distance
            return 'return %d' % self.following if target >= len(self.ops) else 'b = %d; continue' % target
        return 'return %d' % (v.offset >> 1)

    def statement(self, index, op):
        code, inputs, out = op.opcode.name, op.inputs, op.output
        a = self.value(inputs[0]) if inputs else None
        b = self.value(inputs[1]) if len(inputs) > 1 else None
        size = inputs[0].size if inputs else 0
        mask = (1 << out.size * 8) - 1 if out else 0
        if code == 'IMARK': return 'pass'
        if code == 'COPY' or code == 'INT_ZEXT': return self.assign(out, a)
        if code == 'LOAD': return self.assign(out, 'load((%s) << 1, %d)' % (b, out.size))
        if code == 'STORE': return 'store((%s) << 1, %d, %s)' % (b, inputs[2].size, self.value(inputs[2]))
        if code in ('BRANCH', 'CALL'): return self.jump(index, inputs[0])
        if code == 'CBRANCH': return 'if %s: %s' % (b, self.jump(index, inputs[0]))
        if code in ('BRANCHIND', 'CALLIND', 'RETURN'): return 'return (%s) & 0x3FFFFF' % a
        if code == 'CALLOTHER':
            name = inputs[0].getUserDefinedOpName()
            if name not in USER_OPERATIONS: raise EmulationError('p-code operation %s is not supported' % name)
            call = 'user[%r](%s)' % (name, ', '.join(self.value(v) for v in inputs[1:]))
            return self.assign(out, call) if out else call
        if code in ARITHMETIC: return self.assign(out, '(%s %s %s) & %d' % (a, ARITHMETIC[code], b, mask))
        if code in COMPARE: return self.assign(out, 'int(%s %s %s)' % (a, COMPARE[code], b))
        if code in COMPARE_SIGNED:
            return self.assign(out, 'int(%s %s %s)' % (_signed(a, size), COMPARE_SIGNED[code], _signed(b, size)))
        if code == 'INT_SEXT': return self.assign(out, '%s & %d' % (_signed(a, size), mask))
        if code == 'INT_2COMP': return self.assign(out, '-(%s) & %d' % (a, mask))
        if code == 'INT_NEGATE': return self.assign(out, '~(%s) & %d' % (a, mask))
        if code == 'INT_CARRY': return self.assign(out, 'int(%s + %s > %d)' % (a, b, (1 << size * 8) - 1))
        if code in ('INT_SCARRY', 'INT_SBORROW'):
            sign, half = '+' if code == 'INT_SCARRY' else '-', 1 << size * 8 - 1
            return self.assign(out, 'int(not %d <= %s %s %s < %d)' % (-half, _signed(a, size), sign, _signed(b, size), half))
        if code == 'INT_LEFT': return self.assign(out, 'shl(%s, %s) & %d' % (a, b, mask))
        if code == 'INT_RIGHT': return self.assign(out, '(%s) >> min(%s, 128)' % (a, b))
        if code == 'INT_SRIGHT': return self.assign(out, '(%s >> min(%s, 128)) & %d' % (_signed(a, size), b, mask))
        if code in ('INT_DIV', 'INT_REM'):
            return self.assign(out, '((%s) %s (%s))' % (a, '//' if code == 'INT_DIV' else '%', b))
        if code == 'BOOL_NEGATE': return self.assign(out, '1 - (%s)' % a)
        if code == 'PIECE': return self.assign(out, '(%s) << %d | (%s)' % (a, inputs[1].size * 8, b))
        if code == 'SUBPIECE': return self.assign(out, '((%s) >> %d) & %d' % (a, inputs[1].offset * 8, mask))
        if code == 'POPCOUNT': return self.assign(out, 'bin(%s).count("1")' % a)
        if code == 'LZCOUNT': return self.assign(out, '%d - (%s).bit_length()' % (size * 8, a))
        x = _float_of(size) % a if inputs else None
        if code in COMPARE_FLOAT:
            return self.assign(out, 'int(%s %s %s)' % (x, COMPARE_FLOAT[code], _float_of(size) % b))
        if code in FLOAT_ARITHMETIC:
            return self.assign(out, _bits_of(size) % FLOAT_ARITHMETIC[code].format(x, _float_of(size) % b))
        if code in FLOAT_FUNCTIONS: return self.assign(out, _bits_of(size) % ('%s(%s)' % (FLOAT_FUNCTIONS[code], x)))
        if code == 'FLOAT_NAN': return self.assign(out, 'int(%s != %s)' % (x, x))
        if code == 'FLOAT_NEG': return self.assign(out, '(%s) ^ %d' % (a, 1 << size * 8 - 1))
        if code == 'FLOAT_ABS': return self.assign(out, '(%s) & %d' % (a, (1 << size * 8 - 1) - 1))
        if code == 'FLOAT_INT2FLOAT': return self.assign(out, _bits_of(out.size) % ('float(%s)' % _signed(a, size)))
        if code == 'FLOAT_FLOAT2FLOAT': return self.assign(out, _bits_of(out.size) % x)
        if code == 'FLOAT_TRUNC': return self.assign(out, 'trunc(%s, %d)' % (x, out.size * 8))
        raise EmulationError('p-code operation %s is not supported' % code)

    def source(self):
        """Without jumps inside the instruction the steps follow each other, otherwise they are numbered."""
        lines = ['def run():']
        numbered = any(op.opcode.name in ('BRANCH', 'CBRANCH') and op.inputs[0].space.name == 'const' for op in self.ops)
        if not numbered:
            lines += ['    ' + self.statement(i, op) for i, op in enumerate(self.ops)]
            return '\n'.join(lines + ['    return %d' % self.following])
        lines += ['    b = 0', '    while True:']
        for i, op in enumerate(self.ops):
            lines += ['        if b == %d:' % i, '            ' + self.statement(i, op), '            b = %d' % (i + 1)]
        return '\n'.join(lines + ['        return %d' % self.following])


class PcodeCpu(Machine):

    def __init__(self, program, ldefs):
        super().__init__(program)
        language = pypcode.Arch(Path(ldefs).stem, str(ldefs)).languages[0]
        self.context = pypcode.Context(language)
        for name, value in (('ctx_objmode', 1), ('ctx_amode', 0), ('ctx_page0', 0)):
            try:
                self.context.setVariableDefault(name, value)
            except Exception:                                        # not every module has all of them
                pass
        self.places = {n: (v.offset, v.size) for n, v in self.context.registers.items()}
        self.registers = bytearray(0x10000)
        temporaries = bytearray(SPACE)
        self.functions = {}
        self.supplied = {}                                           # address -> instruction that the module lacks
        r, u = memoryview(self.registers), memoryview(temporaries)
        self.environment = {
            'R1': r, 'R2': r.cast('H'), 'R4': r.cast('I'), 'R8': r.cast('Q'),
            'U1': u, 'U2': u.cast('H'), 'U4': u.cast('I'), 'U8': u.cast('Q'),
            'load': self._load, 'store': self._store, 'user': USER_OPERATIONS,
            'F4': bits_float, 'B4': float_bits, 'F8': _f8, 'B8': _b8, 'trunc': _truncate, 'fdiv': _divide,
            'fsqrt': _square_root, 'fceil': _ceil, 'ffloor': _floor, 'fround': _round,
            'shl': lambda a, n: a << n if n < 128 else 0,
        }
        self.reset_registers()
        for name in ('SXM', 'OBJMODE'):
            self.set_reg(name, 1)
        self.set_reg('RPC', RETURN)
        # A decompiler does not need the return addresses on the stack, and some modules leave them out.
        # In that case, this engine supplies calls and returns itself.
        self.describes_stack = any(op.output and op.output.offset == self.places['SP'][0]
                                   and op.output.space.name == 'register' for op in self._ops(b'\x06\0' * 4, 0))

    def _ops(self, words, address):
        return self.context.translate(words, base_address=address, max_instructions=1).ops

    # ---- memory: p-code uses byte offsets

    def _load(self, offset, size):
        a = offset >> 1
        if size == 2: return self.read16(a)
        if size == 4: return self.read32(a)
        if size == 1: return self.read16(a) >> 8 * (offset & 1) & 0xFF
        return sum(self.read16(a + i) << 16 * i for i in range(size // 2))

    def _store(self, offset, size, v):
        a = offset >> 1
        if size == 2: self.write16(a, v)
        elif size == 4: self.write32(a, v)
        elif size == 1:
            shift = 8 * (offset & 1)
            self.write16(a, self.read16(a) & ~(0xFF << shift) | (v & 0xFF) << shift)
        else:
            for i in range(size // 2):
                self.write16(a + i, v >> 16 * i)

    # ---- registers

    def _place(self, name):
        if name in self.places: return self.places[name]
        for other in (name + 'H', 'STF_' + name):                    # R0 is R0H, ZF is STF_ZF
            if other in self.places: return self.places[other]
        raise KeyError(name)

    def reg(self, name):
        offset, size = self._place(name)
        return int.from_bytes(self.registers[offset:offset + size], 'little')

    def set_reg(self, name, v):
        offset, size = self._place(name)
        self.registers[offset:offset + size] = (v & (1 << size * 8) - 1).to_bytes(size, 'little')

    # ---- execution

    def translate(self, pc):
        first, second, *more = (self.read16(pc + i) for i in range(4))
        if not self.describes_stack:
            own = self._call_or_return(first, second, pc)
            if own: return own
        try:
            ops = self._ops(struct.pack('<4H', first, second, *more), pc * 2)
        except (pypcode.BadDataError, pypcode.UnimplError) as e:
            if first in MISSING_INSTRUCTIONS:
                self.supplied[pc] = MISSING_INSTRUCTIONS[first]
                return self._missing(USER_OPERATIONS[MISSING_INSTRUCTIONS[first]], second, pc + 2)
            raise EmulationError('no p-code for %#07x: %s' % (pc, e))
        length = sum(v.size for op in ops if op.opcode == OpCode.IMARK for v in op.inputs)
        scope = dict(self.environment)
        exec(_Writer(ops, pc + length // 2).source(), scope)
        return scope['run']

    def _call_or_return(self, first, second, pc):
        if first == 0x0006: return self.pop_return                   # LRETR
        if first & 0xFFC0 == 0x7640:                                 # LCR 22bit
            target = (first & 0x3F) << 16 | second
            return lambda: self.push_return(pc + 2) or target
        if first & 0xFFF8 == 0x3E60:                                 # LCR *XARn
            def run():
                target = self.reg('XAR%d' % (first & 7)) & 0x3FFFFF
                self.push_return(pc + 1)
                return target
            return run

    def _missing(self, f, operand, following):
        def run():
            self.set_reg('R%d' % (operand & 7), f(self.reg('R%d' % (operand >> 3 & 7))))
            return following
        return run

    def step(self, pc):
        run = self.functions.get(pc)
        if run is None:
            run = self.functions[pc] = self.translate(pc)
        self.steps += 1
        return run()

    def push_return(self, address):
        sp = self.reg('SP')
        self.write16(sp, self.reg('RPC'))
        self.write16(sp + 1, self.reg('RPC') >> 16)
        self.set_reg('SP', sp + 2)
        self.set_reg('RPC', address)

    def pop_return(self):
        target, sp = self.reg('RPC'), self.reg('SP') - 2
        self.set_reg('SP', sp)
        self.set_reg('RPC', self.read16(sp) | self.read16(sp + 1) << 16)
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
