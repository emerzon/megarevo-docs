"""Which limits apply on the grid, and what choosing a grid standard changes."""

from ..dsp import ANALOG, ON_GRID
from . import claim

USED = 'grid-standard-defaults.md#limits-the-inverter-really-uses'
LOADED = 'grid-standard-defaults.md#codes-and-what-they-load'
STANDARDS = ('AU', 'AU-W', 'NZ', 'UK', 'PK', 'KR', 'PHI', 'CN', 'US', 'THAIL', 'SA', 'Custom', 'POL', 'EN50549', 'VDE4105', 'JPN',
             'ITA', 'SLO', 'CZE', 'SWE', 'HU', 'SK', 'AT', 'BE', 'JM')
WIDE = '150-280 V, 40-70 Hz'
EUROPE = {n: '150-280 V, 47-53 Hz, 60 s' for n in ('POL', 'EN50549', 'VDE4105', 'ITA', 'SLO', 'CZE', 'SWE', 'HU', 'SK', 'AT', 'BE', 'JM')}


def text(low_v, high_v, low_f, high_f):
    return '%g-%g V, %g-%g Hz' % tuple(round(v, 2) for v in (low_v, high_v, low_f, high_f))


@claim(USED, 'Limits that the DSP applies for each grid standard', arm=True, both={
    'AU': '180-260 V, 47-52 Hz', 'AU-W': '180-260 V, 45-52 Hz', 'NZ': '180-260 V, 45-52 Hz', 'UK': '184-264 V, 47-52 Hz',
    'PK': '184-264 V, 47.5-51.5 Hz', 'KR': '184-264 V, 55-65 Hz', 'PHI': '150-280 V, 55-65 Hz', 'CN': '150-280 V, 47-53 Hz',
    'US': 'trip settings', 'THAIL': '198-240 V, 46.9-52.1 Hz', 'SA': 'trip settings', 'Custom': 'Vac/Fac Min/Max',
    'JPN': 'Vac/Fac Min/Max', **{n: WIDE for n in EUROPE},
})
def limits_in_use(fw):
    """Changes the trip settings and the Vac/Fac limits in turn, and looks at which of them move the DSP's limits."""
    trip = dict(u16_VacHV0Trip=1100, u16_VacLV0Trip=880, u16_FacHF1Trip=6120, u16_FacLF1Trip=5850)
    window = dict(VGridMin=1900, VGridMax=2500, FGridMin=5600, FGridMax=6400)
    other_trip = dict(u16_VacHV0Trip=1150, u16_VacLV0Trip=850, u16_FacHF1Trip=6250, u16_FacLF1Trip=5750)
    other_window = dict(VGridMin=2000, VGridMax=2600, FGridMin=5700, FGridMax=6300)
    result = {}
    for code, name in enumerate(STANDARDS):
        fw.arm.factory_state()
        fw.arm['GridStd'] = code
        messages = fw.arm.messages()

        def limits(*settings):
            d = fw.dsp.boot().receive(messages)
            for values in settings:
                for n, v in values.items(): d[ANALOG + n] = v
            d.set({'enum_InvMode': ON_GRID, 'f32_GridFreqMeter': 60})
            d.call('App_GenStdDeal'); d.call('App_GridParaConfig')
            return (2 * d['st_GridVoltPara.f32_DownLimit'], 2 * d['st_GridVoltPara.f32_UpLimit'],
                    d['st_GridFreqPara.f32_DownLimit'], d['st_GridFreqPara.f32_UpLimit'])
        first = limits(trip, window)
        result[name] = ('Vac/Fac Min/Max' if limits(trip, other_window) != first else
                        'trip settings' if limits(other_trip, window) != first else text(*first))
    return result


def loaded(arm):
    return text(arm['VacMin'] / 10, arm['VacMax'] / 10, arm['FacMin'] / 100, arm['FacMax'] / 100) + ', %d s' % arm['TStart']


