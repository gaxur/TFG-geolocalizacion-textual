#!/usr/bin/env python3
"""Emite un permiso individual para la campaña funcional H26 en PGX compartida."""

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from urllib.request import urlopen
from uuid import UUID


ROOT = Path(__file__).resolve().parents[4]
RUNTIME = ROOT / ".runtime/mvp-general-development"
NATIVE = RUNTIME / "native-ct2l-text-dq-8x1"
SESSION = "7ba87f0f-d712-4e4b-8b3b-dc0f9f589224"
CAMPAIGN = "VALIDACIÓN FUNCIONAL AUTÓNOMA CON RESPUESTAS SIMULADAS"
COMPONENTS = {"text": "qwen", "retrieval": "crosstext2loc", "question": "dq_pilot"}


def authorize():
    sys.path[:0] = [str(ROOT), str(NATIVE)]
    import src.tfg_phase0 as phase0

    phase0.__path__.append(str(NATIVE / "src/tfg_phase0"))
    from src.tfg_phase0.dialogue_text_blocks import CARTOGRAPHIC_UNITS_PROMPT_VERSION
    from backend.atlas_api.dialogue_h26 import (
        B10_OPERATION, CT2L_TEXT_LOADER, CT2L_TEXT_VALIDATION, DQ_MLP_VALIDATION,
        Q1_PARALLEL_STOP_OPERATION, Q1_STOP_OPERATION, Q1_THP_STOP_OPERATION,
        validate_h26_prefill_profile,
    )
    from research import dq_pilot53_supervisor as visual
    from research import dq_supervised_ct2l as ct2l
    from research import dq_supervised_qwen_cpu as qwen
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes, publish, read, require
    from scripts.prepare_dq_pilot53_worker import RUNTIME as VISUAL_RUNTIME
    from scripts.qwen_cpu_parallelism import PARALLELISM

    with urlopen(f"http://127.0.0.1:8080/api/v1/dialogue/sessions/{SESSION}", timeout=5) as response:
        live = json.load(response)
    require(live["id"] == SESSION and live["source"] == "supervised"
            and live["status"] == "awaiting_authorization"
            and live["admission_policy"] == "general" and live["automatic_abstention"] is False,
            "La API no confirma una operación pendiente de la campaña H26")
    worker = live["operations"][-1]
    operation, scope = worker["operation"], worker["approval_scope"]
    stage, index = operation["stage"], operation["round"]
    require(stage == live["pending_stage"] and worker["status"] == "awaiting_authorization"
            and operation["session_id"] == SESSION and index == live["round"]
            and stage in COMPONENTS and 0 <= index <= 3
            and (stage != "text" or index > 0) and (stage != "question" or index < 3),
            "Etapa fuera del alcance de la campaña H26")
    operation_id = operation["operation_id"]
    require(str(UUID(operation_id)) == operation_id, "UUID de operación inválido")
    root = RUNTIME / "operations" / operation_id
    approved = root / "authorization.operator.json"
    pending = read(root / "pending.json")
    expected, plan = pending["expected"], pending["plan"]
    operation_sha, plan_sha = digest(expected), digest(plan)
    preflight_path = root / "preflight.json"
    preflight_sha = file_digest(preflight_path.read_bytes())
    proof = read(preflight_path)
    expected_scope = dict(session_id=SESSION, stage=f"E{index}", component=COMPONENTS[stage],
                          operation_id=operation_id, operation_sha256=operation_sha,
                          plan_sha256=plan_sha, preflight_sha256=preflight_sha,
                          status="PENDING_OPERATOR_AUTHORIZATION", mode="real", maximum_launches=1, retries=0)
    require(scope == read(root / "authorization.request.json") == expected_scope
            and expected["component"] == COMPONENTS[stage] and expected["ground_truth_used"] is False
            and expected["mode"] == plan["mode"] == "real"
            and expected["stage"] == plan["stage"] == f"E{index}"
            and expected["operation_id"] == plan["operation_id"] == operation_id
            and expected["session_id"] == plan["session_id"]
            and digest(expected["input"]) == expected["input_sha256"]
            and plan["operation_sha256"] == operation_sha
            and plan["maximum_launches"] == 1 and plan["retries"] == 0
            and proof["status"] == "PASS_NO_INFERENCE"
            and proof["proof"]["expected_operation_sha256"] == operation_sha
            and proof["proof"]["verified_plan_sha256"] == plan_sha
            and proof["proof"]["exclusive_pipeline_checked"] is True
            and visual._snapshot_ok(proof["proof"]),
            "Planes, solicitud y preflight sellados divergentes")
    if stage == "retrieval":
        require(expected["session_id"] == f"dq-iterative-{SESSION}"
                and expected["model"] == ct2l.CT2L_IDENTITY and plan["image_id"] == ct2l.IMAGE_ID
                and expected["configuration_sha256"] == ct2l.sha(ct2l.CONFIG)
                and expected["policy_sha256"] == ct2l.POLICY_SHA256
                and expected["input"]["gallery_ids"] == ["madrid-50m"] and expected["input"]["k"] == 253,
                "El plan no corresponde a CT2L exhaustivo en D004")
    elif stage == "text":
        require(expected["session_id"] == f"dq-iterative-{SESSION}"
                and expected["model"] == qwen.BLOCK_MODEL and plan["image_id"] == qwen.IMAGE
                and expected["configuration_sha256"] == qwen.CONFIG_SHA256
                and expected["policy_sha256"] == qwen.POLICY_B_SHA256
                and expected["input"]["request"]["prompt_version"] == CARTOGRAPHIC_UNITS_PROMPT_VERSION
                and qwen.h26_parallelism_applies(expected["session_id"], expected["stage"], "qwen"),
                "El plan no corresponde a Qwen textual 8/1 de H26")
    else:
        request = expected["input"]["request"]
        require(expected["session_id"] == f"dq-dev-b-flexible-{operation_id}"
                and request["query_id"] == f"{SESSION}-E{index}"
                and request.get("automatic_abstention", False) is False
                and expected["model"] == {"model_id": "graysonggg/dlgpr", "revision": visual.MODEL_REVISION}
                and expected["configuration_sha256"] == file_digest(VISUAL_RUNTIME.read_bytes())
                and expected["policy_sha256"] == visual.POLICY_SHA256 and plan["image_id"] is None,
                "El plan no corresponde a DQ-Pilot de H26")

    lease = StageLease.for_host()
    with lease._guard(reject_busy=True):
        session = read(RUNTIME / "sessions" / f"{SESSION}.json")
        require(session["status"] == live["status"] and session["pending"]["ready_file"] == str(approved)
                and session["workers"][-1] == worker, "La sesión cambió durante la comprobación")
        if stage == "retrieval":
            validation = read(RUNTIME / CT2L_TEXT_VALIDATION)
            recovery = session["retrieval_memory_recoveries"]
            require(len(recovery) == 1 and recovery[0]["prior_retrieval_operation_id"] == B10_OPERATION
                    and recovery[0]["validation_sha256"] == digest(validation)
                    and (index != 0 or recovery[0]["operation_id"] == operation_id)
                    and validation["status"] == "PASS_TEXT_TRANSFER_EQUIVALENCE"
                    and validation["loader"] == CT2L_TEXT_LOADER
                    and all(plan["files"][key] == value for key, value in validation["source_sha256"].items())
                    and plan["files"]["targets"] == digest(dict(
                        resource_root=str(ROOT), clip=str(Path.home() / ".cache/clip/ViT-L-14-336px.pt"),
                        output=str(root / "execution"), loader=CT2L_TEXT_LOADER)),
                    "El plan no deriva de la intervención CT2L validada para B-10")
        if stage == "question":
            validation = read(RUNTIME / DQ_MLP_VALIDATION)
            recovery = session["question_memory_recoveries"]
            measured = proof["proof"]["worker_validate_only"]
            validate_h26_prefill_profile(RUNTIME, validation, plan["files"]["cpu_worker"],
                                         plan["files"]["runtime_implementation"], plan["files"]["cpu_parallelism_helper"])
            require([row["prior_question_operation_id"] for row in recovery] ==
                    [Q1_STOP_OPERATION, Q1_THP_STOP_OPERATION, Q1_PARALLEL_STOP_OPERATION]
                    and recovery[-1]["validation_sha256"] == digest(validation)
                    and measured["thp_disabled"] is True and measured["thread_profile"] == PARALLELISM,
                    "El preflight no acredita el perfil del prefill de DQ-Pilot")
            if index == 0:
                prior = read(RUNTIME / "operations" / Q1_PARALLEL_STOP_OPERATION / "pending.json")["expected"]["input"]
                require(all(expected["input"][key] == prior[key] for key in
                            ("ranking_sha256", "reserve_sha256", "panel_sha256", "candidates_and_photos_sha256"))
                        and {k: v for k, v in request.items() if k not in {"session_id", "request_id"}}
                        == {k: v for k, v in prior["request"].items() if k not in {"session_id", "request_id"}},
                        "La pregunta Q1 recuperada cambió las entradas de inferencia")
        require(not lease.owner.exists() and not (lease.root / f"{operation_sha}.claim.json").exists()
                and not (root / "execution").exists() and not approved.exists(),
                "StageLease ocupado u operación ya autorizada o consumida")
        now = datetime.now(timezone.utc)
        authorization = dict(contract_version="atlas-dq53-operator-approval-v1",
                             operation_sha256=operation_sha, plan_sha256=plan_sha, mode="real",
                             expires_at=(now + timedelta(minutes=3)).isoformat(),
                             maximum_launches=1, approved=True)
        approved_sha = file_digest(native_bytes(authorization))
        visual.check_authorization(plan, authorization, approved_sha, now=now)
        publish(root / "authorization.delegation.json", native_bytes(dict(
            campaign=CAMPAIGN, authority="Autorización expresa del usuario para H26 en PGX compartida",
            issued_at=now.isoformat(), scope=scope, approved_sha256=approved_sha)))
        publish(approved, native_bytes(dict(authorization=authorization, approved_sha256=approved_sha)))
    print(f"Permiso de un lanzamiento publicado para {stage} E{index}: {operation_id}")


if __name__ == "__main__":
    authorize()
