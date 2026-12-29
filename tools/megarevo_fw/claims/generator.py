"""What a generator has to deliver."""

from ..dsp import ANALOG, GRID_CHARGE, ON_GRID
from . import claim

PAGE = 'firmware-behavior.md#generator'
LEGS = ('A', 'B')
CHECKS = ('st_GridVoltStatus.st_PhaseA', 'st_GridVoltStatus.st_PhaseB', 'st_GridFreqStatus')


@claim(PAGE, 'Voltage at the generator port that counts as normal (L1-L2)', april={'from': 172, 'to': 320},
       december={'from': 144, 'to': 320})
def generator_port_voltage(fw):
    """Rising from 120 V in steps of 2 V. The lower limit includes a hysteresis of 4 V."""
    d = fw.dsp.boot()
    d.events('b_PhaseACross0')
    seen = {}
    for volts in range(120, 350, 2):
        for leg in LEGS: d['st_GenVoltRmsMeter.st_Phase%s.f32_Result' % leg] = volts / 2
        for _ in range(70): d.call('App_GEN_VoltFreqChk')
        seen.setdefault(d['st_GenVoltStatus.st_PhaseA.st_Flag.bStatus'], volts)
    return {'from': seen.get(0), 'to': seen.get(2)}


@claim(PAGE, 'Warm-up time in seconds', both={'seconds': 61})
def generator_warm_up(fw):
    d = fw.dsp.boot()
    for event in ('b_PhaseACross0', 'b_PhaseBCross0', 'b_PhaseCCross0'):
        d.events(event)
        for leg in LEGS: d['st_GenVoltRmsMeter.st_Phase%s.f32_Result' % leg] = 120
        for _ in range(400): d.call('App_GEN_VoltFreqChk')
    d['st_GenFlag.bGenVoltOn'] = 0
    d['u16_GenWarmUpCnt'] = 0
    d.events('b_1s')
    return {'seconds': d.count('App_GEN_VoltFreqChk', lambda: d['st_GenFlag.bGenVoltOn'], 900)}


def connect(d, hertz=60.0, volts=240.0, running=True, accepted=True, standard=8, cycles=120):
    """Run the grid check on a generator, or on the grid. Returns the cycles until its verdict changes."""
    d.set({'u16_RawGridTiedStd': standard, 'st_GenFlag.bGenCtrlMode': 2 if running else 0, 'st_GenFlag.bGeneratorEnable': 1,
           'un_McuToDspCfgRecvFlag.bits.bPowerOnCfgFinished': 1, 'enum_InvMode': ON_GRID,
           'enum_MachineMode': GRID_CHARGE, 'f32_GridFreqMeter': hertz, 'st_InvCtrlFlag.bGridFreqSystem': 1})
    for leg in 'ABC':
        for meter in ('st_GridVoltRmsMeter', 'st_GridVoltRmsMeterOrignal'):
            for value in ('f32_Result', 'f32_ResultFilter'): d['%s.st_Phase%s.%s' % (meter, leg, value)] = volts / 2
    for check in CHECKS:
        for flag in ('bStatus', 'bStatusConf'): d['%s.st_Flag.%s' % (check, flag)] = 0 if accepted else 1
        d[check + '.u16_UpCnt'] = d[check + '.u16_DownCnt'] = 0
    d.call('App_GenStdDeal'); d.call('App_GridParaConfig')
    for n in range(1, cycles + 1):
        for leg in LEGS:
            d.events('b_20ms', 'grid b_Phase%sCross0' % leg)
            d.call('App_GridTiedStdVoltFreqChk')
        d.call('App_GridSyncStaus')
        if d['st_GridFlag.bGridLoss'] == accepted: return n
    return None


def verdict(d, **conditions):
    """Is it accepted when it appears, and kept when it was accepted before?"""
    if connect(d, accepted=True, **conditions) is not None: return 'refused'
    return 'accepted' if connect(d, accepted=False, **conditions) is not None else 'refused'


@claim(PAGE, 'With factory settings, a 60 Hz generator is refused', arm=True, both={
    'factory settings': {'59.4 Hz': 'accepted', '60.0 Hz': 'refused', '61.5 Hz': 'refused'},
    'Fac Max raised to 63 Hz': {'59.4 Hz': 'accepted', '60.0 Hz': 'accepted', '61.5 Hz': 'accepted'},
    'after a factory reset': {'59.4 Hz': 'accepted', '60.0 Hz': 'refused', '61.5 Hz': 'refused'},
})
def generator_with_factory_settings(fw):
    def try_it():
        result = {}
        for hertz in (59.4, 60.0, 61.5):
            result['%.1f Hz' % hertz] = verdict(fw.dsp.boot().receive(fw.arm.messages()), hertz=hertz)
        return result
    fw.arm.factory_state()
    result = {'factory settings': try_it()}
    fw.arm.app_write(FacMax=6300)
    result['Fac Max raised to 63 Hz'] = try_it()
    fw.arm.factory_reset()
    result['after a factory reset'] = try_it()
    return result


def limits(d, **changes):
    names = dict(vac_min='VGridMin', vac_max='VGridMax', fac_min='FGridMin', fac_max='FGridMax',
                 gen_v_low='VGenMin', gen_v_high='VGenMax', gen_f_low='FGenMin', gen_f_high='FGenMax')
    values = dict(vac_min=1500, vac_max=2800, fac_min=5500, fac_max=6500, gen_v_low=1500, gen_v_high=2800,
                  gen_f_low=5500, gen_f_high=6500)
    for n, v in {**values, **changes}.items(): d[ANALOG + names[n]] = v
    return d


