#!/usr/bin/env python3
"""Seal and run the protected successor using the recovered GB10 initialization."""

import argparse
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import importlib.util
import os
from pathlib import Path
from select import poll
import subprocess
import sys
from time import monotonic, monotonic_ns, sleep
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.run_ordinary_dialoguevpr import approval, bound, load_scope, run
from scripts.run_ordinary_dialoguevpr_successor import read, verify, verify_photo_inventory, wire
from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
from src.tfg_phase0.dialogue_text_blocks import digest
from src.tfg_phase0.dq56_ordinary_gate import bind_worker, require
from src.tfg_phase0.pgx_native_control_candidate import own_gpu_fds
from src.tfg_phase0.pgx_supervisor_dispatch import decode, expiry


def build_bootstrap(previous, target):
    source = bound(previous["successor"]["bootstrap"]).read_text()
    original = '    bind(Path(f"/proc/{pid}"), proc / str(pid), tree=True)\n'
    updated = original + '    bind(Path(f"/proc/{pid}/task"), proc / str(pid) / "task", tree=True, write=True)\n'
    require(source.count(original) == 1, "Vista reducida de procfs divergente")
    source = source.replace(original, updated)
    marker = '    process_view(root)\n'
    metadata = '''    if plan["devices"]:
        for name in ("proc/devices", "proc/driver/nvidia/params", "proc/sys/vm/mmap_min_addr",
                     "sys/devices/system/memory/block_size_bytes", "sys/devices/system/cpu/online",
                     "sys/devices/system/cpu/possible", "sys/devices/system/cpu/present",
                     "sys/module/nvidia/initstate", "sys/module/nvidia_uvm/initstate",
                     "usr/share/nvidia/nvidia-application-profiles-580.173.02-rc"):
            source = Path("/") / name
            bind(source.resolve(strict=True), root / name)
        bind(Path("/sys/devices/system/node"), root / "sys/devices/system/node", tree=True)
        for gpu in Path("/proc/driver/nvidia/gpus").iterdir():
            name = Path("sys/bus/pci/devices") / gpu.name / "numa_node"
            source = Path("/") / name
            bind(source.resolve(strict=True), root / name)
'''
    require(source.count(marker) == 1, "Montaje de metadatos divergente")
    source = source.replace(marker, marker + metadata)
    compile(source, str(target), "exec")
    with target.open("x", encoding="utf-8") as file:
        file.write(source)
    return binding(target)


