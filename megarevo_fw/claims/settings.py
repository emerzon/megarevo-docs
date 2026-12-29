"""Settings that do nothing, and settings that do something unexpected."""

from ..dsp import ANALOG, BMS, LITHIUM, ON_GRID, RS485, SWITCH
from ..plant import LIMITED_CONSUMPTION, Home
from . import claim

NOTHING = 'firmware-behavior.md#settings-that-do-nothing'
SURPRISE = 'firmware-behavior.md#settings-that-surprise'
YES, NO = 'reaches the DSP', 'never reaches the DSP'

# Settings with several valid values each
VALUES = {
    'LVRT and HVRT enable': ('ACTIVE_CFG.u16_ALL', (0x470, 0x4F0, 0x570, 0x5F0)),
    'Forced OffGrid switch': ('ACTIVE_CFG.u16_ALL', (0x470, 0x4470)),
    'Test Cmd2-Bit8': ('GridAdvFunc2.u16_ALL', (0, 0x100)),
    'DSP debug 485': ('GridAdvFunc2.u16_ALL', (0, 0x800)),
    'Cei Eps Mutex': ('GridFuncWord3.GridFuncWord3_ALL', (0, 0x10)),
    'Test Cmd3-Bit5 to Bit10': ('GridFuncWord3.GridFuncWord3_ALL', (0, 0x20, 0x40, 0x80, 0x100, 0x200, 0x400)),
    'lockinPwr': ('LockInPwr', (50, 100, 200, 500)),
    'lockoutPwr': ('LockOutPwr', (20, 50, 100, 400)),
    'GEN WarmupTime': ('GenWarmupTime', (0, 10, 30, 120, 300)),
    'GEN Stop PowerRatio': ('GenStopPowerRatio', (0, 5, 10, 20, 50, 100)),
    'GEN Voltage Low': ('GenLV', (1800, 2000, 2100, 2200)),
    'GEN Frequency High': ('GenHF', (5500, 6100, 6300, 6500)),
    'Restar Soc': ('ReStartSOC', (10, 25, 40)),
    'AC Couple Trip SOC': ('ACC_TripSOC', (50, 80, 95)),
    'AC Couple Trip Frequency': ('ACC_TripFreq', (6050, 6200, 6300, 6500)),
    'Lithium charge voltage without BMS': ('Lithium_ChgVolt', (530, 540, 560)),
    'Lithium cut-off without BMS': ('Lithium_Min', (440, 460, 480)),
    'Lithium over-voltage without BMS': ('Lithium_Max', (560, 580, 590)),
    'Lithium capacity without BMS': ('LithiumCapacity', (100, 200, 400)),
    'American Standard Classification': ('US_GridClass', (0, 1, 5, 6)),
    # for comparison, settings that do arrive
    'Vac Pwr Stop': ('VacPwrStop', (106, 108, 112, 115)),
    'Bat Charge Current': ('BatChgCurr', (25, 50, 100)),
}


@claim(NOTHING, 'Which settings the ARM or the DSP drops on the way', arm=True, both={
    **{n: NO for n in VALUES}, 'Vac Pwr Stop': YES, 'Bat Charge Current': YES,
}, april={'GEN Voltage Low': YES, 'GEN Frequency High': YES},        # arrive, but are not used
   december={'Forced OffGrid switch': YES, 'DSP debug 485': YES,     # arrive, but are not used
             'AC Couple Trip SOC': YES})
def settings_on_the_way(fw):
    """Changes a setting on the ARM, sends all messages to the DSP and looks for any change in its settings."""
    d, result = fw.dsp, {}
    place = d.program.locate('st_McuToDspMsg')
    others = [d.program.locate(n) for n in ('u16_RawTOUSet', 'u16_BatPrioritySet', 'u16_RawCTLimitPower') if d.program.has(n)]

    def state():
        d.boot().receive(fw.arm.messages())
        return [d.mem[a] for p in (place, *others) for a in range(p.address, p.address + p.words)]
    for label, (name, values) in VALUES.items():
        fw.arm.factory_state()
        if name not in fw.arm.settings: result[label] = NO; continue
        seen = []
        for v in values:
            fw.arm[name] = v
            seen.append(state())
        result[label] = YES if any(s != seen[0] for s in seen) else NO
    return result


@claim(NOTHING, 'Work Mode 3, Forced Off-grid, while grid, sun and battery are there', arm=True,
       both={'Self Consume': 'on the grid'}, april={'Forced Off-grid': 'off the grid'}, december={'Forced Off-grid': 'on the grid'})
def forced_off_grid(fw):
    def runs(mode):
        fw.arm.factory_state()
        fw.arm.app_write(WorkMode=mode)
        d = fw.dsp.boot().receive(fw.arm.messages())
        d.call('App_DeyeLikeModeDeal')
        d.set({'st_GridFlag.bGridLoss': 0, 'st_PvFlag.bAllPvLost': 0, 'st_PvFlag.bAllChkDlyFinished': 1, 'st_BatSynStatus.bLost': 0,
               'st_BatSynStatus.bVoltUnder': 0})
        d.call('App_MachineModeCmd', AL=2)
        state = d.machine.reg('AL')
        return {2: 'on the grid', 4: 'off the grid'}.get(state, 'state %d' % state)
    return {'Self Consume': runs(0), 'Forced Off-grid': runs(3)}


