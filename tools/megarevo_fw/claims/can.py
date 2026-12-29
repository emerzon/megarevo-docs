"""Batteries on the CAN bus."""

from ..dsp import ANALOG, BMS, LITHIUM
from . import claim

PAGE = 'firmware-behavior.md#batteries-over-can'
PROTOCOLS = ('Pylontech', 'Alpha ESS', 'DLG', 'Fortress', 'WECO')
MAILBOXES = (0x351, 0x355, 0x356, 0x359, 0x35C, 0x373, 0x373)        # the order in which the firmware reads them
CONNECTED = 'st_BMSComm_information.st_Flag.bCommStatus'
PERMISSION = BMS + 'un_BMS_Status.bits.'


@claim(PAGE, 'The inverter tries five protocols, 5 seconds each', both={
    'order': 'Pylontech, Alpha ESS, DLG, Fortress, WECO, Pylontech', 'seconds each': 5,
})
def protocol_search(fw):
    d = fw.dsp.boot()
    d.stub('Drv_BmsCanCompanySelect', lambda m: None)                # sets up the CAN hardware
    d.events('b_20ms')
    d.set({'u16_RawBatType': LITHIUM, 'un_McuToDspCfgRecvFlag.bits.bPowerOnCfgFinished': 1})
    order, times = [d['enum_BmsCanCompany']], [0]
    for n in range(1400):
        d.call('Dat_BMSCommCheck')
        if d['enum_BmsCanCompany'] != order[-1]: order.append(d['enum_BmsCanCompany']); times.append(n)
    return {'order': ', '.join(PROTOCOLS[i] for i in order), 'seconds each': round((times[-1] - times[1]) / (len(times) - 2) * 0.02, 1)}


class Battery:
    """A battery that speaks the Pylontech protocol."""

    def __init__(self, dsp, ident=0, skip=(), soc=60, charge=100, discharge=100, permission=0xC0, volts=52.0, reported=53.0):
        d = self.dsp = dsp.boot()
        scale = 10 if ident in (1, 2) else 100
        self.data = {0x351: (560, charge * 10, discharge * 10, 480), 0x355: (soc, 99, 0, 0),
                     0x356: (round(reported * scale), 100, 250, 0), 0x359: (0, 0, 0, 0), 0x35C: (permission, 0, 0, 0),
                     0x373: (3300, 3350, 295, 298)}
        self.skip = set(skip)
        d.set({'u16_RawBatType': LITHIUM, ANALOG + 'u16_CanBMS_ID': ident, 'un_McuToDspCfgRecvFlag.bits.bPowerOnCfgFinished': 1,
               'st_BatVoltAvg.f32_Result': volts, 'st_BuckBoostAlg.st_BuckAlg.f32_ChgVoltTgt': 56.0,
               PERMISSION + 'bChargeEnable': 1, PERMISSION + 'bDischargeEnable': 1})
        d.events('b_20ms')
        turn = d.address('Dat_BmsCanProcPylon:u16_PrdCnt')
        buffer = d.address('u16_BmsCanRxMsgData[0]')
        d.mem[turn] = 6                                              # start with 0x351

        def receive(machine):
            number = MAILBOXES[machine.mem[turn]]
            if number in self.skip: machine.set_reg('AL', 0); return
            for i, v in enumerate(self.data[number]): machine.mem[buffer + i] = v
            machine.set_reg('AL', 1)
        d.stub('Drv_CANReadMessage', receive)

    def permissions(self, rounds=3):
        for _ in range(7 * rounds): self.dsp.call('Dat_BmsCanProcPylon')
        words = ['charge'] * self.dsp[PERMISSION + 'bChargeEnable'] + ['discharge'] * self.dsp[PERMISSION + 'bDischargeEnable']
        return ' and '.join(words) or 'nothing'


@claim(PAGE, 'Messages that a Pylontech battery has to send', both={
    'all': 'accepted after 5 s', 'without 0x351': 'never accepted', 'without 0x355': 'never accepted', 'without 0x356': 'never accepted',
    'without 0x359': 'never accepted', 'without 0x35c': 'never accepted', 'without 0x373': 'accepted after 5 s',
    'only 0x351, 0x355 and 0x356, CAN_BMSID 1': 'accepted after 5 s',
}, april={'silent': 'lost after 10 s'}, december={'silent': 'lost after 20 s'})
def required_messages(fw):
    def accepted(ident=0, skip=()):
        d = Battery(fw.dsp, ident, skip).dsp
        n = d.count('Dat_BmsCanProcPylon', lambda: d[CONNECTED], 1000)
        return 'accepted after %.0f s' % (n * 0.02) if n else 'never accepted'
    result = {'all': accepted()}
    d = fw.dsp
    n = d.count('Dat_BMSCommCheck', lambda: not d[CONNECTED], 2000)
    result['silent'] = 'lost after %.0f s' % (n * 0.02) if n else 'never lost'
    for number in sorted(set(MAILBOXES)): result['without %#x' % number] = accepted(skip=(number,))
    result['only 0x351, 0x355 and 0x356, CAN_BMSID 1'] = accepted(1, (0x359, 0x35C, 0x373))
    return result


