"""Command line: ``python -m megarevo_fw <command>``."""

import argparse
import os
import struct
import sys
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from elftools.common.exceptions import ELFError

from . import Firmware, claims
from .c28x.program import NotInFirmware, Program

CACHE = Path(os.environ.get('MEGAREVO_FW_CACHE') or Path.home() / '.cache' / 'megarevo_fw')     # compiled Ghidra modules only


_firmware = None


def _open(*files):
    global _firmware
    _firmware = Firmware(*files)
    claims.load()


def _run(name):
    """One check, in a worker process. Returns (name, result, error, seconds)."""
    c = next(c for c in claims.CLAIMS if c.name == name)
    start = time.time()
    try:
        return name, c.function(_firmware), None, time.time() - start
    except NotInFirmware as e:
        return name, None, str(e), time.time() - start
    except Exception as e:
        return name, None, '%s: %s' % (type(e).__name__, e), time.time() - start


def prepare(folder):
    if not folder: return None
    from .c28x.pcode import prepare_module
    return str(prepare_module(folder, CACHE))


def build_of(sha256):
    return next((b for b, (_, dsp, arm) in claims.BUILDS.items() if sha256 in (dsp, arm)), None)


def show(value, indent=8):
    if value is None: return 'never'
    if isinstance(value, float): return '%.6g' % value
    if isinstance(value, (list, tuple)): return ', '.join(map(show, value))
    if not isinstance(value, dict): return str(value)
    return ''.join('\n%s%s:%s%s' % (' ' * indent, k, '' if isinstance(v, dict) else ' ', show(v, indent + 4)) for k, v in value.items())


def select(words):
    """The checks with one of these words in their name or title."""
    found = [c for c in claims.load() if not words or any(w.lower() in (c.name + ' ' + c.title).lower() for w in words)]
    if not found: raise ValueError('no check has %s in its name' % ' or '.join('"%s"' % w for w in words))
    return found


def check(a):
    """Rerun the statements in the documentation."""
    selected = select(a.only)
    module = prepare(a.module)
    program = Program(a.dsp)
    build = build_of(program.sha256)
    if a.arm:
        from .arm import Arm
        if build_of(Arm(a.arm).sha256) != build: print('Note: the ARM and DSP files are not a known pair.')
    print('DSP file: %s' % (claims.BUILDS[build][0] if build else 'not a build that the documentation is based on'))
    work = [c for c in selected if a.arm or not c.needs_arm]
    with ProcessPoolExecutor(min(a.jobs, len(work) or 1), initializer=_open, initargs=(a.dsp, a.arm, module)) as pool:
        results = {r[0]: r[1:] for r in pool.map(_run, [c.name for c in work])}
    count = Counter()
    for c in work:
        measured, error, took = results[c.name]
        status = verdict(c, build, measured, error)
        count[status] += 1
        if status == 'as documented' and not a.verbose:
            print('  ok  %s' % c.title)
            continue
        if status == UNDOCUMENTED and not a.verbose:
            print('  --  %s (%s)' % (c.title, 'not in this firmware' if absent(error) else 'failed' if error else like(c, measured)))
            continue
        if status.startswith('like') and not a.verbose:
            print('  %s: %s' % (status, c.title))
            continue
        print('  %s: %s%s' % (status, c.title, '  (%.0f s)' % took if a.verbose else ''))
        print('      %s%s' % (claims.DOCS, c.page))
        if error: print('      ' + error)
        elif status == 'DIFFERENT':
            for k in claims.differences(measured, c.expected[build]):
                values = [show(side[k], 16) if k in side else 'nothing' for side in (measured, c.expected[build])]
                print('      %s\n          measured:   %s\n          documented: %s' % (k, *values))
        else: print('      ' + show(measured, 6).strip())
    if len(selected) > len(work): print('  not run, because they need the ARM file as well (--arm): %d' % (len(selected) - len(work)))
    print(', '.join('%d %s' % (n, s) for s, n in count.most_common()))
    return 1 if count['DIFFERENT'] or count['FAILED'] else 0


UNDOCUMENTED = 'not documented for this build'


def verdict(c, build, measured, error):
    if build and build not in c.expected: return UNDOCUMENTED
    if build and error: return 'FAILED'
    if build: return 'as documented' if claims.agrees(measured, c.expected[build]) else 'DIFFERENT'
    if error: return 'not in this firmware' if absent(error) else 'FAILED'
    return like(c, measured)