@claim(NOTHING, 'Grid Peak Shaving: 5 kW load during its hours, battery below the target of the time slot', both={
    'switch off': 'battery rests', 'switch on': 'battery rests',
}, may={'switch off': 'battery rests', 'switch on': 'battery helps'})
def peak_shaving(fw):
    def run(switch):
        home = Home(fw.dsp, mode=LIMITED_CONSUMPTION, soc=40, target=60)
        home.dsp.set({SWITCH + 'bPeakShavingEn': switch, ANALOG + 'i16_PeakShavingLimit': 1000})
        home.dsp[ANALOG + 'u16_TOU_CtlWord'] |= 1 << 4               # the ARM reports that its hours have begun
        for _ in range(300): _, battery, _ = home.step(0, 5000)
        return 'battery helps' if battery < -1000 else 'battery rests'
    return {'switch off': run(0), 'switch on': run(1)}


@claim(SURPRISE, 'Direction of the current transformers', both={
    'split phase, CT inversely off': 'L1 normal, L2 normal',
}, april={'split phase, CT inversely on': 'L1 normal, L2 normal', 'single phase, CT inversely on': 'L1 reversed',
          'split phase, L2 Reverse connection on': 'no such setting'},
   december={'split phase, CT inversely on': 'L1 reversed, L2 normal', 'single phase, CT inversely on': 'L1 reversed',
             'split phase, L2 Reverse connection on': 'L1 normal, L2 reversed'})
def ct_direction(fw):
    def measure(split, inversely=0, l2_reverse=0, legs=2):
        words = []
        for leg, letter in enumerate('AB'[:legs]):
            d = fw.dsp.boot()
            d.set({'u16_GlobalGridType': split, ANALOG + 'u16_GridType': split, SWITCH + 'bManualCTReverseEn': inversely,
                   'st_AdcRawData.i16_IGrid' + letter: 500, 'f32_IgridCoeffL1': 0.05, 'f32_IgridCoeffL2': 0.05},
                  optional={SWITCH + 'bGridCTL2ReversedEnable': l2_reverse})
            d.call('Dat_GridCal', AL=leg)
            words.append('L%d %s' % (leg + 1, 'normal' if d['st_GridCurr.f32_' + letter] > 0 else 'reversed'))
        return ', '.join(words)
    has_l2 = fw.dsp.program.has(SWITCH + 'bGridCTL2ReversedEnable')
    return {'split phase, CT inversely off': measure(1), 'split phase, CT inversely on': measure(1, inversely=1),
            'single phase, CT inversely on': measure(0, inversely=1, legs=1),
            'split phase, L2 Reverse connection on': measure(1, l2_reverse=1) if has_l2 else 'no such setting'}


@claim(SURPRISE, 'Test Cmd2-Bit5 changes the scale of the load current', both={'factor': 2.0})
def load_current_scale(fw):
    scale = []
    for on in (0, 1):
        d = fw.dsp.boot()
        d.events('b_PhaseACross0')
        d.set({SWITCH + 'bLionNewCoeff': on, ANALOG + 'u16_L1EpsCurrCalibK': 1000, ANALOG + 'u16_L2EpsCurrCalibK': 1000,
               ANALOG + 'u16_L1EpsVoltCalibK': 1000})
        d.call('App_EPSPrd')
        scale.append(d['st_Cali_Coeff.f32_KIepsCoeffL1'])
    return {'factor': scale[1] / scale[0]}


GRID_POWER = 'st_GridStdPowerCtrl[0].'


