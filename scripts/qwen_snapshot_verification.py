"""Verificación Qwen CPU y métricas de fase, sin importar el modelo."""

from pathlib import Path
import mmap
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))

from scripts.dq_pilot32_e0_contract import MODEL, require, verify_snapshot
from scripts.run_dq_cpu_worker import BLOCK_BYTES, _resident_pages, hash_checkpoint_file
from src.tfg_phase0.f5_text_transform import hash_tree_manifest

VMLINUX_COUNTERS = ("pgfault", "pgmajfault", "pswpin", "pswpout", "pgscan_direct",
                   "pgsteal_direct", "pgscan_kswapd", "pgsteal_kswapd", "oom_kill")


def resident_shards(root):
    result = {}
    for path in sorted(root.glob("*.safetensors")):
        try:
            with path.open("rb") as stream:
                size = path.stat().st_size
                result[path.name] = {
                    "resident_pages": _resident_pages(stream, size),
                    "total_pages": (size + mmap.PAGESIZE - 1) // mmap.PAGESIZE,
                    "page_bytes": mmap.PAGESIZE,
                }
        except OSError:
            result[path.name] = None
    return result


def _read(path):
    try:
        return path.read_text().strip()
    except OSError:
        return None


def _selected(path, names, separator):
    text = _read(path)
    if text is None:
        return None
    return {key: value.strip() for line in text.splitlines()
            for key, _, value in (line.partition(separator),) if key in names}


def phase_resources():
    proc = Path("/proc/self")
    stat = _read(proc / "stat")
    fields = stat.rpartition(") ")[2].split() if stat is not None else []
    relative = next((line[3:] for line in (_read(proc / "cgroup") or "").splitlines()
                     if line.startswith("0::")), None)
    group = Path("/sys/fs/cgroup") / relative.lstrip("/") if relative is not None else None
    mem = None if group is None else {
        name: _read(group / name) for name in ("memory.current", "memory.peak", "memory.events",
           "memory.swap.current", "memory.pressure", "memory.stat", "io.stat")
    }
    return {
        "monotonic_ns": time.monotonic_ns(),
        "status": _selected(proc / "status", ("VmRSS", "Threads"), ":"),
        "smaps_rollup": _selected(proc / "smaps_rollup", ("Rss", "Pss", "Pss_Anon", "Pss_File"), ":"),
        "minor_faults": int(fields[7]) if len(fields) > 9 else None,
        "major_faults": int(fields[9]) if len(fields) > 9 else None,
        "io": _selected(proc / "io", ("read_bytes", "rchar"), ":"),
        "host_psi": _read(Path("/proc/pressure/memory")),
        "host_memory": _selected(Path("/proc/meminfo"), ("MemAvailable", "Cached", "SwapFree"), ":"),
        "host_vmstat": _selected(Path("/proc/vmstat"), VMLINUX_COUNTERS, " "),
        "cgroup": mem,
    }


def verify_qwen_snapshot(root, *, strategy="RWF_DONTCACHE", on_file=None):
    require(strategy in ("RWF_DONTCACHE", "buffered"), "lector de Qwen desconocido")
    verify_snapshot(root, full=False)
    initial = resident_shards(root)
    buffer = bytearray(BLOCK_BYTES) if strategy == "RWF_DONTCACHE" else None
    files = []
    started = time.monotonic_ns()

    def read_file(path, size):
        return hash_checkpoint_file(path, size, buffer, dropbehind_required=True)

    def report(row):
        files.append(row)
        if on_file is not None:
            on_file(row)

    manifest = hash_tree_manifest(root, read_file=read_file if buffer is not None else None, report=report)
    duration = time.monotonic_ns() - started
    final = resident_shards(root)
    require(manifest == MODEL["artifact_manifest_sha256"], "manifiesto SHA-256 del checkpoint de Qwen divergente")
    return {
        "strategy": strategy, "block_bytes": BLOCK_BYTES, "manifest_sha256": manifest, "files": files,
        "bytes_verified": sum(row["size"] for row in files), "verification_ns": duration,
        "residency_before": initial, "residency_after": final, "model_loads": 0, "generate_calls": 0,
    }


def comparison_worker(control, pending):
    from research.dq_pilot_cpu_resident import deny_sockets, verify_sandbox
    from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read
    from scripts.run_dq_cpu_worker import Status, wait_for_arm

    verify_sandbox()
    deny_sockets()
    packet = read(pending)
    plan, expected = packet["plan"], packet["expected"]
    operation_sha = digest(expected)
    require(digest(plan) == packet["plan_sha256"] and plan["operation_sha256"] == operation_sha
            and file_digest(Path(__file__).read_bytes()) == plan["files"]["worker"]
            and expected["readers"] == ["RWF_DONTCACHE", "buffered"], "operación de verificación divergente")
    require(not {"torch", "transformers"} & sys.modules.keys(), "se importó el runtime del modelo")
    wait_for_arm(control, operation_sha)
    checkpoint = Path(expected["checkpoint"])
    initial = None
    status = Status(control, operation_sha)
    for index, strategy in enumerate(expected["readers"]):
        prefix = "B" if index == 0 else "A"
        before = phase_resources()
        residence = resident_shards(checkpoint)
        if index == 0:
            initial = residence
        elif residence != initial or any(not row or row["resident_pages"] is None for row in initial.values()):
            publish(control / "A-skipped.json", native_bytes({"reason": "residencia inicial no equivalente",
                    "B_initial": initial, "A_initial": residence, "resources": before}))
            break

        status.emit("CHECKPOINT_VERIFICATION", {"reader": prefix, "event": "started"})

        def progress(row):
            status.emit("CHECKPOINT_VERIFICATION", {"reader": prefix, "event": "file_verified", **row})
            publish(control / f"{prefix}-{len(completed):02d}-file.json", native_bytes(row))
            completed.append(row)

        completed = []
        report = verify_qwen_snapshot(checkpoint, strategy=strategy, on_file=progress)
        publish(control / f"{prefix}-receipt.json", native_bytes({
            **report, "resources_before": before, "resources_after": phase_resources(),
            "operation_sha256": operation_sha,
        }))
        status.emit("CHECKPOINT_VERIFICATION", {"reader": prefix, "event": "complete"})


if __name__ == "__main__":
    comparison_worker(Path(sys.argv[1]), Path(sys.argv[2]))
