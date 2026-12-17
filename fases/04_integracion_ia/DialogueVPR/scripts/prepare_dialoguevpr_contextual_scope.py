#!/usr/bin/env python3
"""Vincula la trayectoria ordinaria y coteja el E0 sucesor sin inferencias."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from scripts import check_ordinary_dialoguevpr_candidate as prior
from scripts import prepare_f53_selector_qualification as local
from src.tfg_phase0 import pgx_trajectory_scope as trajectory
from src.tfg_phase0 import qwen_cartographic_normalization as textual
from src.tfg_phase0.pgx_supervisor_dispatch import digest


HISTORICAL = local.BASE / "qwen-normalization-offline-20261202.json"
HISTORICAL_SHA256 = "b2d06ce6e55f3ab379bd7034fc05e69e4a4b940803ca5fac1f6449eb87984138"
E0_SCOPE = {
    "path": str(local.BASE / "qwen-lexical-e0-final-20261202/dialoguevpr-e0-458/scope.json"),
    "sha256": "e61d1f9cee86da6e32544fa4ae1ae6feb966c6cc3c924bedb1bae79789bc43a9",
}
CODE = (
    "src/tfg_phase0/pgx_derived_ledger.py", "src/tfg_phase0/pgx_trajectory_scope.py",
    "src/tfg_phase0/pgx_operational_registry.py",
    "backend/atlas_api/dialogue_sessions.py", "backend/atlas_api/dialogue_native.py",
    "backend/atlas_api/dialogue_expansion_native.py",
    "backend/atlas_api/dialogue_pgx.py", "backend/atlas_api/dialogue_pgx_projection.py",
    "backend/atlas_api/dialogue_panel.py", "backend/atlas_api/dialogue_handoff.py",
    "scripts/pgx_native_qwen.py", "scripts/pgx_native_ct2l.py", "scripts/pgx_native_dq.py",
    "scripts/pgx_materialize_operation_mount.py", "scripts/prepare_dialoguevpr_contextual_scope.py",
)


def publish(path, document):
    with path.open("xb") as stream:
        stream.write(textual.blocks.canonical_bytes(document) + b"\n")
    return local.binding(path)


def flexible_eos(tokenizer, eos_ids, prompt):
    parser_data = textual.constrained.tokenizer_data(tokenizer)
    eos = tokenizer.eos_token_id
    valid = [("e1", 1, '[{"text":"I see an arch."}]'),
             ("e2", 2, '[{"text":"The tower is behind the bridge."}]'),
             ("e3", 3, '[{"text":"I cannot see a door."}]'),
             ("redundant", 3, '[]')]
    invalid = [("root_object", 1, '{"text":"I see an arch."}'),
               ("extra_key", 2, '[{"text":"I see an arch.","replaces":[]}]'),
               ("duplicate_key", 2, '[{"text":"I see an arch.","text":"I see a door."}]'),
               ("truncated", 3, '[{"text":"I see an arch."}')]
    outcomes = {}
    for wanted, cases in ((True, valid), (False, invalid)):
        for key, turn, raw in cases:
            request = {"turn_indices": [turn], "arm": "flexible", "recovery": False,
                       "prompt_version": textual.blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION}
            constraint = textual.constrained.constraint(parser_data, textual.grammar(request))
            root = list(prompt)
            enforcer = constraint.token_enforcer
            for token in tokenizer.encode(raw, add_special_tokens=False):
                if token not in enforcer.get_allowed_tokens(root).allowed_tokens:
                    accepted = False
                    break
                root.append(token)
            else:
                accepted = eos in enforcer.get_allowed_tokens(root).allowed_tokens and eos in eos_ids
            if accepted != wanted:
                raise ValueError(f"El control Flexible de EOS diverge: {key}")
            outcomes[key] = {"turn": turn, "eos_allowed": accepted}
    return outcomes


def e0_package(output, reference):
    local.paths()
    from scripts import qwen_gb10_ats_text as ats, qwen_gb10_supervised_text as worker
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
    from transformers import AutoTokenizer

    frozen = prior.bound(reference["packet"])
    assets = reference["budget"]
    expected = dict(frozen["expected"])
    del expected["fidelity"]
    inp = expected["input"]
    config, _ = ats.arguments(expected)
    if sys.executable != assets["interpreter"]:
        raise ValueError("Se requiere el intérprete textual sellado")
    tokenizer = AutoTokenizer.from_pretrained(expected["checkpoint"], local_files_only=True, trust_remote_code=False)
    ids, count = tokenize(tokenizer, {"generation": config, "prompt": inp["prompt"]})
    if (count != assets["input_tokens"] or count != 458
            or ats.f53_tokenization(ids, count) != assets["input_ids_sha256"]
            or config["max_new_tokens"] != assets["max_new_tokens"]):
        raise ValueError("Cambió la referencia de tokens de E0")
    expected.update(operation_id=str(uuid4()), cartographic_fidelity={
        "format": textual.format_binding(inp["request"]), "input_tokens": count,
        "input_ids_sha256": assets["input_ids_sha256"],
    })
    plan = worker.build(expected, files=worker.text_assets(expected), image_id=None)
    packet = publish(output / "pending.json", {"expected": expected, "plan": plan})
    verified = {}
    for path in (Path(worker.__file__), ROOT / "scripts/pgx_native_qwen.py"):
        check = subprocess.run(
            [sys.executable, "-IB", str(path), str(output), str(worker.host.ROOT), "--verify-contextual-plan"],
            env={**worker.host.ENV, "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"},
            check=True, capture_output=True, text=True, timeout=30,
        )
        if check.stdout.strip() != digest(plan):
            raise ValueError(f"El worker no reconstruye el plan sellado: {path.name}")
        verified[path.name] = check.stdout.strip()
    eos = flexible_eos(tokenizer, config["eos_token_id"], ids["input_ids"][0].tolist())
    return expected, packet, plan, verified, eos


def prepare(output):
    local.require(all(os.environ.get(key) == value for key, value in {
        "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    }.items()), "La preparación requiere tokenización local con CUDA oculta")
    proposal = prior.bound({"path": str(prior.PROPOSAL), "sha256": prior.PROPOSAL_SHA})
    reference = prior.bound(E0_SCOPE)
    pool = prior.bound(proposal["photo_pool"])
    prompts = prior.bound(proposal["profiles"]["dq_pilot"]["prompts"])
    if (len(pool["photos"]) != 64 or not pool["exact_and_perceptual_recheck_passed"] or pool["network"]
            or prompts["rounds"] != [row["prompt"] for row in proposal["stage_order"] if "prompt" in row]):
        raise ValueError("El inventario o los prompts divergen del protocolo")
    output.mkdir(mode=0o700)
    expected, packet, plan, workers, eos = e0_package(output, reference)
    inp = expected["input"]
    historical = {"path": str(HISTORICAL), "sha256": HISTORICAL_SHA256}
    old = prior.bound(historical)
    raw = old["conditional_trajectory"]["e0_coverage_probe"]["raw_output"]
    assessment = textual.assess(inp, raw)
    if assessment["final_verdict"]["decision"] != "admit" or assessment["changes_applied"]:
        raise ValueError("El cotejo offline de las dos proposiciones de referencia no pasó")
    session = inp["state"]["query_id"]
    coordinator = prior.coordinator_plan(proposal, session)
    coordinator.update(contract=trajectory.ORDINARY_CONDITIONAL_CONTRACT,
                       status="PENDING_EFFECTIVE_DISPATCH_BINDINGS",
                       fixed_inputs={
                           "native_scope": packet["sha256"],
                           "e0_native_plan": digest(plan),
                           "e0_input": digest({key: inp[key] for key in ("state", "turns", "request")}),
                           "normalization_policy": local.checksum(Path(textual.__file__)),
                           "closed_photo_pool": proposal["photo_pool"]["sha256"],
                       })
    coordinator["stage_order"][0]["requires"] = trajectory.CONDITIONAL_E0_PARENTS
    trajectory.validate_budget(coordinator)
    operation = {"session_id": session, "operation_id": expected["operation_id"], "stage": "text",
                 "round": 0, "source": "supervised", "input_sha256": coordinator["fixed_inputs"]["e0_input"]}
    file = publish(output / "scope.json", {
        "contract": "atlas-ordinary-dialoguevpr-contextual-scope/v1",
        "status": coordinator["status"], "authorization": None, "launch_authority": False,
        "model_calls": 0, "downloads": 0, "photos_opened": 0,
        "original_proposal_sha256": prior.PROPOSAL_SHA, "reference": E0_SCOPE, "packet": packet,
        "native_plan_sha256": digest(plan), "native_operation_sha256": digest(expected),
        "operation_envelope": operation,
        "native_input_sha256": expected["input_sha256"], "module_resolution_proof": workers,
        "reference_token_budget": reference["budget"], "verified_view_inventory_count": len(pool["photos"]),
        "photo_pool": proposal["photo_pool"], "profiles": proposal["profiles"], "coordinator": coordinator,
        "budget": proposal["budget"], "acceptance": proposal["acceptance"],
        "vlm": {**proposal["vlm"], "gate": "current_conservative_visual_quality_policy",
                "requires": ["completed_admitted_handoff", "ordered_top50_and_exact_ct2l_scores",
                             "verbatim_supported_verifiable_claim", "compatible_authorized_local_view"],
                "success": "at_least_one_valid_real_visual_verdict",
                "on_ineligible_handoff": "exact_current_fallback_without_visual_qualification"},
        "extra_clarification": {"included_in_generation": 2, "extra_slots_in_scope": 0,
                                "one_extra_dq_operation_only": {"operations": 19, "gb10_launches": 12,
                                                                "watchdogs_sum_seconds": 3720}},
        "offline_coverage_reference": {"origin": historical, "assessment": assessment},
        "flexible_eos_offline": eos,
        "code": [local.binding(ROOT / path) for path in CODE],
        "pending": ["effective_operation_materializers_and_terminal_verifiers",
                    "effective_dispatch_custody_and_photo_exclusion",
                    "bind_compound_approval_to_effective_manifest"],
    })
    return file["sha256"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=lambda path: Path(path).resolve())
    args = parser.parse_args()
    os.umask(0o077)
    print(prepare(args.output))
