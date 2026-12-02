#!/usr/bin/env python3
"""Enlace Qwen textual con StageLease único y vista PGX por operación."""

from datetime import datetime, timezone
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
from sys import argv, path as python_path, prefix
from time import monotonic_ns

SOURCE = Path(__file__).resolve()

if __name__ == "__main__":
    python_path[:0] = [argv[2], str(SOURCE.parents[1]), str(SOURCE.parent)]
    from src import tfg_phase0

    tfg_phase0.__path__.append(str(SOURCE.parents[1] / "src/tfg_phase0"))

from scripts import pgx_mount_worker as mounted, qwen_gb10_supervised_text as original
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, bounded_file, must


host, isolation = original.host, original.isolation
require, read, publish = original.require, original.read, original.publish
digest, native_bytes = original.digest, original.native_bytes


def mounted_argv(document, fingerprint):
    namespaces = [os.readlink("/proc/self/ns/" + name) for name in ("mnt", *isolation.NAMESPACES)]
    return ["/usr/bin/env", "-i", "PATH=/usr/bin:/bin", "/usr/bin/aa-exec", "-p", "rootlesskit", "--",
            "/usr/bin/unshare", "--user", "--map-root-user", "--mount", "--net", "--ipc",
            "/usr/bin/python3", "-IB", str(Path(mounted.__file__).resolve()), str(document), fingerprint, *namespaces]


def launch_mounted(port, plan):
    host.command(
        "systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
        "--expand-environment=no", "--unit=" + port.unit, "--description=" + port.label,
        "--working-directory=/", "--property=KillMode=control-group", "--property=TimeoutStopSec=10s",
        "--property=Restart=no", "--property=UMask=0077", "--property=StandardInput=null",
        "--property=StandardError=inherit", "--property=StandardOutput=append:" + str(port.control / "worker.log"),
        "--property=RuntimeMaxSec=" + str(plan["timeout_seconds"]),
        "--property=MemoryMax=" + str(plan["cgroup_memory_max"]),
        *(("--property=MemorySwapMax=0",) if plan.get("memory_swap_max_bytes") == 0 else ()),
        *isolation.PROPERTIES, "--", *mounted_argv(port.document, port.fingerprint),
    )
    row = host._unit(port.unit)
    identity = {"unit": port.unit, "invocation_id": row["InvocationID"], "pid": int(row["MainPID"]),
                "cgroup_path": row["ControlGroup"], "operation_sha256": plan["operation_sha256"]}
    original._owned(plan, identity)
    require(port._ours(identity)["ActiveState"] == "active"
            and host._cgroup(identity["pid"]) == identity["cgroup_path"], "Cgroup del worker divergente")
    return identity


class Port(original.Port):
    def __init__(self, directory, expected, plan, *, lease, cancelled, fingerprint):
        super().__init__(directory, expected, plan, lease=lease, fetch_expected=lambda: expected, cancelled=cancelled)
        self.document = directory / "mount.json"
        self.fingerprint = fingerprint

    def verify_view(self, plan):
        view = mounted.load_plan(self.document, self.fingerprint)
        require(view["operation_sha256"] == plan["operation_sha256"]
                and view["output"] == str(self.output)
                and view["root"] == str(self.packet / "mount-root")
                and view["gate"] == str(self.control / "armed")
                and view["python"] == str(self.python) and view["entry"] == str(SOURCE)
                and view["arguments"] == [str(self.packet), str(host.ROOT)]
                and view["isolation"] == str(isolation.CODE)
                and view["isolation_sha256"] == sha256(isolation.CODE.read_bytes()).hexdigest()
                and set(view["devices"]) == mounted.DEVICES, "Vista Qwen fuera del perfil")
        return view

    def preflight(self, plan):
        self.verify_view(plan)
        return super().preflight(plan)

    def start(self, plan):
        self.verify_packet()
        self.verify_view(plan)
        owner = read(self.lease.owner)
        require(plan == self.plan and not self.cancelled.is_set()
                and owner["operation_sha256"] == plan["operation_sha256"]
                and owner["operation_id"] == plan["operation_id"]
                and host._unit(self.unit)["LoadState"] == "not-found"
                and not host.ollama_models() and not host._cuda_pids() and host._other_pipeline_absent(),
                "Recursos o StageLease divergentes al lanzar Qwen CUDA")
        self.control.mkdir(mode=0o700)
        self.output.mkdir(mode=0o700)
        (self.packet / "mount-root").mkdir(mode=0o700)
        publish(self.control / "lease-claim.json", native_bytes(owner))
        return launch_mounted(self, plan)


