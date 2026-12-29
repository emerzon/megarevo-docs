"""What triggers the alarms. The numbers are positions in the alarm list."""

from ..dsp import ANALOG, FAULT, LEAD_ACID, LITHIUM, OFF_GRID, ON_GRID, SWITCH
from . import claim
from .limits import seconds, supervise

BATTERY, GRID, INVERTER, LEAKAGE = ('alarms.md#' + s for s in ('battery', 'grid', 'inverter-and-loads', 'solar-and-leakage'))


@claim(BATTERY, 'DischgOverCur, 8 kW: seconds at a discharge current', both={'330 A': None, '345 A': 10})
def discharge_over_current(fw):
    result = {}
    for amps in (330, 345):
        d = fw.dsp.boot()
        d.events('b_20ms', 'b_3ms', 'b_50ms')
        d.call('App_BatParaConfig')
        d.set({'f32_BatCurr': -amps, 'st_BatCtrlFlag.bBuckBoostMode': 2, 'u16_RawBatType': LITHIUM})
        result['%d A' % amps] = seconds(d.count('App_BatOverCurr', lambda: d['st_BatSynStatus.bBatDisChgOvCurr'], 700))
    return result


@claim(BATTERY, 'Chg over cur at a limit of 100 A: seconds at a charge current', both={'140 A': None, '155 A': 4})
def charge_over_current(fw):
    result = {}
    for amps in (140, 155):
        d = fw.dsp.boot()
        d.events('b_20ms', 'b_3ms')
        d.set({'f32_BatCurr': amps, 'st_BuckBoostAlg.f32_BatChgCurrMaxFromMon': 100, 'st_BatCtrlFlag.bBuckBoostMode': 1, 'f32_DcbusVolt': 400})
        for i in range(4): d['f32_PvVolt[%d]' % i] = 430
        result['%d A' % amps] = seconds(d.count('App_BatOverCurr', lambda: d['st_BatSynStatus.bBatChgOvCurr'], 1600), 0.003)
    return result


@claim(BATTERY, 'BatDisconnect: battery voltage', both={'appears at': 35, 'clears at': 40})
def battery_disconnected(fw):
    d = fw.dsp.boot()
    for _ in range(3): d.call('App_BatParaConfig')
    block = 'st_BatDisconnectStatus'
    supervise(d, block, 52, False)
    low = next(v for v in range(52, 25, -1) if supervise(d, block, v, False))
    return {'appears at': low, 'clears at': next(v for v in range(low, 60) if not supervise(d, block, v, False))}


@claim(BATTERY, 'Bat over vol with lead-acid and Bat Max V 58.0', both={'appears at': 58, 'clears at': 55})
def battery_over_voltage(fw):
    d = fw.dsp.boot()
    d.set({'u16_RawBatType': LEAD_ACID, ANALOG + 'u16_BatVMax': 580})
    d.events('b_20ms', 'b_50ms', 'b_1s')
    for routine in ('App_BatParaConfig', 'App_BatPrd', 'App_BatParaConfig'): d.call(routine)
    block = 'st_BatVoltOverStatus'
    high = next(v / 2 for v in range(100, 130) if supervise(d, block, v / 2, True))
    return {'appears at': high, 'clears at': next(v / 2 for v in range(round(high * 2), 90, -1) if not supervise(d, block, v / 2, True))}


def grid_and_inverter(d, apart, check_off=0):
    d.events('b_20ms')
    d.set({'enum_InvMode': ON_GRID, 'st_InverterFlag.bInvOngridDelayOK': 1, SWITCH + 'bBit12': check_off})
    for leg in 'AB': d['st_GridVoltRmsMeter.st_Phase%s.f32_ResultFilter' % leg] = d['st_InverterVoltRmsMeter.st_Phase%s.f32_Result' % leg] = 120
    d['st_InverterVoltRmsMeter.st_PhaseA.f32_Result'] = 120 - apart
    return d


@claim(GRID, 'Relay OC (BatCellUnball): seconds with grid and inverter apart', both={'19 V': None, '21 V': 1, '21 V, function word 2 bit 12 on': None})
def relay_alarm(fw):
    result = {}
    for label, apart, off in (('19 V', 19, 0), ('21 V', 21, 0), ('21 V, function word 2 bit 12 on', 21, 1)):
        d = grid_and_inverter(fw.dsp.boot(), apart, off)
        result[label] = seconds(d.count('App_InverterFlag', lambda: d.alarm(25), 200))
    return result


@claim(INVERTER, 'Inv over cur: peak current that triggers it', both={
    '8 kW, 99 A': False, '8 kW, 101 A': True, '10 kW, 114 A': False, '10 kW, 116 A': True, 'stays on after trip number': 5,
})
def inverter_over_current(fw):
    flag, result = 'i16InvOvCurrFlag_Int_0', {}
    for kw, amps in ((8, 99), (8, 101), (10, 114), (10, 116)):
        d = fw.dsp.boot(kw)
        d.set({'st_InverterIL.f32_A': amps, 'enum_InvMode': ON_GRID})
        result['%d kW, %d A' % (kw, amps)] = d.count('App_InverterOvCurrentFault', lambda: d[flag], 20) is not None
    d = fw.dsp.boot()
    d.events('b_20ms')
    d.set({'u16_FaultResetTimeAt20ms': 50, 'enum_InvMode': ON_GRID})
    for trip in range(1, 9):
        d[flag] = 1
        d.call('App_InverterOvCurrFault')
        d[flag] = 0
        for _ in range(60): d.call('App_InverterOvCurrFault')
        if d.alarm(15): result['stays on after trip number'] = trip; break
    return result


