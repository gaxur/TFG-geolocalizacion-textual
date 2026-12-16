#!/usr/bin/env python3
"""Recupera un E0 ordinario admitido tras un veto de memoria de CT2L."""

import argparse
from contextlib import closing
from datetime import datetime, timedelta, timezone
import importlib.util
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import run_dialoguevpr_cuda_recovered as recovered
from scripts.dq56_ordinary_driver_probe import write_once
from scripts.prepare_ordinary_dq56_candidates import binding
from scripts.resume_dialoguevpr_after_e0 import clip_audit
from scripts.run_ordinary_dialoguevpr import approval, bound
from src.tfg_phase0 import dialogue_fidelity_equivalence as fidelity, dialogue_observer_surface_aliases as surface
from src.tfg_phase0 import dialogue_text_blocks as blocks, pgx_trajectory_scope as trajectory
from src.tfg_phase0.dq56_ordinary_gate import require
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_supervisor_dispatch import decode, expiry


def read(path):
    return decode(path.read_bytes())


def release_record(workspace, lease, worker):
    op = worker["operation"]
    pointer = read(workspace / f"{op['operation_id']}.packet.json")
    require(pointer["operation"] == op, "Identidad del worker recuperado divergente")
    key = pointer["native"]
    decision = workspace / "native-state" / key / "decision.json"
    body = read(decision)
    release = lease / (key + ".release.json")
    telemetry = worker["terminal"]["telemetry"]["dispatch_release"]
    require(body["terminal"]["operation_sha256"] == key
            and body["terminal"]["status"] == telemetry["status"] == worker["status"]
            and body["postflight"]["resource_release_verified"] is True
            and read(release)["terminal_sha256"] == telemetry["terminal_sha256"] == blocks.digest(body["terminal"])
            and binding(release)["sha256"] == telemetry["release_sha256"], "Liberación del worker no verificable")
    return key, binding(decision), binding(release)


def configure(original):
    recovered.wire(original)
    recovered.verify_photo_inventory(original)
    from src import tfg_phase0

    native = Path(original["native_root"])
    sys.path.append(str(native))
    tfg_phase0.__path__.append(str(native / "src/tfg_phase0"))
    custody = recovered.read(original["local_custody"])["cuda_recovery"]
    bound(custody["probe"])
    bound(custody["postflight"])
    name = "scripts.run_dq_flexible_concise"
    spec = importlib.util.spec_from_file_location(name, bound(custody["archived_dialogue_helper"]))
    require(name not in sys.modules, "Auxiliar de DialogueVPR importado antes del sellado")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    from backend.atlas_api import dialogue_native

    fidelity.observer = surface
    dialogue_native.audit_clip = lambda state, receipt: clip_audit(original["ct2l_python"], state, receipt)


