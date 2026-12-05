#!/usr/bin/env python3
"""Build the portable, offline S10 direct-wind release from its verified inputs."""

import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
from urllib.request import Request, urlopen
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo


NAME = 'ZJG_CCX_Direct_Wind_v1'
PACKAGE_FILES = (
    'run.sh', 'start.py', 'verify_wind.py', 'verify_wind_direct.py', 'fetch_assets.py',
    'prepare_direct.py', 'build_release.py', 'inputs/wind760.inp', 'rebuild/build_s10.py',
    'validation/direct_inputs.json', 'validation/direct_table_readback.json',
    'validation/direct_wind_test.json',
)
PORTABLE_FILE = re.compile(r'^(?:LICENSE(?:[.-].*)?|COPYING(?:[.-].*)?|[\w.-]+\.(?:md|txt|sh|py|json|sha256|tar.gz|part\d{3}))$')


def digest(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def runtime_files(base, scratch):
    folder = base / 'portable'
    signature = (folder / 'runtime.sha256').read_text('ascii').strip().split()
    if len(signature) != 2 or not re.fullmatch('[0-9a-f]{64}', signature[0]) or signature[1].lstrip('*') != 'runtime.tar.gz':
        raise ValueError('Invalid portable/runtime.sha256')
    expected = signature[0]
    files = {p.name: p for p in folder.iterdir() if p.is_file() and PORTABLE_FILE.fullmatch(p.name)}
    if 'runtime.tar.gz' in files:
        if digest(files['runtime.tar.gz']) != expected:
            raise ValueError('Incorrect portable/runtime.tar.gz SHA-256')
    else:
        combined = hashlib.sha256()
        ref = os.environ.get('GITHUB_SHA', 'main')
        root_url = f'https://raw.githubusercontent.com/Hiram-test/agentic/{ref}/research/zjg-catwalk-ccx-direct/portable/'
        index = 0
        while combined.hexdigest() != expected:
            part = f'runtime.tar.gz.part{index:03d}'
            if part not in files:
                local = scratch / part
                with urlopen(Request(root_url + part, headers={'User-Agent':'ZJG-CCX-release'}), timeout=90) as source:
                    # All parts except the last are exactly 9,000,000 bytes.
                    with local.open('xb') as out:
                        shutil.copyfileobj(source, out, 1024 * 1024)
                files[part] = local
            size = files[part].stat().st_size
            if not 0 < size <= 9_000_000:
                raise ValueError(f'Invalid runtime part size: {part}')
            with files[part].open('rb') as stream:
                while chunk := stream.read(1024 * 1024):
                    combined.update(chunk)
            index += 1
            if size < 9_000_000 and combined.hexdigest() != expected:
                raise ValueError('Combined portable runtime SHA-256 mismatch')
        parts = {name for name in files if name.startswith('runtime.tar.gz.part')}
        if parts != {f'runtime.tar.gz.part{i:03d}' for i in range(index)}:
            raise ValueError('Unexpected extra runtime part')
    return {'portable/' + name: path for name, path in files.items()}


def bundle(base, out):
    sys.path.insert(0, str(base))
    from fetch_assets import ASSETS, SEED, SOURCE, SOURCE_COMPACT, WIND, WIND_XZ, ensure_assets, installed

    ensure_assets(base)
    out.mkdir(parents=True, exist_ok=True)
    target = out / (NAME + '.zip')
    sidecar = target.with_suffix('.zip.sha256')
    if target.exists() or sidecar.exists():
        raise FileExistsError(f'Release output already exists in {out}')
    with tempfile.TemporaryDirectory(dir=out, prefix='.building-') as temp:
        scratch = Path(temp)
        names = [*PACKAGE_FILES, SEED.path, *(a.path for a in ASSETS)]
        names.append(WIND.path if installed(base, WIND) else WIND_XZ.path)
        names.append(SOURCE_COMPACT.path if installed(base, SOURCE_COMPACT) else SOURCE.path)
        readme = sorted(p for p in base.glob('README*') if p.is_file())
        if not readme:
            raise FileNotFoundError('Package README is missing')
        extras = [*readme, *(base / 'validation').glob('*.json'), *base.glob('*.cmd'), *base.glob('*.bat'),
                  *base.glob('LICENSE*'), *base.glob('COPYING*')]
        files = {name:base / name for name in names}
        files.update({p.relative_to(base).as_posix():p for p in extras if p.is_file()})
        files.update(runtime_files(base, scratch))
        archive = scratch / target.name
        with ZipFile(archive, 'w') as packed:
            for name, path in sorted(files.items()):
                if path.is_symlink() or not path.is_file():
                    raise FileNotFoundError(f'Missing regular release file: {name}')
                entry = ZipInfo(f'{NAME}/{name}', date_time=(2026, 1, 1, 0, 0, 0))
                entry.create_system = 3
                executable = name.endswith('.sh') or name == 'bin/ccx_2.24_combined_guarded'
                entry.external_attr = (0o100755 if executable else 0o100644) << 16
                entry.file_size = path.stat().st_size
                precompressed = name.endswith(('.zip', '.xz', '.gz')) or re.search(r'\.part\d+$', name)
                entry.compress_type = ZIP_STORED if precompressed else ZIP_DEFLATED
                with path.open('rb') as source, packed.open(entry, 'w') as dest:
                    shutil.copyfileobj(source, dest, 1024 * 1024)
        with ZipFile(archive) as packed:
            bad = packed.testzip()
            if bad:
                raise ValueError(f'ZIP verification failed at {bad}')
        checksum = digest(archive)
        stage_sha = scratch / sidecar.name
        stage_sha.write_text(f'{checksum}  {target.name}\n', encoding='ascii')
        print(f'{archive.stat().st_size} bytes, SHA-256 {checksum}', flush=True)
        os.replace(archive, target)
        os.replace(stage_sha, sidecar)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--package', type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    bundle(args.package.resolve(), args.output.resolve())
