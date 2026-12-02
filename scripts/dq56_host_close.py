"""Muestreo DQ56 cuando systemd retira el cgroup durante el cierre."""

from pathlib import Path
import shutil
from subprocess import SubprocessError
from time import monotonic, monotonic_ns, sleep

from research import dq_pilot56_host as host
from research import dq_pilot56_isolation as isolation
from scripts.prepare_dq_pilot52_visual import digest, native_bytes, require


class ClosingHostPort(host.GB10HostPort):
    memory_monitor_version = "atlas-dq56-memory-monitor-v4-close-v1"

    def preflight(self, plan, *, observe=None):
        if observe is None:
            return super().preflight(plan)

        def check(criterion, observed, threshold, reason):
            if observed != threshold:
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
        observe("cgroup", None, None, {"unit_load_state": unit["LoadState"],
                                        "unit_active_state": unit.get("ActiveState"),
                                        "unit_cgroup": unit.get("ControlGroup")})
        check("unit_load_state", unit["LoadState"], "not-found", reason)
        check("cgroup_v2_controllers", (host.CGROUPS / "cgroup.controllers").is_file(), True, reason)
        check("ollama_models", host.ollama_models(), [], "Ollama tiene modelos residentes")
        host.command("systemd-run", "--user", "--quiet", "--wait", "--collect", "--expand-environment=no",
                     "--property=StandardInput=null", "--property=StandardOutput=null", "--property=StandardError=null",
                     *isolation.PROPERTIES, "--", *isolation.launch(self.python))
        snapshot = host._stable(self.output.parent, on_sample=lambda sample: observe("sample", None, None, sample))
        return {**snapshot, "exclusive_pipeline_checked": host._other_pipeline_absent(),
                "expected_operation_sha256": digest(self.fetch_expected()), "verified_plan_sha256": digest(plan)}

    def wait(self, identity, *, timeout):
        if self.arm_failure is not None:
            return self.arm_failure
        limit = monotonic() + timeout
        while monotonic() < limit:
            row = self._ours(identity)
            exited = row["MainPID"] == "0"
            if row["Result"] == "timeout":
                raise TimeoutError
            try:
                sample, final_row = self.closing_sample(identity, exited=exited)
                if final_row is not None:
                    row, exited = final_row, True
                verdict = self.memory_guard.observe(sample, exited=exited)
            except InterruptedError:
                raise
            except (OSError, ValueError, KeyError, SubprocessError) as error:
                sample = {"monotonic_ns": monotonic_ns(), "memory_telemetry_error": type(error).__name__}
                verdict = {"memory_guard": "STOP", "memory_guard_reason": "memory_telemetry_unavailable"}
            with (self.control / "monitor.jsonl").open("ab") as log:
                log.write(native_bytes({**sample, **verdict, "operation_sha256": self.plan["operation_sha256"],
                                       "memory_monitor_version": self.memory_monitor_version}))
            if verdict["memory_guard"] == "STOP":
                return {"status": "STOPPED_MEMORY", "stop_reason": "host_resource_guard"}
            if sample["cuda"] or sample["ollama"]:
                return {"status": "FAILED", "stop_reason": "foreign_cuda_or_ollama"}
            if exited:
                ok = self.clean_exit(row)
                return {"status": "SUCCEEDED" if ok else "FAILED", "stop_reason": None,
                        "monitor_verified": True}
            sleep(1)
        raise TimeoutError

    @staticmethod
    def clean_exit(row):
        return (row["MainPID"] == "0" and row["SubState"] == "exited"
                and row["Result"] == "success" and row["ExecMainStatus"] == "0")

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
            final = self._ours(identity)
            if not self.clean_exit(final):
                raise
            sample = host._memory_sample(identity["cgroup_path"], exited=True)
            if sample["cgroup_memory"] is not None or group.exists():
                raise
            sample["cgroup_exit_confirmed_after_sampling"] = True
            return sample, final
