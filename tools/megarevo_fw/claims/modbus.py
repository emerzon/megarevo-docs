"""Settings and commands over Modbus. Only the ARM is involved."""

from . import claim

SAVING = 'firmware-behavior.md#saving-settings-over-modbus'
COMMANDS = 'firmware-changelog.md#modbus-changes'


@claim(SAVING, 'Which Modbus writes are saved to the memory chip', arm=True, both={
    'even without a change': '0x3400-0x340B, 0x340D-0x3415, 0x3418-0x341C, 0x341E-0x3426, 0x342A-0x342B, 0x3445, 0x347D',
    '0x3402': 'every write', '0x3402, negative power factor': 'every write',
    '0x3442': 'only changes', '0x3493': 'only changes', '0x220C': 'only changes',
}, may={
    'even without a change': '', '0x3402': 'only changes', '0x3402, negative power factor': 'only changes',
    '0x3442': 'only changes', '0x3493': 'only changes', '0x220C': 'only changes',
})
def what_is_saved(fw):
    """In the first block, a conversion of the power factor's sign always looks like a change, so the whole block is saved."""
    def saved(register, v): return 'xTaskGenericNotify' in fw.arm.modbus_write(register, v)

    def writes(register, first, second, **before):
        fw.arm.factory_state()
        for name, v in before.items(): fw.arm[name] = v
        seen = [saved(register, v) for v in (first, first, second, second)]
        return {(True, True, True, True): 'every write', (True, False, True, False): 'only changes'}.get(tuple(seen), seen)

    def without_a_change(register):
        fw.arm.factory_state()
        for v in (1, 100, 107, 500, 1000, 5000, 5137, 0):            # the first value that the register accepts, twice
            try: saved(register, v)
            except ValueError: continue
            return saved(register, v)
    settings = [r for r in (*range(0x2200, 0x2324), *range(0x3400, 0x3499), *range(0x3504, 0x3510)) if r in fw.arm.registers]
    commands = (0x3416, 0x3417, 0x341D)
    return {'even without a change': ranges(r for r in settings if r not in commands and without_a_change(r)),
            '0x3402': writes(0x3402, 50, 60), '0x3402, negative power factor': writes(0x3402, 50, 60, PowerFactor=-95),
            '0x3442': writes(0x3442, 500, 600), '0x3493': writes(0x3493, 6, 7), '0x220C': writes(0x220C, 111, 112)}


def ranges(registers):
    found = []
    for r in registers:
        if found and found[-1][-1] == r - 1: found[-1] = found[-1][0], r
        else: found.append((r, r))
    return ', '.join('0x%04X' % a if a == b else '0x%04X-0x%04X' % (a, b) for a, b in found)


@claim(COMMANDS, 'Remote commands: which write is acted on', arm=True, april={
    'off': 'the first', 'on': 'the first', 'restart': 'the first',
}, december={
    'off': 'the confirmation', 'on': 'the confirmation', 'restart': 'the confirmation', 'off, after a wrong confirmation': 'none',
})
def remote_commands(fw):
    arm = fw.arm
    start, size = arm.symbols['gdata']                               # what the ARM knows and sends to the DSP

    def write(register, v):
        """Which bytes change, and does the inverter restart?"""
        before = arm.read(start, size)
        called = arm.modbus_write(register, v)
        after = arm.read(start, size)
        return {i for i in range(size) if before[i] != after[i]}, 'jump_to_dfu_firmware_if' in called
    result = {}
    for label, command, code, confirm in (('off', 0x1400, 0xAAAA, 0x13FE), ('on', 0x1400, 0x5555, 0x13FE), ('restart', 0x1401, 0xAAAA, 0x13FF)):
        arm.factory_state()
        for _ in range(3): write(command, 0)                         # settle what changes without a command
        result[label] = 'none'
        for name, register, v in (('the first', command, code), ('the confirmation', confirm, 0xBBBB)):
            if register not in arm.registers: break                  # April knows no confirmation
            changed, restarts = write(register, v)
            if changed or restarts: result[label] = name; break
    if 0x13FE in arm.registers:
        arm.factory_state()
        for _ in range(3): write(0x1400, 0)
        acted = [any(write(register, v)) for register, v in ((0x1400, 0xAAAA), (0x13FE, 0x1234), (0x13FE, 0xBBBB))]
        result['off, after a wrong confirmation'] = 'number %d' % (acted.index(True) + 1) if any(acted) else 'none'
    return result


@claim(COMMANDS, 'Highest value that these registers accept', arm=True,
       april={'0x3428': 550, '0x3479': 0, '0x3495': 3}, december={'0x3428': 700, '0x3479': 6, '0x3495': 32767})
def register_ranges(fw):
    def accepts(register, v):
        fw.arm.factory_state()
        try: fw.arm.modbus_write(register, v)
        except ValueError: return False
        return True
    return {'%#06x' % r: max(v for v in (0, 1, 3, 4, 6, 7, 550, 551, 700, 701, 32767) if accepts(r, v)) for r in (0x3428, 0x3479, 0x3495)}
