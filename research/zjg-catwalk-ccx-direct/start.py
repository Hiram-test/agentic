#!/usr/bin/env python3
"""Prepare the transferred S10 state and run 760 s of nonlinear direct wind response."""
import argparse
from contextlib import nullcontext
import fcntl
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

BASE = Path(__file__).resolve().parent
GIB = 1024 ** 3
SOLVER = "ccx_2.24_combined_guarded"
SOLVER_SHA = "0dc08604f01e6a5cbd9c0dfca81a73d01f27de1498344a22cc892ce600109522"
S10 = {
    "S10_model.inp": "3a147a085185407b3fa037f00e50f57fc77622fd7a3b9ae8e92ae85426cf2b24",
    "S10_prestress.inp": "fb8e9d1c743cac5cc41aa0d3e01064012d2af2c2144550ec30c879ee185d6760",
}
JOBS = {"head": [*S10, "direct_loads.inp", "direct_head_amplitudes.inp", "direct_head.inp"],
        "tail": ["direct_tail_amplitudes.inp", "direct_tail.inp"]}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def record(path, contents):
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as tmp:
        json.dump(contents, tmp, indent=2, ensure_ascii=False)
        tmp.write("\n")
    Path(tmp.name).replace(path)


def check_file(path, expected):
    if not path.is_file() or digest(path) != expected:
        raise ValueError(f"SHA-256 check failed: {path}")


def prepare(work):
    from prepare_direct import prepare as prepare_wind
    cache = work / "prepared"
    cache.mkdir(exist_ok=True)
    necessary = ["bin/" + SOLVER, "bin/libccx_paged_alloc_hybrid.so", "bin/heap_zero_reclaim.py",
                 "inputs/ZJG_CCX_NL_loads.inp", "inputs/wind760.inp",
                 "rebuild/ZJG_CCX_NL_model.inp", "rebuild/s10_data.zip"]
    if (not all((BASE / name).is_file() for name in necessary) or
            not any((BASE / name).is_file() for name in ("rebuild/wind.inp.xz", "inputs/ZJG_CCX_NL_wind.inp"))):
        from fetch_assets import ensure_assets
        ensure_assets(BASE)
    check_file(BASE / "bin" / SOLVER, SOLVER_SHA)
    check_file(BASE / "bin/libccx_paged_alloc_hybrid.so",
               "47184d1c8a7307c456c0b8d2fe3baec8b04d0ef415b2131a235f7c11e402b5b6")
    if not all((cache / name).is_file() for name in S10):
        print("Preparing transferred S10 geometry, cable forces and beam stress.", flush=True)
        subprocess.run([sys.executable, str(BASE / "rebuild/build_s10.py"), "--model",
                        str(BASE / "rebuild/ZJG_CCX_NL_model.inp"), "--checkpoint",
                        str(BASE / "rebuild/s10_data.zip"), "--output", str(cache)], check=True)
    for name, sha in S10.items():
        check_file(cache / name, sha)
    expected = read_json(BASE / "validation/direct_inputs.json")
    if not (cache / "direct_inputs.json").is_file():
        print("Preparing 2,550 direct-wind channels.", flush=True)
        prepare_wind(BASE, cache)
    if read_json(cache / "direct_inputs.json") != expected:
        raise ValueError(f"Direct wind manifest differs from the delivered model: {cache}")
    for name, identity in expected["files"].items():
        check_file(cache / name, identity["sha256"])
    return cache


def memory_limits():
    total = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    available = total
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            available = int(line.split()[1]) * 1024
    for root_path, limit_name, used_name in (
            ("/sys/fs/cgroup", "memory.max", "memory.current"),
            ("/sys/fs/cgroup/memory", "memory.limit_in_bytes", "memory.usage_in_bytes")):
        root = Path(root_path)
        paths = {root}
        for line in Path("/proc/self/cgroup").read_text().splitlines():
            _, controllers, location = line.split(":", 2)
            if controllers == "" or "memory" in controllers.split(","):
                parts = Path(location.lstrip("/")).parts
                paths.update(root.joinpath(*parts[:n]) for n in range(1, len(parts) + 1))
        for path in paths:
            try:
                limit = int((path / limit_name).read_text())
                used = int((path / used_name).read_text())
            except (OSError, ValueError):
                continue
            if limit > 0:
                total = min(total, limit)
                available = min(available, max(0, limit - used))
    return total, available


