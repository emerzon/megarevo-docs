"""A very simple home around the DSP firmware: sun, loads, a battery and the inverter's power limit.

The firmware decides how much the battery may charge or discharge. The battery follows, and the
resulting power flows go back into the firmware's measurements. This is good enough to see which
way the energy goes. It is no model of voltages, efficiency or timing.
"""

import math

from .dsp import ANALOG, BATTERY_ON_GRID, BMS, LITHIUM, ON_GRID, SWITCH

# Advance Work Mode
SELL_FIRST, LIMITED_CONSUMPTION, ZERO_EXPORT = 1, 2, 3

MODE_ROUTINES = ('App_GenStdDeal', 'App_DeyeLikeModeDeal', 'App_BatLimitCal')
BATTERY_VOLTS = 52.0


class Home:

    def __init__(self, dsp, mode=SELL_FIRST, soc=50, target=25, in_slot=True, sell=False, power=4000,
                 export_limit=8000, charge_amps=100, grid_charge=False, margin=5, bms=True, ct_limit=0, kw=8):
        d = self.dsp = dsp.boot(kw)
        self.soc, self.limit, self.battery = soc, kw * 1000, 0.0
        d.set({
            'u16_RawDeyeLikeModeSet': mode, 'u16_RawCTLimitPower': ct_limit, SWITCH + 'bGlobalGridChgEn': grid_charge,
            'u16_RawMaxExportGridPower': export_limit, ANALOG + 'u16_ExportGridCurrLimit': 348,
            ANALOG + 'u16_BatChgCurrMax': charge_amps, ANALOG + 'i16_BatMaxDischgPercent': 100,
            ANALOG + 'u16_AdvancedModeOnGridBatDODHyst': margin,
            'st_BatCapacity.f32_RatedCurr': 190, 'u16_RawBatType': LITHIUM,
            'st_BMSComm_information.st_Flag.bCommStatus': bms,
            BMS + 'un_BMS_Status.bits.bChargeEnable': 1, BMS + 'un_BMS_Status.bits.bDischargeEnable': 1,
            BMS + 'st_BMS_Analog.u16BatChargeCurrLimit': 200, BMS + 'st_BMS_Analog.u16BatDischargeCurrLimit': 200,
            'st_BuckBoostAlg.st_BuckAlg.f32_ChgVoltTgt': 56, 'enum_InvMode': ON_GRID, 'enum_MachineMode': BATTERY_ON_GRID,
            'st_BatCtrlFlag.bLLCMode': 3, 'st_BatCtrlFlag.bBuckBoostMode': 1,
            'f32Deratingcoeff': 1, 'i16DeratingcoeffCnt': 500,
            'i16_HbatThermal': 40, 'i16_InvThermal': 40, 'i16_LbatThermal': 40,
            'st_DcbusVoltTgt.f32_DcAc': 400, 'st_DcbusVoltTgt.f32_Pv': 410,
            'i16MaxExportGridPower': min(export_limit, self.limit),
        }, optional={'st_BatCapacity.f32_RatedDisChgCurr': 190, 'u16_RawTOUSet': in_slot})
        d.events('b_20ms')
        self.slot(in_slot, sell, target, power, grid_charge)

    def slot(self, active, sell=False, target=25, power=4000, grid_charge=False, schedule=True):
        """The time slot that applies now, as the ARM would report it."""
        d = self.dsp
        d[ANALOG + 'u16_TOU_CtlWord'] = (schedule and (active or sell or grid_charge)) | active << 1 | grid_charge << 2 | sell << 3
        d[ANALOG + 'u16_TOU_SlotSOCLimit'], d[ANALOG + 'u16_TOU_SlotBatPowerLimit'] = target, power

    def limits(self):
        """What the firmware allows now, in amperes: (charging, discharging)."""
        d = self.dsp
        return d['st_BuckBoostAlg.f32_BatCurrLimtH'], -d['st_BuckBoostAlg.f32_BatCurrLimtL']

    def step(self, sun, load):
        """One control cycle. Returns the power to the grid, into the battery, and lost, in watts."""
        d = self.dsp
        charge, discharge = (amps * BATTERY_VOLTS for amps in self.limits())
        if d['st_BatCtrlFlag.bBatForceDischg']:                      # discharge what the inverter can still carry
            wish = -min(discharge, max(0.0, self.limit - sun))
        else:
            wish = min(charge, sun)
        self.battery += max(-400, min(400, wish - self.battery))
        output = min(sun - self.battery, self.limit)
        lost = max(0.0, sun - output - self.battery)
        grid = output - load
        for leg in ('st_PhaseA', 'st_PhaseB'):
            d['st_GridPMeter.%s.f32_ResultFilter' % leg] = d['st_GridPMeter.%s.f32_Result' % leg] = grid / 2
            d['st_InverterPMeter.%s.f32_Result' % leg] = output / 2
            d['st_EpsPMeter.%s.f32_Result' % leg] = load / 2
            d['st_InverterVoltRmsMeter.%s.f32_Result' % leg] = 120
        for i in (0, 1):
            d['st_InvAlg.st_CsiAlg[%d].f32_IdMax' % i] = self.limit / 240 * math.sqrt(2)
        d['st_BatVoltAvg.f32_Result'] = d['f32_BatVolt'] = BATTERY_VOLTS
        d['st_BatCurrAvg.f32_Result'] = self.battery / BATTERY_VOLTS
        d['st_DcbusVoltAvg.f32_Result'] = 411 if lost > 50 else 399  # the bus rises when solar power has no way out
        d[BMS + 'st_BMS_Analog.u16BatSOC'] = int(self.soc)
        for routine in MODE_ROUTINES: d.call(routine)
        return grid, self.battery, lost

    def settle(self, sun, load, steps=500):
        """Power flows after the control loops have settled, rounded to 100 W."""
        last = [self.step(sun, load) for _ in range(steps)][-200:]
        grid, battery, lost = (sum(s[i] for s in last) / len(last) for i in range(3))
        return {'to grid': _hundreds(grid), 'into battery': _hundreds(battery), 'lost': _hundreds(lost)}


def _hundreds(watts):
    return round(watts / 100) * 100


def sunshine(hour, peak):
    """Solar power on a clear summer day."""
    x = (hour - 13.25) / 7.2
    return peak * math.cos(x * math.pi / 2) ** 1.35 if abs(x) < 1 else 0.0


def consumption(hour):
    return 700 if hour < 6 else 1200 if hour < 9 else 900 if hour < 16 else 2200 if hour < 22 else 900


def lost_on_a_sunny_day(dsp, slots, export_limit, battery_kwh, peak=12000):
    """Solar energy that a day cannot use, in kWh. The first of two days only sets the battery level."""
    home = Home(dsp, soc=25, in_slot=False, export_limit=export_limit, charge_amps=110)
    full, minutes = False, 10
    for day in (1, 2):
        lost = 0.0
        for i in range(24 * 60 // minutes):
            hour = i * minutes / 60
            home.slot(False)
            for start, end, target, power, sell in slots:
                if start <= hour < end: home.slot(True, sell, target, power)
            full = home.soc >= 99.99 or (full and home.soc > 96)
            home.dsp[BMS + 'un_BMS_Status.bits.bChargeEnable'] = not full
            home.dsp['st_BatSynStatus.bBatFullChg'] = full
            sun = sunshine(hour, peak)
            for _ in range(36): grid, battery, waste = home.step(sun, consumption(hour))
            home.soc = max(0, min(100, home.soc + battery * minutes / 60 / 1000 / battery_kwh * 100))
            lost += waste * minutes / 60 / 1000
    return lost
