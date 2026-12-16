"""Bind the host-side DQ56 unit identity to the PID visible inside the worker."""

import os
from pathlib import Path
import re
from select import poll


CONTRACT = "atlas-dq56-ordinary-gate/v1"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def cgroup_path(identity):
    group = Path(identity["cgroup_path"])
    require(group.is_absolute() and group.as_posix() == identity["cgroup_path"] and ".." not in group.parts
            and group.name == identity["unit"] and re.fullmatch(r"atlas-dq56-[a-f0-9-]{36}\.service", group.name)
            and re.fullmatch(r"[a-f0-9]{32}", identity["invocation_id"])
            and re.fullmatch(r"[a-f0-9]{64}", identity["operation_sha256"]), "Identidad DQ56 divergente")
    return group


def _check_unit(identity, row):
    pid = str(identity["pid"])
    require(type(identity["pid"]) is int and identity["pid"] > 1 and row["MainPID"] == row["ExecMainPID"] == pid
            and row["ActiveState"] == "active" and row["ControlGroup"] == identity["cgroup_path"]
            and row["InvocationID"] == identity["invocation_id"]
            and row["Description"] == "Atlas DQ56 " + identity["operation_sha256"], "Unidad DQ56 sustituida")


def _process_fields(pid, check_members):
    descriptor = os.pidfd_open(pid)
    try:
        watcher = poll()
        watcher.register(descriptor)
        require(not watcher.poll(0) and check_members(), "El proceso dejó su cgroup")
        proc = os.open(Path("/proc") / str(pid), os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            require(not watcher.poll(0) and check_members(), "Cambió el proceso al abrir su procfs")
            with os.fdopen(os.open("status", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=proc)) as stream:
                fields = {name: value.split() for name, _, value in (line.partition(":") for line in stream)
                          if name in {"Pid", "PPid", "NSpid", "TracerPid"}}
        finally:
            os.close(proc)
        require(not watcher.poll(0) and check_members(), "Cambió el proceso al leer su identidad")
        return fields
    finally:
        os.close(descriptor)


def bind_worker(identity, read_unit, *, cgroups=Path("/sys/fs/cgroup"), traced=False, wrapped=False):
    """Produce the gate payload after StageLease is bound and MemoryGuard admits arm."""
    group = cgroup_path(identity)
    _check_unit(identity, read_unit(identity["unit"]))
    members = cgroups / group.relative_to("/") / "cgroup.procs"
    before = {int(pid) for pid in members.read_text().split()}
    unit_pid = identity["pid"]
    require(not (traced and wrapped) and len(before) == (3 if traced or wrapped else 2)
            and unit_pid in before and min(before) > 1,
            "Miembros de la unidad DQ56 divergentes")

    def check_members():
        return before == {int(pid) for pid in members.read_text().split()}

    fields = {pid: _process_fields(pid, check_members) for pid in before - {unit_pid}}
    worker_pid, = (pid for pid, row in fields.items() if row["NSpid"] == [str(pid), "1"])
    unit_trace = str(unit_pid) if traced else "0"
    launcher_pid = unit_pid
    if traced or wrapped:
        launcher_pid, = fields.keys() - {worker_pid}
        require(fields[launcher_pid] == {"Pid": [str(launcher_pid)], "PPid": [str(unit_pid)],
                                        "NSpid": [str(launcher_pid)], "TracerPid": [unit_trace]},
                "El lanzador no desciende del proceso principal propio")
    require(fields[worker_pid] == {"Pid": [str(worker_pid)], "PPid": [str(launcher_pid)],
                                  "NSpid": [str(worker_pid), "1"], "TracerPid": [unit_trace]}
            and check_members(), "El PID 1 no corresponde al hijo propio de la unidad DQ56")
    _check_unit(identity, read_unit(identity["unit"]))
    # Los workers existentes comprueban `pid` en su namespace. DQ56 conserva
    # la identidad exterior original para cierre y reconciliación.
    return {**identity, "contract": CONTRACT, "pid": 1, "host_unit_pid": unit_pid, "host_worker_pid": worker_pid}


def verify_worker(gate, operation_sha256):
    group = cgroup_path(gate)
    require(gate["contract"] == CONTRACT and gate["operation_sha256"] == operation_sha256
            and gate["pid"] == os.getpid() == 1 and os.readlink("/proc/self") == "1"
            and Path("/proc/self/cgroup").read_text().splitlines() == [f"0::{group}"]
            and all(type(gate[key]) is int and gate[key] > 1 for key in ("host_unit_pid", "host_worker_pid"))
            and gate["host_unit_pid"] != gate["host_worker_pid"], "Gate de worker DQ56 divergente")
