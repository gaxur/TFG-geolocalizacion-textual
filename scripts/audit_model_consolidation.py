#!/usr/bin/env python3
"""Vincula recibos existentes y prepara criterios de futuras calificaciones sin lanzar modelos."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import prepare_qwen_text_independent as archive
from scripts.audit_dq_prompt_configuration import HISTORICAL_CASES
from scripts.f53_independent_runtime import installed_assets
from research.dq_pilot_supervised_v1 import validate_terminal


BASE = archive.BASE
read, sha, digest, require = archive.read, archive.sha256, archive.digest, archive.require
CONTINUITY = BASE / "ct2l-qwen-dq-vlm-followup-20261201"


def binding(path):
    return {"path": str(path.relative_to(ROOT)), "sha256": sha(path)}


def ct2l():
    directory = BASE / "ct2l-reproducible-20261130/qualification-e3-tf32-20261201"
    prior = BASE / "dq56-continuity-20261201/ct2l-profile-inventory.json"
    inventory = read(prior)
    scope, receipt, phases = (read(directory / p) for p in ("scope.json", "execution/receipt.json", "phase-receipt.json"))
    require(sha(directory / "scope.json") == receipt["scope_sha256"] == inventory["scope_sha256"]
            == "25ccbc534a6e03d3452c2cc7c8202b204e6af55e252e9ac3cf1b0073f5a1df0e", "Sello CT2L divergente")
    require(sha(directory / "three-way.json") == inventory["three_way_sha256"]
            and sha(directory / "execution/ranking.json") == receipt["scores_sha256"]
            and sha(directory / "execution/equivalence.json") == receipt["comparison_sha256"]
            and phases["publication_admitted"] is True, "Resultado CT2L divergente")
    timing = inventory["latency_seconds"]
    details = phases["trace"]["durations"]
    imports = Counter()
    for event in details:
        if event["phase"] == "dependencies_import":
            imports[event["detail"]["module"]] += 1
    require(len(phases["trace"]["memory_guard_correlation"]) == 13
            and all(row["memory_guard"] == "OK" for row in phases["trace"]["memory_guard_correlation"]),
            "Traza MemoryGuard divergente")
    return {
        "state": "qualified_for_sealed_e3", "profile_inventory": binding(prior),
        "sealed_scope": binding(directory / "scope.json"), "three_way_scores": binding(directory / "three-way.json"),
        "ranking": binding(directory / "execution/ranking.json"), "runtime_receipt": binding(directory / "execution/receipt.json"),
        "phase_receipt": binding(directory / "phase-receipt.json"), "policy": scope["limits"],
        "target": {"device": "NVIDIA GB10", "tensor_dtype": "float32", "cublas_allow_tf32": True,
                   "clip_tokenizer": receipt["runtime_pre_cuda"]["bpe_sha256"],
                   "text_loader": "direct_mmap_text", "expanded_positional_embedding": True,
                   "normalization": "l2", "metric": "cosine", "search": "exhaustive", "candidates": 1671,
                   "reserve": 50, "k_dialogue": 10, "k_output": 10, "tie_breaker": "candidate_id_ascending"},
        "latency_study": {
            "archive_measures": timing, "memory": inventory["memory"],
            "import_calls": dict(imports),
            "preflight_and_postflight_measured_spans": timing["live_preflight_sample_span"] + timing["postflight_sample_span"],
            "load_of_text_tower_to_device_seconds": timing["phases"]["transfer_text_encoder_to_device"],
            "traced_disk_persistence_and_publication_seconds": timing["phases"]["persistence"] + timing["phases"]["publication"],
        },
    }


def dq():
    candidate_path = BASE / "dq-prompt-candidate-offline-20261201/prompt-audit.json"
    candidate = read(candidate_path)
    config_path = ROOT / "config/dq_prompt_configuration_candidate.json"
    require(sha(config_path) == candidate["configuration_sha256"], "Configuración DQ candidata divergente")
    runtime = read(BASE / "qwen-text-independent-offline-20261201/runtime.json")
    assets = installed_assets(runtime)
    python = Path(runtime["python"])
    rows = []
    for index, (case, row) in enumerate(zip(HISTORICAL_CASES, candidate["dq"], strict=True)):
        operation = row["operation_id"]
        directory = BASE / case / "expanded/operations" / operation
        pending = read(directory / "pending.json")
        expected, plan = pending["expected"], pending["plan"]
        terminal_path = directory / "inbox/terminals" / f"{operation}.json"
        terminal = read(terminal_path)
        validate_terminal(expected, terminal)
        operation_sha = terminal["operation_sha256"]
        release_path = ROOT / ".runtime/stagelease" / f"{operation_sha}.release.json"
        release = read(release_path)
        decision = read(directory / "state" / operation_sha / "decision.json")
        require(terminal == decision["terminal"] and terminal["status"] == "SUCCEEDED"
                and release["terminal_sha256"] == digest(terminal)
                and release["postflight_sha256"] == terminal["evidence"]["postflight_sha256"] == digest(decision["postflight"])
                and sha(release_path) == row["stagelease_release_sha256"] and release["cgroup_state"] == "removed"
                and decision["postflight"]["resource_release_verified"] and not decision["postflight"]["cuda_pids"],
                f"Falta liberación DQ56 de {row['stage']}")
        packet = directory / "packet"
        _packet_bindings = {"host_runtime": "host-runtime.json", "normalized_runtime": "normalized-runtime.json",
                            "processor": "processor.json", "panel": "panel.json"}
        require(all(sha(packet / name) == plan["files"][key] for key, name in _packet_bindings.items()),
                "Paquete archivado DQ divergente")
        host_runtime, spec, processor, panel = (read(packet / name) for name in _packet_bindings.values())
        require(host_runtime["independent_runtime"] == runtime and Path(host_runtime["executable"]) == python
                and host_runtime["executable_sha256"] == assets[str(python)]
                and all(Path(name).is_relative_to(python.parent.parent) for name in host_runtime["locations"].values()),
                "Intérprete y orígenes DQ divergentes")
        checkpoint = Path(spec["model"]["checkpoint_root"])
        checkpoint_sha = sha(checkpoint / "atlas-checkpoint-manifest.json")
        require(checkpoint_sha == spec["model"]["checkpoint_manifest_sha256"] == processor["checkpoint_manifest_sha256"]
                and all(sha(checkpoint / path) == checksum for path, checksum in processor["auxiliary_sha256"].items())
                and expected["model_revision"] == row["model_revision"] == processor["revision"],
                "Identidad de checkpoint o procesador DQ divergente")
        request = expected["input"]["request"]
        require(spec["model"]["dtype"] == "bfloat16" and spec["model"]["attention"] == "sdpa"
                and spec["platform"]["device"] == "NVIDIA GB10" and spec["platform"]["compute_capability"] == [12, 1]
                and plan["execution_variant"] == row["profile"] == "gb10_ats_sequential"
                and processor["expectation"] == request["processor_expectation"]
                and request["round_index"] == index and digest(request) == row["request_sha256"]
                and [item["sha256"] for item in panel["images"]] == row["selected_photo_sha256"],
                "Precisión, prompt o panel DQ divergente")
        phases = directory / "dq56-control/phase-resources.jsonl"
        events = [json.loads(line) for line in phases.read_text().splitlines()]
        cuda, = (event["details"] for event in events if event["phase"] == "cuda_ready")
        names = {event["phase"] for event in events}
        require(all(event["operation_sha256"] == operation_sha for event in events)
                and {"weights_mapped", "visual_encoder_started", "visual_encoder_finished",
                     "text_prefill_finished", "references_released"} <= names, "Traza DQ incompleta")
        telemetry_path = directory / "execution/telemetry.json"
        telemetry = read(telemetry_path)
        generation = telemetry["generation"]
        require(telemetry["model_loads_total"] == telemetry["generate_calls_total"] == 1
                and telemetry["automatic_retries"] == telemetry["fallbacks"] == 0
                and generation["input_tokens"] == row["input_tokens"]
                and generation["image_grid_thw"] == processor["expectation"]["image_grid_thw"]
                and generation["pixel_values_shape"] == processor["expectation"]["pixel_values_shape"]
                and terminal["result"]["telemetry_sha256"] == sha(telemetry_path), "Telemetría DQ divergente")
        rows.append({
            "stage": row["stage"], "prompt": row["candidate"], "request_sha256": row["request_sha256"],
            "prompt_identity": processor["prompt_identity"], "panel": binding(packet / "panel.json"),
            "image_hashes": row["selected_photo_sha256"], "history_sha256": processor["history_sha256"],
            "literal_answers_sha256": row["literal_responses_sha256"], "checkpoint_manifest_sha256": checkpoint_sha,
            "python": host_runtime["executable"], "versions": host_runtime["versions"], "runtime": binding(packet / "host-runtime.json"),
            "processor": binding(packet / "processor.json"), "numeric_profile": {"dtype": "bfloat16", "attention": "sdpa", "cuda": cuda},
            "worker_wall_ms": telemetry["wall_ms"], "generation_ms": generation["generation_ms"],
            "terminal": binding(terminal_path), "stagelease": binding(release_path), "phase_trace": binding(phases),
        })
    return {"historical_real": rows, "current_configuration": binding(config_path), "offline_parity": binding(candidate_path),
            "remaining": "calibración de novedad semántica y robustez con nuevas escenas y respuestas"}


def vlm():
    evidence_path = CONTINUITY / "model-entrypoints.json"
    evidence = read(evidence_path)["vlm"]
    root = CONTINUITY / "verified-mounts"
    manifests, plans, relative_assets = [], [], []
    for mount in ("ordinary", "factorial/native"):
        directory = root / mount / "expanded/operations/h33-visual-offline"
        path, = directory.glob("*/pending.json")
        packet = read(path)
        plan = dict(packet["plan"])
        normalized = {}
        for name, checksum in plan.pop("files").items():
            path_asset = Path(name)
            require(sha(path_asset) == checksum, "Activo VLM divergente")
            key = path_asset.relative_to(path.parent).as_posix() if path_asset.is_relative_to(path.parent) else name
            normalized[key] = checksum
        manifests.append(binding(path))
        plans.append((packet["expected"], plan))
        relative_assets.append(normalized)
    require(plans[0] == plans[1] and relative_assets[0] == relative_assets[1], "Puntos de entrada VLM divergentes")
    expected, plan = plans[0]
    require(plan["profile"] == evidence["profile"] == "gb10_ats_joint" and plan["maximum_launches"] == 1
            and plan["retries"] == 0 and expected["configuration_sha256"] == evidence["independent_configuration_sha256"]
            and sum(view["verdicts"] for view in evidence["views"]) == 16
            and all(view["gate"] == "ACCEPT" for view in evidence["views"]), "Evidencia H33 divergente")
    return {"offline_mounts": manifests, "equal_plan_after_relocation": True, "profile": plan["profile"],
            "configuration_sha256": expected["configuration_sha256"], "input_sha256": expected["input_sha256"],
            "original_checkpoint": expected["model"], "historical_h33": binding(evidence_path),
            "assets_checked_per_mount": len(relative_assets[0]), "future_post_dialogue_case_bound": False}


def future(output, evidence, attachment):
    f53 = BASE / "f53-e3-conditioned-closure-offline-20261201"
    audit = read(f53 / "audit.json")
    tokens = read(f53 / "selection-token-probe.json")
    require(tokens["generation_calls"] == tokens["model_loads"] == 0
            and all(audit["cases"][name]["route"] == "candidate_selection" for name in tokens["menu_probes"]),
            "Controles F5.3 divergentes")
    runtime = BASE / "qwen-text-independent-offline-20261201/runtime.json"
    return {
        "contract": "development-qualification-preconditions/v1", "execution_ready": False,
        "authorization_for_inference": False, "request_attachment_sha256": sha(attachment),
        "consolidation_receipt": binding(output / "models.json"), "independent_runtime": binding(runtime),
        "guardrails": {"stagelease": True, "dq56": True, "memoryguard": True, "retry_limit": 0,
                       "download_limit": 0, "avoid_e3_inference": True, "qualification_requires_own_authorization": True},
        "vlm": {
            "profile": evidence["vlm"]["profile"], "scope_status": "awaiting_eligible_dialogue_handoff",
            "prerequisites": ["completed_dialogue_checkpoint", "admitted_claims_linked_to_witness_literals",
                              "authorized_photographs_and_coverage", "identical_ordinary_and_factorial_plans",
                              "existing_top50_beta_gate_and_fallbacks"],
            "success": ["gate_and_claim_verdicts_linked_per_view", "conservative_reranking", "exact_fallback_if_applicable",
                        "accepted_postflight_and_resource_release"],
        },
        "f53": {
            "scope_status": "awaiting_grounded_selection_case_and_supervised_port",
            "audit": binding(f53 / "audit.json"), "token_probe": binding(f53 / "selection-token-probe.json"),
            "known_catalogs": {name: audit["cases"][name]["C_token_example"]["sha256"] for name in tokens["menu_probes"]},
            "prerequisites": ["full_profile_v2_coverage_after_selection", "independent_reference_for_positive_choice",
                              "unresolved_ambiguity_abstains", "seal_enum_schema_and_selector_supervisor"],
            "success": ["selected_grounded_alternatives", "shared_validator", "global_rejection_on_unresolved_evidence",
                        "accepted_postflight_and_resource_release"],
        },
        "dq_and_qwen": {"standalone_repetition_justified": False,
                        "calibration": ["blind_text_admission_controls", "novelty_and_grounding_of_questions",
                                        "cost_and_stability_per_admitted_operation"]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--request-attachment", required=True, type=Path)
    args = parser.parse_args()
    output = args.output.resolve()
    models = {"contract": "independent-model-consolidation-archive/v1", "ct2l": ct2l(), "dq": dq(), "vlm": vlm(),
              "inferences": 0, "downloads": 0}
    archive.publish(output / "models.json", archive.native_bytes(models))
    archive.publish(output / "future-qualifications.json", archive.native_bytes(future(output, models, args.request_attachment)))
    print(sha(output / "models.json"), sha(output / "future-qualifications.json"))


if __name__ == "__main__":
    main()
