"""Paralelismo provisional de Qwen textual en H26 y telemetría de CPU."""

import os
from pathlib import Path
import time

from research.dq_pilot_iterative_controller_v1 import digest

H26_SESSION_ID = "7ba87f0f-d712-4e4b-8b3b-dc0f9f589224"
PARALLELISM = {
    "intra_op": 8,
    "inter_op": 1,
    "env": {
        "OMP_NUM_THREADS": "8",
        "OMP_THREAD_LIMIT": "8",
        "OMP_DYNAMIC": "FALSE",
        "MKL_NUM_THREADS": "8",
        "MKL_DYNAMIC": "FALSE",
        "OPENBLAS_NUM_THREADS": "8",
    },
}
CONFIG_SHA256 = digest({
    "profile": "qwen_cpu", "version": 2, "device": "cpu", "dtype": "bfloat16",
    "parallelism": PARALLELISM,
})


def h26_parallelism_applies(session_id, stage, component):
    return (session_id == f"dq-iterative-{H26_SESSION_ID}"
            and stage in ("E0", "E1", "E2", "E3") and component == "qwen")


def apply_parallelism(torch, config):
    if any(os.environ.get(key) != value for key, value in config["env"].items()):
        raise ValueError("entorno de paralelismo Qwen divergente")
    torch.set_num_threads(config["intra_op"])
    torch.set_num_interop_threads(config["inter_op"])
    effective = {"intra_op": torch.get_num_threads(), "inter_op": torch.get_num_interop_threads()}
    if any(effective[key] != config[key] for key in effective):
        raise ValueError("paralelismo efectivo de Qwen divergente")
    return effective


def _read(path):
    try:
        return path.read_text()
    except OSError:
        return ""


def _fields(path, keys):
    return {key: value.strip() for line in _read(path).splitlines()
            for key, _, value in (line.partition(":"),) if key in keys}


def _stat(path):
    return _read(path).rpartition(") ")[2].split()


def sample_worker_cpu(pid, previous=None, *, lightweight=False):
    """Datos opcionales, tomados en paralelo a la sonda de seguridad."""
    started = time.monotonic_ns()
    root = Path(f"/proc/{pid}")
    fields = _stat(root / "stat")
    try:
        tasks = list((root / "task").iterdir())
    except OSError:
        tasks = []
    ticks = {}
    deadline = started + 20_000_000
    for task in tasks:
        if time.monotonic_ns() >= deadline:
            break
        row = _stat(task / "stat")
        if len(row) > 19:
            ticks[task.name] = [int(row[19]), int(row[11]) + int(row[12])]
    old_ticks = previous["thread_ticks"] if previous and len(fields) > 19 and previous["process_start_ticks"] == int(fields[19]) else {}
    changes = {tid: count - old_ticks[tid][1]
               for tid, (birth, count) in ticks.items()
               if tid in old_ticks and old_ticks[tid][0] == birth and count >= old_ticks[tid][1]}
    status = _fields(root / "status", {"VmRSS", "Threads", "Cpus_allowed_list"})
    pss = _fields(root / "smaps_rollup", {"Pss", "Pss_Anon", "Pss_File"}) if not lightweight and time.monotonic_ns() < deadline else {}
    io = {} if lightweight else _fields(root / "io", {"read_bytes", "rchar"})
    return {
        "pid": pid, "sampled_from_monotonic_ns": started, "sampled_until_monotonic_ns": time.monotonic_ns(),
        "process_start_ticks": int(fields[19]) if len(fields) > 19 else None,
        "minor_faults": int(fields[7]) if len(fields) > 9 else None,
        "major_faults": int(fields[9]) if len(fields) > 9 else None,
        "status": status,
        "pss_kib": {key: int(value.split()[0]) for key, value in pss.items()},
        "io_bytes": {key: int(value) for key, value in io.items()},
        "thread_ticks": ticks, "delta_thread_ticks": changes,
        "threads_with_cpu_time": sum(delta > 0 for delta in changes.values()) if changes else None,
        "cpu_activity_reference_ns": previous["sampled_from_monotonic_ns"] if changes else None,
        "clock_ticks_per_second": os.sysconf("SC_CLK_TCK"),
        "threads_sampled": len(ticks), "threads_seen": len(tasks),
    }