def prepare(source, original, workspace, instruction):
    from backend.atlas_api.dialogue_ordinary import OrdinarySessions, OrdinaryWorkers

    previous = Path(original["workspace"])
    session_id = original["coordinator"]["session_id"]
    checkpoint = previous / "sessions" / f"{session_id}.json"
    session = read(checkpoint)
    require(session["status"] == "stopped" and session["stop_code"] == "STOPPED_MEMORY"
            and session["round"] == 0 and not (session["rankings"] or session["panels"] or session["turns"])
            and len(session["queries"]) == 1, "Checkpoint fuera de CT2L E0")
    text, failed = session["workers"]
    require([(r["operation"]["stage"], r["status"]) for r in (text, failed)]
            == [("text", "SUCCEEDED"), ("retrieval", "STOPPED_MEMORY")], "Secuencia de terminales divergente")
    lease = Path(recovered.read(original["local_custody"])["lease"])
    text_key, text_decision, text_release = release_record(previous, lease, text)
    _, ct2l_decision, ct2l_release = release_record(previous, lease, failed)
    prior = read(previous / "qwen-e0.terminal.json")
    require(prior["terminal"]["status"] == "ADMITTED_AND_RELEASED"
            and prior["terminal"]["validated_decision_sha256"] == blocks.digest(session["text_admissions"]["0"])
            and prior["terminal"]["native_terminal_sha256"] == blocks.digest(read(bound(text_decision))["terminal"])
            and prior["operation"] == read(previous / "qwen-e0.json")
            and recovered.read(original["e0_packet"])["plan"]["operation_sha256"] == text_key,
            "Admisión E0 divergente")

    workspace.mkdir(mode=0o700)
    executed_code = workspace / "recovery-runner.executed.py"
    with executed_code.open("xb") as output:
        output.write(Path(__file__).read_bytes())
    receipt = {"source_scope": binding(source), "checkpoint": binding(checkpoint),
               "e0_admission": binding(previous / "qwen-e0.terminal.json"), "e0_native_decision": text_decision,
               "e0_release": text_release, "ct2l_previous_decision": ct2l_decision, "ct2l_previous_release": ct2l_release,
               "instruction": binding(instruction), "implementation": binding(executed_code),
               "e0_qwen_launches": 0, "ct2l_e0_new_launches": 1,
               "total_new_gb10_launches": 10, "window_seconds": 5400, "further_retries": 0}
    receipt_path = workspace / "checkpoint-recovery.json"
    write_once(receipt_path, receipt)
    mounts = {**recovered.read(original["mount_configuration"]), "packets": str(workspace / "packets")}
    write_once(workspace / "mounts.json", mounts)
    coordinator = original["coordinator"]
    manifest = {**original, "workspace": str(workspace), "mount_configuration": binding(workspace / "mounts.json"),
                "checkpoint_recovery": binding(receipt_path), "coordinator": {**coordinator, "fixed_inputs": {
                    **coordinator["fixed_inputs"], "checkpoint_recovery": binding(receipt_path)["sha256"]}}}
    scope_path = workspace / "scope.json"
    write_once(scope_path, manifest)
    seal = binding(scope_path)["sha256"]
    now = datetime.now(timezone.utc)
    authority_path = workspace / "authorization.operator.json"
    write_once(authority_path, {"approved": True, "scope_sha256": seal, "session_id": session_id,
                               "expires_at": (now + timedelta(seconds=receipt["window_seconds"])).isoformat()})
    grant = approval(authority_path, manifest, seal)
    write_once(workspace / "started.json", {"started_at": now.isoformat()})
    e0 = trajectory.child(manifest["coordinator"], grant, [], manifest["coordinator"]["fixed_inputs"],
                          stage_id="qwen-e0", input_sha256=prior["operation"]["input_sha256"],
                          plan_sha256=prior["operation"]["native_plan_sha256"], now=now)
    write_once(workspace / "qwen-e0.json", e0)
    workers = OrdinaryWorkers(workspace, manifest, grant)
    with closing(OrdinarySessions(workspace / "sessions", workers, workers.profile.area,
                                  visual_profile="B_adaptive", visual_minimum=9)) as store:
        require(blocks.digest(store.retrieval_payload(session)) == failed["operation"]["input_sha256"],
                "La consulta CT2L E0 cambió tras la recuperación")
        session["retrieval_memory_recoveries"] = [{"receipt": binding(receipt_path), "prior_retrieval": session["workers"].pop(),
                                                    "previous_stop_detail": session.pop("stop_detail")}]
        store.transition(session, "queued")
    return manifest, grant


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=lambda p: Path(p).resolve(strict=True))
    parser.add_argument("source_sha256")
    parser.add_argument("workspace", type=lambda p: Path(p).resolve())
    parser.add_argument("authority", type=lambda p: Path(p).resolve(strict=True))
    args = parser.parse_args()
    os.umask(0o077)
    require(args.workspace.parent == args.source.parent.parent, "Espacio de recuperación fuera de desarrollo")
    original = recovered.verify(args.source, args.source_sha256)
    configure(original)
    claim = args.source.parent.with_name(args.source.parent.name + "-ct2l-recovery.json")
    if claim.exists():
        require(read(claim)["workspace"] == str(args.workspace), "El presupuesto de recuperación ya tiene expediente")
    scope_path = args.workspace / "scope.json"
    if args.workspace.exists():
        manifest = read(scope_path)
        receipt = recovered.read(manifest["checkpoint_recovery"])
        require(receipt["source_scope"] == binding(args.source) and receipt["instruction"] == binding(args.authority)
                and manifest["workspace"] == str(args.workspace), "Expediente de recuperación divergente")
        require(binding(args.workspace / "recovery-runner.executed.py")["sha256"] == receipt["implementation"]["sha256"],
                "El código archivado de recuperación difiere del recibo")
        bound(manifest["mount_configuration"])
        grant = approval(args.workspace / "authorization.operator.json", manifest, binding(scope_path)["sha256"])
    else:
        manifest, grant = prepare(args.source, original, args.workspace, args.authority)
    fixed_file(claim, blocks.canonical_bytes({"source_sha256": args.source_sha256, "workspace": str(args.workspace),
                                             "scope_sha256": binding(scope_path)["sha256"]}) + b"\n")
    with recovered.ComputeOccupancy() as occupancy, recovered.controlled_host(occupancy, expiry(grant["expires_at"])):
        require(occupancy.count() == 0, "GB10 ocupada al recuperar el checkpoint")
        return recovered.run(manifest, grant)


if __name__ == "__main__":
    raise SystemExit(main())
