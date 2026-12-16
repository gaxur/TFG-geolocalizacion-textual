#!/usr/bin/env python3
"""Run the sealed CUDA-only probe with the historical DQ56 supervisor."""

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
from subprocess import run as invoke
import sys
from tempfile import TemporaryDirectory
from time import monotonic, monotonic_ns, sleep


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.dq56_ordinary_driver_probe import BUDGET, CONTRACT, write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.run_ordinary_dialoguevpr import bound, load_scope
from src.tfg_phase0.dq56_ordinary_boundary import private_pid_argv
from src.tfg_phase0.dq56_ordinary_gate import bind_worker, require
from src.tfg_phase0.pgx_compute_occupancy import ComputeOccupancy
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode


def read(path):
    return decode(bounded_file(path, os.geteuid(), limit=8 * 2**20))



def verify(candidate, seal):
    scope = read(bound({"path": str(candidate), "sha256": seal}))
    require(scope["contract"] == CONTRACT and scope["budget"] == BUDGET
            and scope["status"] == "CANDIDATE_PENDING_RESERVATION" and not scope["launch_authority"]
            and scope["authorization"] is None and scope["reservation"] is None,
            "Candidato CUDA divergente")
    for asset in [scope["historical_isolation"], *scope["code"]]:
        bound(asset)
    previous = load_scope(bound(scope["predecessor"]), scope["predecessor"]["sha256"])
    profile = read(bound(previous["mount_configuration"]))["profiles"]["qwen-text"]
    require(scope["python"] == profile["python"] and scope["lease"] == read(bound(previous["local_custody"]))["lease"],
            "Runtime o StageLease divergentes")
    return scope, previous


def historical_ports(previous):
    import scripts
    from src import tfg_phase0

    native = Path(previous["native_root"])
    sys.path.extend((str(native), previous["operator_site"]))
    scripts.__path__.append(str(native / "scripts"))
    tfg_phase0.__path__.append(str(native / "src/tfg_phase0"))

    from research import dq_pilot53_supervisor as visual
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts.dq56_host_close import ClosingHostPort, host, isolation

    return visual, StageLease, ClosingHostPort, host, isolation


def reconcile_unstarted(folder, scope, seal, visual, host, lease):
    operation = scope["operation_sha256"]
    state = folder / "state" / operation
    unit = f'atlas-dq56-{scope["operation_id"]}.service'
    claim = lease.root / f"{operation}.claim.json"
    supervisor = visual.VisualSupervisor(state=state.parent, inbox=folder / "inbox", lease=lease, worker=None)
    with supervisor._serialize(state), lease._guard(reject_busy=True):
        intent = read(state / "intent.json")
        receipt = read(folder / "authorization.operator.json")
        require(intent["plan"]["files"]["candidate"] == seal and intent["plan"]["operation_sha256"] == operation
                and intent["plan"]["files"]["scope"] == receipt["scope_sha256"]
                and intent["lease"] == host.read(claim) == host.read(lease.owner)
                and os.path.samefile(claim, lease.owner)
                and not (lease.root / f"{operation}.execution.json").exists()
                and {p.name for p in state.iterdir()} <= {"intent.json", "supervisor.lock", "unstarted-release.json"}
                and not any((folder / name).exists() for name in ("execution", "dq56-control", "tmp")),
                "El expediente no acredita una reclamación propia anterior al arranque")
        row = host._unit(unit)
        require(row["LoadState"] == "not-found" and row["MainPID"] == "0" and not row["ControlGroup"],
                "La unidad propia llegó a arrancar")
        with ComputeOccupancy() as occupancy:
            count = occupancy.count()
        require(count == 0, "GB10 ocupada al reconciliar la reclamación")
        proof = {"status": "CANCELLED_BEFORE_START", "intent_sha256": binding(state / "intent.json")["sha256"],
                 "operation_sha256": operation, "unit": unit, "compute_context_count": count,
                 "cuda_initializations": 0, "model_loads": 0, "tokens": 0}
        visual.publish(state / "unstarted-release.json", visual.native_bytes(proof))
        lease.owner.unlink()
        lease._sync()
    print(json.dumps(proof), flush=True)
    return 0


def trace_argv(path):
    return ("/usr/bin/strace", "-f", "-qq", "-ttt", "-o", str(path), "-e",
            "trace=%file,ioctl,fcntl,mmap,mprotect,socket,setsockopt,connect,bind,listen,readlink,prctl,getpid", "--")