STANDARD = {'0x35C forbids both': 'nothing', 'charge limit 0': 'charge and discharge', 'discharge limit 0': 'charge and discharge',
            '100 %': 'charge and discharge', 'voltage too high at 96 %': 'charge and discharge'}
DECEMBER_ONLY = {
    'CAN_BMSID 5': {'0x35C forbids both': 'charge and discharge', 'charge limit 0': 'discharge', 'discharge limit 0': 'charge',
                    '100 %': 'discharge', 'voltage too high at 96 %': 'charge and discharge', 'after 100 %, charges again at': 98,
                    'after a charge limit of 0 at 99 %, charges again at': 97},
    'CAN_BMSID 6': {'0x35C forbids both': 'charge and discharge', 'charge limit 0': 'discharge',
                    'discharge limit 0': 'charge and discharge', '100 %': 'discharge',
                    'voltage too high at 96 %': 'charge and discharge', 'after 100 %, charges again at': 98,
                    'after a charge limit of 0 at 99 %, charges again at': 97},
}


@claim(PAGE, 'What CAN_BMSID changes: what the battery may do', both={
    'CAN_BMSID 0': STANDARD, 'CAN_BMSID 2': STANDARD,
    'CAN_BMSID 1': {'charge limit 0': 'discharge', 'discharge limit 0': 'charge'},
    'CAN_BMSID 3': {'0x35C forbids both': 'charge and discharge', 'charge limit 0': 'discharge', 'discharge limit 0': 'charge',
                    '100 %': 'charge and discharge', 'voltage too high at 96 %': 'charge and discharge',
                    'after a charge limit of 0 at 99 %, charges again at': 98},
    'CAN_BMSID 4': {'0x35C forbids both': 'charge and discharge', 'charge limit 0': 'charge and discharge', 'discharge limit 0': 'charge',
                    '100 %': 'charge and discharge', 'voltage too high at 96 %': 'discharge',
                    'voltage too high at 94 %': 'charge and discharge'},
}, april={'CAN_BMSID 5': STANDARD, 'CAN_BMSID 6': STANDARD}, december=DECEMBER_ONLY)
def bms_id(fw):
    cases = {'0x35C forbids both': dict(permission=0), 'charge limit 0': dict(charge=0), 'discharge limit 0': dict(discharge=0),
             '100 %': dict(soc=100), 'voltage too high at 96 %': dict(soc=96, volts=56.5, reported=53.0)}
    result = {}
    for ident in range(7):
        r = result['CAN_BMSID %d' % ident] = {}
        for label, changes in cases.items():
            # Number 1 does not need 0x359 and 0x35C, and batteries that use it do not send them
            if ident == 1 and not label.endswith('limit 0'): continue
            r[label] = Battery(fw.dsp, ident, (0x359, 0x35C) if ident == 1 else (), **changes).permissions()
        if ident == 4: r['voltage too high at 94 %'] = Battery(fw.dsp, ident, soc=94, volts=56.5, reported=53.0).permissions()
        if ident != 1:
            if r['100 %'] == 'discharge': r['after 100 %, charges again at'] = charges_again(fw, ident, soc=100)
            if r['charge limit 0'] == 'discharge':
                r['after a charge limit of 0 at 99 %, charges again at'] = charges_again(fw, ident, soc=99, charge=0)
    return result


def charges_again(fw, ident, **blocked):
    """The highest charge at which charging is allowed again, once the reason for the stop is gone."""
    battery = Battery(fw.dsp, ident, **blocked)
    battery.permissions()
    battery.data[0x351] = (560, 1000, 1000, 480)
    for soc in range(99, 90, -1):
        battery.data[0x355] = (soc, 99, 0, 0)
        if battery.permissions().startswith('charge'): return soc


@claim(PAGE, 'What CAN_BMSID changes: volts for the value 5300 in message 0x356', both={
    '0': 53, '1': 530, '2': 530, '3': 53, '4': 53, '5': 53, '6': 53,
})
def bms_voltage(fw):
    result = {}
    for ident in range(7):
        battery = Battery(fw.dsp, ident)
        battery.data[0x356] = (5300, 100, 250, 0)
        battery.permissions()
        result[str(ident)] = battery.dsp[BMS + 'st_BMS_Analog.u16BatVoltage'] / 10
    return result
