"""Loads a TI C28x COFF file (``.out``): memory image, functions and typed variables.

Megarevo ships its DSP firmware with symbols and debug information, so every global variable
can be found by name, including structure members, array elements and single bits:

>>> prog = Program('firmware.out')            # doctest: +SKIP
>>> prog.locate('st_Flags.bReady')            # doctest: +SKIP
Place(address=51345, bits=[14], words=1, type=...)
"""

import hashlib
import inspect
import io
import struct
from array import array
from collections import namedtuple

from elftools.dwarf.dwarfinfo import DebugSectionDescriptor, DwarfConfig, DWARFInfo

MEM_WORDS = 0x100000

# COFF section flags
NOLOAD, TEXT = 0x10, 0x20

Function = namedtuple('Function', 'name start end source')
Variable = namedtuple('Variable', 'address name type routine')      # routine: for variables inside one
Place = namedtuple('Place', 'address bits words type')


class NotInFirmware(KeyError):
    """A function or variable that this firmware file does not have."""

    def __str__(self):
        return '%s is not in this firmware' % self.args[0]


class Type:
    """A C type, reduced to what is needed to find and convert values. Sizes are in 16-bit words."""

    __slots__ = ('kind', 'name', 'size', 'item', 'members', 'count')

    def __init__(self, kind, name='', size=1):
        self.kind, self.name, self.size = kind, name, size
        self.item, self.members, self.count = None, [], 0

    @property
    def is_float(self):
        return self.kind == 'base' and self.size == 2 and 'float' in self.name.lower()

    @property
    def is_signed(self):
        n = self.name.lower()
        return self.kind == 'base' and not n.startswith(('u', 'unsigned')) and 'uint' not in n


def _text(attribute):
    v = attribute.value
    return v.decode('latin1') if isinstance(v, bytes) else v


def _leb128(data):
    value = shift = 0
    for b in data:
        value |= (b & 0x7F) << shift
        shift += 7
    return value


