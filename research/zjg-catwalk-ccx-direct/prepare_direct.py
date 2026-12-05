#!/usr/bin/env python3
"""Prepare two directly integrated wind jobs from the frozen v4 S10 and wind inputs."""
import argparse
from contextlib import ExitStack
from decimal import Decimal
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import tempfile


POINTS = 15_201
CUT = 1_200  # 60 s / 0.05 s
CHANNELS = 2_550
WIND_SHA = 'ee4574954bd08d0eb04e699b2baa42574de6e5fdb1202e758cf61e39abbdb368'
LOADS_SHA = '18a47abd35c9cff1cefe961e818a4384b098e45440b43a2f04b621261b0f8373'
TEMPLATE_SHA = 'da75073e1478a18fa26feeb3bfb4bc3f624fbe56d7712226f4384bc61d04cb0f'
AMPLITUDE = re.compile(rb'^\*AMPLITUDE,NAME=(CW_(?:LY|LZ|MO)_D[01]_S[0-9]{3}),TIME=TOTAL TIME,SHIFTY=([^,\s]+)$')
LOAD_CARD = re.compile(rb'^\*CLOAD,AMPLITUDE=(CW_(?:LY|LZ|MO)_D[01]_S[0-9]{3})\n(\d+),3,1\.\n', re.M)


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def tick(i, unit_ms):
    t = i * unit_ms
    if t % 1000 == 0:
        return str(t // 1000).encode('ascii')
    return f'{t // 1000}.{t % 1000:03d}'.rstrip('0').encode('ascii')


def shift_clock(source, dest):
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != LOADS_SHA:
        raise ValueError('Unexpected v4 loads file')
    marker = b'*TIME POINTS,NAME=CW_WIND_CLOCK,TIME=TOTAL TIME\n'
    before, clock = raw.split(marker)
    boundary = re.search(rb'^\*', clock, re.M)
    stop = boundary.start() if boundary else len(clock)
    prior = clock[:stop].splitlines()
    previous = [x.strip() for row in prior for x in row.split(b',') if x.strip()]
    shifted = [tick(i, 25) for i in range(1, 30401)]
    if len(previous) != len(shifted) or any(Decimal(x.decode()) * 1000 != 3200 + 25*i
                                           for i, x in enumerate(previous, 1)):
        raise ValueError('Unexpected v4 monitor times')
    with dest.open('wb') as f:
        f.write(before + marker)
        for i in range(0, len(shifted), 8):
            f.write(b','.join(shifted[i:i+8]) + b'\n')
        f.write(clock[stop:])


def split_amplitudes(source, head_path, tail_path):
    original = hashlib.sha256()
    old = [tick(k+64, 50) for k in range(POINTS)]
    new = [tick(k, 50) for k in range(POINTS)]
    names = set()
    n = 0
    active = None
    curve_count = 0
    with ExitStack() as stack:
        reader = stack.enter_context(lzma.open(source, 'rb') if source.suffix == '.xz' else source.open('rb'))
        head = stack.enter_context(head_path.open('wb', buffering=1<<20))
        tail = stack.enter_context(tail_path.open('wb', buffering=1<<20))
        for row in reader:
            original.update(row)
            row = row.strip()
            if not row or row.startswith(b'**'):
                continue
            if row.startswith(b'*'):
                if active is not None and n != POINTS:
                    raise ValueError(f'Incomplete curve: {active}, {n} samples')
                m = AMPLITUDE.fullmatch(row)
                if m is None or m[1] in names:
                    raise ValueError(f'Unexpected amplitude: {row}')
                active = m[1]
                names.add(active)
                n = 0
                curve_count += 1
                head.write(row + b'\n')
                tail.write(row.replace(b'NAME=CW_', b'NAME=DW_') + b'\n')
                continue
            fields = row.split(b',')
            width = len(fields)//2
            if active is None or not width or len(fields)%2 or n+width>POINTS:
                raise ValueError('Invalid amplitude data line')
            if fields[::2] != old[n:n+width]:
                raise ValueError(f'Unexpected time grid for {active} at sample {n}')
            fields[::2] = new[n:n+width]
            # Both jobs contain the original sample at exactly 60.000 s.
            if n <= CUT:
                head.write(b','.join(fields[:(CUT+1-n)*2]) + b'\n')
            if n+width > CUT:
                tail.write(b','.join(fields[max(0, CUT-n)*2:]) + b'\n')
            n += width
    if n != POINTS or curve_count != CHANNELS or original.hexdigest() != WIND_SHA:
        raise ValueError('Wind table was truncated or changed')
    return names


def make_entries(template, names, head_path, tail_path):
    src = template.read_bytes()
    if hashlib.sha256(src).hexdigest() != TEMPLATE_SHA:
        raise ValueError('Unexpected v4 wind-step template')
    steps = [m.group(0) for m in re.finditer(rb'^\*STEP,[^\n]+\n[\s\S]*?^\*END STEP\n', src, re.M)]
    if len(steps) != 13:
        raise ValueError('Thirteen original nonlinear dynamic steps are required')
    load_cards = list(LOAD_CARD.finditer(steps[0]))
    if len(load_cards) != CHANNELS or {m[1] for m in load_cards} != names:
        raise ValueError('Amplitude and force channels do not match')
    if len({m[2] for m in load_cards}) != CHANNELS:
        raise ValueError('Repeated wind proxy node')
    if steps[0].count(b'*CLOAD') != CHANNELS or not all(b'*DYNAMIC,ALPHA=-0.05,SOLVER=SPOOLES' in s for s in steps):
        raise ValueError('Unexpected v4 dynamic procedure')
    preamble = (b'** Direct S10 nonlinear wind, N-mm-t-s. Total time is local wind time.\n'
                b'*INCLUDE,INPUT=S10_model.inp\n'
                b'*INCLUDE,INPUT=direct_loads.inp\n'
                b'*INCLUDE,INPUT=S10_prestress.inp\n'
                b'*INCLUDE,INPUT=direct_head_amplitudes.inp\n')
    gravity = b'*DLOAD,AMPLITUDE=CW_GRAV_FULL\nCW_MASS,GRAV,9806.,0.,0.,-1.\n'
    head_path.write_bytes(preamble + steps[0].replace(b'*CLOAD', gravity + b'*CLOAD', 1))
    continued_loads = b''.join(m[0].replace(b'AMPLITUDE=CW_', b'AMPLITUDE=DW_') for m in load_cards)
    tail_first = steps[1].replace(b'*EL FILE', continued_loads + b'*EL FILE', 1)
    tail_path.write_bytes(b'*RESTART,READ,STEP=1\n*INCLUDE,INPUT=direct_tail_amplitudes.inp\n' +
                          tail_first + b''.join(steps[2:]))


def prepare(package, output):
    inputs = package / 'inputs'
    wind = inputs / 'ZJG_CCX_NL_wind.inp'
    if not wind.is_file():
        wind = package / 'rebuild/wind.inp.xz'
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output, prefix='.building-') as td:
        work = Path(td)
        shift_clock(inputs / 'ZJG_CCX_NL_loads.inp', work / 'direct_loads.inp')
        names = split_amplitudes(wind, work/'direct_head_amplitudes.inp', work/'direct_tail_amplitudes.inp')
        make_entries(inputs/'wind760.inp', names, work/'direct_head.inp', work/'direct_tail.inp')
        files = sorted(work.glob('*.inp'))
        manifest = {'source_wind_sha256': WIND_SHA, 'wind_channels': len(names),
                    'samples_per_channel': POINTS, 'head_samples_per_channel': CUT+1,
                    'tail_samples_per_channel': POINTS-CUT, 'shared_sample_time_s': 60.0,
                    'monitor_clock_s': {'first':0.025,'interval':0.025,'last':760.0,'count':30400},
                    'steps': {'initial_job': [1, 1], 'restart_job': [2, 13]},
                    'files': {p.name:{'bytes':p.stat().st_size,'sha256':digest(p)} for p in files}}
        receipt = work/'direct_inputs.json'
        receipt.write_text(json.dumps(manifest,indent=2)+'\n')
        for p in [*files,receipt]:
            os.replace(p,output/p.name)
        return manifest


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package', type=Path, required=True, help='Extracted v4 S10 package root')
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    print(json.dumps(prepare(args.package, args.output), indent=2))
