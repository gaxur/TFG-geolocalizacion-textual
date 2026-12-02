#!/usr/bin/env python3
"""Vincula la custodia y sella la preparación de las tres calificaciones pendientes."""

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import prepare_f53_selector_qualification as prep
from scripts import qualify_f53_selector_supervised as selector

ROOT, BASE = prep.ROOT, prep.BASE
ARCHIVE = BASE / "model-consolidation-20261201"
CLOSURE = BASE / "f53-e3-conditioned-closure-offline-20261201/operational"
OLD = ROOT / ".runtime/mvp-real/operations/a4f389ea-c6d0-4ee5-a7b6-8cc998b46f95/closure.verification.json"
CALIBRATION = BASE / "cierre-tfg-20261130/recepcion-calibracion.json"
CONTINUITY = BASE / "ct2l-qwen-dq-vlm-followup-20261201"
DQ_CONFIG = ROOT / "config/dq_prompt_configuration_candidate.json"


def record(path):
    item = prep.binding(path)
    return {**item, "path": str(path.relative_to(ROOT))}


def inspect_handoffs():
    from backend.atlas_api.dialogue_refinement import visual_claims
    from backend.atlas_api.dialogue_refinement_conditioned import prepare_conditioned_extraction
    from src.tfg_phase0.osm_geometry_verifier import RefinementResult

    receipt_path = CLOSURE / "consolidated-report.json"
    closure = prep.read(receipt_path)
    name, = (key for key in closure["sha256"] if key.startswith("expanded/sessions/"))
    current_path = CLOSURE / name
    prep.require(prep.checksum(current_path) == closure["sha256"][name], "Snapshot E3 divergente")
    current = prep.read(current_path)
    prep.require(current["status"] == "completed" and current["round"] == 3, "E3 sin cierre conservado")
    old_meta = prep.read(OLD)
    old_path = Path(old_meta["references"]["session_file"])
    old = prep.read(old_path)
    prep.require(prep.checksum(old_path) == old_meta["references"]["session_file_sha256"]
                 and old["status"] == "completed" and old["round"] == 3,
                 "Cierre histórico de 253 celdas divergente")
    final = old["rankings"][-1]
    old_source = RefinementResult(old["description"], final["query"]["text"], tuple(row["answer"] for row in old["turns"]),
                                  "E3", final["ranking"], tuple(row["candidate_id"] for row in final["reserve"]),
                                  human_questions=tuple(row["question"] for row in old["turns"]))
    paths = [*sorted((ROOT / ".runtime/independent-refinement").glob("*/handoff.json")),
             BASE / "expanded-interactive/refinement-development/handoff.json",
             BASE / "expanded-interactive/fase-04-f53-restringido-20261129/operation/handoff.json"]
    sources = [(current_path, prep.load_case(current["refinement_handoff"]), True, "expanded_e3"),
               (old_path, old_source, True, "historical_253")]
    for path in paths:
        handoff = prep.read(path)
        sources.append((path, prep.load_case(handoff), handoff["provenance"]["dialogue_enabled"], "independent_e0"))

    report = []
    for path, source, after_dialogue, family in sources:
        assessed = prepare_conditioned_extraction(source, "historical-read-only")
        claims = len(visual_claims(source))
        positive = assessed["route"] == "candidate_selection"
        viable_visual = after_dialogue and claims > 0
        prep.require(not positive and not viable_visual, "Se encontró un candidato. Requiere atestación de alcance propia")
        report.append({"source": record(path), "family": family, "post_dialogue": after_dialogue,
                       "stage": source.final_stage, "turns": len(source.human_answers), "reserve": len(source.reserve_top_n),
                       "claims_before_osm_deduplication": claims, "f53_route": assessed["route"],
                       "f53_uncovered_without_alternatives": len(assessed["coverage"]["without_alternatives"]),
                       "visual_stop": "no_admitted_visual_claim" if after_dialogue else "dialogue_disabled"})
    prep.require(closure["new"]["visual"]["fallback"] == "no_admitted_visual_claim"
                 and closure["new"]["model_inferences"] == {"qwen": 0, "vlm": 0}, "Cierre neutro E3 divergente")
    return report


