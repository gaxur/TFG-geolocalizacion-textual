"""Puerto del lote VLM para una operación visual PGX."""

from hashlib import sha256
import os
from pathlib import Path
import sys
from types import ModuleType

from scripts import pgx_native_qwen as qwen
from scripts import qwen_vl_gb10_supervised as native
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, must


PROFILE = "vlm-batch"


class Port(qwen.MountedPort, native.Port):
    mount_entry = native.SOURCE
    mount_arguments = ("--pgx-mounted-vlm",)

    def __init__(self, directory, expected, plan, *, lease, cancelled, fingerprint):
        super().__init__(directory, expected, plan, lease=lease, cancelled=cancelled,
                         fetch_expected=lambda: expected,
                         live_files=lambda: native.assets(directory, expected, expected["input"]["decoder_files"]))
        self.document = directory / "mount.json"
        self.fingerprint = fingerprint


def packet_document(path, files=None):
    must(path.resolve(strict=True) == path, "PGX_VLM_ARTIFACT_DIVERGENT")
    raw = bounded_file(path, os.geteuid(), limit=4 * 1024**2)
    fingerprint = sha256(raw).hexdigest()
    if files is not None:
        must(fingerprint == files[str(path)], "PGX_VLM_ARTIFACT_DIVERGENT")
    return decode(raw), fingerprint


def load_quality_gate(path, fingerprint, uid):
    """Carga el validador fijado por el supervisor, fuera del paquete del runner."""
    path = Path(path)
    must(path.is_absolute() and path.resolve(strict=True) == path, "PGX_VLM_VALIDATOR_DIVERGENT")
    raw = bounded_file(path, uid)
    must(sha256(raw).hexdigest() == fingerprint, "PGX_VLM_VALIDATOR_DIVERGENT")
    identity = digest([str(path), fingerprint])
    name = f"src.tfg_phase0.pgx_visual_quality_{identity}"
    if name in sys.modules:
        return sys.modules[name]
    gate = ModuleType(name)
    gate.__package__ = "src.tfg_phase0"
    gate.__file__ = str(path)
    sys.modules[name] = gate
    try:
        exec(compile(raw, str(path), "exec"), gate.__dict__)
    except Exception:
        del sys.modules[name]
        raise
    return gate


def check_gate_binding(expected, plan, gate_sha256):
    """Evita consumir una reserva si el supervisor validaría otra tarea visual."""
    cache = Path(expected["input"]["cache"])
    gate_path = cache.with_name("visual_quality_gate.py")
    must(plan["files"].get(str(gate_path)) == gate_sha256
         and sha256(cache.read_bytes()).hexdigest() == plan["files"].get(str(cache)),
         "PGX_VLM_VALIDATOR_DIVERGENT")
    return cache


def validate_batch(expected, observed, output, *, gate, gate_sha256):
    from backend.atlas_api.dialogue_refinement_native import validate_gate_and_claims

    packet = output.parent
    pending, _ = packet_document(packet / "pending.json")
    plan = pending["plan"]
    must(pending["expected"] == expected and observed["policy_compliant"] is True
         and observed["resource_release_verified"] is True and observed["worker_close_verified"] is True
         and observed["cuda_pids"] == [] and observed["dq_post_exit"]["cgroup_state"] == "removed",
         "PGX_VLM_RELEASE_UNVERIFIED")
    files = plan["files"]
    inputs = expected["input"]
    runtime = plan["independent_runtime"]
    proof, _ = packet_document(output / "receipt.json")
    armed, _ = packet_document(packet / "dq56-control" / "armed")
    phases = output / "phases.jsonl"
    must(phases.resolve(strict=True) == phases, "PGX_VLM_ARTIFACT_DIVERGENT")
    phase_sha = sha256(bounded_file(phases, os.geteuid(), limit=4 * 1024**2)).hexdigest()
    must(proof["identity"] == armed and proof["plan_sha256"] == digest(plan)
         and proof["tensors"] == 750 and phase_sha == proof["phase_sha256"]
         and list(proof["runs"]) == inputs["views"] and proof["independent_runtime"]["python"] == runtime["python"],
         "PGX_VLM_RECEIPT_DIVERGENT")
    if inputs.get("explicit_cuda_close"):
        must(native.valid_cuda_close(proof), "PGX_VLM_RELEASE_UNVERIFIED")
    cache = check_gate_binding(expected, plan, gate_sha256)

    records = {}
    for name in inputs["views"]:
        directory = packet / "views" / name
        fixture, _ = packet_document(directory / "fixture.json", files)
        quality_policy, _ = packet_document(directory / "quality-policy.json", files)
        gate.validate_policy(quality_policy)
        view, view_sha = packet_document(output / name / "run.json")
        selection, = fixture["associations"]
        key = selection[inputs.get("view_identity", "candidate_id")]
        must(view_sha == proof["runs"][name] and key not in records, "PGX_VLM_VIEW_DIVERGENT")
        records[key] = validate_gate_and_claims(view, fixture, selection, directory, gate,
                                               quality_policy=quality_policy, vision_cache=cache, cuda=True)
    return {"views": records, "resources": {"loading": proof["timing"],
                                           "views": {cid: row["resources"] for cid, row in records.items()}}}


class Supervisor(native.VisualSupervisor):
    modes = ("real",)
    build_plan = staticmethod(native.build)

    def __init__(self, *, gate, gate_sha256, **kwargs):
        super().__init__(**kwargs)
        self.gate = gate
        self.gate_sha256 = gate_sha256

    def _terminal(self, expected, verdict, observed, output):
        status, result = verdict["status"], None
        if status == "SUCCEEDED":
            try:
                result = validate_batch(expected, observed, output, gate=self.gate, gate_sha256=self.gate_sha256)
            except (OSError, ValueError, RuntimeError, KeyError, TypeError):
                status = "FAILED"
        return {"operation_id": expected["operation_id"], "status": status, "result": result,
                "postflight_sha256": digest(observed)}


class Adapter(qwen.Adapter):
    def __init__(self, *args, gate_source, gate_sha256, gate_uid=0, **kwargs):
        super().__init__(*args, **kwargs)
        self.gate = load_quality_gate(gate_source, gate_sha256, gate_uid)
        self.gate_sha256 = gate_sha256

    def _operation(self, key, record, cancelled):
        scope = record["scope"]
        folder, expected, plan, approval = self.refinement_packet(key, record, PROFILE)
        must(plan["independent_runtime"] == expected["input"]["independent_runtime"]
             and scope["timeout_seconds"] == plan["timeout_seconds"] == native.TIMEOUT
             and plan["cgroup_memory_max"] == native.MEMORY_MAX
             and plan == native.build(expected, files=plan["files"], image_id=None), "PGX_VLM_PLAN_DIVERGENT")
        check_gate_binding(expected, plan, self.gate_sha256)
        port = self.create_port(Port, key, record, expected, folder, expected, plan,
                                lease=self.lease, cancelled=cancelled, fingerprint=scope["mount_sha256"])
        supervisor = Supervisor(state=self.state, inbox=folder / "inbox", lease=self.lease, worker=port,
                                gate=self.gate, gate_sha256=self.gate_sha256)
        return supervisor, port, expected, plan, approval

    @staticmethod
    def project(terminal, port):
        return terminal["result"]
