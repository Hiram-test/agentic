#!/usr/bin/env python3
"""Run the S10 gravity correction/mean wind in advance and reuse its fourth-step CCX state."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
INPUTS = ROOT / "inputs"
REFERENCE = ROOT / "reference"
SOLVER = ROOT / "bin/ccx_2.24_combined_guarded"
BALANCE = ["balance_s10.inp", "S10_model.inp", "S10_prestress.inp",
           "ZJG_CCX_NL_loads.inp", "ZJG_CCX_NL_audit_sets.inp"]
WIND = ["wind760.inp", "ZJG_CCX_NL_wind.inp"]


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def record(path, contents):
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(contents, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def verify_files(files):
    expected = json.loads((ROOT / "inputs.json").read_text())
    observed = {}
    for path in files:
        key = path.relative_to(ROOT).as_posix()
        observed[key] = sha(path)
        if observed[key] != expected[key]:
            raise ValueError(f"File differs from the delivered model: {key}")
    return observed


def stage(folder, names, job):
    folder.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(INPUTS / names[0], folder / (job + ".inp"))
    for name in names[1:]:
        (folder / name).symlink_to(INPUTS / name)


def solve(folder, name, args):
    SOLVER.chmod(SOLVER.stat().st_mode | 0o100)
    threads = min(8, len(os.sched_getaffinity(0)))
    env = dict(os.environ, CCX_GRAPH_UNIQUE="1", CCX_ELEMENT_GRAPH_UNION="1",
               CCX_COPY_EQUAL_SKIP="1", CCX_SPARSE_OFFSET_CACHE="1",
               CCX_MASTRUCT_CACHE="1", CCX_MASTRUCT_CACHE_MAX_BYTES=str(4 * 1024**3),
               CCX_MASTRUCT_CACHE_COMPRESSED_MAX_BYTES=str(1024**3),
               OMP_NUM_THREADS=str(min(threads, 2)), CCX_NPROC_RESULTS=str(min(threads, 2)),
               CCX_NPROC_STIFFNESS=str(threads), CCX_NPROC_EQUATION_SOLVER="1",
               OPENBLAS_NUM_THREADS="1", MALLOC_MMAP_THRESHOLD_="131072",
               GFORTRAN_UNBUFFERED_PRECONNECTED="y")
    if name == "balance":
        env.update(CCX_REACTION_REQUEST=str(REFERENCE / "support_request_nodes.txt"),
                   CCX_REACTION_OUTPUT=str(folder / "condensed_reactions.csv"))
    else:
        env.pop("CCX_REACTION_REQUEST", None)
        env.pop("CCX_REACTION_OUTPUT", None)
    heap_parent = args.heap_dir
    if heap_parent is None and os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") < 32 * 1024**3:
        heap_parent = folder
    with tempfile.TemporaryDirectory(dir=heap_parent, prefix="ccx_heap_") if heap_parent else null_dir() as heap:
        if heap:
            env.update(LD_PRELOAD=str(ROOT / "bin/libccx_paged_alloc_hybrid.so"),
                       CCX_PAGED_DIR=heap, CCX_PAGED_MIN_BYTES=str(2**20),
                       CCX_PAGED_ANON_BUDGET_BYTES=str(5 * 1024**3))
        log = folder / "solver.log"
        command = [str(SOLVER), "-i", name]
        if shutil.which("stdbuf"):
            command = ["stdbuf", "-oL", "-eL", *command]
        print(f"Running {name}. Log: {log}", flush=True)
        with log.open("wb") as stream:
            proc = subprocess.Popen(command, cwd=folder, env=env, stdout=stream,
                                    stderr=subprocess.STDOUT, start_new_session=True)
            try:
                last_reclaim = 0.0
                while proc.poll() is None:
                    if heap and shutil.disk_usage(heap).free < 3 * 1024**3 and time.monotonic() - last_reclaim > 60:
                        sys.path.insert(0, str(ROOT / "bin"))
                        from heap_zero_reclaim import reclaim_zero_heap
                        result = reclaim_zero_heap(proc.pid, heap, max_pause_s=45, file_timeout_s=30)
                        record(folder / "heap_reclaim.json", result)
                        last_reclaim = time.monotonic()
                    for volume in [folder, *([Path(heap)] if heap else [])]:
                        if shutil.disk_usage(volume).free < 512 * 1024**2:
                            raise RuntimeError(f"Less than 512 MiB of scratch space remains on {volume}")
                    try:
                        proc.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        pass
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGTERM)
                    try:
                        proc.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid, signal.SIGKILL)
                        proc.wait()
        with log.open("rb") as stream:
            stream.seek(max(0, log.stat().st_size - 65536))
            ok = b"Job finished" in stream.read()
        if proc.returncode or not ok:
            raise RuntimeError(f"CCX exited with code {proc.returncode}. Inspect {log}")


@contextmanager
def null_dir():
    yield None


def verify_equilibrium(folder, identities, args):
    audit = folder / "s10_equilibrium.json"
    cmd = [sys.executable, str(REFERENCE / "audit_s10.py"), "--reference", str(REFERENCE),
           "--transfer", str(REFERENCE), "--dat", str(folder / "balance.dat"), "--sta",
           str(folder / "balance.sta"), "--reactions", str(folder / "condensed_reactions.csv"),
           "--out", str(audit)]
    if args.numerical_budget:
        cmd.extend(["--numerical-budget", str(args.numerical_budget.resolve())])
    subprocess.run(cmd, check=True)
    if not json.loads(audit.read_text())["equilibrium"]["available_equilibrium_checks_pass"]:
        raise ValueError(f"Four-stage equilibrium checks did not pass: {audit}")
    checkpoint = folder / "balance.rout"
    if checkpoint.stat().st_size == 0:
        raise ValueError("Empty CCX equilibrium checkpoint")
    receipt = {"inputs": identities, "step": 4, "total_s": 3.2, "checkpoint_sha256": sha(checkpoint),
               "audit_sha256": sha(audit), "checkpoint_bytes": checkpoint.stat().st_size}
    record(folder / "ready.json", receipt)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["all", "balance", "wind", "audit"], nargs="?", default="all")
    p.add_argument("--work", type=Path, default=Path("ccx_runs"))
    p.add_argument("--wind-dir", type=Path, help="New wind output directory, reusable balance under --work")
    p.add_argument("--heap-dir", type=Path, help="Existing disk directory for v3's file-backed allocator")
    p.add_argument("--numerical-budget", type=Path, help="v3 audit bound derived from actual accepted solver residuals")
    args = p.parse_args()
    base = args.work.resolve() / "s10_balance"
    ready = base / "ready.json"
    observed = verify_files([SOLVER, *(INPUTS / n for n in BALANCE), *sorted(REFERENCE.glob("*.npz")),
                             REFERENCE / "support_request_nodes.txt"])
    if not ready.exists():
        if args.mode == "wind":
            raise ValueError(f"Run balance first or select an existing completed --work directory: {base}")
        if args.mode != "audit":
            stage(base, BALANCE, "balance")
            record(base / "started.json", {"inputs": observed, "job": "balance", "step": [1, 4]})
            solve(base, "balance", args)
        elif json.loads((base / "started.json").read_text())["inputs"] != observed or sha(base / "balance.inp") != observed["inputs/balance_s10.inp"]:
            raise ValueError("Equilibrium input differs from this release")
        verify_equilibrium(base, observed, args)
    receipt = json.loads(ready.read_text())
    if (receipt["inputs"] != observed or receipt["step"] != 4 or receipt["total_s"] != 3.2
            or receipt["audit_sha256"] != sha(base / "s10_equilibrium.json")
            or receipt["checkpoint_sha256"] != sha(base / "balance.rout")):
        raise ValueError("Equilibrium checkpoint/audit does not match the S10 model")
    if args.mode in ("balance", "audit"):
        print(f"Wind-start state: {base / 'balance.rout'}")
        return
    wind = args.wind_dir.resolve() if args.wind_dir else base.parent / "wind760"
    inputs = verify_files([INPUTS / n for n in WIND])
    stage(wind, WIND, "wind760")
    (wind / "wind760.rin").symlink_to(base / "balance.rout")
    record(wind / "started.json", {"inputs": inputs, "source_checkpoint": receipt, "step": [5, 17]})
    solve(wind, "wind760", args)
    from verify_wind import verify_wind
    result = verify_wind(wind / "wind760.sta", wind / "wind760.dat")
    record(wind / "wind_result.json", result)
    print(f"Wind response: {wind / 'wind_result.json'}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