def build_scope(predecessor, predecessor_sha, receipt, workspace):
    previous = load_scope(predecessor, predecessor_sha)
    probe = decode(receipt.read_bytes())
    require(probe["status"] == "SUCCEEDED" and probe["initialization_calls"] == 1
            and probe["device"] == "NVIDIA GB10" and probe["capability"] == [12, 1]
            and probe["model_loads"] == probe["tokens"] == 0, "Falta la recuperación de CUDA")
    archive = receipt.parents[1]
    terminal = archive / "state" / probe["operation_sha256"] / "decision.json"
    decision = decode(terminal.read_bytes())
    require(decision["terminal"]["driver_probe"] == probe and decision["postflight"]["resource_release_verified"],
            "Falta el postflight de recuperación CUDA")
    workspace.mkdir(mode=0o700)
    bootstrap = build_bootstrap(previous, workspace / "pgx_mount_worker.py")
    scope = deepcopy(previous)
    settings = read(previous["mount_configuration"])
    settings.update(bootstrap_sha256=bootstrap["sha256"], packets=str(workspace / "packets"))
    mounts = workspace / "mounts.json"
    write_once(mounts, settings)
    scope["mount_configuration"] = binding(mounts)
    proofs = {}
    for profile in settings["profiles"]:
        output = workspace / (profile + "-import.json")
        subprocess.run((sys.executable, "-B", str(ROOT / "scripts/check_ordinary_mounted_imports.py"),
                        str(predecessor), bootstrap["path"], profile, str(output)), check=True, timeout=100)
        proofs[profile] = binding(output)
    scope["successor"].update(bootstrap=bootstrap, previous_scope=binding(predecessor), import_receipts=proofs)
    scope["workspace"] = str(workspace)
    recovery = {"probe": binding(receipt), "postflight": binding(terminal), "mounts": scope["mount_configuration"],
                "bootstrap": bootstrap, "profile_imports": proofs, "previous_custody": scope["local_custody"],
                "archived_dialogue_helper": binding(Path(scope["native_root"]) / "scripts/run_dq_flexible_concise.py")}
    custody = {**read(previous["local_custody"]), "cuda_recovery": recovery}
    write_once(workspace / "local-custody.json", custody)
    scope["local_custody"] = binding(workspace / "local-custody.json")
    op = str(uuid4())
    packet = read(previous["e0_packet"])
    packet["expected"]["operation_id"] = op
    packet["plan"].update(operation_id=op, operation_sha256=digest(packet["expected"]))
    write_once(workspace / "e0.pending.json", packet)
    scope["e0_packet"] = binding(workspace / "e0.pending.json")
    scope["e0_operation"]["operation_id"] = op
    scope["coordinator"]["fixed_inputs"].update(native_scope=scope["e0_packet"]["sha256"],
        e0_native_plan=digest(packet["plan"]), custody_receipt=scope["local_custody"]["sha256"])
    scope["code"].extend([bootstrap, binding(Path(__file__).resolve()),
                         binding(ROOT / "scripts/run_ordinary_dq56_probe.py"),
                         binding(ROOT / "src/tfg_phase0/dq56_ordinary_gate.py")])
    path = workspace / "scope.json"
    write_once(path, scope)
    sealed = binding(path)
    verify(path, sealed["sha256"])
    print(sealed["sha256"], flush=True)


@contextmanager
def controlled_host(occupancy, end, *, mounted_worker=True):
    """Bind the archived DQ56 port to count-only telemetry in this controller."""
    from scripts import pgx_native_qwen as qwen
    from scripts.dq56_host_close import host

    argv = qwen.mounted_argv
    originals = host._sample, host._cuda_pids, host._other_pipeline_absent, host.ollama_models, host.GB10HostPort.arm
    armed_workers = {}

    def idle():
        return datetime.now(timezone.utc) < end and occupancy.count() == 0

    def veto():
        return [] if idle() else ["aggregate_occupancy_or_expiry"]

    def sample(group=None):
        row = dict(host.ProcSampleProvider().sample(target_pid=None, stage=None))
        require(all(key in row["vmstat"] for key in host.COUNTERS), "Telemetría global incompleta")
        count = occupancy.count()
        initial_count = count
        own = False
        target = armed_workers.get(group)
        worker_alive = None
        if target is not None:
            pid, _, watcher = target
            worker_alive = not bool(watcher.poll(0))
            if count == 1:
                if worker_alive:
                    try:
                        own = own_gpu_fds(group, host.CGROUPS, pid, alive=lambda: not watcher.poll(0))
                    except (FileNotFoundError, ProcessLookupError):
                        pass  # El worker puede cerrar entre las lecturas de procfs.
                if not own:
                    count = occupancy.count()
            worker_alive = not bool(watcher.poll(0))
        row.update(monotonic_ns=monotonic_ns(), compute_context_count=count, own_device_descriptors=own,
                   own_worker_alive=worker_alive, initial_compute_context_count=initial_count,
                   cuda=["aggregate_occupancy"] if count > int(own) else [], ollama=[])
        return row

    def private_argv(document, fingerprint):
        command = argv(document, fingerprint)
        position = command.index("--ipc") + 1
        return [*command[:position], "--pid", "--kill-child=SIGKILL", "--mount-proc", *command[position:]]

    def track(identity, pid):
        descriptor = os.pidfd_open(pid)
        watcher = poll()
        watcher.register(descriptor)
        armed_workers[identity["cgroup_path"]] = (pid, descriptor, watcher)
        require(not watcher.poll(0), "El PID propio terminó antes de abrir el gate")

    def arm(port, identity):
        port._ours(identity)
        members = host.CGROUPS / identity["cgroup_path"].lstrip("/") / "cgroup.procs"
        if not mounted_worker:
            pid = identity["pid"]
            require({int(row) for row in members.read_text().split()} == {pid}
                    and host._cgroup(pid) == identity["cgroup_path"], "Unidad propia de refinamiento divergente")
            track(identity, pid)
            return originals[-1](port, identity)
        wrapped = port.close_wrapper
        deadline = monotonic() + 2
        while len(members.read_text().split()) < (3 if wrapped else 2) and monotonic() < deadline:
            sleep(0.05)
        gate = bind_worker(identity, host._unit, wrapped=wrapped)
        snapshot, guard = port._monitor_memory(identity)
        if guard["memory_guard"] == "OK":
            require(not snapshot["cuda"] and idle(), "Cambió el estado de GB10 antes de abrir el gate")
            track(identity, gate["host_worker_pid"])
            host.publish(port.control / "armed", host.native_bytes(gate))
            port.arm_failure = None

    host._sample, host._cuda_pids, host._other_pipeline_absent, host.ollama_models = sample, veto, idle, veto
    host.GB10HostPort.arm = arm
    if mounted_worker:
        qwen.mounted_argv = private_argv
    try:
        yield
    finally:
        host._sample, host._cuda_pids, host._other_pipeline_absent, host.ollama_models, host.GB10HostPort.arm = originals
        qwen.mounted_argv = argv
        for _, descriptor, _ in armed_workers.values():
            os.close(descriptor)