class Supervisor(original.Supervisor):
    @staticmethod
    def _terminal(expected, verdict, observed, output):
        if verdict["status"] == "SUCCEEDED":
            try:
                for name in ("result.json", "worker-cuda.json"):
                    bounded_file(output / name, os.geteuid(), limit=1024**2)
            except (OSError, ValueError):
                verdict = {"status": "FAILED", "stop_reason": "untrusted_worker_outputs"}
        return original.Supervisor._terminal(expected, verdict, observed, output)


class Adapter:
    def __init__(self, packets, state, expected_lease, outbox):
        self.packets, self.state, self.outbox = Path(packets), Path(state), Path(outbox)
        self.lease = original.StageLease.for_host()
        must(self.lease.root == Path(expected_lease), "PGX_STAGELEASE_DIVERGENT")
        info = self.outbox.lstat()
        must(self.outbox.is_dir() and self.outbox.resolve(strict=True) == self.outbox
             and info.st_uid == os.geteuid() and info.st_mode & 0o2000 and not info.st_mode & 0o027,
             "PGX_UNTRUSTED_OUTBOX")

    def _operation(self, key, record, cancelled):
        scope = record["scope"]
        folder = self.packets / scope["native_operation_sha256"]
        require(folder.resolve(strict=True) == folder and folder.is_dir(), "Paquete nativo inaccesible")
        sealed = read(folder / "pending.json")
        expected, plan = sealed["expected"], sealed["plan"]
        require(digest(plan) == scope["plan_sha256"] and digest(expected) == scope["native_operation_sha256"]
                and expected["session_id"] == scope["session_id"] and expected["mode"] == "real"
                and expected["configuration_sha256"] == original.CONFIGURATION
                and plan["maximum_launches"] == 1 and plan["retries"] == 0
                and plan["timeout_seconds"] == scope["timeout_seconds"] == original.TIMEOUT
                and plan["cgroup_memory_max"] == original.MEMORY_MAX and "independent_runtime" in plan,
                "Plan Qwen nativo fuera del alcance")
        auth_bytes = (folder / "authorization.operator.json").read_bytes()
        require(sha256(auth_bytes).hexdigest() == scope["native_approval_sha256"], "Permiso nativo divergente")
        approval = json.loads(auth_bytes)
        require(not (folder / "interactive-approval.json").exists(), "Permiso interactivo ajeno a la operación")
        port = Port(folder, expected, plan, lease=self.lease, cancelled=cancelled, fingerprint=scope["mount_sha256"])
        supervisor = Supervisor(state=self.state, inbox=folder / "inbox", lease=self.lease, worker=port)
        return supervisor, port, expected, plan, approval

    def preflight(self, key, record):
        from threading import Event

        _, port, expected, plan, approval = self._operation(key, record, Event())
        original.check_authorization(plan, approval["authorization"], approval["approved_sha256"],
                                     now=datetime.now(timezone.utc))
        port.verify_packet()
        port.verify_view(plan)
        return {"operation_sha256": key, "stagelease": str(self.lease.root), "native_plan_sha256": digest(plan)}

    def run(self, key, record, cancelled):
        supervisor, port, expected, plan, approval = self._operation(key, record, cancelled)
        terminal = supervisor.run(expected, plan, authorization=approval["authorization"],
                                  approved_sha256=approval["approved_sha256"], output=port.output)
        return self._result(key, record, expected, terminal, port, cancelled.is_set())

    def recover(self, key, record):
        from threading import Event

        supervisor, port, expected, plan, _ = self._operation(key, record, Event())
        state = self.state / digest(expected)
        if not (state / "identity.json").is_file():
            raise Denied("PGX_NATIVE_INVOCATION_UNVERIFIED")
        identity = read(state / "identity.json")
        original._owned(plan, identity)
        if not (state / "verdict.json").exists() and port._ours(identity)["MainPID"] != "0":
            # Tras reinicio solo se cierra la invocación registrada.
            port.stop(identity)
        terminal = supervisor.reconcile(expected, output=port.output)
        return self._result(key, record, expected, terminal, port, False)

    def _result(self, key, record, expected, terminal, port, cancelled):
        release = self._release(expected, terminal, cancelled)
        if release["status"] == "SUCCEEDED":
            projection = self.project(terminal, port)
            body = {**projection, "operation_sha256": key, "session_id": record["scope"]["session_id"],
                    "native_terminal_sha256": release["terminal_sha256"], "release_sha256": release["release_sha256"]}
            payload = native_bytes(body)
            fixed_file(self.outbox / (key + ".json"), payload, limit=1024**2)
            release["output_sha256"] = sha256(payload).hexdigest()
        return release

    @staticmethod
    def project(terminal, port):
        result = terminal["result"]
        return {"text": result["text"], "text_sha256": result["text_sha256"],
                "prompt_version": result["prompt_version"]}

    def _release(self, expected, terminal, cancelled):
        operation = digest(expected)
        receipt = self.lease.root / f"{operation}.release.json"
        release = read(receipt)
        owner = read(self.lease.owner) if self.lease.owner.exists() else None
        require(release["terminal_sha256"] == digest(terminal) and release["cgroup_state"] == "removed"
                and release["lease"]["operation_sha256"] == operation
                and (owner is None or owner["operation_sha256"] != operation), "Liberación de otro cgroup")
        status = terminal["status"]
        if cancelled and status == "FAILED":
            status = "CANCELLED"
        return {"status": status, "terminal_sha256": digest(terminal),
                "release_sha256": sha256(receipt.read_bytes()).hexdigest()}