def positive_env(env, name, default):
    value = int(env.get(name, default))
    if value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    env[name] = str(value)


def solver_config(work, heap_parent):
    total, avail = memory_limits()
    low = min(total, avail) < 32 * GIB
    cpus = len(os.sched_getaffinity(0))
    env = os.environ.copy()
    for name in ("CCX_GRAPH_UNIQUE", "CCX_ELEMENT_GRAPH_UNION", "CCX_COPY_EQUAL_SKIP",
                 "CCX_SPARSE_OFFSET_CACHE", "CCX_MASTRUCT_CACHE"):
        env.setdefault(name, "1")
    defaults = {"CCX_MASTRUCT_CACHE_MAX_BYTES": 4 * GIB,
                "CCX_MASTRUCT_CACHE_COMPRESSED_MAX_BYTES": GIB, "OMP_NUM_THREADS": min(cpus, 2),
                "CCX_NPROC_RESULTS": min(cpus, 2), "CCX_NPROC_STIFFNESS": min(cpus, 2 if low else 8),
                "CCX_NPROC_EQUATION_SOLVER": 1, "OPENBLAS_NUM_THREADS": 1}
    for name, value in defaults.items():
        positive_env(env, name, value)
    env.setdefault("MALLOC_MMAP_THRESHOLD_", "131072")
    env["GFORTRAN_UNBUFFERED_PRECONNECTED"] = "y"
    env["GFORTRAN_UNBUFFERED_ALL"] = "y"
    for name in ("CCX_REACTION_REQUEST", "CCX_REACTION_OUTPUT"):
        env.pop(name, None)
    if heap_parent is not None or low:
        heap_parent = heap_parent or (work / "heap")
        heap_parent.mkdir(parents=True, exist_ok=True)
        positive_env(env, "CCX_PAGED_MIN_BYTES", 2**20)
        budget = min(5 * GIB, total * 42 // 100, avail * 68 // 100)
        budget -= budget % (64 * 2**20)
        # Zero is valid for the allocator and puts all qualifying arrays on disk.
        budget = int(env.get("CCX_PAGED_ANON_BUDGET_BYTES", budget))
        if budget < 0:
            raise ValueError("CCX_PAGED_ANON_BUDGET_BYTES must be nonnegative")
        env["CCX_PAGED_ANON_BUDGET_BYTES"] = str(budget)
        # LD_PRELOAD splits on spaces even inside a filename. The library search path does not.
        search_path = env.get("LD_LIBRARY_PATH")
        env["LD_LIBRARY_PATH"] = str(BASE / "bin") + (os.pathsep + search_path if search_path else "")
        preload = "libccx_paged_alloc_hybrid.so"
        env["LD_PRELOAD"] = " ".join([preload, env.get("LD_PRELOAD", "")]).strip()
    return env, heap_parent


def last_lines(path):
    if not path.is_file():
        return []
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 65536))
        return stream.read().decode("utf-8", errors="replace").splitlines()


def finished(folder):
    return any("Job finished" in line for line in last_lines(folder / "solver.log"))


def status(work):
    if (work / "completed.json").is_file():
        print((work / "completed.json").read_text(), end="")
        return
    for stage in JOBS:
        folder = work / stage
        name = "direct_" + stage
        rows = (line.split() for line in reversed(last_lines(folder / (name + ".sta"))))
        row = next((r for r in rows if len(r) == 7 and all(t.isdigit() for t in r[:4])), None)
        if row:
            print(f"{stage}: accepted step {row[0]}, increment {row[1]}, total wind time {row[4]} s")
        elif folder.exists():
            print(f"{stage}: no accepted increment yet")
        log_lines = [line.strip() for line in last_lines(folder / "solver.log") if line.strip()]
        host = folder / "host_status.json"
        if host.is_file():
            data = read_json(host)
            print(f"elapsed {data['elapsed_s']:.1f} s, peak RSS {data['peak_rss_bytes'] / GIB:.2f} GiB, "
                  f"free heap disk {data['heap_free_bytes'] / GIB:.2f} GiB")
        if log_lines:
            print(f"{folder / 'solver.log'}  {log_lines[-1]}")
    if not any((work / stage).exists() for stage in JOBS):
        print(f"No solver output yet in {work}")


