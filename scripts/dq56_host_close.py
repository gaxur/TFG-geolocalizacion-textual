"""Coordina la última muestra DQ56 con la retirada del cgroup del worker."""

from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
from subprocess import SubprocessError, run
import sys
from time import monotonic, monotonic_ns, sleep

CLOSE_VERSION = "atlas-dq56-supervised-close-v1"


def hold_cgroup(control, operation, command):
    # El portador no usa el acelerador. El worker conserva su aislamiento y
    # el mismo cgroup, incluidos límites y contadores durante su salida real.
    status = run(command, check=False).returncode
    return await_cgroup_close(control, operation, status)


def await_cgroup_close(control, operation, status):
    """Mantiene el PID principal hasta que el supervisor muestree el cierre."""
    finished = control / "worker-exited.json"
    temporary = finished.with_suffix(".tmp")
    receipt = {"contract": CLOSE_VERSION, "operation_sha256": operation,
               "pid": os.getpid(), "exit_code": status, "monotonic_ns": monotonic_ns()}
    with temporary.open("x", encoding="utf-8") as file:
        json.dump(receipt, file, sort_keys=True)
        file.flush()
        os.fsync(file.fileno())
    os.replace(temporary, finished)
    expected = sha256(finished.read_bytes()).hexdigest()
    deadline = monotonic() + 10
    while monotonic() < deadline:
        try:
            acknowledged = (control / "close-ack.json").read_bytes()
        except FileNotFoundError:
            sleep(0.05)
        else:
            if json.loads(acknowledged)["worker_exited_sha256"] == expected:
                return status if status >= 0 else 128 - status
            break
    return 125


if __name__ == "__main__":
    raise SystemExit(hold_cgroup(Path(sys.argv[1]), sys.argv[2], sys.argv[3:]))


from research import dq_pilot56_host as host
from research import dq_pilot56_isolation as isolation
from scripts.prepare_dq_pilot52_visual import digest, native_bytes, publish, require


class MemoryGuardVeto(ValueError):
    """Una muestra disponible que ya ha recibido un veto de memoria."""

    def __init__(self, sample, reason):
        super().__init__(reason)
        self.sample = sample
        self.reason = reason