def selector_guards(proof):
    from research.dq_pilot53_supervisor import _snapshot_ok, check_authorization, postflight
    from research.dq_pilot_stage_lease_v1 import StageLease
    from scripts.prepare_dq_pilot52_visual import digest, file_digest, native_bytes

    op = str(uuid4())
    source = prep.transcript_control("Control de contrato offline.")
    expected = selector.scope_expected(source, f"dq-iterative-{op}", op, "0" * 64, proof["input"], proof)
    plan = selector.plan_for(expected, files=selector.assets(), image_id=None)
    now = datetime.now(timezone.utc)
    approval = {"contract_version": "atlas-dq53-operator-approval-v1", "operation_sha256": plan["operation_sha256"],
                "plan_sha256": digest(plan), "expires_at": (now + timedelta(minutes=5)).isoformat(),
                "mode": "real", "maximum_launches": 1, "approved": True}
    auth_hash = file_digest(native_bytes(approval))
    check_authorization(plan, approval, auth_hash, now=now)
    try:
        check_authorization(plan, approval, "0" * 64, now=now)
    except ValueError:
        pass
    else:
        raise ValueError("Se admitió una autorización divergente")

    archived = BASE / "ct2l-reproducible-20261130/qualification-e3-tf32-20261201"
    decision_path, = (archived / "state").glob("*/decision.json")
    snapshot = prep.read(decision_path)["postflight"]["host_snapshot"]
    prep.require(_snapshot_ok(snapshot) and not _snapshot_ok({**snapshot, "foreign_cuda_processes": [1]}),
                 "Ensayo offline de preflight divergente")
    unit = f"atlas-dq56-{op}.service"
    identity = {"unit": unit, "invocation_id": "9" * 32, "pid": 42, "cgroup_path": f"/test/{unit}",
                "operation_sha256": plan["operation_sha256"]}
    process = {"execution_id": identity["invocation_id"], "terminated": True, "running": False,
               "restarting": False, "pid": 0, "exit_code": 0, "oom_killed": False}
    observed = {"identity": identity, "process": process, "cgroup_state": "removed", "host_snapshot": snapshot}
    verdict = {"status": "SUCCEEDED", "stop_reason": None, "monitor_verified": True}
    prep.require(postflight(plan, identity, observed, verdict)["policy_compliant"]
                 and not postflight(plan, identity, {**observed, "cgroup_state": "empty"},
                                    verdict)["resource_release_verified"], "Ensayo offline de postflight divergente")

    with TemporaryDirectory(prefix="f53-selector-contract-") as directory:
        root = Path(directory)
        port = selector.Port(root, {"expected": expected, "native_plan": plan}, "0" * 64, StageLease(root / "lease"))
        prep.require(port.python == Path(expected["independent_runtime"]["python"])
                     and port.memory_guard_class is selector.host.MemoryGuard and port.unit == unit
                     and plan["maximum_launches"] == 1 and plan["retries"] == 0,
                     "El puerto no retiene las guardas DQ56")
    return {"preflight_and_foreign_cuda_veto": True, "postflight_and_retained_cgroup_veto": True,
            "authorization_binding_and_veto": True, "stagelease_port_binding": True,
            "watchdog_seconds": plan["timeout_seconds"], "memory_max_bytes": plan["cgroup_memory_max"],
            "guard_policy_sha256": plan["policy_sha256"], "plan_contract": plan["contract_version"],
            "runtime_asset_count": len(plan["files"]), "model": expected["model"],
            "profile": plan["profile"], "numeric": {"device": "NVIDIA GB10", "dtype": "BF16", "attention": "SDPA"}}