def worker(directory, native_runtime):
    from qwen_gb10_ats_text import generate
    from run_gb10_ats_probe import qwen_ats_probe
    from scripts.qwen_snapshot_verification import phase_resources

    sealed = read(directory / "pending.json")
    expected, plan = sealed["expected"], sealed["plan"]
    runtime = plan["independent_runtime"]
    require(native_runtime == host.ROOT and Path(prefix) == Path(runtime["python"]).parent.parent
            and all(version(name) == pin for name, pin in original.RUNTIME_VERSIONS.items())
            and expected["configuration_sha256"] == original.CONFIGURATION
            and plan == original.build(expected, files=original.text_assets(expected), image_id=None),
            "Paquete o intérprete Qwen textual divergentes")
    approval = read(directory / "authorization.operator.json")
    original.check_authorization(plan, approval["authorization"], approval["approved_sha256"],
                                 now=datetime.now(timezone.utc))
    control = directory / "dq56-control"
    claim, armed = read(control / "lease-claim.json"), read(control / "armed")
    key = digest(expected)
    group = host._cgroup(os.getpid())
    require(armed["operation_sha256"] == key == claim["operation_sha256"]
            and claim["authorization_sha256"] == approval["approved_sha256"]
            and claim["operation_id"] == expected["operation_id"]
            and armed["pid"] == os.getpid() and armed["cgroup_path"] == group
            and (Path("/sys/fs/cgroup") / group.lstrip("/") / "memory.max").read_text().strip() == str(original.MEMORY_MAX)
            and not host.monitored_ollama(control / "monitor.jsonl", key), "Qwen fuera de StageLease o cgroup")
    output = directory / "execution"
    phases = output / "phases"
    phases.mkdir(mode=0o700)
    sequence = 0

    def trace(phase, **details):
        nonlocal sequence
        sequence += 1
        publish(phases / f"{sequence:02d}-{phase}.json", native_bytes({
            "phase": phase, "operation_sha256": key, "monotonic_ns": monotonic_ns(),
            "resources": phase_resources(), **details,
        }))

    origins = original.independent_runtime_checks().worker_origins
    origins(runtime)
    proof = qwen_ats_probe(Path(expected["checkpoint"]), trace,
                           execute=lambda torch, model, tokenizer, mark:
                           generate(torch, model, tokenizer, expected, mark))
    proof["independent_runtime"] = origins(runtime, required_packages=("torch", "transformers", "tokenizers", "safetensors"))
    inp, raw = expected["input"], proof["raw_output"]
    result = {key: expected[key] for key in ("stage", "session_id", "model")}
    result.update({key: inp[key] for key in ("description_sha256", "session_sha256", "transcript_sha256", "prompt_sha256")})
    result.update(text=raw.strip(), raw_output=raw, duration_ms=1000 * proof["generation_seconds"],
                  text_sha256=original.text_digest(raw.strip()), raw_output_sha256=original.text_digest(raw),
                  variant=inp["request"]["variant"], prompt_version=inp["request"]["prompt_version"])
    publish(output / "result.json", native_bytes({"operation_sha256": key, "result": result}))
    publish(output / "worker-cuda.json", native_bytes({
        **proof, "operation_sha256": key, "identity": armed, "device": "cuda", "result_sha256": digest(result),
    }))


if __name__ == "__main__":
    worker(Path(argv[1]).resolve(strict=True), Path(argv[2]).resolve(strict=True))
