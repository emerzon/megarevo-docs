"""Solar inputs."""

import math

from ..dsp import ANALOG, OFF_GRID, ON_GRID, SWITCH
from . import claim
from .limits import supervise

PAGE = 'firmware-behavior.md#solar'
RUNNING, STOPPED = 0x31, 0x30                                        # state of an input: tracking, or waiting


def solar_input(d, state=RUNNING, volts=400.0, amps=0.0):
    """Input 1 with these measurements."""
    d.set({SWITCH + 'bPvType': 1, 'st_PvVoltAvg[0].f32_Result': volts, 'st_PvCurrAvg[0].f32_Result': amps,
           'st_PvPower[0].f32_Result': volts * amps})
    d.mem[d.address('st_PvCtrlFlag[0]')] = state
    d.mem[d.address('st_PvLostStatus[0].st_Flag')] = 0
    return d


@claim(PAGE, 'Each input is limited to 3600 W and 14 A, on every size', both={
    '8 kW': {'413 V, 9.4 A': 3600, '300 V, 13.5 A': 3600, '200 V, 13.9 A': 2800},
    '10 kW': {'413 V, 9.4 A': 3600, '300 V, 13.5 A': 3600, '200 V, 13.9 A': 2800},
    '12 kW, without battery': {'413 V, 9.4 A': 3600, '300 V, 13.5 A': 3600, '200 V, 13.9 A': 2800},
})
def input_limit(fw):
    result = {}
    for label, kw, battery in (('8 kW', 8, 1), ('10 kW', 10, 1), ('12 kW, without battery', 12, 0)):
        result[label] = {}
        for volts, amps in ((413.0, 9.4), (300.0, 13.5), (200.0, 13.9)):
            d = solar_input(fw.dsp.boot(kw), volts=volts, amps=amps)
            d.events('b_20ms', 'b_PhaseACross0')
            for _ in range(3): d.call('App_PvPrd')
            d.set({'enum_InvMode': ON_GRID, 'enum_MachineMode': 2, 'st_BatSynStatus.bLost': 1 - battery, 'st_BatVoltAvg.f32_Result': 52,
                   'st_BatCtrlFlag.bLLCMode': 3, 'st_BatCtrlFlag.bBuckBoostMode': 1, 'st_BuckBoostAlg.f32_BatCurrLimtH': 190,
                   'u16_RawMaxExportGridPower': kw * 1000, ANALOG + 'u16_ExportGridCurrLimit': 348,
                   'st_DcbusVoltAvg.f32_Result': 400, 'st_DcbusVoltTgt.f32_Pv': 410})
            solar_input(d, volts=volts, amps=amps)
            for _ in range(200): d.call('Dat_PvPowerLimit', AL=0)
            result[label]['%g V, %g A' % (volts, amps)] = round(d['f32_IPvmit[0]'] * volts)
    return result


@claim(PAGE, 'Voltage at which an input counts as lost, and as back', both={'lost below': 80, 'back at': 120})
def input_lost(fw):
    d = fw.dsp.boot()
    supervise(d, 'st_PvLostStatus[0]', 60, False)
    back = next(v for v in range(60, 200, 2) if not supervise(d, 'st_PvLostStatus[0]', v, False))
    return {'back at': back, 'lost below': next(v for v in range(back, 20, -2) if supervise(d, 'st_PvLostStatus[0]', v, False))}


@claim(PAGE, 'A shaded string: tracking stays at the smaller of two peaks', both={
    'peaks': '1500 W at 390 V, 2300 W at 250 V', 'reached after 75 s': 'the smaller one',
})
def shading(fw):
    def power(v): return 1500 * math.exp(-((v - 390) / 28) ** 2) + 2300 * math.exp(-((v - 250) / 40) ** 2) if v < 430 else 0.0
    d = solar_input(fw.dsp.boot(), STOPPED)
    d.events('b_7ms')
    d.set({'enum_InvMode': ON_GRID, 'st_BatCtrlFlag.bBuckBoostMode': 1, 'f32_PvPowerRated': 3600, 'f32_PvCurrRated': 14,
           SWITCH + 'bAntiReverseEn': 1})
    volts = 430.0
    for n in range(int(75 / 0.007)):
        if n == 20: d.mem[d.address('st_PvCtrlFlag[0]')] = RUNNING
        watts = power(volts)
        d['st_PvPower[0].f32_Result'], d['st_PvCurrAvg[0].f32_Result'] = watts, watts / max(volts, 1)
        d.call('Alg_MPPT', R0=float(volts), R1=float(watts), AL=0)
        if n >= 20: volts += max(-1.0, min(1.0, d['st_PvMTTPAlg[0].f32_VpvRef'] - volts))
    return {'peaks': '1500 W at 390 V, 2300 W at 250 V',
            'reached after 75 s': 'the smaller one' if 360 < volts < 420 else 'the larger one' if 220 < volts < 280 else round(volts)}


