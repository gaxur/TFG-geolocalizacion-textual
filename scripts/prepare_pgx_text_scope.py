#!/usr/bin/env python3
"""Prepara paquetes sin permiso para Qwen y CT2L en desarrollo protegido."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

PROJECT = Path(__file__).resolve().parents[1]
RELEASE = Path(os.environ.get("ATLAS_PGX_TEXT_RELEASE", PROJECT)).resolve(strict=True)
sys.path[:0] = [str(RELEASE), str(PROJECT)]

from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.pgx_native_session import bound_native_session
from src.tfg_phase0.pgx_observer_dispatch import fixed_file
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, digest, must, valid_session, valid_sha
from src.tfg_phase0.pgx_trajectory_scope import CONDITIONAL_E0_PARENTS, ORDINARY_CONDITIONAL_CONTRACT, validate_budget
from src.tfg_phase0.qwen_cartographic_blocks import operation_input, validate_input


def prepare(request, pending, budget_template, *, custody_sha256, normalizer):
    from src import tfg_phase0

    project_modules = str(PROJECT / "src/tfg_phase0")
    if project_modules not in tfg_phase0.__path__:
        tfg_phase0.__path__.append(project_modules)
    from scripts.check_ordinary_dialoguevpr_candidate import coordinator_plan

    must(request.keys() == {"contract", "operation", "authority_sha256"}
         and request["contract"] == "atlas-pgx-protected-dispatch-request/v1"
         and valid_sha(request["authority_sha256"]) and valid_sha(custody_sha256), "PGX_FIRST_TEXT_REQUEST_DIVERGENT")
    operation = request["operation"]
    must(operation.keys() == {"session_id", "operation_id", "stage", "round", "source", "input_sha256"}
         and valid_session(operation["session_id"]) and valid_session(operation["operation_id"])
         and operation["stage"] == "text" and type(operation["round"]) is int and operation["round"] == 0
         and operation["source"] == "supervised", "PGX_FIRST_TEXT_REQUEST_DIVERGENT")
    packet = decode(pending)
    must(packet.keys() == {"expected", "plan"}, "PGX_FIRST_TEXT_PACKET_DIVERGENT")
    expected, plan = packet["expected"], packet["plan"]
    bound_native_session("qwen-text", expected, operation["session_id"])
    inputs = expected["input"]
    validate_input(inputs, stage="E0")
    must(expected["operation_id"] == operation["operation_id"] and expected["stage"] == "E0"
         and expected["mode"] == "real" and expected["ground_truth_used"] is False
         and inputs["state"]["query_id"] == operation["session_id"] and inputs["turns"] == []
         and inputs["arm"] == "common" and expected["input_sha256"] == digest(inputs)
         and operation["input_sha256"] == digest({key: inputs[key] for key in ("state", "turns", "request")})
         and plan["operation_sha256"] == digest(expected) and plan["image_id"] is None
         and type(plan["maximum_launches"]) is int and plan["maximum_launches"] == 1
         and type(plan["retries"]) is int and plan["retries"] == 0, "PGX_FIRST_TEXT_PACKET_DIVERGENT")
    code = sha256(normalizer.read_bytes()).hexdigest()
    must(Path(normalizer).name == "qwen_cartographic_normalization.py"
         and plan["files"].get(str(normalizer)) == code, "PGX_FIRST_TEXT_NORMALIZER_DIVERGENT")
    document = coordinator_plan(budget_template, operation["session_id"])
    document.update(contract=ORDINARY_CONDITIONAL_CONTRACT, status="SEALED_FOR_APPROVAL", fixed_inputs={
        "native_scope": sha256(pending).hexdigest(), "e0_native_plan": digest(plan),
        "e0_input": operation["input_sha256"], "normalization_policy": code, "custody_receipt": custody_sha256,
    })
    document["stage_order"][0]["requires"] = CONDITIONAL_E0_PARENTS
    validate_budget(document)
    budget = document["operation_types"]["qwen"]
    must(plan["timeout_seconds"] == budget["timeout_s"] and plan["cgroup_memory_max"] == budget["memory_bytes"],
         "PGX_FIRST_TEXT_BUDGET_DIVERGENT")
    return document


def check_development_trajectory(checkpoint, document, index, code):
    from src.tfg_phase0.pgx_trajectory_scope import CONTROL_CONTRACT, CONTROL_MODULES, DIALOGUE_MODULES, reviewed_variant

    if document["contract"] == CONTROL_CONTRACT:
        must(index == 0 and not checkpoint["turns"] and not checkpoint["panels"]
             and "prefix_reuse" not in checkpoint and document["variant"] in CONTROL_MODULES, code)
        modules = CONTROL_MODULES[document["variant"]]
    else:
        must("prefix_reuse" not in checkpoint and "dialogue_continuation" not in checkpoint, code)
        modules = DIALOGUE_MODULES[reviewed_variant(document)]
    must(type(index) is int and index in range(4)
         and digest(checkpoint.get("interactive_modules")) == digest(modules), code)


def reviewed_text_history(checkpoint, request, ledger):
    """Confronta E0–E3 con los cierres de custodia antes de leer los activos del modelo."""
    from src.tfg_phase0.development_dialogue_profile import verify_session
    from src.tfg_phase0.pgx_trajectory_scope import child
    from src.tfg_phase0.refinement_pipeline import PGX_DEVELOPMENT_TEXT_SHA256

    doc, permission = ledger.document, ledger.approval
    fixed = doc["fixed_inputs"]
    operation = request["operation"]
    index = operation["round"]
    code = "PGX_TEXT_HISTORY_DIVERGENT"
    check_development_trajectory(checkpoint, doc, index, code)
    must(checkpoint["round"] == index == len(checkpoint["turns"]) == len(checkpoint["rankings"])
         and len(checkpoint["queries"]) == len(checkpoint["text_proposals"]) == index
         and checkpoint["id"] == doc["session_id"] == operation["session_id"]
         and request["authority_sha256"] == digest(permission)
         and sha256(checkpoint["description"].encode()).hexdigest() == PGX_DEVELOPMENT_TEXT_SHA256, code)
    verify_session(checkpoint, seal=fixed["dialogue_profile"])
    slot = f"qwen-e{index}"
    history = ledger._history(slot)
    child(doc, permission, history, fixed, stage_id=slot,
          input_sha256=operation["input_sha256"], plan_sha256="0"*64)
    state = checkpoint["text_state"]
    must(state["query_id"] == checkpoint["id"] and state["original"]["literal"] == checkpoint["description"]
         and len(state["events"]) == index, code)
    releases = {row["operation"]["slot_id"]:row["terminal"] for row in history}
    for k, turn in enumerate(checkpoint["turns"]):
        answer = releases[f"observer-q{k+1}"]
        event = state["events"][k]
        previous = {**state, "events":state["events"][:k+1]}
        must(turn.keys() == {"question", "answer", "round", "clarifications"}
             and type(turn["round"]) is int and turn["round"] == k+1 and turn["clarifications"] == []
             and answer["status"] == "ADMITTED_AND_RELEASED" and answer["output_sha256"] == digest(turn)
             and checkpoint["text_proposals"][k] == {key:event[key] for key in ("proposal", "review")}
             and digest(previous) == checkpoint["queries"][k]["state_sha256"]
             == releases[f"qwen-e{k}"]["output_sha256"]
             and digest(checkpoint["rankings"][k]) == releases[f"ct2l-e{k}"]["output_sha256"], code)
    return history


def text_asset_identity(expected, files):
    """Identidad del inventario de Qwen en el espacio de montaje del emisor."""
    return dict(checkpoint=expected["checkpoint"], runtime=digest(expected["text_independent_runtime"]),
                prefill=expected.get("text_prefill_mlp_tokens"), files=digest(files))


def build_text_packet(checkpoint, request, *, ledger=None):
    """Reconstruye el paquete de Qwen sin aprobarlo. E1–E3 requieren un libro v3."""
    from backend.atlas_api.dialogue_native import NativeWorkers, independent_runtime, local_path
    from backend.atlas_api.dialogue_sessions import DialogueSessions
    from scripts import qwen_gb10_supervised_text as qwen
    from src.tfg_phase0 import dialogue_text_blocks as blocks, qwen_cartographic_normalization as textual

    operation = request["operation"]
    worker = checkpoint["workers"][-1]
    must(checkpoint["id"] == operation["session_id"] and checkpoint["status"] == "awaiting_authorization"
         and (checkpoint["cartographic_fidelity"] is True or checkpoint["cartographic_fidelity"] == textual.ADMISSION)
         and (ledger is not None or (checkpoint["round"] == 0 and not checkpoint["turns"] and not checkpoint["rankings"]))
         and worker["status"] == "awaiting_authorization" and worker["approval_scope"] == request
         and worker["operation"] == operation and operation["stage"] == "text" and operation["round"] == checkpoint["round"]
         and request["contract"] == "atlas-pgx-protected-dispatch-request/v1" and operation["source"] == "supervised"
         and valid_session(operation["operation_id"]) and valid_session(operation["session_id"]),
         "PGX_FIRST_TEXT_REQUEST_DIVERGENT")
    if ledger is not None:
        history = reviewed_text_history(checkpoint, request, ledger)
    payload = DialogueSessions.text_payload(checkpoint)
    text_request = payload["request"]
    prompt_version = text_request["prompt_version"]
    inputs = operation_input(payload["state"], payload["turns"], arm=text_request["arm"],
                             units_only=prompt_version in blocks.UNITS_PROMPT_VERSIONS,
                             units_prompt_version=prompt_version)
    must(text_request == inputs["request"] and digest(payload) == operation["input_sha256"],
         "PGX_FIRST_TEXT_REQUEST_DIVERGENT")
    must(os.environ.get("ATLAS_QWEN_TEXT_RUNTIME_SHA256") and os.environ.get("ATLAS_QWEN_MODEL_PATH"),
         "PGX_FIRST_TEXT_RUNTIME_DIVERGENT")
    runtime = independent_runtime("ATLAS_QWEN_TEXT_RUNTIME")
    model = local_path("ATLAS_QWEN_MODEL_PATH", "")
    prefill = os.environ.get("ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS")
    must(prefill in (None, str(qwen.TEXT_PREFILL_MLP_TOKENS)), "PGX_FIRST_TEXT_RUNTIME_DIVERGENT")
    configuration = qwen.CONFIGURATION if prefill is None else qwen.TEXT_PREFILL_CONFIGURATION
    expected = NativeWorkers.expected(operation, "qwen", qwen.qwen.BLOCK_MODEL, qwen.qwen.QWEN_IDENTITY["revision"],
                                      configuration, qwen.POLICY_SHA256, inputs)
    expected.update(checkpoint=str(model), text_independent_runtime=runtime, explicit_cuda_close=True,
                    cartographic_fidelity={"format": textual.format_binding(inputs["request"])})
    if prefill is not None:
        expected["text_prefill_mlp_tokens"] = int(prefill)
    plan = qwen.build(expected, files=qwen.text_assets(expected), image_id=None)
    if ledger is not None:
        from src.tfg_phase0.pgx_trajectory_scope import child

        child(ledger.document, ledger.approval, history, ledger.document["fixed_inputs"],
              stage_id=f"qwen-e{operation['round']}", input_sha256=operation["input_sha256"], plan_sha256=digest(plan))
    return dict(expected=expected, plan=plan)


def materialize_text_packet(checkpoint, request, packets, *, ledger=None):
    packet = build_text_packet(checkpoint, request, ledger=ledger)
    folder = packets / digest(packet["expected"])
    folder.mkdir(mode=0o700, exist_ok=True)
    pending = folder / "pending.json"
    fixed_file(pending, canonical_bytes(packet) + b"\n", limit=1024**2)
    return pending


def build_retrieval_packet(checkpoint, request, *, ledger, assets, identity, qwen_receipt):
    """Deriva CT2L CPU exclusivamente de la consulta aprobada por el paso anterior."""
    from types import SimpleNamespace
    from backend.atlas_api.dialogue_native import NativeWorkers
    from backend.atlas_api.dialogue_sessions import DialogueSessions
    from backend.atlas_api.dialogue_workers import SequentialWorkers
    from research.dq_supervised_ct2l import CT2L_IDENTITY
    from scripts import pgx_native_ct2l as ct
    from src.tfg_phase0 import dialogue_text_blocks as blocks
    from src.tfg_phase0.development_dialogue_profile import verify_session
    from src.tfg_phase0.pgx_supervisor_client import verify_terminal
    from src.tfg_phase0.pgx_trajectory_scope import child
    from src.tfg_phase0.refinement_pipeline import PGX_DEVELOPMENT_TEXT_SHA256

    operation = request["operation"]
    index = operation["round"]
    doc, fixed = ledger.document, ledger.document["fixed_inputs"]
    error = "PGX_RETRIEVAL_HISTORY_DIVERGENT"
    check_development_trajectory(checkpoint, doc, index, error)
    must(checkpoint["id"] == doc["session_id"] == operation["session_id"]
         and request["authority_sha256"] == digest(ledger.approval)
         and checkpoint["status"] == checkpoint["workers"][-1]["status"] == "awaiting_authorization"
         and checkpoint["workers"][-1]["approval_scope"] == request
         and checkpoint["workers"][-1]["operation"] == operation and operation["source"] == "supervised"
         and request["contract"] == "atlas-pgx-protected-dispatch-request/v1"
         and operation["stage"] == "retrieval" and valid_session(operation["operation_id"])
         and len(checkpoint["turns"]) == len(checkpoint["rankings"]) == checkpoint["round"] == index
         and len(checkpoint["queries"]) == len(checkpoint["text_proposals"]) == index+1
         and checkpoint["search_area"]["catalog_identity"] == identity
         and sha256(checkpoint["description"].encode()).hexdigest() == PGX_DEVELOPMENT_TEXT_SHA256, error)
    verify_session(checkpoint, seal=fixed["dialogue_profile"])
    slot = f"ct2l-e{index}"
    history = ledger._history(slot)
    parent = history[-1]
    result = parent["terminal"]
    verify_terminal(qwen_receipt, qwen_receipt["operation_sha256"])
    query = checkpoint["queries"][index]
    must(parent["operation"]["slot_id"] == f"qwen-e{index}" and result["status"] == "ADMITTED_AND_RELEASED"
         and qwen_receipt["status"] == "SUCCEEDED" and "output_sha256" in qwen_receipt
         and qwen_receipt["terminal_sha256"] == result["native_terminal_sha256"]
         and qwen_receipt["release_sha256"] == result["release_sha256"]
         and query["status"] == "READY_FOR_CT2L" and query["state_sha256"] == result["output_sha256"]
         and digest(checkpoint["text_state"]) == result["output_sha256"]
         and checkpoint["text_state"]["original"]["literal"] == checkpoint["description"], error)
    port = SimpleNamespace(source="supervised", validate=SequentialWorkers.validate)
    payload = DialogueSessions.retrieval_payload(SimpleNamespace(workers=port), checkpoint)
    payload["catalog_identity"] = identity
    parents = {k:payload[k] for k in ("text_admission_sha256", "qwen_terminal_sha256",
                                     "interpretation_sha256", "description_sha256")}
    must(digest(payload) == operation["input_sha256"] and parents["qwen_terminal_sha256"] == digest(qwen_receipt)
         and parents["description_sha256"] == PGX_DEVELOPMENT_TEXT_SHA256
         and all(valid_sha(v) for v in parents.values()), error)
    text = query["text"]
    inputs = dict(**parents, assets=assets, profile=ct.CPU_PROFILE, candidate_order_sha256=ct.MADRID_ORDER,
                  embedding_sha256=ct.MADRID_MATRIX, text=text, text_sha256=blocks.text_digest(text))
    expected = NativeWorkers.expected(operation, "crosstext2loc", CT2L_IDENTITY, CT2L_IDENTITY["cvg_commit"],
                                      ct.MADRID_ASSETS["profile"], ct.visual.POLICY_SHA256, inputs)
    plan = ct.build(expected, files=ct.MADRID_ASSETS, image_id=None)
    child(doc, ledger.approval, history, fixed, stage_id=slot,
          input_sha256=operation["input_sha256"], plan_sha256=digest(plan))
    return dict(expected=expected, plan=plan)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("request", "budget-template", "normalizer", "output"):
        parser.add_argument("--" + option, type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--pending", type=Path)
    source.add_argument("--checkpoint", type=Path)
    parser.add_argument("--packets", type=Path)
    parser.add_argument("--custody-receipt-sha256", required=True)
    args = parser.parse_args()
    if (args.checkpoint is None) != (args.packets is None):
        parser.error("--checkpoint requiere --packets")
    os.umask(0o077)
    uid = os.geteuid()
    request = decode(bounded_file(args.request, uid))
    pending = args.pending
    if args.checkpoint:
        checkpoint = decode(bounded_file(args.checkpoint, uid, limit=1024**2))
        pending = materialize_text_packet(checkpoint, request, args.packets.resolve(strict=True))
    document = prepare(request, bounded_file(pending, uid, limit=1024**2),
                       decode(bounded_file(args.budget_template, uid, limit=1024**2)),
                       custody_sha256=args.custody_receipt_sha256, normalizer=args.normalizer.resolve(strict=True))
    with args.output.open("xb") as stream:
        stream.write(canonical_bytes(document) + b"\n")
    print(json.dumps({"status": document["status"], "approved": False, "slot": "qwen-e0",
                      "manifest_sha256": digest(document), "operation_sha256": digest(request["operation"]),
                      "pending": str(pending)}))


if __name__ == "__main__":
    main()
