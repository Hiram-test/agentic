#!/usr/bin/env python3
"""Rebuild the Zhangjinggao S10 CCX buffeting package from two frozen archives.

python build_package.py --v3 original-v3.zip --s10 s10-transfer-v8.zip --output ZJG_CCX_v4
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZipFile


V3_SHA = '4e9dc418d4dea88f57d6c3a73c996770a4b5cd499da7d5b6c4ce49895033d93f'
S10_SHA = '0377bb52e7e0e69f5087acc5bd6166fb14029e8073fac4c9e9a4f98fe9c41422'
V3_ROOT = '张靖皋猫道_CCX全非线性_v3/'
EQUILIBRIUM = 'ccx_opt/full_equilibrium_v3/'
V3_MEMBERS = {
    'inputs/ZJG_CCX_NL_loads.inp': 'ccx_opt/input_v2/ZJG_CCX_NL_loads.inp',
    'inputs/ZJG_CCX_NL_wind.inp': 'ccx_opt/input_v2/ZJG_CCX_NL_wind.inp',
    'inputs/ZJG_CCX_NL_audit_sets.inp': EQUILIBRIUM + 'ZJG_CCX_NL_audit_sets.inp',
    'bin/ccx_2.24_combined_guarded': EQUILIBRIUM + 'build_combined_guarded/ccx_2.24_combined_guarded',
    'bin/libccx_paged_alloc_hybrid.so': EQUILIBRIUM + 'libccx_paged_alloc_hybrid.so',
    'bin/heap_zero_reclaim.py': EQUILIBRIUM + 'heap_zero_reclaim.py',
    'rebuild/v3_solver_source_and_verification.zip': '软件与局部核验_v3b.zip',
}
for name in ('audit_full_equilibrium.py', 'audit_reactions.py', 'full_audit_data.npz',
             'support_request_nodes.txt', 'source_integrity.json'):
    V3_MEMBERS['reference/' + name] = EQUILIBRIUM + name
S10_MEMBERS = ('s10_cable_transfer_candidate.npz', 's10_ccx_candidate_map.npz',
               's10_generated_geometry_candidate.npz', 's10_static_reactions.npz', 's10_ccx_transfer_audit.json')
CODE_FILES = ('inputs/balance_s10.inp', 'inputs/wind760.inp', 'run_buffeting.py', 'verify_wind.py',
              'reference/audit_s10.py', 'rebuild/build_s10.py')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def unpack(z, member, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with z.open(member) as source, destination.open('xb') as target:
        shutil.copyfileobj(source, target, length=2**20)
    if destination.stat().st_size != z.getinfo(member).file_size:
        raise ValueError(f'Incorrect unpacked size: {member}')


def rebuild(args):
    src = args.code_dir.resolve()
    out = args.output.resolve()
    if out.exists():
        raise FileExistsError(f'Select a new output directory: {out}')
    for p, expected in ((args.v3, V3_SHA), (args.s10, S10_SHA)):
        if digest(p) != expected:
            raise ValueError(f'SHA-256 mismatch: {p.name} (expected {expected})')
    for name in CODE_FILES:
        if not (src / name).is_file():
            raise FileNotFoundError(src / name)
    out.parent.mkdir(parents=True, exist_ok=True)
    # Reserve the new directory atomically, even for simultaneous invocations. The runnable
    # inputs manifest is installed last. An interrupted build never overwrites prior work.
    out.mkdir()
    try:
        with tempfile.TemporaryDirectory(prefix='.building-', dir=out) as staging:
            tree = Path(staging)
            for name in CODE_FILES:
                dst = tree / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src / name, dst)
            for name in ('README.md', 'README_先读.md'):
                if (src / name).is_file():
                    shutil.copy2(src / name, tree / name)
            documentation = src / 'validation'
            (tree / 'validation').mkdir()
            if documentation.is_dir():
                for source_record in sorted(documentation.glob('*.json')):
                    if source_record.name not in ('s10_seed_validation.json', 's10_state.json'):
                        shutil.copy2(source_record, tree / 'validation' / source_record.name)
            print('Reading the v3 CCX model, loads, solver and S10 source records', flush=True)
            model = tree / 'original_model.inp'
            with ZipFile(args.v3) as z:
                unpack(z, V3_ROOT + 'ccx_opt/input_v2/ZJG_CCX_NL_model.inp', model)
                for target, member in V3_MEMBERS.items():
                    unpack(z, V3_ROOT + member, tree / target)
            with ZipFile(args.s10) as z:
                for name in S10_MEMBERS:
                    unpack(z, name, tree / 'reference' / name)
            binary = tree / 'bin/ccx_2.24_combined_guarded'
            binary.chmod(0o755)
            subprocess.run([sys.executable, str(tree/'rebuild/build_s10.py'), '--model', str(model),
                            '--checkpoint', str(args.s10.resolve()), '--output', str(tree/'inputs')], check=True)
            model.unlink()
            state = tree / 'validation/s10_state.json'
            (tree/'inputs/s10_state.json').rename(state)
            for name, expected in json.loads(state.read_text())['output'].items():
                path = tree / 'inputs' / name
                if path.stat().st_size != expected['size'] or digest(path) != expected['sha256']:
                    raise ValueError(f'Generated input differs from builder receipt: {name}')
            ref = tree / 'reference'
            subprocess.run([sys.executable, '-B', str(ref/'audit_s10.py'), '--reference', str(ref),
                            '--transfer', str(ref), '--out', str(tree/'validation/s10_seed_validation.json')], check=True)
            tracked = [binary, *sorted((tree/'inputs').glob('*.inp')), *sorted(ref.glob('*.npz')), ref/'support_request_nodes.txt']
            manifest = {p.relative_to(tree).as_posix(): digest(p) for p in sorted(tracked)}
            # A published manifest, when present, permits direct comparison against the archive delivered with this revision.
            published = src / 'inputs.json'
            if published.is_file():
                comparison = json.loads(published.read_text())
                if comparison != manifest:
                    changed = sorted(k for k in set(comparison) | set(manifest) if comparison.get(k) != manifest.get(k))
                    raise ValueError(f'Rebuild differs from published inputs.json: {changed}')
            for child in list(tree.iterdir()):
                child.rename(out / child.name)
            pending = out / '.inputs.pending'
            pending.write_text(json.dumps(manifest, indent=2) + '\n')
            pending.rename(out/'inputs.json')
    except BaseException:
        # Only files in this call's brand-new reservation can exist here. Keep a partially
        # installed tree for inspection rather than deleting any concurrently added files.
        if not any(out.iterdir()):
            out.rmdir()
        raise
    print(f'Run directory: {out}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--v3', type=Path, required=True)
    p.add_argument('--s10', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--code-dir', type=Path, default=Path(__file__).resolve().parent,
                   help='Directory containing run_buffeting.py and the source INP entry files')
    args = p.parse_args()
    try:
        rebuild(args)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        p.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
