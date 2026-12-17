"""Run Qwen snapshot verification once under the existing CPU verification supervisor."""

from datetime import datetime, timedelta
from pathlib import Path
import sys
from uuid import uuid4

PROJECT = Path(__file__).resolve().parents[4]
NATIVE = PROJECT / ".runtime/mvp-general-development/native"
sys.path.insert(0, str(NATIVE))
sys.path.insert(1, str(PROJECT))

from scripts import run_dq_checkpoint_verification as verification
from scripts.dq_pilot32_e0_contract import MODEL
from scripts.qwen_snapshot_verification import BLOCK_BYTES
from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require

host = verification.host
SESSION_ID = "7ba87f0f-d712-4e4b-8b3b-dc0f9f589224"
PURPOSE = "qwen_snapshot_sha256_comparison_only"
WORKER = NATIVE / "scripts/qwen_snapshot_verification.py"
DEADLINE = datetime.fromisoformat("2026-11-27T23:59:00+01:00")
TIMEOUT = 600


def asset_hashes():
    files = {
        "worker": WORKER, "launcher": Path(__file__), "reader": NATIVE / "scripts/run_dq_cpu_worker.py",
        "manifest": NATIVE / "src/tfg_phase0/f5_text_transform.py",
        "qwen_contract": NATIVE / "scripts/dq_pilot32_e0_contract.py",
        "supervisor": NATIVE / "research/dq_pilot53_supervisor.py",
        "stage_lease": NATIVE / "research/dq_pilot_stage_lease_v1.py",
        "memory_guard": host.HOST_CODE, "cpu_launcher": NATIVE / "scripts/run_dq_cpu_resident.py",
        "checkpoint_supervisor": PROJECT / "scripts/run_dq_checkpoint_verification.py",
        "cpu_postflight": NATIVE / "scripts/run_dq_e1_multivisual.py",
    }
    return {key: file_digest(path.read_bytes()) for key, path in files.items()}


def build_plan(expected, *, files, image_id):
    require(image_id is None, "la verificación utiliza el aislamiento CPU existente")
    return {
        "contract_version": "atlas-qwen-snapshot-verification-plan-v1",
        "operation_sha256": digest(expected), "files": files, "image_id": None,
        **{key: expected[key] for key in ("operation_id", "mode", "purpose", "policy_sha256")},
        "block_bytes": BLOCK_BYTES, "timeout_seconds": TIMEOUT,
        "maximum_launches": 1, "retries": 0, "maximum_model_loads": 0, "maximum_generate_calls": 0,
    }


class QwenVerificationPort(verification.VerificationPort):
    def verify_packet(self):
        packet = read(self.packet / "plan.pending.json")
        expected = self.fetch_expected()
        require(packet == {"expected": expected, "plan": self.plan, "plan_sha256": digest(self.plan)}
                and self.plan == build_plan(expected, files=asset_hashes(), image_id=None)
                and expected["checkpoint"] == str(self.checkpoint)
                and expected["manifest_sha256"] == MODEL["artifact_manifest_sha256"],
                "paquete o checkpoint de comparación divergente")

    def start(self, plan):
        self.verify_packet()
        owner = read(self.lease.owner)
        require(plan == self.plan and owner["operation_sha256"] == plan["operation_sha256"]
                and owner["operation_id"] == plan["operation_id"]
                and host._unit(self.unit)["LoadState"] == "not-found"
                and host._other_pipeline_absent() and not host.ollama_models() and not host._cuda_pids()
                and not host.command("docker", "ps", "--quiet", "--filter",
                                     "label=atlas.dq.operation-sha256").strip(),
                "permiso, exclusividad o unidad de verificación divergente")
        self.control.mkdir(mode=0o700)
        return self.launch_worker(plan, WORKER, self.control, self.packet / "plan.pending.json")


class QwenVerificationSupervisor(verification.VerificationSupervisor):
    build_plan = staticmethod(build_plan)

    def _terminal(self, expected, verdict, observed, output):
        status = verdict["status"]
        reason = verdict["stop_reason"]
        receipts = {}
        control = self.worker.control
        for label, strategy in zip(("B", "A"), expected["readers"]):
            path = control / f"{label}-receipt.json"
            if path.is_file():
                data = read(path)
                require(data["operation_sha256"] == digest(expected)
                        and data["model_loads"] == data["generate_calls"] == 0
                        and data["manifest_sha256"] == expected["manifest_sha256"]
                        and data["strategy"] == strategy, "recibo de lectura divergente")
                receipts[label] = file_digest(path.read_bytes())
        if status == "SUCCEEDED" and not (observed["policy_compliant"] and "B" in receipts
                and ("A" in receipts or (control / "A-skipped.json").is_file())):
            status, reason = "FAILED", "verificación incompleta o postflight no conforme"
        return {
            "operation_id": expected["operation_id"], "operation_sha256": digest(expected),
            "status": status, "stop_reason": reason, "reader_receipts": receipts,
            "postflight_sha256": digest(observed),
        }


def main():
    require(len(sys.argv) == 2, "proporcionar la ruta del checkpoint de Qwen")
    cutoff = DEADLINE - timedelta(seconds=TIMEOUT + 60)
    require(datetime.now(DEADLINE.tzinfo) < cutoff, "reserva insuficiente para verificación y postflight")
    checkpoint = Path(sys.argv[1]).resolve(strict=True)
    operation_id = str(uuid4())
    root = NATIVE.parent / "qwen-checkpoint-verification" / operation_id
    expected = {
        "operation_id": operation_id, "session_id": SESSION_ID, "component": "qwen",
        "mode": "real", "purpose": PURPOSE,
        "checkpoint": str(checkpoint), "model_revision": MODEL["revision"],
        "manifest_sha256": MODEL["artifact_manifest_sha256"], "policy_sha256": verification.POLICY_SHA256,
        "readers": ["RWF_DONTCACHE", "buffered"],
    }
    plan = build_plan(expected, files=asset_hashes(), image_id=None)
    packet = root / "packet"
    document = packet / "plan.pending.json"
    publish(document, native_bytes({"expected": expected, "plan": plan, "plan_sha256": digest(plan)}))
    lease = verification.StageLease.for_host()
    port = QwenVerificationPort(plan=plan, packet=packet, checkpoint=checkpoint, control=root / "dq56-control",
                                output=root / "execution", fetch_expected=lambda: read(document)["expected"],
                                lease=lease)
    supervisor = QwenVerificationSupervisor(state=root / "state", inbox=root, lease=lease, worker=port)
    approval = {
        "contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": digest(expected),
        "plan_sha256": digest(plan), "expires_at": cutoff.isoformat(),
        "mode": "real", "maximum_launches": 1, "approved": True,
    }
    approved_sha256 = file_digest(native_bytes(approval))
    print(root, flush=True)
    publish(root / "authorization.operator.json", native_bytes({
        "authorization": approval, "approved_sha256": approved_sha256,
    }))
    terminal = supervisor.run(expected, plan, authorization=approval,
                              approved_sha256=approved_sha256, output=port.output)
    print(native_bytes(terminal).decode(), end="", flush=True)


if __name__ == "__main__":
    main()
