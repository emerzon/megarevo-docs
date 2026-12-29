"""The DSP firmware as an inverter that has just been switched on.

``Dsp.boot()`` runs the firmware's own start-up routines. A check then sets the measurements and
settings that it needs, runs one or more routines, and reads the result.
"""

ANALOG = 'st_McuToDspMsg.st_AnalogMsg.'             # settings with a value
SWITCH = 'st_McuToDspMsg.st_ConfigMsg.'             # settings that are on or off
RS485 = 'st_McuToDspMsg.st_485BMSMsg.'              # data from a battery on RS485
BMS = 'st_BMS_information.'                         # data from a battery on CAN
WARNING, FAULT = 'u32_WarningCode', 'u32_FaultCode'

START_UP = ('Init_Protocol', 'Init_EPS', 'Init_Grid', 'Init_GridCtrl', 'Init_Bat', 'Init_BatCtrl', 'Init_GEN',
            'Init_Inverter', 'Init_InverterCtrl', 'Init_PvCtrl', 'Init_PV', 'Init_System', 'Init_Dcbus',
            'Init_DcbusCtrl', 'Init_Bms', 'Init_MachineMode')

EVENTS = 'st_MainEventReg'
EVENT_GROUPS = ('.st_TimeEvent.bits.', '.st_InvPhaseEvent.bits.', '.st_GridPhaseEvent.bits.')

# Operating states, as the firmware numbers them
OFF_GRID, ON_GRID = 1, 2                            # enum_InvMode
BATTERY_ON_GRID, OFF_GRID_SUPPLY, GRID_CHARGE = 2, 4, 5     # enum_MachineMode
LEAD_ACID, LITHIUM = 1, 2                           # battery types

CHANGING = 0x80000                                  # memory below this address can change, flash cannot


class Dsp:
    """One machine that is put back into its start state for every check, which is much faster than a new one."""

    def __init__(self, machine):
        self.machine = machine
        self.program = machine.program
        self._start = {}
        self._blank = machine.mem[:CHANGING]

    def boot(self, kw=8):
        """The state after start-up of an inverter with this rating, as single phase, with nothing connected."""
        m = self.machine
        m.stubs.clear()
        if kw not in self._start:
            m.mem[:CHANGING] = self._blank
            m.reset_registers()
            for routine in START_UP:
                if self.program.has_function(routine): m.call(routine, limit=60_000)
            size = round(kw * 10)
            m.set({'st_McuToDspMsg.st_Firmware.u16_EpsCap': size, 'st_McuToDspMsg.st_Firmware.u16_MachineCap': size,
                   'st_EpsRatedCap.f32_RatedWatt': kw * 1000, 'st_EpsRatedCap.f32_RatedVA': kw * 1000,
                   'st_InverterRatedCap.f32_RatedWatt': kw * 1000, 'st_InverterRatedCap.f32_RatedVA': kw * 1000,
                   ANALOG + 'u16_PowerPercent': 100, 'u16_FaultResetTimeAt20ms': 15000})
            self._start[kw] = m.mem[:CHANGING]
        m.mem[:CHANGING] = self._start[kw]
        m.reset_registers()
        self.call, self.stub, self.has, self.set, self.address = m.call, m.stub, m.has, m.set, m.address
        self.mem = m.mem
        return self

    def __getitem__(self, name): return self.machine[name]
    def __setitem__(self, name, value): self.machine[name] = value

    def events(self, *names):
        """Which periodic events are due in this pass, for example ``b_20ms``. All others are switched off."""
        place = self.program.locate(EVENTS)
        for a in range(place.address, place.address + place.words): self.mem[a] = 0
        for name in names:
            for group in EVENT_GROUPS:
                if name.startswith('grid ') == (group == EVENT_GROUPS[2]) and self.has(EVENTS + group + name.split()[-1]):
                    self[EVENTS + group + name.split()[-1]] = 1

    def alarm(self, number):
        """State of an alarm, by its position in the alarm list."""
        return bool(self[WARNING if number < 32 else FAULT] >> number % 32 & 1)

    def count(self, routine, done, limit, **registers):
        """Run a routine until ``done()`` is true. Returns the number of calls, or None if the limit is reached."""
        for n in range(1, limit + 1):
            self.call(routine, **registers)
            if done(): return n
        return None

    def receive(self, messages):
        """Take over settings from the ARM, with the DSP's own code for received messages."""
        for number, data in messages.items():
            self['st_CommFrameRxDMA.st_FrameType.u16_ID'] = number
            a = self.address('st_CommFrameRxDMA.u16_Data[0]')
            for i, b in enumerate(data): self.mem[a + i] = b
            self.call('App_CfgMsgRecvProc')
        return self
