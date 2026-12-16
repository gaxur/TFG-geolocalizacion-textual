#!/usr/bin/env python3
"""Coteja la propuesta ordinaria y prepara el plan del coordinador sin expedir ranuras."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Event
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import prepare_f53_selector_qualification as local
from scripts import prepare_qwen_fidelity_scope as qwen_scope
from src.tfg_phase0 import pgx_derived_ledger as ledger, pgx_trajectory_scope as coordinator
from src.tfg_phase0 import qwen_fidelity_frozen_e0 as frozen
from src.tfg_phase0 import qwen_fidelity_lexical as lexical


PROPOSAL = local.BASE / "continuidad-qwen-real-20261202/dialoguevpr-autorizacion-compuesta-candidata.json"
PROPOSAL_SHA = "370dcbcb611d7df4f6f09540684f6e4b46f7712754340c5dd6e8f69f66a486f8"
PROMPTS = {1: "Q1 v2", 2: "Q2 v4", 3: "Q3 v5"}


def bound(asset):
    path = ROOT / asset["path"]
    local.require(local.checksum(path) == asset["sha256"], f"Activo divergente: {path.name}")
    return local.read(path)


def coordinator_plan(proposal, session):
    stages = []
    for row in proposal["stage_order"]:
        slot = row["id"]
        kind = "dq_pilot" if slot.startswith("dq-") else slot.split("-")[0]
        requires = list(row["prerequisites"])
        if slot == "qwen-e0":
            requires = ["native_scope", "qwen_qualification", "custody_receipt"]
        if kind == "panel":
            requires.extend(("closed_photo_pool", "photo_exclusion"))
        stage = {"id": slot, "kind": kind, "requires": requires}
        if kind == "dq_pilot":
            stage["prompt"] = PROMPTS[int(slot[-1])]
            stage["native_prompt"] = row["prompt"]
        stages.append(stage)
    types = {kind: {"executor": "supervisor_gb10" if memory is not None else "runner_cpu",
                    "timeout_s": seconds, "memory_bytes": memory, "model_calls": int(memory is not None)}
             for kind, (_, seconds, memory) in ledger.ORDINARY_PROFILES.items()}
    types["answer"].update(executor="runner_human", max_clarifications=2)
    types["dq_pilot"]["max_clarifications"] = 2
    budget = proposal["budget"]
    limits = {"operations": budget["maximum_operations"], "rounds": budget["human_answers"],
              "human_answers": budget["human_answers"], "observer_calls": budget["observer_model_calls"],
              "local_gb10_calls": budget["local_gb10_launches"], "total_model_calls": budget["local_gb10_launches"],
              "stage_watchdogs_sum_s": budget["watchdogs_sum_seconds"],
              "schedule_stop_after_s": budget["session_window_seconds"], "calls_per_slot": budget["per_slot"],
              "clarifications_per_question": proposal["acceptance"]["same_operation_clarifications"],
              "clarifications_total": proposal["acceptance"]["max_total_clarifications"],
              "retries": budget["retries"], "downloads": budget["downloads"],
              "model_cpu_fallback": bool(budget["cpu_fallbacks"])}
    plan = {"contract": coordinator.ORDINARY_CONTRACT, "status": "OFFLINE_PENDING_EFFECTIVE_BINDINGS",
            "session_id": session, "limits": limits, "operation_types": types, "stage_order": stages,
            "fixed_inputs": {}}
    coordinator.validate_budget(plan)
    local.require(all(types[stage["kind"]]["model_calls"] == row["model_calls"]
                      and types[stage["kind"]]["timeout_s"] == row["watchdog_s"]
                      for stage, row in zip(stages, proposal["stage_order"], strict=True)),
                  "La propuesta y el coordinador difieren por operación")
    return plan


def freeze_e0(directory, previous, e0, scope_asset):
    expected = previous["expected"]
    entry = qwen_scope.overlay(directory / "executor", constrained=True, lexical=True, frozen_e0=True)
    executor = qwen_scope.load_executor(entry)
    expected = {**expected, "operation_id": str(uuid4()), "fidelity": {
        "version": frozen.VERSION, "input_tokens": e0["budget"]["input_tokens"],
        "input_ids_sha256": e0["budget"]["input_ids_sha256"],
        "grammar_sha256": frozen.blocks.text_digest(frozen.GRAMMAR),
    }}
    plan = executor.build(expected, files=executor.text_assets(expected), image_id=None)
    packet = directory / "pending.json"
    executor.publish(packet, executor.native_bytes({"expected": expected, "plan": plan}))
    port = executor.Port(directory, expected, plan, lease=executor.StageLease.for_host(),
                         cancelled=Event(), fetch_expected=lambda: local.read(packet)["expected"])
    port.verify_packet()
    check = subprocess.run(
        [e0["budget"]["interpreter"], "-IB", str(entry), str(directory), str(executor.host.ROOT), "--verify-plan"],
        check=True, capture_output=True, text=True, timeout=30,
        env={**executor.host.ENV, "CUDA_VISIBLE_DEVICES": ""},
    )
    seal = executor.digest(plan)
    local.require(check.stdout.strip() == seal, "Plan E0 de 458 tokens divergente en worker aislado")
    local.require(expected["input"] == previous["expected"]["input"] and expected["session_id"] == previous["expected"]["session_id"]
                  and all(plan[key] == previous["plan"][key] for key in (
                      "timeout_seconds", "cgroup_memory_max", "maximum_launches", "retries", "independent_runtime",
                  )), "Cambió el presupuesto o la entrada fija de E0")
    scope_path = directory / "scope.json"
    executor.publish(scope_path, executor.native_bytes({
        "contract": "atlas-ordinary-dialoguevpr-frozen-e0-candidate/v1",
        "status": "PENDING_QUALIFICATION_AND_COMPOUND_APPROVAL", "authorization": None,
        "previous_plan_sha256": e0["native_plan_sha256"], "qwen_qualification_scope": scope_asset,
        "packet": local.binding(packet), "executor": local.binding(entry), "native_plan_sha256": seal,
        "operation_sha256": executor.digest(expected), "budget": e0["budget"],
        "acceptance": ["native_grammar_eos", "shared_v4_contextual_admission", "verified_release"],
    }))
    return local.binding(scope_path)


def check(scope_asset, frozen_candidate=None):
    local.require(all(os.environ.get(key) == value for key, value in {
        "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    }.items()), "Se requiere tokenización local con CUDA oculta")
    proposal = bound({"path": str(PROPOSAL), "sha256": PROPOSAL_SHA})
    local.require(proposal["approval"] is None and proposal["launch_authority"] is False
                  and proposal["stage_order"] == proposal["sealed_protocol"]["stages"], "Propuesta divergente")
    e0 = bound(proposal["e0_scope"])
    trajectory = bound(proposal["trajectory_scope"])
    pool = bound(proposal["photo_pool"])
    pending = bound(e0["packet"])
    candidate = bound(scope_asset)
    local.require(candidate["authorization"] is None and candidate["contract"] ==
                  "atlas-qwen-independent-lexical-e0-scope/v1", "Alcance de calificación divergente")
    local.require(len(pool["photos"]) == proposal["verified_local_views"] == 64
                  and pool["exact_and_perceptual_recheck_passed"] is True and pool["network"] is False,
                  "Inventario local divergente")
    prompts = bound(proposal["profiles"]["dq_pilot"]["prompts"])
    local.require([row["prompt"] for row in proposal["stage_order"] if "prompt" in row] == prompts["rounds"],
                  "Perfiles DQ-Pilot divergentes")
    local.require(sys.executable == e0["budget"]["interpreter"], "Intérprete textual divergente")
    local.paths()
    from scripts.qwen_gb10_ats_text import arguments, f53_tokenization
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
    from transformers import AutoTokenizer

    expected, plan = pending["expected"], pending["plan"]
    local.require(coordinator.digest(expected) == e0["operation_sha256"]
                  and coordinator.digest(plan) == e0["native_plan_sha256"] == proposal["e0"]["plan_sha256"],
                  "Plan nativo E0 divergente")
    local.require(all(local.checksum(Path(path)) == checksum for path, checksum in plan["files"].items()),
                  "Activo nativo E0 divergente")
    tokenizer = AutoTokenizer.from_pretrained(expected["checkpoint"], local_files_only=True, trust_remote_code=False)
    generation, _ = arguments(expected)
    inp = expected["input"]
    tokens, count = tokenize(tokenizer, {"generation": generation, "prompt": inp["prompt"]})
    local.require(count == e0["budget"]["input_tokens"] == 458
                  and f53_tokenization(tokens, count) == e0["budget"]["input_ids_sha256"], "Tokens E0 divergentes")
    protected = {int(key): names for key, names in inp["protected_toponyms"].items()}
    updated = lexical.operation_input(inp["state"], inp["turns"], protected_toponyms=protected)
    changed_tokens, changed_count = tokenize(tokenizer, {"generation": generation, "prompt": updated["prompt"]})
    compatible = None
    if frozen_candidate is not None:
        frozen_candidate.mkdir(mode=0o700)
        compatible = freeze_e0(frozen_candidate, pending, e0, scope_asset)
    return {"proposal_sha256": PROPOSAL_SHA, "qwen_candidate": scope_asset,
            "launch_authority": False, "model_calls": 0, "photos_read": False,
            "trajectory_contract": trajectory["contract"], "local_views": len(pool["photos"]),
            "native_assets_verified": len(plan["files"]),
            "coordinator_plan": coordinator_plan(proposal, e0["envelope"]["session_id"]),
            "e0": {"frozen_tokens": count, "frozen_ids_sha256": e0["budget"]["input_ids_sha256"],
                   "lexical_prompt_tokens": changed_count, "lexical_ids_sha256": f53_tokenization(changed_tokens, changed_count),
                   "frozen_plan_sha256": e0["native_plan_sha256"], "compatible_candidate": compatible,
                   "effective_binding_pending": True},
            "pending": ["accepted_qwen_qualification", "same_session_effective_e0_and_native_bindings",
                        "production_materializers_and_terminal_verifiers", "explicit_compound_approval"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qwen_scope", type=lambda p: Path(p).resolve(strict=True))
    parser.add_argument("qwen_sha256")
    parser.add_argument("receipt", type=Path)
    parser.add_argument("--freeze-e0-candidate", type=lambda p: Path(p).resolve())
    args = parser.parse_args()
    os.umask(0o077)
    result = check({"path": str(args.qwen_scope), "sha256": args.qwen_sha256}, args.freeze_e0_candidate)
    with args.receipt.open("x", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2, sort_keys=True)
        file.write("\n")
    print(local.checksum(args.receipt))
