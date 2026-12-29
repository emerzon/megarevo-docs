"""The statements in megarevo-docs that were found by running the firmware, as repeatable checks.

Each check runs firmware routines and returns what it measured, as a dictionary of plain labels and
values. The values that the documentation is based on are stored next to it, for each build.
"""

import importlib
from collections import namedtuple

MODULES = ('settings', 'modes', 'generator', 'grid', 'limits', 'solar', 'can', 'alarms', 'modbus')
DOCS = 'https://github.com/emerzon/megarevo-docs/blob/main/docs/'

Claim = namedtuple('Claim', 'name title page needs_arm expected function')

# Firmware files that the documentation is based on: name, SHA-256 of the DSP file and of the ARM file
BUILDS = {
    'april': ('April 2024 (20240428)',
        '4f408360831cbf6a210755bdfd1bc7851b8b28ab7d38cbde8f9e8864c41bd85f',
        '1943aa198ef5203327a00d1fd82b4f3bf4e04bb918250d46130760d5bc094ed4'),
    'december': ('December 2024',
        '92a6c3a6c6d4d4bef4a96b3f7c1566a959647c7645b069865496423c49e232c9',
        '29a371bff07f6c1071806b7e8749999fd3f791bb6c3042ad674b40fb825ca6ba'),
    'may': ('May 2025, for color-screen models',
        'b33fcf3c200be79160dbd69a3be2a68f28680c861672ad1f01bfc39d8dac8d11',
        '78d0ae9483639b54103de2f5467e0b78b0353fff537f1ba6652a940b72a1639b'),
}

CLAIMS = []


def claim(page, title, *, arm=False, both=None, april=None, december=None, may=None):
    """Register a check. ``both`` holds expected values that are the same in April and December 2024."""
    def register(function):
        expected = {}
        for build, own in (('april', april), ('december', december)):
            if both is not None or own is not None: expected[build] = {**(both or {}), **(own or {})}
        if may is not None: expected['may'] = may
        CLAIMS.append(Claim(function.__name__, title, page, arm, expected, function))
        return function
    return register


def load():
    for m in MODULES:
        importlib.import_module('.' + m, __name__)
    return CLAIMS


def agrees(measured, expected):
    """Numbers may differ by 3 %, or by 0.3 for small ones. Everything else has to be equal."""
    if isinstance(expected, dict):
        return isinstance(measured, dict) and measured.keys() == expected.keys() and all(
            agrees(measured[k], v) for k, v in expected.items())
    if isinstance(expected, (tuple, list)):
        return len(measured) == len(expected) and all(map(agrees, measured, expected))
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        return (isinstance(measured, (int, float)) and not isinstance(measured, bool)
                and abs(measured - expected) <= max(0.3, 0.03 * abs(expected)))
    return measured == expected


def differences(measured, expected):
    """Labels whose value is not the expected one."""
    return [k for k in {**expected, **measured} if k not in expected or k not in measured
            or not agrees(measured[k], expected[k])]
