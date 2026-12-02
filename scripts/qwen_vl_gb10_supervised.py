"""Puerto DQ56 para el VLM conjunto y residente durante una operación visual."""

from datetime import datetime, timezone
from importlib.metadata import version
import os
from pathlib import Path
import sys
from time import monotonic_ns

SOURCE = Path(__file__).resolve()
if __name__ == "__main__":
    sys.path[:0] = [str(Path(sys.argv[2]).resolve(strict=True)), str(SOURCE.parents[1]), str(SOURCE.parent)]

from research import dq_pilot56_host as host, dq_pilot56_isolation as isolation
from research.dq_pilot53_supervisor import POLICY_SHA256, VisualSupervisor, _owned, check_authorization
from research.dq_pilot_stage_lease_v1 import LEASE_CODE, StageLease
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
from scripts.qwen_cpu_parallelism import PARALLELISM

from scripts.dq56_host_close import ClosingHostPort

PROFILE = "gb10_ats_joint"
MODEL = "Qwen/Qwen3-VL-8B-Instruct"
REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
INPUTS = ("fixture.json", "assets.json", "review.json", "quality-policy.json", "photo.jpg")
ENV = {**host.ENV, **PARALLELISM["env"]}
MEMORY_MAX = 32 * 1024**3
TIMEOUT = 480
VERSIONS = {"torch": "2.11.0", "transformers": "5.9.0"}


def assets(packet, expected, decoder_files):
    inp = expected["input"]
    runner, cache = Path(inp["runner"]), Path(inp["cache"])
    checkpoint, decoder = Path(inp["checkpoint"]), Path(inp["decoder"])
    paths = [SOURCE, host.HOST_CODE, isolation.CODE, Path(LEASE_CODE), runner, cache,
             *(SOURCE.with_name(name) for name in (
                 "dq56_host_close.py", "dq_gb10_ats_q1.py", "run_gb10_ats_probe.py", "qwen_vl_gb10_ats_joint.py",
                 "qwen_vl_gb10_ats_gate.py", "run_qwen3_gb10_load_worker.py", "probe_qwen3_safetensors_dropbehind.py",
             )), *(host.ROOT / "scripts" / name for name in (
                 "dq_gb10_verified_shards.py", "qwen_cpu_parallelism.py", "qwen_snapshot_verification.py",
             )), host.ROOT / "research/dq_pilot53_supervisor.py",
             *cache.parent.glob("*.py"), *checkpoint.glob("*.json"), *checkpoint.glob("*.txt"),
             *(packet / "views" / view / name for view in inp["views"] for name in INPUTS),
             *(decoder / name for name in decoder_files)]
    require(all(path == path.resolve(strict=True) for path in paths), "Activos CUDA fuera de rutas verificables")
    files = {str(path): file_digest(path.read_bytes()) for path in paths}
    if runtime := inp.get("independent_runtime"):
        from scripts.f53_independent_runtime import installed_assets

        files.update(installed_assets(runtime))
    return files


def build(expected, *, files, image_id):
    inp = expected["input"]
    views = inp["views"]
    require(image_id is None and expected["component"] == "qwen3_vl_final"
            and expected["model"] == {"model_id": MODEL, "revision": REVISION}
            and expected["model_revision"] == REVISION and expected["policy_sha256"] == POLICY_SHA256
            and expected["ground_truth_used"] is False and expected["mode"] == "real"
            and expected["input_sha256"] == digest(inp) and inp["profile"] == PROFILE
            and 1 <= len(views) <= 50 and views == [f"{index:02d}" for index in range(len(views))],
            "Identidad del VLM CUDA divergente")
    return dict(contract_version="atlas-vlm-ats-one-shot-plan-v1", profile=PROFILE,
                **{key: expected[key] for key in ("session_id", "stage", "operation_id", "mode", "policy_sha256",
                                                  "configuration_sha256", "model_revision", "component")},
                operation_sha256=digest(expected), files=files, image_id=None, timeout_seconds=TIMEOUT,
                cgroup_memory_max=MEMORY_MAX, maximum_launches=1, retries=0, versions=VERSIONS, environment=ENV,
                **({"independent_runtime": inp["independent_runtime"]} if inp.get("independent_runtime") else {}))


