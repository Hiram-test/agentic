"""Install frozen numeric inputs from the original public ZJG v3 release."""

from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
from urllib.error import URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile


RELEASE_NAME = 'ZJG_Catwalk_CCX_Nonlinear_v3.zip'
RELEASE_URL = 'https://github.com/Hiram-test/agentic/releases/download/zjg-catwalk-ccx-v3/' + RELEASE_NAME
SEED_URL = ('https://raw.githubusercontent.com/Hiram-test/agentic/main/'
            'research/zjg-catwalk-ccx-direct/rebuild/s10_data.zip')
RELEASE_SIZE = 517342858
RELEASE_SHA = '4e9dc418d4dea88f57d6c3a73c996770a4b5cd499da7d5b6c4ce49895033d93f'
PART_SIZE = 3_000_000
PART_SHA = (
    'e12715628097d92f237b6fedc7196715c3dbaf2a85713b9b74034a90ddbb7a23',
    '9e19ea9f7a59a395ed7dd17d595b5beed263afeb5b449f8a35dbb1024d4d3e81',
    '43380e22e074f5b9eadb5f9de28dbef8e9ea776b95085706ba7bc99f3e8af234',
    'c7d5460318475250780748801b9fe7595d49d79db68415dccf8b329027fa4ed1',
    '7ff3f72f44e8db13b657de152feee66255dd465f03a5805e42c3a0aac649fa2c',
    '7be391fdce3984fd504347c4252f9affe02cfdb8aa5e814d72e34a616da76973',
    'd96815eadfb0cf8c937d3ac2b924cac40e68ed2a26b5a78eedfc25c8cb1d5248',
    '333977c205582daf91894bc6b5389b868a4887dd83ea7611576044a1ef1c2e76',
    'eb37f85fa8207906d3c5055fb7cd34da7aa61c29b9e0a6b3bad9953c7cb7492d',
    '1b74c6738afa33943d068fdb2013488625a3388b248eb3be15e37a32f60ac4d1',
    'f68c7b5921c5fae8f5a7d0f87897653620f380168a84240aa608d30aaecebc77',
    'ba706b2cb15b629d36f8d077aa3590d467b1203d14044f82f17fd8c39ea07ad3',
)
ARCHIVE_ROOT = '张靖皋猫道_CCX全非线性_v3/'
INPUT = 'ccx_opt/input_v2/'
SOLVER = 'ccx_opt/full_equilibrium_v3/'


@dataclass(frozen=True)
class Asset:
    path: str
    size: int
    sha: str
    member: str = ''


SEED = Asset('rebuild/s10_data.zip', 34910315,
             '9f86843add5c01e84f90088cbc8702d66b80e60ad267f609d5732401b32d799e')
TEMPLATE = Asset('inputs/wind760.inp', 115084,
                 'da75073e1478a18fa26feeb3bfb4bc3f624fbe56d7712226f4384bc61d04cb0f')
WIND = Asset('inputs/ZJG_CCX_NL_wind.inp', 1033932202,
             'ee4574954bd08d0eb04e699b2baa42574de6e5fdb1202e758cf61e39abbdb368',
             INPUT + 'ZJG_CCX_NL_wind.inp')
WIND_XZ = Asset('rebuild/wind.inp.xz', 392511316,
                '026d7b8feda76d120248bda4721cd8eafc8fcaaf8a2773b02dbac92a17c1da8f')
SOURCE = Asset('rebuild/v3_solver_source_and_verification.zip', 56575479,
               'a73c9949d47b949fe4043db2ad8fe52f899a0fc24dc21c4df2092d6fc9578ea5', '软件与局部核验_v3b.zip')
SOURCE_COMPACT = Asset('rebuild/v3_solver_source.zip', 6687843,
                       '5086367d26bb7d3404bd7ef64d8fc7847d0bf7f564a3d6532af18534ccb7b068')
SOLVER_EXE = 'bin/ccx_2.24_combined_guarded'
ASSETS = (
    Asset('rebuild/ZJG_CCX_NL_model.inp', 92294728,
          '1833131d04f547b65671eed247442f18025114fca78136292e7eddb491f98385', INPUT + 'ZJG_CCX_NL_model.inp'),
    Asset('inputs/ZJG_CCX_NL_loads.inp', 12235641,
          '18a47abd35c9cff1cefe961e818a4384b098e45440b43a2f04b621261b0f8373', INPUT + 'ZJG_CCX_NL_loads.inp'),
    Asset(SOLVER_EXE, 6725712,
          '0dc08604f01e6a5cbd9c0dfca81a73d01f27de1498344a22cc892ce600109522',
          SOLVER + 'build_combined_guarded/ccx_2.24_combined_guarded'),
    Asset('bin/libccx_paged_alloc_hybrid.so', 21936,
          '47184d1c8a7307c456c0b8d2fe3baec8b04d0ef415b2131a235f7c11e402b5b6', SOLVER + 'libccx_paged_alloc_hybrid.so'),
    Asset('bin/heap_zero_reclaim.py', 8673,
          'b42b42af356e4b16fcb3afc76eab1aae3f385f4c20a189d5b865487157030077', SOLVER + 'heap_zero_reclaim.py'),
)