def absent(error):
    return error is not None and error.endswith('is not in this firmware')


def like(c, measured):
    """Which documented build behaves the same?"""
    same = [' '.join(claims.BUILDS[b][0].split()[:2]).rstrip(',') for b, e in c.expected.items() if claims.agrees(measured, e)]
    return 'like ' + ' and '.join(same) if same else 'new behavior'


def _compare(job):
    from .c28x.crosscheck import compare
    path, module, samples, part, parts, special = job
    return compare(Program(path), module, samples, part, parts, special)


def crosscheck(a):
    """Compare the emulator with a Ghidra module, instruction by instruction."""
    from .c28x.crosscheck import Result
    module, total = prepare(a.module), Result()
    for special in (False, True):
        r = Result()
        with ProcessPoolExecutor(a.jobs) as pool:
            for part in pool.map(_compare, [(a.dsp, module, a.samples, i, a.jobs, special) for i in range(a.jobs)]): r.add(part)
        total.add(r)
    print('%d distinct instructions, %d operations, %d comparisons'
          % (total.instructions // 2, len(total.compared), sum(total.compared.values())))
    same = [n for n in total.compared if n not in total.differences]
    print('%d operations agree in every comparison' % len(same))
    for name, fields in sorted(total.differences.items()):
        print('  %-12s differs in %s' % (name, ', '.join('%s (%d of %d)' % (f, n, total.compared[name]) for f, n in fields.most_common())))
        if a.verbose:
            for field in fields:
                pc, what, here, there = total.examples[name, field]
                print('      at %#07x: %s is %s here, %s in the module' % (pc, what, hexadecimal(here), hexadecimal(there)))
    if total.undefined: print('not compared, because TI leaves the result open: ' + ', '.join('%s (%d)' % x for x in total.undefined.most_common()))
    for who in ('this project', 'the module'):
        names = sorted({message.split(':')[0] for w, message in total.unsupported if w == who})
        if names: print('not supported by %s: %s' % (who, ', '.join(names)))
    return 0


def hexadecimal(v):
    return '%#x' % v if isinstance(v, int) else ', '.join('%#x at %#x' % (x, a) for a, x in sorted(v.items())) or 'unchanged'


def info(a):
    """What is in a DSP file."""
    p = Program(a.dsp)
    build = build_of(p.sha256)
    print('build:     %s\nSHA-256:   %s\nroutines:  %d\nvariables: %d'
          % (claims.BUILDS[build][0] if build else 'unknown', p.sha256, len(p.functions), len(p.variables)))
    return 0


def main():
    for stream in (sys.stdout, sys.stderr): stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(prog='megarevo_fw', description='Checks what a Megarevo LNA firmware does. You supply the firmware files.')
    commands = parser.add_subparsers(required=True, metavar='command')
    cores = max(1, min(16, (os.cpu_count() or 2) - 2))
    for function, extra in ((check, 'arm module only jobs verbose'), (crosscheck, 'module! samples jobs verbose'), (info, '')):
        p = commands.add_parser(function.__name__, help=function.__doc__.rstrip('.'))
        p.set_defaults(run=function)
        p.add_argument('dsp', help='DSP firmware file (.out)')
        if 'arm' in extra: p.add_argument('--arm', help='ARM firmware file (.axf) that belongs to it')
        if 'module' in extra:
            p.add_argument('--module', required='module!' in extra, metavar='FOLDER',
                           help='folder of a Ghidra module for the C28x' + ('' if 'module!' in extra else ': run the checks with it instead'))
        if 'only' in extra: p.add_argument('--only', nargs='+', metavar='WORD', help='only checks with one of these words in their name')
        if 'samples' in extra: p.add_argument('--samples', type=int, default=12, help='random states per instruction (default 12)')
        if 'jobs' in extra: p.add_argument('--jobs', type=int, default=cores, help='processes to use (default %d)' % cores)
        if 'verbose' in extra: p.add_argument('-v', '--verbose', action='store_true', help='show all values')
    a = parser.parse_args()
    try:
        return a.run(a)
    except ImportError as e:
        print('%s. Install the packages that README.md lists.' % e, file=sys.stderr)
    except (OSError, ValueError, RuntimeError, struct.error, ELFError) as e:
        print('error: %s' % e, file=sys.stderr)
    return 2