def run_solver(folder, name, env, heap_parent, lock_fd):
    binary = BASE / "bin" / SOLVER
    if not os.access(binary, os.X_OK):
        binary.chmod(binary.stat().st_mode | 0o100)
    scratch = tempfile.TemporaryDirectory(dir=heap_parent, prefix="ccx_heap_") if heap_parent else nullcontext()
    with scratch as heap, (folder / "solver.log").open("xb") as log:
        env = env.copy()
        if heap:
            env["CCX_PAGED_DIR"] = heap
        print(f"Running {name}. Log {folder / 'solver.log'}, disk heap {heap}, "
              f"assembly threads {env['CCX_NPROC_STIFFNESS']}.", flush=True)
        command = [str(binary), "-i", name]
        if shutil.which("stdbuf"):
            command = ["stdbuf", "-oL", "-eL", *command]
        proc = subprocess.Popen(command, cwd=folder, env=env, stdout=log,
                                stderr=subprocess.STDOUT, start_new_session=True, pass_fds=(lock_fd,))
        try:
            start = time.monotonic()
            last_reclaim = last_record = 0.
            metrics = {"pid": proc.pid, "elapsed_s": 0., "peak_rss_bytes": 0,
                       "heap_minimum_free_bytes": shutil.disk_usage(heap or folder).free,
                       "heap_directory": str(heap) if heap else None,
                       "anon_budget_bytes": int(env.get("CCX_PAGED_ANON_BUDGET_BYTES", 0)) if heap else None,
                       "threads": int(env["CCX_NPROC_STIFFNESS"])}
            metrics["heap_free_bytes"] = metrics["heap_minimum_free_bytes"]
            while True:
                child, status_code, usage = os.wait4(proc.pid, os.WNOHANG)
                if child:
                    proc.returncode = os.waitstatus_to_exitcode(status_code)
                    metrics["peak_rss_bytes"] = max(metrics["peak_rss_bytes"], usage.ru_maxrss * 1024)
                    break
                free = shutil.disk_usage(heap or folder).free
                metrics["heap_free_bytes"] = free
                metrics["heap_minimum_free_bytes"] = min(free, metrics["heap_minimum_free_bytes"])
                metrics["elapsed_s"] = round(time.monotonic() - start, 1)
                try:
                    for line in Path(f"/proc/{proc.pid}/status").read_text().splitlines():
                        if line.startswith("VmHWM:"):
                            metrics["peak_rss_bytes"] = max(metrics["peak_rss_bytes"], int(line.split()[1]) * 1024)
                            break
                except OSError:
                    pass
                if time.monotonic() - last_record >= 10:
                    record(folder / "host_status.json", metrics)
                    last_record = time.monotonic()
                if heap and free < 3 * GIB and time.monotonic() - last_reclaim > 60:
                    sys.path.insert(0, str(BASE / "bin"))
                    from heap_zero_reclaim import reclaim_zero_heap
                    record(folder / "heap_reclaim.json", reclaim_zero_heap(proc.pid, heap, max_pause_s=45, file_timeout_s=30))
                    last_reclaim = time.monotonic()
                for volume in (folder, heap) if heap else (folder,):
                    if shutil.disk_usage(volume).free < GIB // 2:
                        raise RuntimeError(f"Less than 512 MiB free on {volume}")
                time.sleep(1)
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid, signal.SIGTERM)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
            metrics["elapsed_s"] = round(time.monotonic() - start, 1)
            metrics["returncode"] = proc.returncode
            record(folder / "host_status.json", metrics)
        if proc.returncode or not finished(folder):
            raise RuntimeError(f"CCX exited {proc.returncode}. See {folder / 'solver.log'}")