@claim(PAGE, 'Which limits a running generator is checked against', both={
    '61.5 Hz, Fac Max 60': 'refused', '56 Hz, Fac Min 57': 'refused', '262 V, Vac Max 250': 'refused',
    '170 V, Vac Min 180': 'refused', '61.5 Hz, GEN Frequency High 60': 'accepted',
    '220 V, GEN Voltage Low 230': 'accepted', 'all in range': 'accepted',
}, may={
    '61.5 Hz, Fac Max 60': 'accepted', '56 Hz, Fac Min 57': 'accepted', '262 V, Vac Max 250': 'accepted',
    '170 V, Vac Min 180': 'accepted', '61.5 Hz, GEN Frequency High 60': 'refused',
    '220 V, GEN Voltage Low 230': 'refused', 'all in range': 'accepted',
})
def generator_limits(fw):
    def run(hertz=60.0, volts=240.0, **changes): return verdict(limits(fw.dsp.boot(), **changes), hertz=hertz, volts=volts)
    return {
        'all in range': run(),
        '61.5 Hz, Fac Max 60': run(61.5, fac_max=6000), '56 Hz, Fac Min 57': run(56.0, fac_min=5700),
        '262 V, Vac Max 250': run(volts=262, vac_max=2500), '170 V, Vac Min 180': run(volts=170, vac_min=1800),
        '61.5 Hz, GEN Frequency High 60': run(61.5, gen_f_high=6000),
        '220 V, GEN Voltage Low 230': run(volts=220, gen_v_low=2300),
    }


@claim(PAGE, 'Cycles until it leaves a generator that is out of range', april={'cycles': 7}, december={'cycles': 50},
       may={'cycles': None})
def generator_leave_time(fw):
    return {'cycles': connect(limits(fw.dsp.boot(), fac_max=6000), hertz=61.5)}


@claim('firmware-changelog.md#changed', 'Cycles until it leaves a grid that is out of range, with a custom standard',
       april={'cycles': 7}, december={'cycles': 50})
def grid_leave_time(fw):
    return {'cycles': connect(limits(fw.dsp.boot(), fac_max=6000), hertz=61.5, running=False, standard=11)}


@claim(PAGE, 'To be accepted again, it has to come 0.5 Hz and 10 V inside the limits', both={
    'Vac Min 150 V': {'158 V': 'refused', '162 V': 'accepted'}, 'Fac Min 55 Hz': {'55.4 Hz': 'refused', '55.6 Hz': 'accepted'},
})
def generator_return(fw):
    def run(**conditions):
        return 'accepted' if connect(limits(fw.dsp.boot()), accepted=False, **conditions) else 'refused'
    return {'Vac Min 150 V': {'158 V': run(volts=158), '162 V': run(volts=162)},
            'Fac Min 55 Hz': {'55.4 Hz': run(hertz=55.4), '55.6 Hz': run(hertz=55.6)}}


@claim(PAGE, 'GEN Connect to Grid Input replaces the limits of the grid standard', both={
    'off': 'US limits', 'on': 'Vac/Fac Min/Max', 'on, with GEN Enable': 'Vac/Fac Min/Max', 'only GEN Enable': 'US limits',
}, may={'off': 'US limits', 'on': 'US limits', 'on, with GEN Enable': 'Vac/Fac Min/Max', 'only GEN Enable': 'US limits'})
def generator_on_the_grid_port(fw):
    def run(word):
        d = fw.dsp.boot()
        d.events('b_20ms')
        d.set({'u16_RawGridTiedStd': 8, ANALOG + 'u16_GenCtrlWord': word})
        for _ in range(3): d.call('App_GEN_Ctrl')
        d.call('App_GenStdDeal')
        return {8: 'US limits', 11: 'Vac/Fac Min/Max'}.get(d['u16_GridTiedStd'], d['u16_GridTiedStd'])
    return {'off': run(0), 'on': run(0x20), 'on, with GEN Enable': run(0x21), 'only GEN Enable': run(1)}


@claim(PAGE, 'The December build also gives up a generator that is very slow', december={
    '60 Hz system, 51.5 Hz': 'given up', '60 Hz system, 52.5 Hz': 'kept', '50 Hz system, 42.5 Hz': 'given up',
    '50 Hz system, 43.5 Hz': 'kept',
})
def generator_too_slow(fw):
    result = {}
    for system, hertz in ((60, 51.5), (60, 52.5), (50, 42.5), (50, 43.5)):
        d = fw.dsp.boot()
        d.events('b_20ms', 'b_1ms')
        d.set({'st_GenFlag.bGenCtrlMode': 2, 'st_InvCtrlFlag.bGridFreqSystem': system == 60, 'f32_GridFreqMeter': hertz})
        for leg in LEGS: d['st_GridVoltRmsMeterOrignal.st_Phase%s.f32_ResultFilter' % leg] = 120
        for _ in range(80): d.call('App_GEN_VoltFreqChk')
        result['%d Hz system, %g Hz' % (system, hertz)] = 'given up' if d['u16_GenFreqAbnormalFlag'] else 'kept'
    return result
