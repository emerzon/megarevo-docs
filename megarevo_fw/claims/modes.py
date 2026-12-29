"""Operating modes and time slots."""

from ..dsp import ANALOG, BMS, LITHIUM, SWITCH
from ..plant import LIMITED_CONSUMPTION, SELL_FIRST, ZERO_EXPORT, Home, lost_on_a_sunny_day
from . import claim

PAGE = 'firmware-behavior.md#modes-and-time-slots'
RECIPE = 'firmware-behavior.md#storing-only-the-solar-power-that-would-be-lost'
SUN, NIGHT = 11000, 0


@claim(PAGE, 'Sell First: what gets the solar power first', both={
    'sun, slot sells, charge at the target': {'to grid': 4800, 'into battery': 5200, 'lost': 0},
    'night, slot sells, charge above the target': {'to grid': 2500, 'into battery': -4000, 'lost': 0},
}, december={
    'sun, slot does not sell': {'to grid': 4800, 'into battery': 5200, 'lost': 0},
    'night, slot does not sell': {'to grid': 0, 'into battery': -1500, 'lost': 0},
}, april={                                                           # no such switch: every slot sells
    'sun, slot does not sell': {'to grid': 7000, 'into battery': 0, 'lost': 3000},
    'night, slot does not sell': {'to grid': 2500, 'into battery': -4000, 'lost': 0},
})
def sell_first(fw):
    return {
        'sun, slot sells, charge at the target': Home(fw.dsp, soc=25, target=25, sell=True).settle(SUN, 1000),
        'night, slot sells, charge above the target': Home(fw.dsp, sell=True).settle(NIGHT, 1500),
        'sun, slot does not sell': Home(fw.dsp).settle(SUN, 1000),
        'night, slot does not sell': Home(fw.dsp).settle(NIGHT, 1500),
    }


@claim(PAGE, 'Outside every slot, the battery charges but does not discharge', both={
    'sun': {'to grid': 4800, 'into battery': 5200, 'lost': 0},
    'night': {'to grid': -1500, 'into battery': 0, 'lost': 0},
})
def outside_the_slots(fw):
    return {'sun': Home(fw.dsp, soc=80, in_slot=False).settle(SUN, 1000),
            'night': Home(fw.dsp, soc=80, in_slot=False).settle(NIGHT, 1500)}


@claim(PAGE, 'A lithium battery without a BMS connection does not discharge on grid', both={
    'night, without BMS': {'to grid': -1500, 'into battery': 0, 'lost': 0},
})
def no_bms_no_discharge(fw):
    return {'night, without BMS': Home(fw.dsp, bms=False).settle(NIGHT, 1500)}


@claim('firmware-behavior.md#settings-that-surprise', 'Slot Power limits only discharging', both={
    'grid charging at 0, 1000 and 8000 W': [100, 100, 100],
    'solar charging does not depend on it': True,
    'discharging at 0, 1000 and 2000 W': [0.5, 19.2, 38.5],
})
def slot_power(fw):
    def limit(which, power, sun, load, **settings):
        home = Home(fw.dsp, power=power, **settings)
        for _ in range(400): home.step(sun, load)
        return home.limits()[which]
    at_night = dict(mode=LIMITED_CONSUMPTION, soc=30, target=100, grid_charge=True)
    solar = [limit(0, w, 6000, 1000, target=100) for w in (0, 1000, 8000)]
    return {
        'grid charging at 0, 1000 and 8000 W': [limit(0, w, 0, 1000, **at_night) for w in (0, 1000, 8000)],
        'solar charging does not depend on it': max(solar) - min(solar) < 0.1 and min(solar) > 50,
        'discharging at 0, 1000 and 2000 W': [limit(1, w, 0, 6000, soc=80) for w in (0, 1000, 2000)],
    }


@claim(PAGE, 'The margin around the target only counts in slots with Grid Charge', both={
    'no grid charge, charge rising': 'rest, discharge from 51 %',
    'no grid charge, charge falling': 'discharge, rest from 50 %',
    'grid charge, charge rising': 'grid charge, rest from 50 %, discharge from 56 %',
    'grid charge, charge falling': 'discharge, rest from 50 %, grid charge from 44 %',
})
def margin(fw):
    result = {}
    for grid_charge in (False, True):
        for label, path in (('rising', range(40, 61)), ('falling', range(60, 39, -1))):
            d = fw.dsp.boot()
            d.set({'u16_RawDeyeLikeModeSet': SELL_FIRST, SWITCH + 'bGlobalGridChgEn': 1, 'u16_RawBatType': LITHIUM,
                   ANALOG + 'u16_TOU_SlotSOCLimit': 50, ANALOG + 'u16_AdvancedModeOnGridBatDODHyst': 5,
                   ANALOG + 'u16_TOU_CtlWord': 7 if grid_charge else 3,
                   'st_BMSComm_information.st_Flag.bCommStatus': 1}, optional={'u16_RawTOUSet': 1})
            seen = []
            for soc in path:
                d[BMS + 'st_BMS_Analog.u16BatSOC'] = soc
                for _ in range(3): d.call('App_GenStdDeal'); d.call('App_DeyeLikeModeDeal')
                state = ('grid charge' if d['u16_TOU_GridChgEnableFlag'] and not d['u16_TOU_GridChgStandbyFlag']
                         else 'discharge' if d['u16_TOU_DisChgEnableFlag'] else 'rest')
                if not seen: seen.append(state)
                elif not seen[-1].startswith(state): seen.append('%s from %d %%' % (state, soc))
            result['%s, charge %s' % ('grid charge' if grid_charge else 'no grid charge', label)] = ', '.join(seen)
    return result