class Program:
    """One firmware file."""

    def __init__(self, path):
        with open(path, 'rb') as f:
            data = f.read()
        self.path = str(path)
        self.sha256 = hashlib.sha256(data).hexdigest()
        self._types, self._places = {}, {}
        self.functions, self.variables = [], []
        sections, dwarf = self._read_coff(data)
        self.image = self._memory_image(data, sections)
        self.initial = self._initial_values(sections)
        self._read_dwarf(dwarf)

    # ---- file format

    @staticmethod
    def _read_coff(data):
        _, count, _, symbols, nsyms, opt, _, target = struct.unpack_from('<HHiiiHHH', data, 0)
        if target != 0x9D:
            raise ValueError('not a TI C28x COFF file (target id %#x instead of 0x9d)' % target)
        strings = symbols + nsyms * 18

        def name(raw):
            zero, offset = struct.unpack('<II', raw)
            if zero:
                return raw.rstrip(b'\0').decode('latin1')
            start = strings + offset
            return data[start:data.index(b'\0', start)].decode('latin1')

        sections, debug = [], {}
        for i in range(count):
            h = data[22 + opt + i * 48:22 + opt + i * 48 + 48]
            run, load, size, pointer = struct.unpack_from('<IIII', h, 8)
            flags = struct.unpack_from('<I', h, 40)[0]
            n = name(h[:8])
            if n.startswith('.debug'):
                if pointer:
                    debug[n] = debug.get(n, b'') + data[pointer:pointer + size]    # sized in bytes
            else:
                sections.append((n, run, load, size, pointer, flags))              # sized in words

        def descriptor(n):
            if n in debug:
                return DebugSectionDescriptor(stream=io.BytesIO(debug[n]), name=n, global_offset=0,
                                              size=len(debug[n]), address=0)
        kw = {p: descriptor('.' + p[:-4]) for p in list(inspect.signature(DWARFInfo.__init__).parameters)[2:]}
        return sections, DWARFInfo(DwarfConfig(little_endian=True, machine_arch='C28x', default_address_size=4), **kw)

    @staticmethod
    def _memory_image(data, sections):
        image = array('H', bytes(2 * MEM_WORDS))
        for name, run, load, size, pointer, flags in sections:
            if not (pointer and size) or name.startswith('$') or flags & NOLOAD or run + size > MEM_WORDS:
                continue
            words = array('H', data[pointer:pointer + 2 * size])
            for base in {run, load}:              # code that is copied to RAM is placed there directly
                if base + size <= MEM_WORDS:
                    image[base:base + size] = words
        return image

    def _initial_values(self, sections):
        """Start values of global variables. Records are: size (negative: 32-bit address), address, data."""
        values, m = {}, self.image
        for name, start, _, size, pointer, _ in sections:
            if name != '.cinit' or not pointer:
                continue
            p, end = start, start + size
            while p < end:
                n, p = m[p], p + 1
                if n == 0:
                    break
                if n & 0x8000:
                    n, address, p = 0x10000 - n, m[p] | m[p + 1] << 16, p + 2
                else:
                    address, p = m[p], p + 1
                for i in range(n):
                    if address + i < MEM_WORDS:
                        values[address + i] = m[p + i]
                p += n
        return values

    # ---- debug information

    def _read_dwarf(self, dwarf):
        seen = set()
        for unit in dwarf.iter_CUs():
            top = unit.get_top_DIE()
            source = _text(top.attributes['DW_AT_name']).replace('\\', '/').split('/')[-1]
            stack = [(d, None) for d in top.iter_children()]
            while stack:
                d, routine = stack.pop()
                a = d.attributes
                if d.tag == 'DW_TAG_subprogram' and 'DW_AT_low_pc' in a and 'DW_AT_name' in a:
                    name = _text(a['DW_AT_name'])
                    self.functions.append(Function(name, a['DW_AT_low_pc'].value, a['DW_AT_high_pc'].value, source))
                    stack.extend((c, name) for c in d.iter_children())
                elif d.tag == 'DW_TAG_lexical_block':
                    stack.extend((c, routine) for c in d.iter_children())
                elif d.tag == 'DW_TAG_variable' and 'DW_AT_name' in a and 'DW_AT_location' in a:
                    where = a['DW_AT_location'].value
                    if isinstance(where, list) and len(where) == 5 and where[0] == 3:       # a fixed address
                        key = (int.from_bytes(bytes(where[1:]), 'little'), _text(a['DW_AT_name']))
                        if key not in seen:
                            seen.add(key)
                            self.variables.append(Variable(*key, self._type_of(d), routine))
        self.functions.sort(key=lambda f: f.start)
        self.variables.sort(key=lambda v: (v.address, -v.type.size))
        self._by_name = {}
        for f in self.functions:
            self._by_name.setdefault(f.name, f)
        self._var_by_name = {}
        for v in self.variables:
            self._var_by_name.setdefault(v.name, v)
            if v.routine: self._var_by_name[v.routine + ':' + v.name] = v

    def _type_of(self, die):
        if 'DW_AT_type' not in die.attributes:
            return Type('void', 'void', 0)
        return self._convert(die.get_DIE_from_attribute('DW_AT_type'))

    def _convert(self, die):
        if die.offset in self._types:
            return self._types[die.offset]
        a = die.attributes
        name = _text(a['DW_AT_name']) if 'DW_AT_name' in a else ''
        size = a['DW_AT_byte_size'].value if 'DW_AT_byte_size' in a else 0      # TI counts words here
        t = self._types[die.offset] = Type('?', name, size)
        tag = die.tag
        if tag == 'DW_TAG_base_type':
            t.kind = 'base'
        elif tag in ('DW_TAG_structure_type', 'DW_TAG_union_type'):
            t.kind = 'struct'
            t.members = [self._member(c) for c in die.iter_children() if c.tag == 'DW_TAG_member']
        elif tag == 'DW_TAG_array_type':
            self._array(die, t, size)
        elif tag == 'DW_TAG_enumeration_type':
            t.kind, t.size = 'enum', size or 1
        elif tag in ('DW_TAG_pointer_type', 'DW_TAG_reference_type'):
            t.kind, t.size = 'pointer', size or 2
        elif 'DW_AT_type' in a:                       # typedef, const, volatile and TI's own qualifiers
            u = self._type_of(die)
            t.kind, t.size, t.item, t.members, t.count = u.kind, u.size, u.item, u.members, u.count
            t.name = name or u.name
        return t

    def _member(self, die):
        a = die.attributes
        offset = a['DW_AT_data_member_location'].value if 'DW_AT_data_member_location' in a else 0
        if isinstance(offset, list):
            offset = _leb128(offset[1:])
        name = _text(a['DW_AT_name']) if 'DW_AT_name' in a else ''
        t, bit, bits = self._type_of(die), None, None
        if 'DW_AT_bit_size' in a:
            bits = a['DW_AT_bit_size'].value
            storage = (a['DW_AT_byte_size'].value if 'DW_AT_byte_size' in a else t.size) or 1
            bit = storage * 16 - (a['DW_AT_bit_offset'].value if 'DW_AT_bit_offset' in a else 0) - bits
            offset, bit = offset + bit // 16, bit % 16
        return offset, name, t, bit, bits

    def _array(self, die, t, size):
        counts = [c.attributes['DW_AT_upper_bound'].value + 1 if 'DW_AT_upper_bound' in c.attributes else 0
                  for c in die.iter_children() if c.tag == 'DW_TAG_subrange_type']
        item = self._type_of(die)
        for n in reversed(counts[1:]):
            inner = Type('array', '', (item.size or 1) * n)
            inner.item, inner.count = item, n
            item = inner
        t.kind, t.item, t.count = 'array', item, counts[0] if counts else 0
        t.size = size or (item.size or 1) * t.count

    # ---- lookup

    def function(self, name):
        if name not in self._by_name:
            raise NotInFirmware(name)
        return self._by_name[name]

    def has_function(self, name):
        return name in self._by_name

    def locate(self, name):
        """Find a variable. Accepts members, array elements and bit fields: ``a.b[2].c``.

        ``routine:name`` finds a variable that belongs to one routine.
        """
        if name not in self._places:
            self._places[name] = self._locate(name)
        return self._places[name]

    def has(self, name):
        try:
            self.locate(name)
        except NotInFirmware:
            return False
        return True

    def _locate(self, name):
        parts = name.replace('[', '.[').split('.')
        if parts[0] not in self._var_by_name:
            raise NotInFirmware(name)
        v = self._var_by_name[parts[0]]
        address, t, bits = v.address, v.type, None
        for p in parts[1:]:
            if p.startswith('['):
                if t.kind != 'array':
                    raise NotInFirmware(name)
                t, index = t.item, int(p[1:-1])
                address += index * (t.size or 1)
                continue
            for offset, member, mt, bit, count in t.members:
                if member == p:
                    address, t = address + offset, mt
                    bits = None if bit is None else list(range(bit, bit + count))
                    break
            else:
                raise NotInFirmware(name)
        return Place(address, bits, t.size or 1, t)
