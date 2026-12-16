#!/usr/bin/env python3
"""Resume the ordinary controller from its admitted, released Qwen E0."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import subprocess
import sys
from time import monotonic


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import run_dialoguevpr_after_quiet_window as quiet
from scripts import run_dialoguevpr_cuda_recovered as recovered
from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0 import qwen_cartographic_normalization as normalization
from src.tfg_phase0.dq56_ordinary_gate import require


def clip_audit(interpreter, state, receipt):
    from backend.atlas_api.dialogue_workers import StageStopped

    command = [interpreter, "-B", str(Path(__file__).resolve()), "--clip-audit"]
    report = {"session_id": state["query_id"], "stage": f"E{len(state['events']) - 1}",
              "interpreter": interpreter, "command": command, "cwd": str(ROOT)}
    started = monotonic()
    try:
        result = subprocess.run(command, cwd=ROOT, input=json.dumps(state), text=True, capture_output=True, timeout=60)
        report.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        require(result.returncode == 0, f"El auditor CLIP terminó con código {result.returncode}")
        audit = json.loads(result.stdout)
        require(audit["state_sha256"] == blocks.digest(state)
                and audit["status"] in {"READY_FOR_CT2L", "BLOCKED_TEXT_BUDGET"}, "Auditor CLIP divergente")
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        write_once(receipt, {**report, "status": "CLIP_AUDIT_FAILED", "reason": str(error),
                             "duration_ms": (monotonic() - started) * 1000})
        raise StageStopped("CLIP_AUDIT_FAILED", str(error)) from error
    write_once(receipt, {**report, "status": audit["status"], "result": audit, "duration_ms": (monotonic() - started) * 1000})
    return audit


def reconcile_e0(store, workers, session, manifest):
    operation = manifest["e0_operation"]
    require(session["status"] == "stopped" and session["stop_code"] == "INVALID_TEXT"
            and session["stop_detail"] == "admisión operativa divergente" and session["round"] == 0
            and not any(session[key] for key in ("queries", "text_proposals", "rankings", "turns", "panels")),
            "Checkpoint de diálogo fuera del punto de reconciliación")
    record, = session["workers"]
    require(record["operation"] == operation and record["status"] == "SUCCEEDED",
            "El checkpoint carece de un Qwen E0 satisfactorio")
    output = workers.validate(operation, record["terminal"])

    from backend.atlas_api.dialogue_ordinary import read

    workspace = Path(manifest["workspace"])
    packet = read(Path(manifest["e0_packet"]["path"]))
    key = packet["plan"]["operation_sha256"]
    require(blocks.digest(packet["expected"]) == key, "Identidad de la operación E0 divergente")
    decision = read(workspace / "native-state" / key / "decision.json")
    native = decision["terminal"]
    release = record["terminal"]["telemetry"]["dispatch_release"]
    release_path = Path(workers.lease.root) / f"{key}.release.json"
    projection_path = workspace / "released" / (key + ".json")
    projection = read(projection_path)
    require(native["status"] == "SUCCEEDED" and native["operation_sha256"] == key
            and native["release"]["verified"] and native["release"]["policy_compliant"]
            and decision["postflight"]["resource_release_verified"]
            and not workers.lease.owner.exists() and read(release_path)["terminal_sha256"] == blocks.digest(native)
            and release["terminal_sha256"] == blocks.digest(native)
            and release["release_sha256"] == binding(release_path)["sha256"]
            and release["output_sha256"] == binding(projection_path)["sha256"]
            and all(projection[field] == output[field] for field in ("raw_output", "format_proof", "producer")),
            "Los recibos Qwen E0 o de liberación son divergentes")
    state = session["text_state"]
    payload = {"state": state, "turns": [], "request": packet["expected"]["input"]["request"]}
    require(blocks.digest(payload) == operation["input_sha256"], "Entrada del E0 persistido divergente")
    proposal, review = store.contextual_text(session, payload, output)
    accepted = blocks.accept(state, proposal, review, arm="common")
    require(workers.audit(accepted)["status"] == "READY_FOR_CT2L", "La consulta de E0 no admite CT2L")
    checkpoint = {"operation_sha256": key, "terminal_sha256": release["terminal_sha256"],
                  "release_sha256": release["release_sha256"], "controller_stop_code": session["stop_code"],
                  "checkpoint_sha256": blocks.digest(session), "rechecked_admission_sha256": blocks.digest(review),
                  "repair": binding(Path(__file__).resolve()), "new_qwen_launches": 0}
    receipt = workspace / "e0-controller-reconciliation.json"
    if receipt.exists():
        require(read(receipt) == checkpoint, "La reconciliación registrada difiere del checkpoint")
    else:
        write_once(receipt, checkpoint)
    session.pop("stop_detail", None)
    store.transition(session, "queued")


def resume(path, fingerprint, instruction):
    original_run = recovered.run
    evaluate = normalization._verdict

    def evaluate_and_replay(*arguments):
        previous = quiet.fidelity.observer
        quiet.fidelity.observer = quiet.surface
        try:
            return evaluate(*arguments)
        finally:
            quiet.fidelity.observer = previous

    def run(manifest, permission):
        from backend.atlas_api import dialogue_native
        from backend.atlas_api.dialogue_ordinary import OrdinarySessions, OrdinaryWorkers

        os.environ["ATLAS_DIALOGUE_CLIP_PYTHON"] = manifest["ct2l_python"]
        workspace = Path(manifest["workspace"])
        previous_audit = dialogue_native.audit_clip
        dialogue_native.audit_clip = lambda state, receipt: clip_audit(manifest["ct2l_python"], state, receipt)
        try:
            workers = OrdinaryWorkers(workspace, manifest, permission)
            with closing(OrdinarySessions(workspace / "sessions", workers, workers.profile.area,
                                          visual_profile="B_adaptive", visual_minimum=9)) as store, store.lock:
                session = store.load(permission["session_id"])
                if session["status"] == "stopped" and not (workspace / "e0-controller-reconciliation.json").exists():
                    reconcile_e0(store, workers, session, manifest)
                    print("E0 recuperado del terminal conforme. Continúa CT2L.", flush=True)
            return original_run(manifest, permission)
        finally:
            dialogue_native.audit_clip = previous_audit

    recovered.run = run
    normalization._verdict = evaluate_and_replay
    try:
        return quiet.execute(path, fingerprint, instruction, False)
    finally:
        recovered.run = original_run
        normalization._verdict = evaluate


if __name__ == "__main__":
    if sys.argv[1:] == ["--clip-audit"]:
        quiet.fidelity.observer = quiet.surface
        print(json.dumps(blocks.audit_clip(json.load(sys.stdin))))
        raise SystemExit(0)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=lambda path: Path(path).resolve(strict=True))
    parser.add_argument("sha256")
    parser.add_argument("--authority", required=True, type=lambda path: Path(path).resolve(strict=True))
    args = parser.parse_args()
    os.umask(0o077)
    raise SystemExit(resume(args.scope, args.sha256, args.authority))
