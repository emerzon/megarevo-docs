"""Runs routines of the ARM firmware (``.axf``), the processor for the screen, the app and the settings.

The ARM code runs in Unicorn, an existing CPU emulator. This module finds the settings by name,
changes them the way the app or the screen does, and collects the messages for the DSP.
"""

import hashlib
import struct

from elftools.elf.elffile import ELFFile
from unicorn import UC_ARCH_ARM, UC_HOOK_CODE, UC_MODE_MCLASS, UC_MODE_THUMB, Uc
from unicorn.arm_const import (UC_ARM_REG_LR, UC_ARM_REG_PC, UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2,
                               UC_ARM_REG_R3, UC_ARM_REG_SP)

from .c28x.program import NotInFirmware

FLASH, RAM, PERIPHERALS, SYSTEM = 0x08000000, 0x20000000, 0x40000000, 0xE0000000
RAM_SIZE = 0x10000
STACK, SCRATCH, RETURN = RAM + 0xFE00, RAM + 0xF000, FLASH
REGISTERS = (UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3)

# Blocks of settings and the tables with their factory values. The US values are the ones on LNA models
BLOCKS = {'stSysWorkSetVar': 'SysWorkSetInitValue', 'stSysDspSetVar': 'SysDspSetInitValue',
          'stSysCalibSetVar': 'SysCalibSetInitValue', 'stSysCtrlSetVar': 'SysCtrlSetInitValue',
          'stSysIEEE1547SetVar': 'SysIEEE1547InitValue', 'stSysUSSetVar': 'SysUSAInitValue'}

# A Modbus write goes to a copy of the block first. The block's own routine then takes it over
COPIES = {'stSysWorkSetVar': 'modbus_cfg_total', 'stSysDspSetVar': 'modbus_dsp_total', 'stSysCtrlSetVar': 'modbus_ctrl_total',
          'stSysUSSetVar': 'modbus_cfg_total_UL', 'stSysCalibSetVar': 'modbus_calib_total', 'stSysIEEE1547SetVar': 'modbus_cfg_IEEE1547'}

# Routines that need the hardware or the operating system. They return at once instead
SKIPPED = ('Save_', 'xTask', 'xQueue', 'vTask', 'xEvent', 'osDelay', 'sDelay', 'HAL_', 'sLcd', 'sLCD',
           'SaveDebugMsgData', 'sbChangeWin', 'jump_to_dfu_firmware_if')


def _name(die):
    return die.attributes['DW_AT_name'].value.decode() if 'DW_AT_name' in die.attributes else ''