@claim(PAGE, 'Which modes may export', both={
    'basic modes': 'follows Sell Enable', 'Sell First': 'always',
    'Limited Consumption': 'follows Sell Enable', 'Zero Export': 'never',
})
def export_permission(fw):
    result = {}
    for mode, name in ((0, 'basic modes'), (SELL_FIRST, 'Sell First'), (LIMITED_CONSUMPTION, 'Limited Consumption'),
                       (ZERO_EXPORT, 'Zero Export')):
        allowed = []
        for sell_enable in (True, False):
            d = fw.dsp.boot()
            d.set({'u16_RawDeyeLikeModeSet': mode, SWITCH + 'bOrignalAntiReverseEn': not sell_enable})
            d.call('App_GenStdDeal'); d.call('App_DeyeLikeModeDeal')
            allowed.append(not d[SWITCH + 'bAntiReverseEn'])
        result[name] = {(True, True): 'always', (False, False): 'never'}.get(tuple(allowed), 'follows Sell Enable')
    return result


@claim(RECIPE, 'The battery gets the excess only if export limit and home load stay below the rating', december={
    'export limit 6500 W, home 1000 W': {'to grid': 6500, 'into battery': 3500, 'lost': 0},
    'export limit 7000 W, home 1000 W': {'to grid': 7000, 'into battery': 0, 'lost': 3000},
    'export limit 8000 W, home 1000 W': {'to grid': 7000, 'into battery': 0, 'lost': 3000},
})
def export_limit_and_battery(fw):
    return {'export limit %d W, home 1000 W' % w: Home(fw.dsp, sell=True, power=0, target=20, export_limit=w).settle(SUN, 1000)
            for w in (6500, 7000, 8000)}


RECIPE_SLOTS = ((0, 6, 25, 3000, False), (6, 17, 20, 0, True), (17, 24, 25, 4000, False))


def sunny_day(battery_kwh, slots, export_limit, lost):
    """Four separate checks, because each of them takes several seconds."""
    def check(fw): return {'lost': lost_on_a_sunny_day(fw.dsp, slots, export_limit, battery_kwh)}
    check.__name__ = 'sunny_day_%d_kwh_%s' % (battery_kwh, 'setup' if slots else 'no_slots')
    claim(RECIPE, 'Solar energy lost on a sunny day with a %d kWh battery, %s (kWh)' % (
        battery_kwh, 'with the setup' if slots else 'without time slots'), december={'lost': lost})(check)


sunny_day(20, (), 8000, 17.7)
sunny_day(20, RECIPE_SLOTS, 7000, 6.9)
sunny_day(40, (), 8000, 17.7)
sunny_day(40, RECIPE_SLOTS, 7000, 0.6)


@claim(RECIPE, 'The settings of the setup reach the DSP', arm=True, december={
    '03:00': {'in a slot': 1, 'sells': 0, 'power': 3000, 'target': 25},
    '12:00': {'in a slot': 1, 'sells': 1, 'power': 0, 'target': 20},
    '20:00': {'in a slot': 1, 'sells': 0, 'power': 4000, 'target': 25},
    'export limit': 7000,
})
def setup_reaches_the_dsp(fw):
    slots = ((0, 600), (600, 1700), (1700, 2359), (0, 0), (0, 0), (0, 0))
    result = {}
    for hour in (3, 12, 20):
        fw.arm.factory_state()
        for i, ((start, stop), power, soc) in enumerate(zip(slots, (3000, 0, 4000, 0, 0, 0), (25, 20, 25, 0, 0, 0)), 1):
            for name, v in (('StartTime', start), ('StopTime', stop), ('Power', power), ('Soc', soc)):
                fw.arm['Slot%d%s' % (i, name)] = v
        fw.arm['SlotGenChgEn'] = 0b10                                # bit per slot. In December: sell
        fw.arm['GridAdvFunc2.u16_ALL'], fw.arm['DeyeLikeWork'], fw.arm['Grid_export_limit'] = 0x10, SELL_FIRST, 7000
        fw.arm.set_clock(hour)
        d = fw.dsp.boot().receive(fw.arm.slot_messages())
        word = d[ANALOG + 'u16_TOU_CtlWord']
        result['%02d:00' % hour] = {'in a slot': word >> 1 & 1, 'sells': word >> 3 & 1,
                                    'power': d[ANALOG + 'u16_TOU_SlotBatPowerLimit'], 'target': d[ANALOG + 'u16_TOU_SlotSOCLimit']}
    result['export limit'] = d['u16_RawMaxExportGridPower']
    return result


@claim('firmware-changelog.md#not-changed', 'A slot that crosses midnight switches off the whole schedule', arm=True, both={
    'normal slots at 09:00': 'schedule on', 'slot 6 from 20:00 to 01:00, at 09:00': 'schedule off',
    'slot 6 from 20:00 to 01:00, at 21:00': 'schedule off',
})
def slot_across_midnight(fw):
    def schedule(last_stop, hour):
        fw.arm.factory_state()
        fw.arm['GridAdvFunc2.u16_ALL'], fw.arm['DeyeLikeWork'], fw.arm['Slot6StartTime'], fw.arm['Slot6StopTime'] = 0x10, 1, 2000, last_stop
        fw.arm['Slot5StopTime'] = 2000
        fw.arm.set_clock(hour)
        return 'schedule on' if fw.dsp.boot().receive(fw.arm.slot_messages())[ANALOG + 'u16_TOU_CtlWord'] & 1 else 'schedule off'
    return {'normal slots at 09:00': schedule(2359, 9), 'slot 6 from 20:00 to 01:00, at 09:00': schedule(100, 9),
            'slot 6 from 20:00 to 01:00, at 21:00': schedule(100, 21)}