def run(candidate, seal, instruction, *, check, recover_unstarted, trace):
    scope, previous = verify(candidate, seal)
    visual, StageLease, ClosingHostPort, host, isolation = historical_ports(previous)
    expected = scope["expected"]
    lease = StageLease.for_host()
    require(str(lease.root) == scope["lease"] and Path(isolation.CODE) == bound(scope["historical_isolation"])
            and scope["operation_sha256"] == visual.digest(expected) and scope["operation_id"] == expected["operation_id"]
            and expected["mode"] == "real" and expected["component"] == "cuda_driver_probe"
            and expected["ground_truth_used"] is False and expected["policy_sha256"] == visual.POLICY_SHA256,
            "Identidad de sonda divergente")
    folder = candidate.parent
    control, output, temp = (folder / name for name in ("dq56-control", "execution", "tmp"))
    entry = Path(scope["code"][-1]["path"])
    require(entry == ROOT / "scripts/dq56_ordinary_driver_probe.py", "Worker de sonda divergente")
    if recover_unstarted:
        return reconcile_unstarted(folder, scope, seal, visual, host, lease)
    socket_path = temp / "dq56-isolation-abcdefgh" / "test.sock"
    require(scope["environment"]["TMPDIR"] == str(temp) and len(os.fsencode(socket_path)) < 108,
            "TMPDIR demasiado largo para la prueba AF_UNIX de DQ56")
    require(all(not path.exists() for path in (control, output, temp, folder / "authorization.operator.json")),
            "Expediente de sonda ya utilizado")
    if check:
        require(host._unit(f'atlas-dq56-{expected["operation_id"]}.service')["LoadState"] == "not-found",
                "La unidad de sonda ya existe")
        with ComputeOccupancy() as occupancy:
            require(occupancy.count() == 0, "GB10 ocupada según NVML")
        with TemporaryDirectory(prefix="dq56-import-", dir="/tmp") as scratch:
            gate = Path(scratch) / "armed"
            gate.touch(mode=0o600)
            argv = private_pid_argv(isolation.launch(scope["python"], gate, entry, "--check-import", candidate, seal,
                                                      os.readlink("/proc/self/ns/pid"), scratch))
            if trace:
                argv = (*trace_argv(Path(scratch) / "trace.log"), *argv)
            invoke(("systemd-run", "--user", "--quiet", "--pipe", "--wait", "--collect", "--expand-environment=no",
                    "--property=StandardInput=null", "--property=RuntimeMaxSec=25s", "--property=KillMode=control-group",
                    "--property=MemoryMax=2147483648", "--property=MemorySwapMax=0", "--property=UMask=0077",
                    f"--setenv=TMPDIR={scratch}",
                    "--property=UnsetEnvironment=" + " ".join(scope["unset_environment"]), *isolation.PROPERTIES,
                    "--", *argv), check=True, timeout=30)
            require(read(Path(scratch) / "import.json")["cuda_initialized"] is False, "Import CPU sin acreditar")
        print("CHECK_OK torch_import_cpu=true compute_contexts=0 cuda_initializations=0", flush=True)
        return 0

    authority = binding(instruction)
    scope_path = folder / "scope.json"
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=5)
    window = {"declared_by": authority, "starts_at": now.isoformat(), "expires_at": expires.isoformat(),
              "occupancy": "NVML count only", "protection": "StageLease and operator exclusive use"}
    executable = {**scope, "status": "AUTHORIZED_ONE_SHOT", "launch_authority": True,
                  "authorization": authority, "reservation": window, "trace_own_descendants": trace}
    write_once(scope_path, executable)
    fingerprint = binding(scope_path)["sha256"]

    def probe_plan(expected, *, files, image_id):
        require(image_id is None and expected["component"] == "cuda_driver_probe", "Plan de sonda divergente")
        return {**expected, "files": files, "image_id": image_id, "operation_sha256": visual.digest(expected),
                "maximum_launches": 1, **BUDGET}

    files = {"scope": fingerprint, "candidate": seal, "runner": binding(Path(__file__).resolve())["sha256"]}
    plan = probe_plan(expected, files=files, image_id=None)
    auth = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": plan["operation_sha256"],
            "plan_sha256": visual.digest(plan), "mode": "real", "approved": True, "maximum_launches": 1,
            "expires_at": expires.isoformat()}
    write_once(folder / "authorization.operator.json", {"window": window, "scope_sha256": fingerprint,
                                                          "authorization": auth})

    def host_sample(occupancy):
        row = dict(host.ProcSampleProvider().sample(target_pid=None, stage=None))
        row.update(monotonic_ns=monotonic_ns(), compute_context_count=occupancy.count())
        require(all(key in row["vmstat"] for key in host.COUNTERS) and row["memory_psi_avg10"] >= 0,
                "Telemetría de memoria incompleta")
        return row

    class Port(ClosingHostPort):
        def verify_packet(self):
            bound({"path": str(scope_path), "sha256": fingerprint})
            for asset in [scope["historical_isolation"], *scope["code"]]:
                bound(asset)

        def stable(self):
            samples = []
            for index in range(5):
                samples.append(host_sample(self.occupancy))
                if index != 4:
                    sleep(2)
            available = [row["host_available_bytes"] for row in samples]
            deltas = {key: value for a, b in zip(samples, samples[1:]) for key, value in host._delta(a, b).items()}
            counts = [row["compute_context_count"] for row in samples]
            return {"samples": samples, "host_available_bytes": min(available),
                    "host_available_spread_bytes": max(available) - min(available),
                    "memory_psi_avg10": max(row["memory_psi_avg10"] for row in samples),
                    "blocking_vmstat_deltas": deltas, "disk_free_bytes": shutil.disk_usage(folder).free,
                    "foreign_cuda_processes": ["aggregate_occupancy"] if any(counts) else [], "ollama_models": [],
                    "occupancy_source": "NVML count only, all compute clients"}

        def preflight(self, requested):
            require(requested == plan and host._unit(self.unit)["LoadState"] == "not-found"
                    and (host.CGROUPS / "cgroup.controllers").is_file(), "Unidad de sonda no disponible")
            self.verify_packet()
            host.command("systemd-run", "--user", "--quiet", "--wait", "--collect", "--expand-environment=no",
                         "--property=StandardInput=null", "--property=StandardOutput=null",
                         "--property=StandardError=null", *isolation.PROPERTIES, "--", *isolation.launch(self.python))
            snapshot = self.stable()
            write_once(folder / "preflight.aggregate.json", snapshot)
            return {**snapshot, "exclusive_pipeline_checked": not snapshot["foreign_cuda_processes"],
                    "expected_operation_sha256": visual.digest(expected), "verified_plan_sha256": visual.digest(plan)}

        def start(self, requested):
            require(requested == plan, "Plan de arranque divergente")
            owner = host.read(lease.owner)
            require(owner["operation_sha256"] == plan["operation_sha256"] and owner["operation_id"] == plan["operation_id"],
                    "El arranque carece de StageLease propio")
            for directory in (control, output, temp):
                directory.mkdir(mode=0o700)
            write_once(control / "lease-claim.json", owner)
            argv = private_pid_argv(isolation.launch(self.python, control / "armed", entry, scope_path, fingerprint,
                                                      os.readlink("/proc/self/ns/pid")))
            if trace:
                argv = (*trace_argv(control / "trace.log"), *argv)
            environment = {**host.ENV, **scope["environment"]}
            host.command("systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
                         "--expand-environment=no", f"--unit={self.unit}", f"--description={self.label}",
                         "--working-directory=/", "--property=KillMode=control-group", "--property=TimeoutStopSec=10s",
                         "--property=Restart=no", "--property=UMask=0077", "--property=StandardInput=null",
                         f"--property=StandardOutput=append:{control / 'worker.log'}", "--property=StandardError=inherit",
                         f"--property=RuntimeMaxSec={BUDGET['timeout_seconds']}s",
                         f"--property=MemoryMax={BUDGET['cgroup_memory_max']}",
                         "--property=UnsetEnvironment=" + " ".join(scope["unset_environment"]), *isolation.PROPERTIES,
                         *(f"--setenv={key}={value}" for key, value in environment.items()), "--", *argv)
            row = host._unit(self.unit)
            return {"unit": self.unit, "invocation_id": row["InvocationID"], "pid": int(row["MainPID"]),
                    "cgroup_path": row["ControlGroup"], "operation_sha256": plan["operation_sha256"]}

        def closing_sample(self, identity, *, exited):
            row = host_sample(self.occupancy)
            row["host_memory_pressure"] = host._pressure(Path("/proc/pressure/memory"))
            row["memory_psi_avg10"] = max(row["memory_psi_avg10"], *(p["avg10"] for p in row["host_memory_pressure"].values()))
            group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
            final = None
            try:
                before = group.stat()
                current = int((group / "memory.current").read_text())
                local = {"stat": host._counters(group / "memory.stat", host.DIRECT),
                         "events": host._counters(group / "memory.events", host.EVENTS),
                         "pressure": host._pressure(group / "memory.pressure"), "device": before.st_dev,
                         "inode": before.st_ino}
                after = group.stat()
                require(current >= 0 and (before.st_dev, before.st_ino) == (after.st_dev, after.st_ino),
                        "Cgroup propio alterado durante el muestreo")
            except FileNotFoundError as error:
                missing = Path(error.filename) if error.filename else None
                if missing is None or (missing != group and missing.parent != group) or group.exists():
                    raise
                final = self._ours(identity)
                require(exited or self.clean_exit(final), "Cgroup de la sonda retirado con worker vivo")
                local = current = None
            row.update(cgroup_memory=local, cgroup_memory_current=current, monotonic_ns=monotonic_ns(),
                       cuda=bool(row["compute_context_count"]), ollama=[])
            return row, final

        def arm(self, identity):
            self._ours(identity)
            deadline = monotonic() + 2
            members = host.CGROUPS / identity["cgroup_path"].lstrip("/") / "cgroup.procs"
            while len(members.read_text().split()) < (3 if trace else 2) and monotonic() < deadline:
                sleep(0.05)
            gate = bind_worker(identity, host._unit, traced=trace)
            sample, _ = self.closing_sample(identity, exited=False)
            verdict = self.memory_guard.observe(sample)
            (control / "monitor.jsonl").write_bytes(visual.native_bytes({**sample, **verdict,
                "operation_sha256": plan["operation_sha256"], "memory_monitor_version": self.memory_monitor_version}))
            if verdict["memory_guard"] != "OK":
                return
            require(not sample["cuda"] and datetime.now(timezone.utc) < expires, "GB10 ocupada o autorización vencida")
            visual.publish(control / "armed", visual.native_bytes({**gate, "scope_sha256": fingerprint,
                "authorization_sha256": visual.file_digest(visual.native_bytes(auth))}))
            self.arm_failure = None

        def postflight(self, identity):
            snapshot = self.stable()
            row = self._ours(identity)
            group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
            dead = row["MainPID"] == "0" and row["SubState"] in {"exited", "failed", "dead"} and int(row["ExecMainCode"]) > 0
            return {"identity": identity, "host_snapshot": snapshot,
                    "cgroup_state": "removed" if dead and not group.exists() else "unverified",
                    "process": {"execution_id": identity["invocation_id"], "terminated": dead,
                                "running": row["MainPID"] != "0", "restarting": row["SubState"] == "auto-restart",
                                "pid": int(row["MainPID"]), "exit_code": int(row["ExecMainStatus"]) if dead else None,
                                "oom_killed": row["Result"] == "oom-kill"}}

    class Supervisor(visual.VisualSupervisor):
        build_plan = staticmethod(probe_plan)

        @staticmethod
        def _terminal(expected, verdict, observed, output):
            path = output / "driver-probe.json"
            result = read(path) if path.is_file() else None
            if result is not None:
                require(result["identity"] == read(control / "armed") and result["scope_sha256"] == fingerprint
                        and result["operation_sha256"] == visual.digest(expected) and result["tokens"] == result["model_loads"] == 0
                        and result["initialization_calls"] in (0, 1), "Recibo CUDA divergente")
            passed = result and result["status"] == "SUCCEEDED" and result["initialization_calls"] == 1 and observed["policy_compliant"]
            status = "SUCCEEDED" if passed else "FAILED" if verdict["status"] == "SUCCEEDED" else verdict["status"]
            return {"status": status, "driver_probe": result, "scope_sha256": fingerprint,
                    "release_verified": observed["resource_release_verified"], "stop_reason": verdict["stop_reason"]}

    port = Port(plan=plan, packet=folder, checkpoint=None, control=control, output=output,
                fetch_expected=lambda: expected, lease=lease, python=Path(scope["python"]))
    supervisor = Supervisor(state=folder / "state", inbox=folder / "inbox", lease=lease, worker=port)
    with ComputeOccupancy() as occupancy:
        port.occupancy = occupancy
        receipt = supervisor.run(expected, plan, authorization=auth,
                                 approved_sha256=visual.file_digest(visual.native_bytes(auth)), output=output)
    print(json.dumps({key: receipt[key] for key in ("status", "scope_sha256", "release_verified", "stop_reason")}))
    return 0 if receipt["status"] == "SUCCEEDED" else 3


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=lambda path: Path(path).resolve(strict=True))
    parser.add_argument("sha256")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--recover-unstarted", action="store_true")
    mode.add_argument("--authority", type=lambda path: Path(path).resolve(strict=True))
    parser.add_argument("--trace", action="store_true", help="Traza solo los descendientes de la propia unidad")
    arguments = parser.parse_args()
    os.umask(0o077)
    raise SystemExit(run(arguments.candidate, arguments.sha256, arguments.authority,
                         check=arguments.check, recover_unstarted=arguments.recover_unstarted, trace=arguments.trace))