def valid(path, size, expected_sha):
    if not path.is_file() or path.stat().st_size != size:
        return False
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest() == expected_sha


def installed(base, asset):
    return valid(base / asset.path, asset.size, asset.sha)


def save_verified(stream, destination, size, expected_sha):
    """Write only the named member, atomically, after checking all bytes."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    read = 0
    with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as handle:
        temp_path = Path(handle.name)
    try:
        with temp_path.open('wb') as out:
            while chunk := stream.read(1024 * 1024):
                read += len(chunk)
                if read > size:
                    raise ValueError(f'Input exceeds expected size: {destination.name}')
                digest.update(chunk)
                out.write(chunk)
        if read != size or digest.hexdigest() != expected_sha:
            raise ValueError(f'Invalid size or SHA-256: {destination.name} (expected {expected_sha})')
        os.replace(temp_path, destination)
    finally:
        temp_path.unlink(missing_ok=True)


def download(url, dest, size, expected_sha):
    print(f'Downloading {dest.name} ({size / 1_000_000:.1f} MB) from GitHub', flush=True)
    request = Request(url, headers={'User-Agent': 'ZJG-CCX-direct', 'Accept': 'application/octet-stream'})
    for attempt in range(2):
        try:
            with urlopen(request, timeout=90) as response:
                save_verified(response, dest, size, expected_sha)
            return
        except (OSError, URLError, ValueError) as error:
            if attempt:
                raise RuntimeError(f'Download failed for {url}: {error}') from error
            print(f'Retrying download of {dest.name}: {error}', flush=True)


def assemble_seed(base):
    target = base / SEED.path
    target.parent.mkdir(parents=True, exist_ok=True)
    # A GitHub source ZIP already includes the parts. A launcher ZIP fetches them.
    with tempfile.TemporaryDirectory(dir=target.parent, prefix='.seed-') as tmp:
        combined = Path(tmp) / target.name
        with combined.open('wb') as out:
            for index, expected in enumerate(PART_SHA):
                suffix = f'.part{index:03d}'
                size = min(PART_SIZE, SEED.size - index * PART_SIZE)
                part = target.with_name(target.name + suffix)
                if not valid(part, size, expected):
                    download(SEED_URL + suffix, part, size, expected)
                with part.open('rb') as source:
                    shutil.copyfileobj(source, out, 1024 * 1024)
        if not valid(combined, SEED.size, SEED.sha):
            raise ValueError(f'Incorrect S10 seed, expected SHA-256 {SEED.sha}')
        os.replace(combined, target)


def locate_archive(base):
    override = os.environ.get('CCX_V3_ZIP')
    if override:
        path = Path(override).expanduser()
        if not valid(path, RELEASE_SIZE, RELEASE_SHA):
            raise ValueError(f'CCX_V3_ZIP must point to the frozen release ZIP with SHA-256 {RELEASE_SHA}')
        return path
    checked = set()
    for directory in (base, base.parent, Path.cwd()):
        directory = directory.resolve()
        if directory in checked:
            continue
        checked.add(directory)
        # Also recognize renamed copies, including the original Chinese filename.
        for path in directory.glob('*.zip'):
            if valid(path, RELEASE_SIZE, RELEASE_SHA):
                return path
    return None


def ensure_assets(base: Path):
    base = Path(base).resolve()
    if not installed(base, TEMPLATE):
        raise ValueError(f'Restore the matching direct package template: {TEMPLATE.path}')
    if not installed(base, SEED):
        assemble_seed(base)

    missing = [asset for asset in ASSETS if not installed(base, asset)]
    # prepare_direct gives the plain INP precedence when it exists.
    if (base / WIND.path).exists() or not installed(base, WIND_XZ):
        if not installed(base, WIND):
            missing.append(WIND)
    if not installed(base, SOURCE_COMPACT) and not installed(base, SOURCE):
        missing.append(SOURCE)

    if missing:
        archive = locate_archive(base)
        with tempfile.TemporaryDirectory(prefix='.ccx-assets-', dir=base) as folder:
            if archive is None:
                archive = Path(folder) / RELEASE_NAME
                download(RELEASE_URL, archive, RELEASE_SIZE, RELEASE_SHA)
            print(f'Restoring {len(missing)} verified input files from {archive.name}', flush=True)
            with ZipFile(archive) as release:
                for asset in missing:
                    with release.open(ARCHIVE_ROOT + asset.member) as stream:
                        save_verified(stream, base / asset.path, asset.size, asset.sha)

    solver = base / SOLVER_EXE
    if os.name == 'posix' and not os.access(solver, os.X_OK):
        solver.chmod(solver.stat().st_mode | 0o111)


if __name__ == '__main__':
    ensure_assets(Path(__file__).resolve().parent)