class Arm:

    def __init__(self, path):
        with open(path, 'rb') as f:
            self.sha256 = hashlib.sha256(f.read()).hexdigest()
            f.seek(0)
            elf = ELFFile(f)
            rom = elf.get_section_by_name('ER_IROM1')
            data = [s for s in elf.iter_sections() if s.name == 'RW_IRAM1' and s['sh_type'] == 'SHT_PROGBITS'][0]
            self.symbols = {s.name: (s['st_value'], s['st_size']) for s in elf.get_section_by_name('.symtab').iter_symbols()
                            if s.name and s['st_info']['type'] in ('STT_FUNC', 'STT_OBJECT')}
            self.cpu = Uc(UC_ARCH_ARM, UC_MODE_THUMB | UC_MODE_MCLASS)
            for start, size in ((FLASH, 0x80000), (RAM, RAM_SIZE), (PERIPHERALS, 0x30000), (SYSTEM, 0x100000)):
                self.cpu.mem_map(start, size)
            self.cpu.mem_write(rom['sh_addr'], rom.data())
            self.cpu.mem_write(rom['sh_addr'] + rom['sh_size'], data.data())    # packed start values of the RAM
            self._variables = self._find_variables(elf.get_dwarf_info(), (*BLOCKS, 'gdata', 'mb_data_pool_iot'))
        self.called = []                                             # names of skipped routines that ran
        for name, (a, _) in self.symbols.items():
            if name.startswith(SKIPPED): self.cpu.hook_add(UC_HOOK_CODE, self._skip, name, a & ~1, a & ~1)
        self._start_ram = self._run_start_code()
        self.settings = {}                                           # name -> address
        for block in BLOCKS:
            for offset, size, name, _ in self._variables[block]:
                if size == 2: self.settings.setdefault(name.split('.', 1)[-1], self.address(block) + offset)
        self.registers = self._find_registers()                      # Modbus address -> (place, divisor)
        self._frames = {}                                            # message number -> address
        for offset, _, name, _ in self._variables['gdata']:
            if name.startswith('aod_cfg'):
                n = int(''.join(c for c in name.split('.')[0][7:] if c.isdigit()))
                self._frames[n] = min(self._frames.get(n, 1 << 32), self.address('gdata') + offset)
        self.factory_state()

    # ---- debug information

    def _find_variables(self, dwarf, wanted):
        found = {}
        for unit in dwarf.iter_CUs():
            for die in unit.get_top_DIE().iter_children():
                if die.tag == 'DW_TAG_variable' and _name(die) in wanted and 'DW_AT_type' in die.attributes:
                    found.setdefault(_name(die), die)
        types = {n: self._type(d) for n, d in found.items()}
        return {n: self._members(self._type(t) if t.tag == 'DW_TAG_array_type' else t) for n, t in types.items()}

    @staticmethod
    def _type(die):
        die = die.get_DIE_from_attribute('DW_AT_type')
        while die.tag in ('DW_TAG_typedef', 'DW_TAG_const_type', 'DW_TAG_volatile_type'):
            die = die.get_DIE_from_attribute('DW_AT_type')
        return die

    def _find_registers(self):
        """The firmware's own table of Modbus registers. Its layout differs between builds."""
        fields = {name: (offset, size) for offset, size, name, _ in self._variables['mb_data_pool_iot']}
        start, length = self.symbols['mb_data_pool_iot']
        record = max(offset + size for offset, size in fields.values())
        table, result = self.read(start, length), {}
        for i in range(0, length - record + 1, record):
            def field(name): return int.from_bytes(table[i + fields[name][0]:i + sum(fields[name])], 'little')
            if not field('properity') & 3: continue                  # 1 is readable, 2 writable, 0 a gap
            for n in range(field('len_2byte')):
                result.setdefault(field('mb_addr') + n, (field('data_addr') + 2 * n, field('ratio')))
        return result

    def _members(self, t, base=0, prefix=''):
        """Flat list of (offset, size, name, is a bit field)."""
        size = t.attributes['DW_AT_byte_size'].value if 'DW_AT_byte_size' in t.attributes else 4
        if t.tag not in ('DW_TAG_structure_type', 'DW_TAG_union_type'):
            return [(base, size, prefix, False)]
        result = []
        for m in t.iter_children():
            if m.tag != 'DW_TAG_member': continue
            place = m.attributes['DW_AT_data_member_location'].value if 'DW_AT_data_member_location' in m.attributes else 0
            if isinstance(place, list):
                place = sum((b & 0x7F) << 7 * i for i, b in enumerate(place[1:]))
            name = (prefix + '.' + _name(m)).strip('.') if _name(m) else prefix
            if 'DW_AT_bit_size' in m.attributes: result.append((base + place, 0, name, True))
            else: result += self._members(self._type(m), base + place, name)
        return result

    # ---- memory

    def address(self, name):
        if name not in self.symbols: raise NotInFirmware(name)
        return self.symbols[name][0]

    def read(self, address, size): return bytes(self.cpu.mem_read(address, size))
    def read16(self, address): return struct.unpack('<H', self.read(address, 2))[0]
    def write16(self, address, v): self.cpu.mem_write(address, struct.pack('<H', v & 0xFFFF))

    def __getitem__(self, setting): return self.read16(self.settings[setting])
    def __setitem__(self, setting, v): self.write16(self.settings[setting], v)

    # ---- running code

    def _skip(self, cpu, address, size, name):
        """Called at the first instruction of a skipped routine: returns 0 to its caller."""
        self.called.append(name)
        cpu.reg_write(UC_ARM_REG_R0, 0)
        cpu.reg_write(UC_ARM_REG_PC, cpu.reg_read(UC_ARM_REG_LR))

    def _run(self, start, stop, limit):
        """A routine that doesn't reach its end has no result, so that is an error."""
        self.cpu.emu_start(start | 1, stop, count=limit)
        pc = self.cpu.reg_read(UC_ARM_REG_PC) & ~1
        if pc != stop: raise RuntimeError('the ARM code did not return, it stopped at %#x' % pc)

    def _run_start_code(self):
        """The C library unpacks the start values of all variables before main()."""
        self.cpu.reg_write(UC_ARM_REG_SP, RAM + 0xFF00)
        self._run(self.address('__main'), self.address('main') & ~1, 30_000_000)
        return self.read(RAM, RAM_SIZE)

    def call(self, name, *arguments, stack=()):
        """Run a routine until it returns. Returns the names of the skipped routines that it called."""
        self.called = []
        top = STACK - 4 * len(stack)
        if stack: self.cpu.mem_write(top, struct.pack('<%dI' % len(stack), *stack))
        self.cpu.reg_write(UC_ARM_REG_SP, top)
        self.cpu.reg_write(UC_ARM_REG_LR, RETURN | 1)
        for r, v in zip(REGISTERS, arguments):
            self.cpu.reg_write(r, v)
        self._run(self.address(name), RETURN, 3_000_000)
        self.result = self.cpu.reg_read(UC_ARM_REG_R0)
        return self.called

    # ---- settings, the way a user changes them

    def factory_state(self):
        """A new inverter: fresh memory with the factory settings."""
        self.cpu.mem_write(RAM, self._start_ram)
        self.cpu.mem_write(self.address('gd'), struct.pack('<I', self.address('gdata')))
        for block, table in BLOCKS.items():
            size = min(self.symbols[block][1], self.symbols[table][1])
            self.cpu.mem_write(self.address(block), self.read(self.address(table), size))
        self.messages()                                              # as if they had been sent once

    def modbus_write(self, register, v):
        """Write a register, as a Modbus client does. Returns the skipped routines that were called."""
        # The Modbus task keeps doing this between writes
        if 'Certification_48V' in self.symbols: self.call('Certification_48V')     # notes the sign of the power factor
        for block, copy in COPIES.items():
            if copy in self.symbols: self.cpu.mem_write(self.address(copy), self.read(self.address(block), self.symbols[copy][1]))
        self.cpu.mem_write(SCRATCH, struct.pack('>H', v & 0xFFFF))
        called = self.call('write_mb_data', SCRATCH, register, 1)
        if self.result: raise ValueError('register %#06x refuses %d (error %d)' % (register, v, self.result))
        return called

    def register(self, setting):
        """The Modbus address of a setting that the app uses."""
        for block, copy in COPIES.items():
            offset = self.settings[setting] - self.address(block)
            if copy in self.symbols and 0 <= offset < self.symbols[copy][1]:
                place = self.address(copy) + offset
                return next(r for r, (p, ratio) in self.registers.items() if p == place and ratio < 2 and r >= 0x2000)
        raise KeyError(setting)

    def app_write(self, **settings):
        """Change settings in the app."""
        for name, v in settings.items():
            self.modbus_write(self.register(name), v)
        self.messages()

    def choose_standard(self, code, on_screen=False):
        """Select a grid standard, in the app or on the inverter's own screen."""
        if not on_screen:
            self.app_write(GridStd=code)
            return
        self.write16(self.address('wSetDisTempValue'), code)         # the entry that is highlighted
        self.cpu.mem_write(self.address('gdata') + 0x18, b'\0')      # the inverter is not running
        self.call('sConfirmGridStdWin')
        self.messages()

    def factory_reset(self, on_screen=False):
        """Restore the factory settings, in the app or on the inverter's own screen."""
        if on_screen:
            self.cpu.mem_write(self.address('bRoll_Arrow_BufferIndex'), b'\x01')    # "Yes" is highlighted
            self.call('sConfirmFactorySetWin')
        else:
            self.write16(self.address('Set_InitValue'), 1)
            self.call('mb_invoke_SetInitValue')
        self.messages()

    def set_clock(self, hour, minute=0):
        """April reads the time as the clock chip sends it, later builds read a converted copy."""
        self.cpu.mem_write(self.address('PreClockData'), bytes([0, int(str(minute), 16), int(str(hour), 16)]))
        self.cpu.mem_write(self.address('c_time_modbus') + 4, bytes([minute, hour]))

    # ---- messages for the DSP

    def messages(self):
        """The settings as messages for the DSP: number -> 16 bytes."""
        self.call('cfg_frame_serialization')
        return {n: self.read(a, 16) for n, a in sorted(self._frames.items())}

    def slot_messages(self):
        """The same, after the ARM has worked out which time slot applies now."""
        times = [self['Slot%d%sTime' % (i, end)] for i in range(1, 7) for end in ('Start', 'Stop')]
        self.call('WeakPeakTimeDeal_DEYE', *times[:4], stack=times[4:])
        return self.messages()