@claim(SURPRISE, 'Reactive power: positive settings do what the Volt-VAR curve does at low voltage', both={
    'Power Factor +0.90, then -0.90 (tangent)': [0.484, -0.484],
    'Reactive Power +30 %, then -30 % (VA per leg at 8 kW)': [1200, -1200],
    'Volt-VAR at 105, 120 and 135 V': ['positive', 'zero', 'negative'],
})
def reactive_power(fw):
    def run(kind, volts=120, **settings):
        d = fw.dsp.boot()
        d.set({'u16_GridTiedStd': 8, 'f32_RatedVac': 120, SWITCH + 'bRpd': kind, 'enum_InvMode': ON_GRID,
               **{ANALOG + 'u16_VacVarV%d' % i: v for i, v in enumerate((920, 980, 1020, 1080), 1)},
               **{ANALOG + 'u16_VacVarQ%d' % i: v for i, v in enumerate((440, 0, 0, 440), 1)},
               **{ANALOG + n: v for n, v in settings.items()}},
              optional={ANALOG + 'i16_Vref4VacVar': 1000})
        for leg in 'AB': d['st_GridVoltRmsMeter.st_Phase%s.f32_ResultFilter' % leg] = volts
        d.events('b_20ms', 'b_1s', 'b_50ms', 'grid b_PhaseACross0', 'b_PhaseACross0')
        for _ in range(3): d.call('App_GridCtrlParaConfig')
        for _ in range(20): d.call('Dat_GridVarRsp', AL=0)
        return d[GRID_POWER + 'f32_GridPowerTanthetaTgt'], d[GRID_POWER + 'f32_GridVarTgt']
    curve = [run(2, v)[1] for v in (105, 120, 135)]
    return {
        'Power Factor +0.90, then -0.90 (tangent)': [round(run(0, i16_SettingPF=v)[0], 3) for v in (90, -90)],
        'Reactive Power +30 %, then -30 % (VA per leg at 8 kW)': [round(run(1, i16_RPPercent=v)[1]) for v in (30, -30)],
        'Volt-VAR at 105, 120 and 135 V': ['zero' if abs(q) < 1 else 'positive' if q > 0 else 'negative' for q in curve],
    }


@claim(SURPRISE, 'PV Input Type: which inputs share one limit', both={
    'independent': 'each on its own', 'parallel': 'all follow input 1', 'two pairs': '2 follows 1, 4 follows 3',
})
def solar_input_type(fw):
    def limits(parallel, pairs):
        d = fw.dsp.boot()
        d.events('b_20ms')
        d.set({SWITCH + 'bPvParallel': parallel, SWITCH + 'bPvParallel2plus2': pairs, SWITCH + 'bPvType': 1,
               'enum_InvMode': ON_GRID, 'st_BatSynStatus.bLost': 1, 'f32_PvPowerRated': 3600, 'f32_PvCurrRated': 14,
               'st_DcbusVoltTgt.f32_Pv': 410})
        flags = d.address('st_PvCtrlFlag[0]')
        for i, volts in enumerate((300, 280, 260, 240)):
            d.set({'st_PvVoltAvg[%d].f32_Result' % i: volts, 'st_PvCurrAvg[%d].f32_Result' % i: 12.5,
                   'f32_PvPowerTgt[%d]' % i: 3600})
            d.mem[flags + i] = 2
        for i in range(4): d.call('Dat_PvPowerLimit', AL=i)
        return [round(d['f32_IPvmit[%d]' % i], 2) for i in range(4)]
    a, b, c = limits(1, 0), limits(1, 1), limits(0, 0)
    return {'independent': 'each on its own' if len(set(c)) == 4 else c,
            'parallel': 'all follow input 1' if len(set(a)) == 1 else a,
            'two pairs': '2 follows 1, 4 follows 3' if b[0] == b[1] != b[2] == b[3] else b}


@claim(SURPRISE, 'GEN Stop2 SOC needs an RS485 battery with version 1', both={
    'CAN battery, sun': 'runs on', 'RS485 version 1, sun': 'stops', 'RS485 version 1, no sun': 'runs on',
    'RS485 version 2, sun': 'runs on', 'CAN battery at the normal stop value': 'stops',
})
def generator_second_stop(fw):
    def run(rs485=0, version=0, sun=1, soc=60):
        d = fw.dsp.boot()
        d.events('b_20ms')
        d.set({ANALOG + 'u16_GenCtrlWord': 7, ANALOG + 'u16_GenStartVP': 20, ANALOG + 'u16_GenStopVP': 90,
               ANALOG + 'u16_GenStopVP_WhenPVOn': 50, ANALOG + 'u16_GenMaxRunTime': 240, 'st_GenFlag.bGenCtrlMode': 2,
               'st_GenFlag.bGenVoltOn': 1, 'u16_RawBatType': LITHIUM, SWITCH + 'bBmsHost': rs485,
               RS485 + 'u16_Settable_CustomProtocolCode': version, RS485 + 'u16_Soc': soc,
               BMS + 'st_BMS_Analog.u16BatSOC': soc, 'st_PvFlag.bAllPvLost': 1 - sun,
               'st_BMSComm_information.st_Flag.bCommStatus': 1 - rs485,
               RS485 + 'st_BmsCommInfo.st_Flag.b485CommStatus': rs485, 'enum_InvMode': ON_GRID,
               'st_GridFlag.bGridLoss': 0, 'u32_Gen_OnTime': 1_000_000, 'u32_Gen_OffTime': 0, 'f32_DebugCodeVar10': 0})
        for _ in range(3): d.call('App_GEN_Ctrl')
        return {0: 'runs on', 2: 'stops', 12: 'stops'}.get(int(d['f32_DebugCodeVar10']), d['f32_DebugCodeVar10'])
    return {'CAN battery, sun': run(), 'RS485 version 1, sun': run(1, 1), 'RS485 version 1, no sun': run(1, 1, sun=0),
            'RS485 version 2, sun': run(1, 2), 'CAN battery at the normal stop value': run(soc=95)}