class Port(ClosingHostPort):
    def __init__(self, packet, expected, plan, *, lease, fetch_expected, live_files, cancelled):
        super().__init__(plan=plan, packet=packet, checkpoint=Path(expected["input"]["checkpoint"]),
                         control=packet / "dq56-control", output=packet / "execution",
                         fetch_expected=fetch_expected, lease=lease,
                         python=Path(plan.get("independent_runtime", {}).get("python", host.PYTHON)))
        self.cancelled = cancelled
        self.live_files = live_files

    def verify_packet(self):
        expected = self.fetch_expected()
        require(self.plan == build(expected, files=self.live_files(), image_id=None), "El plan VLM CUDA ya no coincide")

    def closing_sample(self, identity, *, exited):
        if not exited and self.cancelled.is_set():
            raise InterruptedError("Operación visual CUDA cancelada")
        return super().closing_sample(identity, exited=exited)

    def start(self, plan):
        self.verify_packet()
        owner = read(self.lease.owner)
        require(plan == self.plan and owner["operation_sha256"] == plan["operation_sha256"]
                and owner["operation_id"] == plan["operation_id"] and host._unit(self.unit)["LoadState"] == "not-found"
                and not host.ollama_models() and not host._cuda_pids() and host._other_pipeline_absent(),
                "Recursos o StageLease divergentes al lanzar el VLM CUDA")
        self.control.mkdir(mode=0o700)
        unset = "PYTHONPATH PYTHONHOME CUDA_VISIBLE_DEVICES"
        if "independent_runtime" in plan:
            unset += " LD_LIBRARY_PATH LD_PRELOAD LD_AUDIT"
        host.command(
            "systemd-run", "--user", "--quiet", "--service-type=exec", "--remain-after-exit",
            "--expand-environment=no", "--unit=" + self.unit, "--description=" + self.label,
            "--working-directory=" + str(host.ROOT), "--property=KillMode=control-group",
            "--property=TimeoutStopSec=10s", "--property=Restart=no", "--property=UMask=0077",
            "--property=RuntimeMaxSec=" + str(plan["timeout_seconds"]),
            "--property=MemoryMax=" + str(plan["cgroup_memory_max"]),
            *isolation.PROPERTIES, "--property=StandardInput=null", "--property=StandardError=inherit",
            "--property=StandardOutput=append:" + str(self.control / "worker.log"),
            "--property=UnsetEnvironment=" + unset,
            *(f"--setenv={key}={value}" for key, value in ENV.items()), "--",
            *isolation.launch(self.python, self.control / "armed", SOURCE, self.packet, host.ROOT),
        )
        row = host._unit(self.unit)
        identity = dict(unit=self.unit, invocation_id=row["InvocationID"], pid=int(row["MainPID"]),
                        cgroup_path=row["ControlGroup"], operation_sha256=plan["operation_sha256"])
        _owned(plan, identity)
        require(self._ours(identity)["ActiveState"] == "active"
                and host._cgroup(identity["pid"]) == identity["cgroup_path"], "Cgroup VLM CUDA divergente")
        return identity


def worker(packet, runtime):
    from qwen_vl_gb10_ats_joint import run_joint
    from scripts.qwen_snapshot_verification import phase_resources

    sealed = read(packet / "pending.json")
    expected, plan = sealed["expected"], sealed["plan"]
    independent = plan.get("independent_runtime")
    python = Path(independent["python"]) if independent else host.PYTHON
    require(runtime == host.ROOT and Path(sys.prefix) == python.parent.parent
            and all(version(name) == pinned for name, pinned in VERSIONS.items()), "Runtime VLM CUDA divergente")
    inp, key = expected["input"], digest(expected)
    require(plan == build(expected, files=assets(packet, expected, inp["decoder_files"]), image_id=None),
            "Activos VLM CUDA divergentes")
    approval = read(packet / "interactive-approval.json")
    check_authorization(plan, approval["authorization"], approval["approved_sha256"], now=datetime.now(timezone.utc))
    claim = read(StageLease.for_host().owner)
    control = packet / "dq56-control"
    armed = read(control / "armed")
    group = host._cgroup(os.getpid())
    require(armed["operation_sha256"] == key == claim["operation_sha256"]
            and claim["authorization_sha256"] == approval["approved_sha256"]
            and claim["operation_id"] == expected["operation_id"]
            and armed["pid"] == os.getpid() and armed["cgroup_path"] == group
            and (host.CGROUPS / group.lstrip("/") / "memory.max").read_text().strip() == str(MEMORY_MAX)
            and not host.monitored_ollama(control / "monitor.jsonl", key), "Autorización o cgroup VLM CUDA divergente")

    if independent:
        from scripts.f53_independent_runtime import worker_origins

        worker_origins(independent)
    else:
        sys.path.append(inp["decoder"])
    output = packet / "execution"
    output.mkdir(mode=0o700)
    input_dirs = [packet / "views" / view for view in inp["views"]]
    output_dirs = [output / view for view in inp["views"]]
    phases = output / "phases.jsonl"
    with phases.open("xb", buffering=0) as stream:
        def trace(phase, **fields):
            stream.write(native_bytes({"phase": phase, "monotonic_ns": monotonic_ns(),
                                       "resources": phase_resources(), **fields}))

        tensors, timing = run_joint(input_dirs, Path(inp["checkpoint"]), output_dirs, runtime, trace,
                                    runner_path=Path(inp["runner"]), cache_path=Path(inp["cache"]))
    origins = {}
    if independent:
        origins["independent_runtime"] = worker_origins(
            independent, required_packages=("torch", "transformers", "tokenizers", "lmformatenforcer",
                                            "interegular", "jsonschema", "safetensors"))
    publish(output / "receipt.json", native_bytes({
        "identity": armed, "plan_sha256": digest(plan), "tensors": tensors, "timing": timing, **origins,
        "phase_sha256": file_digest(phases.read_bytes()),
        "runs": {view: file_digest((scope / "run.json").read_bytes())
                 for view, scope in zip(inp["views"], output_dirs, strict=True)},
    }))


if __name__ == "__main__":
    worker(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve(strict=True))