def visual_scope(handoffs):
    from scripts.audit_model_consolidation import vlm
    from scripts import qwen_vl_gb10_supervised as port

    verified = vlm()
    evidence = prep.read(CONTINUITY / "model-entrypoints.json")["vlm"]
    prep.require(verified["assets_checked_per_mount"] == 167 and verified["equal_plan_after_relocation"]
                 and evidence["final_view_budget"] == 4, "Activos visuales o presupuesto divergentes")
    roots = CONTINUITY / "verified-mounts"
    policies = []
    for mount in ("ordinary", "factorial/native"):
        pending, = (roots / mount / "expanded/operations/h33-visual-offline").glob("*/pending.json")
        paths = prep.read(pending)["plan"]["files"]
        local = [Path(name) for name in paths if name.endswith("/quality-policy.json")]
        prep.require(len(local) == 4, "Gate visual incompleto")
        policies.extend(paths[str(path)] for path in local)
    policy_hash, = set(policies)
    return {"contract": "post-dialogue-vlm-qualification-preparation/v1",
            "status": "BLOCKED_ON_ELIGIBLE_POST_DIALOGUE_HANDOFF", "execution_ready": False,
            "historical_handoffs": handoffs, "historical_joint_h33": verified,
            "policy": {"profile": port.PROFILE, "model": port.MODEL, "revision": port.REVISION,
                       "device": "NVIDIA GB10", "dtype": "BF16", "attention": "SDPA",
                       "gate_sha256": policy_hash, "n": 50, "k_output": 10, "beta": 0.1, "lambda": 0,
                       "normalization": "min_max_top50", "max_views": 4, "max_claims": 4,
                       "photo_unavailable_adjustment": 0, "exact_fallback": True,
                       "drop_evidence_duplicate_with_osm": True},
            "runtime": record(prep.RUNTIME), "watchdog_seconds": port.TIMEOUT,
            "memory_max_bytes": port.MEMORY_MAX, "stagelease": True, "memoryguard": True, "dq56": True,
            "limits_for_successor": selector.LIMITS,
            "required_in_execution_scope": ["authorized_completed_dialogue_checkpoint", "initial_description",
                "literal_questions_and_answers", "accumulated_description", "complete_ct2l_ranking",
                "ordered_top50_and_geometries", "current_osm_result_or_identified_disabled_baseline",
                "admissible_nonduplicate_claims_with_literal_spans", "authorized_local_mapillary_photographs",
                "photo_provenance_orientation_geometry_and_sha256", "gate_and_native_plan_per_mount",
                "cuda_and_python_profiles", "live_preflight", "postflight_release_and_final_top10"],
            "success": "accepted joint terminal; at least one real claim verdict is valid on a compatible admitted view",
            "next": "seal completed authorized trajectory, then authorize the exact VLM scope for one joint launch"}