@claim(INVERTER, 'Inv short: seconds at a low voltage and a high current of one leg', both={
    '33 V, 21 A': None, '33 V, 23 A': 0.2, '71 V, 23 A': None,
}, april={'35 V, 23 A': 0.2, '69 V, 23 A': 0.2}, december={'35 V, 23 A': None, '69 V, 23 A': None})
def inverter_short(fw):
    result = {}
    for volts, amps in ((33, 23), (33, 21), (35, 23), (69, 23), (71, 23)):
        d = fw.dsp.boot()
        d.events('b_20ms')
        d.set({'enum_InvMode': OFF_GRID, 'st_InverterVoltRmsMeter.st_PhaseA.f32_Result': 120,
               'st_InverterVoltRmsMeter.st_PhaseB.f32_Result': volts, 'st_InverterILRmsMeter.st_PhaseB.f32_Result': amps})
        result['%d V, %d A' % (volts, amps)] = seconds(d.count('App_InverterShortFault', lambda: d.alarm(35), 40))
    return result


@claim(INVERTER, 'Load Ct fault: a current at rest', both={'4 A': False, '6 A': True})
def sensor_at_rest(fw):
    result = {}
    for amps in (4, 6):
        d = fw.dsp.boot()
        d.events('b_7ms')
        d['st_InverterILRmsMeter.st_PhaseA.f32_Result'] = amps
        result['%d A' % amps] = d.count('App_CurrentSensorCheck', lambda: d.alarm(42), 170) is not None
    return result


@claim(INVERTER, 'Off-grid output outside these limits (volts per leg, hertz)', both={
    'voltage': [59, 140], 'frequency': [39.5, 70],
})
def output_limits(fw):
    def sweep(block, values):
        """The first value that the supervision rejects. It reads the value through a pointer."""
        d = fw.dsp.boot()
        for _ in range(3): d.call('App_InverterParaConfig')
        where = d.address(block + '.p_Adv')
        for v in values:
            for _ in range(700):
                d.machine.write32(d.machine.read32(where) & 0x3FFFFF, _bits(v))
                d.machine.set_reg('XAR4', where)
                d.call('App_AdvUdStatus')
            if d[block + '.st_Flag.bStatusConf']: return v
    voltage, frequency = 'st_InverterVoltStaus.st_PhaseA', 'st_InverterFreqStatus'
    return {'voltage': [sweep(voltage, range(64, 50, -1)), sweep(voltage, range(134, 150))],
            'frequency': [sweep(frequency, [42 - i / 2 for i in range(10)]), sweep(frequency, [68 + i / 2 for i in range(10)])]}


def _bits(v):
    from ..c28x.machine import float_bits
    return float_bits(v)


@claim(LEAKAGE, 'Gfci over: grid cycles until a jump of the leakage current counts', both={
    '35 mA': None, '45 mA': 10, '75 mA': 4, '160 mA': 1,
})
def leakage(fw):
    result = {}
    for jump in (35, 45, 75, 160):
        d = fw.dsp.boot()
        d.events('b_PhaseACross0')
        d.set({SWITCH + 'bLeakCurrProtectEn': 1, 'enum_InvMode': ON_GRID, 'st_InverterFlag.bInvOngridDelayOK': 1,
               'f32_GfciRmsFilter': 5, 'st_InverterILeakRmsMeter.f32_Result': 5 + jump})
        result['%d mA' % jump] = d.count('App_GfciFault', lambda: d.alarm(10), 60)
    return result


@claim('firmware-behavior.md#arc-faults-and-failed-fans', 'Arc fault and failed fan, as reported by the ARM: does an alarm appear?', both={
    'arc fault': 'no alarm', 'failed fan': 'no alarm',
}, may={'arc fault': 'no alarm', 'failed fan': 'no alarm'})
def arc_and_fan(fw):
    """Runs the DSP's periodic routine for system faults for a minute with the fault reported."""
    result = {}
    for label, flag in (('arc fault', 'bAcfiFault'), ('failed fan', 'bFanFault')):
        d = fw.dsp.boot()
        d.set({'st_McuToDspMsg.un_Fault.bits.' + flag: 1, SWITCH + 'bPvType': 1})
        before = d['u32_WarningCode'], d[FAULT]
        for _ in range(3000):
            d.events('b_20ms', 'b_1s')
            d.call('App_ACFI_Fault')
            d.call('App_SystemPrd')
        result[label] = 'no alarm' if (d['u32_WarningCode'], d[FAULT]) == before else 'alarm'
    return result
