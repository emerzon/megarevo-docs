"""Overload, battery limits, temperature."""

from ..dsp import ANALOG, LITHIUM, OFF_GRID, ON_GRID, SWITCH
from . import claim

OVERLOAD = 'firmware-behavior.md#overload'
BATTERY = 'firmware-behavior.md#battery'
TEMPERATURE = 'firmware-behavior.md#temperature'
STEP = 0.02                                                          # these routines run every 20 ms


def seconds(calls, step=STEP):
    return None if calls is None else round(calls * step, 1)


@claim(OVERLOAD, 'Off-grid overload of one leg: seconds until it switches off', both={
    '104 %': None, '106 %': 60, '111 %': 30, '121 %': 10, '161 %': 0.8, '200 %': 0.8,
})
def overload_off_grid(fw):
    result = {}
    for percent in (104, 106, 111, 121, 161, 200):
        d = fw.dsp.boot()
        d.events('b_20ms')
        d['enum_InvMode'] = OFF_GRID
        d['st_EpsLoadMeter.st_PhaseA.u16_LoadPercent'] = percent * 10
        d['st_EpsLoadMeter.st_PhaseB.u16_LoadPercent'] = 100
        result['%d %%' % percent] = seconds(d.count('App_OverLoad', lambda: d['st_EpsFlag.bOverLoadTimeOut'], 3300))
    return result


@claim(OVERLOAD, 'Battery current off-grid, 8 kW: seconds until Over Load', both={
    '200 A': None, '240 A': 30, '260 A': 30, '310 A': 10, '390 A': 0.7,
})
def overload_from_the_battery(fw):
    result = {}
    for amps in (200, 240, 260, 310, 390):
        d = fw.dsp.boot()
        d.events('b_20ms')
        d.set({'enum_InvMode': OFF_GRID, 'u16_RawBatType': LITHIUM, ANALOG + 'u16_BatChgCurrMax': 190})
        d.call('App_BatParaConfig')
        d['st_BatCurrAvg.f32_Result'] = -amps
        n = d.count('App_BatDischgOverLoad', lambda: d['st_BatSynStatus.bBatDisChgOvLoadTimeOut'], 2000)
        result['%d A' % amps] = seconds(n)
    return result


@claim(OVERLOAD, 'Loads fed through from the grid: seconds until the Grid Over Load warning', april={
    '8 kW': {'110 %': 0, '140 %': 0, '151 %': 0, '171 %': 0}, '10 kW': {'110 %': 0, '121 %': 0, '141 %': 0},
}, december={
    '8 kW': {'110 %': None, '140 %': None, '151 %': 60, '171 %': 20}, '10 kW': {'110 %': None, '121 %': 60, '141 %': 20},
})
def overload_passed_through(fw):
    result = {}
    for kw, percents in ((8, (110, 140, 151, 171)), (10, (110, 121, 141))):
        result['%d kW' % kw] = {}
        for percent in percents:
            d = fw.dsp.boot(kw)
            for relay, closed in (('Inv', 0), ('Grid', 1)):          # only December looks at the relays
                routine = 'Drv_Get%sRlyStatus' % relay
                if d.program.has_function(routine): d.stub(routine, lambda m, v=closed: m.set_reg('AL', v))
            d.events('b_20ms')
            d['enum_InvMode'] = ON_GRID
            for leg in 'AB': d['st_EpsLoadMeter.st_Phase%s.u16_LoadPercent' % leg] = percent * 10
            n = d.count('App_OverLoad', lambda: d['st_EpsFlag.bBypOverLoad'], 3300)
            result['%d kW' % kw]['%d %%' % percent] = seconds(n)
    return result


@claim(BATTERY, 'Highest battery current by size, charging and discharging (A)', both={
    '5 kW': [110, 110], '6 kW': [170, 170], '7.6 kW': [170, 170], '8 kW': [170, 170], '10 kW': [190, 190],
}, april={'12 kW': [190, 190]}, december={'12 kW': [190, 210]})
def battery_current(fw):
    result = {}
    for kw in (5, 6, 7.6, 8, 10, 12):
        d = fw.dsp.boot(kw)
        d.call('App_BatParaConfig')
        charge = d['st_BatCapacity.f32_RatedCurr']
        own = 'st_BatCapacity.f32_RatedDisChgCurr'
        result['%g kW' % kw] = [charge, d[own] if d.has(own) else charge]
    return result