def latency_inventory():
    qwen = BASE / "qwen-text-independent-offline-20261201/offline-proof.json"
    ct2l = BASE / "dq56-continuity-20261201/ct2l-profile-inventory.json"
    h33 = BASE / "cierre-tfg-20261130/h33-autorizado/tiempos-h33.json"
    f53 = CLOSURE / "consolidated-report.json"
    data = prep.read(f53)["new"]
    model_archive = ARCHIVE / "models.json"
    qwen_timing = [{key: row[key] for key in ("stage", "load_seconds", "generation_seconds")} for row in prep.read(qwen)["archived_cases"]]
    models = prep.read(model_archive)
    dq = [{key: row[key] for key in ("stage", "generation_ms", "worker_wall_ms")} for row in models["dq"]["historical_real"]]
    h33_times = prep.read(h33)
    return {"contract": "admitted-latency-inventory/v1", "estimates_hours": {"without_reuse": 64.29, "ideal_reuse": 24.90},
            "qwen_text": {"source": record(qwen), "archive_seconds": qwen_timing,
                          "api_wall_seconds_e0_to_e3": [55.097, 51.453, 48.947, 39.969]},
            "ct2l": {"source": record(ct2l), "admitted_independent": prep.read(ct2l)["latency_seconds"],
                     "buffer_view": record(ARCHIVE / "ct2l-offline-io.json"), "operational_time_saved_verified": False},
            "dq_pilot": {"source": record(model_archive), "archived": dq, "api_wall_seconds_q1_to_q3": [94.025, 52.151, 55.543]},
            "f53_deterministic": {"source": record(f53), "timings_seconds": data["timings"],
                                  "supervised_wall_seconds": data["closure"]["total_wall_seconds"]},
            "f53_hybrid_selector": {"representative_measurement": None},
            "osm": {"source": record(h33), "active_geometry_seconds": h33_times["osm_geometric_scoring_seconds"],
                    "e3_neutral_geometry_seconds": data["timings"]["osm_verifier_seconds"]},
            "vlm": {"source": record(h33), "historical_non_dialogue": h33_times["vlm_timing_seconds"],
                    "stage_wall_seconds": h33_times["stage_seconds"]["vlm"], "post_dialogue_measurement": None},
            "simulated_observer": {"provisional_seconds_per_answer": 3.60, "campaign_measurement": None},
            "factorial_reuse": {"estimates_are_scenarios": True, "campaign_measurement": None},
            "next_measurements": ["loading", "encoding", "generation", "preflight", "postflight", "supervision",
                                  "publication", "wall", "observer_answers", "factorial_reuse",
                                  "f53_deterministic", "f53_hybrid_selector", "visual_inference"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--request", type=Path, required=True)
    args = parser.parse_args()
    directory = args.directory.resolve(strict=True)
    proof_path = directory / "f53-selector-verified.json"
    proof = prep.read(proof_path)
    prep.require(proof["assets"][str(Path(prep.__file__))] == prep.checksum(Path(prep.__file__))
                 and proof["cpu_kv_prefill_and_write"] and proof["generation_calls"] == proof["model_loads"] == 0,
                 "Prueba offline del selector divergente")
    handoffs = inspect_handoffs()
    receives = prep.read(CALIBRATION)
    prep.require(receives["admitted"] == 0 and receives["historical_eligible_expanded"]["eligible"] == 0,
                 "Revisar el catálogo de calibración admitida")
    shared = ROOT / "src/tfg_phase0"
    scripts = ROOT / "scripts"
    documents = {
        "f53-preparation.json": {
            "contract": "f53-selector-qualification-preparation/v1", "execution_ready": False,
            "status": "BLOCKED_ON_AUTHORIZED_POSITIVE_WITNESS_AND_SEALED_INDEPENDENT_REFERENCE",
            "historical_handoffs": handoffs, "probe": record(proof_path), "supervised_port": record(Path(selector.__file__)),
            "checks": selector_guards(proof), "limits_for_successor": selector.LIMITS,
            "successor_requires_operator_sha256_approval": True, "ground_truth_rankings_and_photos_in_model_input": False,
        },
        "vlm-preparation.json": visual_scope(handoffs),
        "blind-trajectory-preparation.json": {
            "contract": "blind-development-trajectory-preparation/v1", "execution_ready": False,
            "status": "BLOCKED_ON_AUTHORIZED_UNSEEN_DIALOGUES", "calibration_registry": record(CALIBRATION),
            "candidate_policy": "dialogue-proposition-history-v2", "historical_proposition_counts": [12, 17, 22, 25],
            "candidate_code": [record(shared / f"{name}.py") for name in (
                "dialogue_proposition_history", "dialogue_scene_propositions", "dialogue_propositions")],
            "decision_and_independent_scoring": record(scripts / "check_blind_dialogue_admission.py"),
            "question_generator": {"only": "DQ-Pilot", "candidate_config": record(DQ_CONFIG), "rounds": ["Q1-v2", "Q2-v4", "Q3-v5"]},
            "materials_excluded": ["comparator_design_cases", "E0-E3_archived", "H38-H61", "50_final_descriptions"],
            "blind_controls": ["paraphrase", "omission", "contradiction", "explicit_correction", "referents",
                               "quantity", "negation", "uncertainty", "preserved_prior_facts"],
            "new_dialogue_controls": ["novelty", "non_redundancy", "image_grounding", "faithful_answers",
                                       "admitted_stage_checkpoints", "release", "end_to_end_wall"],
            "references_read_after_decisions": True, "same_implementation_for_both_mounts": True,
            "smallest_initial_design": "two distinct authorized scenes/responses; one post-dialogue VLM only if eligible; one F5.3 selector only if warranted",
            "reuse": "sealed equivalent checkpoints; distinct per-operation authorizations and receipts",
        },
        "latency-inventory.json": latency_inventory(),
    }
    for name, row in documents.items():
        row.update(preparation_auditor=record(Path(__file__)), previous_preparation=record(ARCHIVE / "future-qualifications.json"),
                   request_sha256=prep.checksum(args.request), inferences=0, downloads=0)
        with (directory / name).open("x", encoding="utf-8") as file:
            json.dump(row, file, ensure_ascii=False, sort_keys=True, indent=2)
            file.write("\n")
    sums = "".join(f"{prep.checksum(directory / name)}  {name}\n" for name in ["f53-selector-verified.json", *documents])
    with (directory / "SHA256SUMS").open("x", encoding="ascii") as file:
        file.write(sums)
    print(sums, end="")


if __name__ == "__main__":
    main()