class ClosingHostPort(host.GB10HostPort):
    memory_monitor_version = "atlas-dq56-memory-monitor-v4-close-v1"
    supervised_close = False
    close_wrapper = False
    continuous_preflight_snapshot = None

    def supervised_command(self, command):
        self.supervised_close = True
        self.close_wrapper = True
        self.memory_monitor_version = "atlas-dq56-memory-monitor-v4-close-v2"
        return ["/usr/bin/python3", "-IBS", str(Path(__file__).resolve()), str(self.control),
                self.plan["operation_sha256"], *command]

    def _exited_worker(self, identity):
        try:
            data = (self.control / "worker-exited.json").read_bytes()
        except FileNotFoundError:
            return None
        receipt = json.loads(data)
        if (not isinstance(receipt, dict) or receipt["contract"] != CLOSE_VERSION
                or receipt["operation_sha256"] != identity["operation_sha256"]
                or type(receipt["pid"]) is not int or receipt["pid"] != identity["pid"]
                or type(receipt["exit_code"]) is not int
                or type(receipt["monotonic_ns"]) is not int):
            raise ValueError("Recibo de salida del worker divergente")
        return receipt, sha256(data).hexdigest()

    def preflight(self, plan, *, observe=None):
        if observe is None and self.continuous_preflight_snapshot is None:
            return super().preflight(plan)

        def check(criterion, observed, threshold, reason):
            if observed != threshold:
                if observe is not None:
                    observe(criterion, observed, threshold, None, reason)
                require(False, reason)

        # Mantener los mismos predicados y su orden que en GB10HostPort.
        reason = "operación host ya preparada para arrancar"
        check("plan_matches", plan == self.plan, True, reason)
        check("control_exists", self.control.exists(), False, reason)
        check("execution_output_exists", self.output.exists(), False, reason)
        self.verify_packet()
        for tool in ("ollama", "nvidia-smi"):
            check(f"probe_{tool}_available", bool(shutil.which(tool, path=host.ENV["PATH"])), True,
                  "faltan sondas del host")
        reason = "unidad/cgroup no disponible"
        unit = host._unit(self.unit)
        if observe is not None:
            observe("cgroup", None, None, {"unit_load_state": unit["LoadState"],
                                            "unit_active_state": unit.get("ActiveState"),
                                            "unit_cgroup": unit.get("ControlGroup")})
        check("unit_load_state", unit["LoadState"], "not-found", reason)
        check("cgroup_v2_controllers", (host.CGROUPS / "cgroup.controllers").is_file(), True, reason)
        check("ollama_models", host.ollama_models(), [], "Ollama tiene modelos residentes")
        host.command("systemd-run", "--user", "--quiet", "--wait", "--collect", "--expand-environment=no",
                     "--property=StandardInput=null", "--property=StandardOutput=null", "--property=StandardError=null",
                     *isolation.PROPERTIES, "--", *isolation.launch(self.python))
        sample_observer = None if observe is None else lambda sample: observe("sample", None, None, sample)
        collect = self.continuous_preflight_snapshot or host._stable
        snapshot = collect(self.output.parent, on_sample=sample_observer)
        return {**snapshot, "exclusive_pipeline_checked": host._other_pipeline_absent(),
                "expected_operation_sha256": digest(self.fetch_expected()), "verified_plan_sha256": digest(plan)}

    def wait(self, identity, *, timeout):
        if self.arm_failure is not None:
            return self.arm_failure
        limit = monotonic() + timeout
        acknowledged = None
        while monotonic() < limit:
            row = self._ours(identity)
            exited = row["MainPID"] == "0"
            if row["Result"] == "timeout":
                raise TimeoutError
            finished = None
            try:
                if self.supervised_close:
                    finished = self._exited_worker(identity)
                if self.supervised_close and exited and acknowledged is None:
                    raise ValueError("El cgroup se retiró antes de verificar el cierre")
                sample, final_row = self.closing_sample(identity, exited=exited)
                if final_row is not None:
                    row, exited = final_row, True
                verdict = self.memory_guard.observe(sample, exited=exited)
                if finished is not None and not exited:
                    sample["worker_exited_sha256"] = finished[1]
            except MemoryGuardVeto as veto:
                sample = veto.sample
                verdict = {"memory_guard": "STOP", "memory_guard_reason": veto.reason}
            except InterruptedError:
                raise
            except (OSError, ValueError, KeyError, SubprocessError) as error:
                sample = {"monotonic_ns": monotonic_ns(), "memory_telemetry_error": type(error).__name__,
                          "memory_telemetry_detail": str(error)}
                verdict = {"memory_guard": "STOP", "memory_guard_reason": "memory_telemetry_unavailable"}
            record = {**sample, **verdict, "operation_sha256": self.plan["operation_sha256"],
                      "memory_monitor_version": self.memory_monitor_version}
            data = native_bytes(record)
            can_close = (finished is not None and not exited and acknowledged is None
                         and verdict["memory_guard"] == "OK")
            with (self.control / "monitor.jsonl").open("ab") as log:
                log.write(data)
                if can_close:
                    log.flush()
                    os.fsync(log.fileno())
            if verdict["memory_guard"] == "STOP":
                return {"status": "STOPPED_MEMORY", "stop_reason": "host_resource_guard"}
            if sample["cuda"] or sample["ollama"]:
                return {"status": "FAILED", "stop_reason": "foreign_cuda_or_ollama"}
            if exited:
                ok = self.clean_exit(row) and (not self.supervised_close or acknowledged["exit_code"] == 0)
                return {"status": "SUCCEEDED" if ok else "FAILED", "stop_reason": None,
                        "monitor_verified": True}
            if can_close:
                receipt, fingerprint = finished
                if sample["cgroup_memory"] is None or sample["monotonic_ns"] < receipt["monotonic_ns"]:
                    return {"status": "STOPPED_MEMORY", "stop_reason": "unverified_close_sample"}
                publish(self.control / "close-ack.json", native_bytes({"contract": CLOSE_VERSION,
                        "worker_exited_sha256": fingerprint, "monotonic_ns": sample["monotonic_ns"],
                        "sample_sha256": sha256(data).hexdigest()}))
                acknowledged = receipt
            sleep(1)
        raise TimeoutError

    @staticmethod
    def clean_exit(row):
        return (row["MainPID"] == "0" and row["SubState"] == "exited"
                and row["Result"] == "success" and row["ExecMainStatus"] == "0")

    def _stopping_processes(self, identity):
        unit = self._ours(identity)
        group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
        try:
            events = dict(line.split() for line in (group / "cgroup.events").read_text().splitlines())
        except FileNotFoundError:
            if unit["MainPID"] == "0" and not group.exists():
                return False
            raise
        if unit["ControlGroup"] != identity["cgroup_path"] or events.get("populated") not in {"0", "1"}:
            raise ValueError("El cgroup de la parada no coincide con la unidad propia")
        return unit["MainPID"] != "0" or events["populated"] == "1"

    def _remove_stopped_cgroup(self, identity):
        unit = self._ours(identity)
        if (unit["MainPID"] != "0" or unit.get("SubState") not in {"exited", "failed", "dead"}
                or int(unit.get("ExecMainCode", "0")) <= 0 or unit["ControlGroup"] != identity["cgroup_path"]):
            return
        group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
        if group.name != identity["unit"] or group.resolve() != group or not group.is_relative_to(host.CGROUPS):
            raise ValueError("El cgroup de cierre no corresponde a la unidad propia")
        try:
            events = dict(line.split() for line in (group / "cgroup.events").read_text().splitlines())
            if (events.get("populated") == "0" and group.stat().st_uid == os.geteuid()
                    and group.parent.stat().st_uid == os.geteuid()):
                # El kernel vuelve a comprobar que el cgroup esté vacío al retirarlo.
                # Conservamos los metadatos systemd para el postflight y StageLease.
                group.rmdir()
        except FileNotFoundError:
            if group.exists():
                raise

    def stop(self, identity):
        for signal in ("TERM", "KILL"):
            if not self._stopping_processes(identity):
                self._remove_stopped_cgroup(identity)
                return
            host.command("systemctl", "--user", "kill", "--kill-whom=all", "--signal=" + signal, identity["unit"])
            deadline = monotonic() + 10
            while self._stopping_processes(identity):
                if monotonic() >= deadline:
                    break
                sleep(0.1)
            else:
                self._remove_stopped_cgroup(identity)
                return
        raise TimeoutError("El cgroup propio sigue poblado tras SIGKILL")

    def closing_sample(self, identity, *, exited):
        group = host.CGROUPS / identity["cgroup_path"].lstrip("/")
        try:
            return host._memory_sample(identity["cgroup_path"], exited=exited), None
        except FileNotFoundError as error:
            # Solo reclasificar la retirada del cgroup propio. Las sondas
            # del host, los PID ajenos y las pérdidas en vivo siguen siendo obligatorios.
            missing = Path(error.filename) if error.filename else None
            if (missing != group and (missing is None or missing.parent != group)) or group.exists():
                raise
            if self.supervised_close and not (self.control / "close-ack.json").is_file():
                raise
            final = self._ours(identity)
            if not self.clean_exit(final):
                raise
            sample = host._memory_sample(identity["cgroup_path"], exited=True)
            if sample["cgroup_memory"] is not None or group.exists():
                raise
            sample["cgroup_exit_confirmed_after_sampling"] = True
            return sample, final