@claim(PAGE, 'An input below 150 W restarts its tracking after 30 s', both={
    '100 W on grid': 30, '160 W on grid': None, '100 W off grid': 30,
})
def weak_input(fw):
    result = {}
    for label, watts, machine, inverter in (('100 W on grid', 100, 2, ON_GRID), ('160 W on grid', 160, 2, ON_GRID),
                                            ('100 W off grid', 100, 4, OFF_GRID)):
        d = solar_input(fw.dsp.boot(), volts=300.0, amps=watts / 300)
        d.events('b_7ms', 'b_20ms')
        d.set({'enum_MachineMode': machine, 'enum_InvMode': inverter, 'st_PvFlag.bAllChkDlyFinished': 1,
               'st_BatCtrlFlag.bLLCMode': 3, 'st_BatCtrlFlag.bBuckBoostMode': 1, 'st_DcbusVoltAvg.f32_Result': 400,
               'st_DcbusVoltTgt.f32_Pv': 410, 'st_BuckBoostAlg.f32_BatCurrLimtH': 50})
        flags = d.address('st_PvCtrlFlag[0]')
        n = d.count('App_PvMode', lambda: d.mem[flags] & 7 == 0, 6000, AL=0)
        result[label] = n and round(n * 0.007)
    return result


@claim(PAGE, 'Insulation test: is a new one due when solar returns?', april={
    '1 hour after the last': 'no', '3 hours after the last': 'yes', '12 hours after, without grid': 'no', '25 hours after, without grid': 'yes',
}, december={
    '1 hour after the last': 'no', '3 hours after the last': 'no', '12 hours after, without grid': 'no', '25 hours after, without grid': 'no',
    '31 days after the last': 'no', '44 days after the last': 'no', '45 days after the last': 'yes',
}, arm=True)
def insulation_test(fw):
    """With the settings that the ARM sends. In December, one of them ends up as the interval."""
    fw.arm.factory_state()
    messages = fw.arm.messages()
    interval = fw.dsp.program.has('u16_PVISOFlag')
    cases = [('1 hour after the last', 1, 0), ('3 hours after the last', 3, 0), ('12 hours after, without grid', 12, 1),
             ('25 hours after, without grid', 25, 1)]
    if interval: cases += [('%d days after the last' % n, 24 * n, 0) for n in (31, 44, 45)]
    result = {}
    for label, hours, no_grid in cases:
        d = fw.dsp.boot().receive(messages)
        d.events('b_20ms')
        d.set({SWITCH + 'bPvIsoResProtectEn': 1, 'enum_InvMode': 0, 'enum_MachineMode': 1, 'st_GridFlag.bGridLoss': no_grid,
               'st_PvFlag.bAllPvLost': 1})
        for i in range(4):
            d.mem[d.address('st_PvCtrlFlag[%d]' % i)] = STOPPED      # the test was passed
            d.machine.write32(d.address('u32_IsoCheckedDlyCnt[%d]' % i), max(1, hours * 3600 * 50 - 5))
            d.mem[d.address('st_PvLostStatus[%d].st_Flag' % i)] = 5  # night
        for _ in range(30):
            for i in range(4): d.call('Dat_PvIsoVoltCal', AL=i)
        result[label] = 'no' if d.mem[d.address('st_PvCtrlFlag[0]')] >> 5 & 1 else 'yes'
    return result


@claim(PAGE, 'Panel voltage limit while export is allowed (V)', arm=True, april={'export allowed': 460, 'export blocked': 460},
       december={'export allowed': 425, 'export blocked': 460})
def voltage_while_exporting(fw):
    """Tracking asks for 460 V. The settings are the ones that the ARM sends."""
    fw.arm.factory_state()
    messages, result = fw.arm.messages(), {}
    for label, blocked in (('export allowed', 0), ('export blocked', 1)):
        d = solar_input(fw.dsp.boot().receive(messages))
        d.events('b_7ms')
        d.set({'enum_InvMode': ON_GRID, 'st_BatCtrlFlag.bBuckBoostMode': 1, SWITCH + 'bAntiReverseEn': blocked,
               'st_PvMTTPAlg[0].f32_VpvRef': 460, 'f32_PvPowerRated': 3600, 'f32_PvCurrRated': 14})
        d.call('Alg_MPPT', R0=460.0, R1=2000.0, AL=0)
        result[label] = round(d['st_PvMTTPAlg[0].f32_VpvRef'])
    return result