IN_THE_TABLE = {
    'AU': '180-260 V, 47-52 Hz, 50 s', 'AU-W': '180-260 V, 45-52.5 Hz, 50 s', 'NZ': '180-260 V, 45-52 Hz, 50 s',
    'UK': '184-264 V, 47-52 Hz, 50 s', 'PK': '184-264 V, 47.5-51.5 Hz, 50 s', 'KR': '150-280 V, 55-65 Hz, 300 s',
    'PHI': '150-280 V, 55-65 Hz, 300 s', 'CN': '150-280 V, 45-55 Hz, 60 s', 'US': '150-280 V, 55-65 Hz, 60 s',
    'THAIL': '150-280 V, 57-63 Hz, 60 s', 'SA': '150-280 V, 47-53 Hz, 60 s', 'Custom': '150-280 V, 42-58 Hz, 60 s',
    'JPN': '180-280 V, 48-65 Hz, 60 s', **EUROPE,
}


def _load_all(arm, on_screen):
    result = {}
    for code, name in enumerate(STANDARDS):
        arm.factory_state()
        arm.choose_standard(3 if code != 3 else 4)                   # choosing the current one changes nothing
        arm.choose_standard(code, on_screen)
        result[name] = loaded(arm)
    return result


@claim(LOADED, 'Limits that a grid standard loads when chosen in the app', arm=True, both=IN_THE_TABLE,
       december={'Custom': '150-280 V, 45-55 Hz, 60 s', 'JPN': '180-280 V, 55-65 Hz, 60 s'})
def loaded_by_the_app(fw):
    return _load_all(fw.arm, on_screen=False)


@claim(LOADED, 'Limits that a grid standard loads when chosen on the screen', arm=True, both={
    **IN_THE_TABLE, 'AU': '150-280 V, 47-53 Hz, 60 s', 'SA': '150-280 V, 57-63 Hz, 60 s',
})
def loaded_on_the_screen(fw):
    return _load_all(fw.arm, on_screen=True)


@claim(LOADED, 'A factory reset keeps the standard but resets the limits', arm=True, both={
    n: 'standard kept, 176-270 V, 42-60 Hz, 30 s' for n in ('US in the app', 'US on the screen', 'UK in the app', 'UK on the screen',
                                                            'SA in the app', 'SA on the screen', 'Custom in the app', 'Custom on the screen')
})
def factory_reset(fw):
    result = {}
    for name in ('US', 'UK', 'SA', 'Custom'):
        for place, on_screen in (('in the app', False), ('on the screen', True)):
            code = STANDARDS.index(name)
            fw.arm.factory_state()
            fw.arm.choose_standard(3 if code != 3 else 4)
            fw.arm.choose_standard(code)
            fw.arm.factory_reset(on_screen)
            kept = 'standard kept, ' if fw.arm['GridStd'] == code else 'standard changed, '
            result['%s %s' % (name, place)] = kept + loaded(fw.arm)
    return result


@claim(LOADED, 'Choosing the current standard again changes nothing', arm=True, both={
    'app': '176-270 V, 42-60 Hz, 30 s', 'screen': '176-270 V, 42-60 Hz, 30 s',
})
def same_standard_again(fw):
    result = {}
    for place in ('app', 'screen'):
        fw.arm.factory_state()
        fw.arm.choose_standard(fw.arm['GridStd'], on_screen=place == 'screen')
        result[place] = loaded(fw.arm)
    return result


@claim('firmware-changelog.md#changed', 'Grid Set after a factory reset', arm=True, april={
    'in the app, single-phase before': 'single-phase', 'in the app, split-phase before': 'single-phase',
    'on the screen, single-phase before': 'single-phase', 'on the screen, split-phase before': 'single-phase',
}, december={
    'in the app, single-phase before': 'single-phase', 'in the app, split-phase before': 'split-phase',
    'on the screen, single-phase before': 'split-phase', 'on the screen, split-phase before': 'split-phase',
})
def grid_set_after_reset(fw):
    names, result = ('single-phase', 'split-phase'), {}
    for place, on_screen in (('in the app', False), ('on the screen', True)):
        for value, name in enumerate(names):
            fw.arm.factory_state()
            fw.arm['GridSet'] = value
            fw.arm.factory_reset(on_screen)
            result['%s, %s before' % (place, name)] = names[fw.arm['GridSet']]
    return result