def execute(path, seal, instruction, check):
    scope = verify(path, seal)
    custody = read(scope["local_custody"])["cuda_recovery"]
    for asset in (custody["probe"], custody["postflight"]):
        bound(asset)
    wire(scope)
    verify_photo_inventory(scope)
    import backend.atlas_api
    from src import tfg_phase0

    require(Path(backend.atlas_api.__file__).resolve().is_relative_to(ROOT / "backend"), "Backend fuera del proyecto")
    native = Path(scope["native_root"])
    sys.path.append(str(native))
    tfg_phase0.__path__.append(str(native / "src/tfg_phase0"))
    # El auxiliar archivado conserva el contrato de generación empleado por
    # el controlador de desarrollo. Los adaptadores PGX proceden del proyecto.
    name = "scripts.run_dq_flexible_concise"
    spec = importlib.util.spec_from_file_location(name, bound(custody["archived_dialogue_helper"]))
    require(name not in sys.modules, "Auxiliar de DialogueVPR importado antes del sellado")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    from backend.atlas_api import dialogue_ordinary

    require(Path(dialogue_ordinary.__file__).resolve().is_relative_to(ROOT / "backend"), "Controlador fuera del proyecto")
    if check:
        print("CHECK_OK", seal, flush=True)
        return 0
    authority_path = path.parent / "authorization.operator.json"
    now = datetime.now(timezone.utc)
    end = now + timedelta(seconds=scope["budget"]["session_window_seconds"])
    if not authority_path.exists():
        write_once(path.parent / "authority-source.json", {"instruction": binding(instruction),
                   "starts_at": now.isoformat(), "expires_at": end.isoformat(), "uses": "GB10 development"})
        write_once(authority_path, {"approved": True, "scope_sha256": seal,
                   "session_id": scope["coordinator"]["session_id"], "expires_at": end.isoformat()})
    permission = approval(authority_path, scope, seal)
    with ComputeOccupancy() as occupancy, controlled_host(occupancy, expiry(permission["expires_at"])):
        require(occupancy.count() == 0, "GB10 ocupada al abrir la trayectoria")
        return run(scope, permission)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=lambda path: Path(path).resolve(strict=True))
    parser.add_argument("sha256")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", nargs=2, metavar=("DRIVER_RECEIPT", "WORKSPACE"), type=lambda path: Path(path).resolve())
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--authority", type=lambda path: Path(path).resolve(strict=True))
    args = parser.parse_args()
    os.umask(0o077)
    if args.prepare:
        build_scope(args.scope, args.sha256, *args.prepare)
    else:
        raise SystemExit(execute(args.scope, args.sha256, args.authority, args.check))