@claim(BATTERY, 'When a lithium battery counts as full', both={
    'minutes at 0.2 V below the charge voltage and 0.3 A': 20, 'stays full 2.49 V below': True, 'seconds to end it 2.51 V below': 60,
})
def battery_full(fw):
    d = fw.dsp.boot()
    d.events('b_50ms')
    d.set({'u16_RawBatType': LITHIUM, 'st_BuckBoostAlg.st_BuckAlg.f32_ChgVoltTgt': 56, 'st_BatCtrlFlag.bLLCMode': 3,
           'st_BatVoltAvg.f32_Result': 55.8, 'st_BatCurrAvg.f32_Result': 0.3})
    full = 'st_BatSynStatus.bBatFullChg'
    n = d.count('App_BatFullChargeChk', lambda: d[full], 40_000)
    result = {'minutes at 0.2 V below the charge voltage and 0.3 A': n and round(n * 0.05 / 60, 1)}
    d['st_BatVoltAvg.f32_Result'] = 53.51
    result['stays full 2.49 V below'] = d.count('App_BatFullChargeChk', lambda: not d[full], 3000) is None
    d['st_BatVoltAvg.f32_Result'] = 53.49
    result['seconds to end it 2.51 V below'] = seconds(d.count('App_BatFullChargeChk', lambda: not d[full], 3000), 0.05)
    return result


@claim(BATTERY, 'Wake Up: seconds until the first attempt, its end, and the second attempt', both={
    'grid, no sun': [60, 146, 3747], 'grid and sun': [120, 206, 3807],
})
def wake_up(fw):
    result = {}
    for label, no_sun in (('grid, no sun', 1), ('grid and sun', 0)):
        d = fw.dsp.boot()
        d.events('b_1s', 'b_20ms')
        d.set({'st_GridFlag.bGridLoss': 0, 'st_PvFlag.bAllPvLost': no_sun, 'st_BatSynStatus.bLost': 1, SWITCH + 'bBatWaken': 1,
               'st_BatVoltAvg.f32_Result': 10, 'enum_MachineMode': 5, 'st_BatCtrlFlag.bLLCMode': 3,
               'st_DcbusVoltAvg.f32_Result': 400, 'st_BatCtrlFlag.bBatWakeUpFirstTime': 1})
        times, active = [], 0
        for second in range(4000):
            d.call('App_BatWakeUp')
            if d['st_BatCtrlFlag.bBatWakeUp'] != active:
                active = 1 - active
                times.append(second)
                if len(times) == 3: break
        result[label] = times
    return result


def supervise(d, block, value, rising):
    """Feed one value into a debounced supervision, long enough to settle. Returns its verdict."""
    for _ in range(600):
        d.machine.set_reg('XAR4', d.address(block + '.p_AdvPara'))
        d.call('App_AdvStatus', R0=float(value), AL=1 if rising else 2)
    return d[block + '.st_Flag.bStatusConf']


@claim(TEMPERATURE, 'Power left at a heatsink temperature (%), and switching off (C)', both={
    'power at 75 C': 100, 'power at 76 C': 92.5, 'power at 78 C': 77.5,
    'inverter side': 'off at 80 C, on at 70 C', 'battery side': 'off at 85 C, on at 75 C',
})
def temperature(fw):
    result = {}
    for celsius in (75, 76, 78):
        d = fw.dsp.boot()
        d.set({'i16_InvThermal': celsius, 'enum_InvMode': ON_GRID, 'st_InverterRatedCap.f32_CurrRms': 40})
        for leg in 'AB': d['st_GridVoltRmsMeter.st_Phase%s.f32_ResultFilter' % leg] = 120
        for i in (0, 1): d['st_GridStdPowerCtrl[%d].f32_GridWattLimit' % i] = 4000
        d.call('App_InvPwrRefCal', AL=1)
        result['power at %d C' % celsius] = round(d['f32_GridLimitPower3'] / 40, 1)
    for label, block in (('inverter side', 'st_InvTempOverStatus'), ('battery side', 'st_BatTempOverStatus')):
        d = fw.dsp.boot()
        off = next(c for c in range(70, 100) if supervise(d, block, c, True))
        on = next(c for c in range(off, 50, -1) if not supervise(d, block, c, True))
        result[label] = 'off at %d C, on at %d C' % (off, on)
    return result


@claim(TEMPERATURE, 'Fans run at full speed from these temperatures', both={
    'battery side': 70, 'inverter side': 68, 'inside the case': 65,
})
def fans(fw):
    result = {}
    for label, sensor in (('battery side', 'i16_LbatThermal'), ('inverter side', 'i16_InvThermal'), ('inside the case', 'i16_EnvirThermal')):
        for celsius in range(55, 80):
            d = fw.dsp.boot()
            d.events('b_20ms')
            d.set({'i16_LbatThermal': 40, 'i16_HbatThermal': 40, 'i16_InvThermal': 40, 'i16_EnvirThermal': 40,
                   'enum_InvMode': ON_GRID, 'enum_MachineMode': 2, 'st_BatCtrlFlag.bBuckBoostMode': 1})
            d[sensor] = celsius
            for _ in range(20): d.call('App_FanSpeed')
            if d['st_SysFlag.bFanSpeed'] == 5: result[label] = celsius; break
    return result