def stage_job(work, cache, stage, retry, head_restart_sha):
    folder = work / stage
    sources = {name: cache / name for name in JOBS[stage]}
    if stage == "tail":
        sources["direct_tail.rin"] = work / "head/direct_head.rout"
    if folder.exists():
        for name, source in sources.items():
            path = folder / name
            if not path.is_file() or not (path.samefile(source) or digest(path) == digest(source)):
                raise ValueError(f"Existing job input differs or is missing: {path}. Select another --work-dir.")
        if finished(folder):
            if stage == "tail" and (not (folder / "restart_input.json").is_file() or
                                    read_json(folder / "restart_input.json")["sha256"] != head_restart_sha):
                raise ValueError(f"Existing tail output does not match the verified head checkpoint in {work}")
            return folder, False
        if any(p.name not in sources for p in folder.iterdir()):
            if not retry:
                raise ValueError(f"Partial job in {folder}. Use --retry to preserve it and rerun this stage.")
            archived = folder.with_name(f"{stage}.partial.{time.time_ns()}")
            folder.rename(archived)
            print(f"Preserved partial job in {archived}", flush=True)
    if not folder.exists():
        folder.mkdir()
        for name, source in sources.items():
            (folder / name).symlink_to(os.path.relpath(source, folder))
    if stage == "tail":
        record(folder / "restart_input.json", {"sha256": head_restart_sha})
    return folder, True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("all", "prepare", "status"), nargs="?", default="all")
    parser.add_argument("--work-dir", "--work", type=Path, default=BASE / "ccx_direct_runs")
    parser.add_argument("--heap-dir", type=Path, help="Disk-backed allocation directory. Automatically enabled below 32 GiB.")
    parser.add_argument("--retry", action="store_true", help="Archive an incomplete job before retrying its stage.")
    args = parser.parse_args()
    work = args.work_dir.resolve()
    if args.mode == "status":
        status(work)
        return
    if not sys.platform.startswith("linux") or os.uname().machine not in ("x86_64", "amd64"):
        parser.error("The bundled CCX binary and paged allocator require Linux x86-64.")
    work.mkdir(parents=True, exist_ok=True)
    with (work / ".active-full-job").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f"Another direct run owns {work}. Use status to inspect it.") from None
        cache = prepare(work)
        if args.mode == "prepare":
            print(f"Verified S10 and direct wind inputs in {cache}")
            return
        from verify_wind import MONITOR_NODES, _verify_dat
        from verify_wind_direct import _check_steps, verify_direct
        env, heap_parent = solver_config(work, args.heap_dir.resolve() if args.heap_dir else None)
        head_restart_sha = None
        for stage in JOBS:
            folder, launch = stage_job(work, cache, stage, args.retry, head_restart_sha)
            name = "direct_" + stage
            if launch:
                run_solver(folder, name, env, heap_parent, lock.fileno())
            if stage == "head":
                _check_steps(folder / (name + ".sta"), (1,), 0., {1:60.})
                _verify_dat(folder / (name + ".dat"), "CW_MONITOR", MONITOR_NODES, 0., .025, 2400)
                restart = folder / (name + ".rout")
                if not restart.is_file() or not restart.stat().st_size:
                    raise ValueError(f"Missing step-1 restart: {restart}")
                head_restart_sha = digest(restart)
                receipt = folder / "checkpoint.json"
                expected = {"sha256": head_restart_sha, "bytes": restart.stat().st_size}
                if receipt.exists() and read_json(receipt) != expected:
                    raise ValueError(f"Step-1 checkpoint differs from its verified receipt: {restart}")
                if not receipt.exists():
                    record(receipt, expected)
        first = work / "head/direct_head"
        last = work / "tail/direct_tail"
        result = verify_direct(first.with_suffix(".sta"), first.with_suffix(".dat"),
                               last.with_suffix(".sta"), last.with_suffix(".dat"))
        record(work / "completed.json", result)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    def terminate(signum, frame):
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, terminate)
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
