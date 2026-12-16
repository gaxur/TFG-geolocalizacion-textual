#!/usr/bin/env python3
"""Materializa el estudio A0-A3 sin inferencias ni nuevas sesiones."""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from src.tfg_phase0.dialogue_answer_parser import (
    parse_structured_answer,
    render_observation_for_query,
    render_relation_for_query,
    semantic_merge,
)


OFFICIAL_ORDER = ("H27", "H28", "H29", "H31", "H33", "H36", "H37")
PROSPECTIVE_A3 = ("H27", "H29", "H31", "H33", "H36", "H37")
V2_PARSER_SHA = "b44478818901778b714234c53a6708460361bb789623af978de38babac94a755"
V2_SELECTOR_SHA = "5e92bec624befdd4bbee160727b3716f743b266f3cc3509c8608787ab546542f"
V2_EXECUTOR_SHA = "cba9cd74bcee6c23ea9ca4245ee1370f3155bc32faa1ce4950c709f30780c465"
V2_POLICY_SHA = "95ae34e5636d919a8eeca6aeef8468d4e749eb9f4e2e791289eec7ab721105fa"
OFFICIAL_PARSER_SHA = "ed6e5de2e049213acafe73f59fe84af143b87c1afadce19524850a077a9b9375"
OFFICIAL_EXECUTOR_SHA = "5b0f60f5e1625207fdce94e2a74f91f9ab0109cc0920efd00a79604601ebe453"


def canonical(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_bytes(canonical(value) + b"\n")


def contractual_hash(session: dict) -> str:
    payload = {key: value for key, value in session.items() if key != "session_sha256"}
    return hashlib.sha256(canonical(payload)).hexdigest()


def logical_stage(session: dict, round_document: dict) -> str:
    if session.get("policy_id") == "post-final-answer-retrieval-v1":
        source = round_document.get("source_answer_turn")
        return "E0" if source is None else f"E{source}"
    return f"E{round_document['round']}"


def elapsed_seconds(session: dict) -> float:
    start = datetime.fromisoformat(session["created_at_utc"].replace("Z", "+00:00"))
    end = datetime.fromisoformat(session["updated_at_utc"].replace("Z", "+00:00"))
    return (end - start).total_seconds()


def inventory_session(path: Path) -> dict:
    session = json.loads(path.read_text())
    root = path.parent
    adaptive = session.get("policy_id") == "post-final-answer-retrieval-v1"
    rounds = []
    for row in session["state"]["rounds"]:
        results = row["ranking"]["results"]
        rounds.append(
            {
                "physical_round": row["round"],
                "logical_stage": logical_stage(session, row),
                "source_answer_turn": row.get("source_answer_turn"),
                "es": row["es"],
                "es_sha256": row["es_sha256"],
                "en": row["en"]["text"],
                "en_sha256": row["en"]["text_sha256"],
                "ranking_sha256": row["ranking_sha256"],
                "candidate_count": len(results),
                "unique_candidate_ids": len({item["candidate_id"] for item in results}),
                "top1_candidate_id": results[0]["candidate_id"],
                "qwen_duration_ms": row["en"]["duration_ms"],
                "ct2l_duration_ms": row["ranking"]["retrieval_elapsed_ms"],
                "ranking_hash_valid": hashlib.sha256(canonical(row["ranking"])).hexdigest() == row["ranking_sha256"],
            }
        )
    turns = []
    for turn in session["state"]["turns"]:
        answer = turn["answer"]
        turns.append(
            {
                "turn": turn["index"],
                "question": turn["question"],
                "answer": {
                    "kind": answer["answer_kind"],
                    "literal": answer["literal"],
                    "sha256": answer["sha256"],
                },
            }
        )
    artifact_counts = {
        "qwen_requests": len(list(root.glob("qwen-request-*.json"))),
        "qwen_outputs": len(list(root.glob("en-*.json"))),
        "qwen_gates": len(list(root.glob("qwen-*-resource-gate.json"))),
        "qwen_supervisors": len(list(root.glob("qwen-*-supervisor.json"))),
        "ct2l_requests": len(list(root.glob("ct2l-request-*.json"))),
        "ct2l_outputs": len(list(root.glob("ranking-*.json"))),
        "ct2l_gates": len(list(root.glob("ct2l-*-resource-gate.json"))),
        "ct2l_supervisors": len(list(root.glob("ct2l-*-supervisor.json"))),
    }
    if adaptive:
        authorization = session["authorization"]
        parser_sha = (
            V2_PARSER_SHA if session["query_id"].endswith("V2") else "aad246c2c9e5038f07888fcd286c2cdef61762450fa3b93cc8cf4d182509563f"
        )
        selector_sha = (
            V2_SELECTOR_SHA if session["query_id"].endswith("V2") else "5a27937bfbc737107d4b6c9a58240bf830be57dfb91098150d1bba15a130c355"
        )
        executor_sha = (
            V2_EXECUTOR_SHA if session["query_id"].endswith("V2") else "9c7e645fa2c03c049a42d1747b66787f79be9c18d4a67000923815ac1ecca154"
        )
        identity = {
            "policy_id": session["policy_id"],
            "parser_policy_label": session["state"]["parser_policy"],
            "parser_sha256": parser_sha,
            "selector_policy_label": session["state"]["question_policy"],
            "selector_sha256": selector_sha,
            "executor_sha256": executor_sha,
            "identity_source": "session labels plus immutable authorization/evaluation bundles",
        }
        kind = "experimental_adaptive_v2" if session["query_id"].endswith("V2") else "experimental_adaptive_v1"
    else:
        authorization = session["authorization"]
        identity = {
            "policy_id": "legacy-official-v1",
            "parser_policy_label": "official deterministic answer interpretation",
            "parser_sha256": OFFICIAL_PARSER_SHA,
            "selector_policy_label": "official selector embedded in executor",
            "selector_sha256": None,
            "executor_sha256": OFFICIAL_EXECUTOR_SHA,
            "identity_source": "authorization binds parser and executor; no independent selector hash exists",
        }
        kind = "official"
    final_round = rounds[-1]
    return {
        "query_id": session["query_id"],
        "source_query_id": "H28" if session["query_id"].startswith("X-DIALOGUE-ADAPTIVE-H28-") else session.get("source_query_id", session["query_id"]),
        "session_id": session["session_id"],
        "session_kind": kind,
        "path": str(path.relative_to(ROOT)),
        "status": session["status"],
        "stop_reason": session["stop_reason"],
        "identity": identity,
        "authorization": authorization,
        "question_count": len(turns),
        "answer_count": len(session["answers"]),
        "turns": turns,
        "physical_round_count": len(rounds),
        "logical_stages": [row["logical_stage"] for row in rounds],
        "rounds": rounds,
        "initial_ranking_sha256": rounds[0]["ranking_sha256"],
        "final_ranking_sha256": final_round["ranking_sha256"],
        "final_ranking_logical_stage": final_round["logical_stage"],
        "final_ranking_precedes_last_answer": bool(turns and (final_round["source_answer_turn"] or 0) < turns[-1]["turn"]),
        "qwen_calls": artifact_counts["qwen_outputs"],
        "ct2l_calls": artifact_counts["ct2l_outputs"],
        "measured_qwen_ct2l_ms": sum(row["qwen_duration_ms"] + row["ct2l_duration_ms"] for row in rounds),
        "wall_duration_s": elapsed_seconds(session),
        "session_sha256": session["session_sha256"],
        "computed_session_sha256": contractual_hash(session),
        "session_hash_valid": contractual_hash(session) == session["session_sha256"],
        "session_file_sha256": sha256(path),
        "artifact_counts": artifact_counts,
        "artifacts_complete": all(value == len(rounds) for value in artifact_counts.values()),
        "rankings_valid": all(row["candidate_count"] == 253 and row["unique_candidate_ids"] == 253 and row["ranking_hash_valid"] for row in rounds),
    }


def query_document(description: str, observations: list[dict], relations: list[dict]) -> dict:
    included = []
    omitted = []
    seen = set()
    text = description
    for item in [*observations, *relations]:
        rendered = render_relation_for_query(item) if "predicate" in item else render_observation_for_query(item)
        if not rendered or not item.get("active", True):
            continue
        signature = hashlib.sha256(rendered.casefold().encode()).hexdigest()
        item_id = item.get("observation_id", item.get("relation_id"))
        if signature in seen:
            omitted.append({"item_id": item_id, "reason": "semantic_duplicate"})
        elif len(text) + 1 + len(rendered) <= 2400:
            text += " " + rendered
            included.append(item_id)
            seen.add(signature)
        else:
            omitted.append({"item_id": item_id, "reason": "character_budget"})
    return {
        "contract_version": "dialogue-adaptive-query-v1",
        "text": text,
        "text_sha256": hashlib.sha256(text.encode()).hexdigest(),
        "included_item_ids": included,
        "omitted_items": omitted,
        "original_preserved": text.startswith(description),
    }


def replay_a2(official: dict) -> dict:
    session = json.loads((ROOT / official["path"]).read_text())
    observations: list[dict] = []
    relations: list[dict] = []
    states = []
    for turn in session["state"]["turns"]:
        question = turn["question"]
        answer = turn["answer"]
        parsed = parse_structured_answer(
            answer["literal"],
            intent_feature=question["feature"].split("|")[0],
            intent_label=question["label"],
            submitted_kind=answer["answer_kind"],
            previous_observations=observations,
        )
        merge = semantic_merge(session["description_es"], observations, parsed["observations"])
        accepted = []
        for observation in merge["observations"]:
            observation["round"] = turn["index"]
            observation["observation_id"] = f"observation-{len(observations) + 1:03d}"
            observations.append(observation)
            if observation["query_eligible"]:
                accepted.append(observation)
        for relation in parsed.get("relations", []):
            relation["round"] = turn["index"]
            relation["relation_id"] = f"relation-{len(relations) + 1:03d}"
            relation["merge_status"] = "new" if relation.get("query_eligible") else "uncertain"
            relations.append(relation)
            if relation.get("query_eligible"):
                accepted.append(relation)
        query = query_document(session["description_es"], observations, relations) if accepted else None
        states.append(
            {
                "turn": turn["index"],
                "question": question["question"],
                "answer_literal": answer["literal"],
                "answer_sha256": answer["sha256"],
                "structured_parse": parsed,
                "merge_decisions": merge["decisions"],
                "new_eligible_item_count": len(accepted),
                "requires_counterfactual_qwen_ct2l": bool(accepted),
                "counterfactual_es": query,
                "ranking_status": "pending_not_executed" if accepted else "reuse_previous_state_no_new_information",
            }
        )
    return {
        "query_id": session["query_id"],
        "source_session_sha256": session["session_sha256"],
        "parser_sha256": V2_PARSER_SHA,
        "selector_used": False,
        "questions_and_answers_reused_from_official_session": True,
        "offline_only": True,
        "states": states,
        "required_qwen_calls": sum(item["requires_counterfactual_qwen_ct2l"] for item in states),
        "required_ct2l_calls": sum(item["requires_counterfactual_qwen_ct2l"] for item in states),
    }


def markdown_inventory(inventory: list[dict]) -> str:
    lines = [
        "# Inventario de sesiones DialogueVPR",
        "",
        "Se inventariaron nueve sesiones terminales: siete oficiales y dos trayectorias experimentales H28. H28 v1/v2 son desarrollo exploratorio del mismo caso y no observaciones independientes.",
        "",
        "| Consulta | Sesión | Tipo | Política | Q/A | Rondas físicas | Etapas lógicas | Qwen/CT2L | Pared s | Hash válido |",
        "|---|---|---|---|---:|---:|---|---:|---:|---|",
    ]
    for row in inventory:
        lines.append(
            f"| {row['query_id']} | `{row['session_id']}` | {row['session_kind']} | `{row['identity']['policy_id']}` | "
            f"{row['question_count']}/{row['answer_count']} | {row['physical_round_count']} | {', '.join(row['logical_stages'])} | "
            f"{row['qwen_calls']}/{row['ct2l_calls']} | {row['wall_duration_s']:.3f} | {row['session_hash_valid']} |"
        )
    lines.extend(
        [
            "",
            "## Contenido exacto",
            "",
            "`session_inventory.json` conserva preguntas, respuestas, ES/EN, hashes, rankings inicial/final, tiempos medidos y pared, artefactos e identidades. En las sesiones oficiales no existe un hash independiente del selector: queda ligado indirectamente al ejecutor autorizado.",
            "",
            "La duración de pared incluye espera humana, gates y cargas; `measured_qwen_ct2l_ms` separa el tiempo persistido de transformación y retrieval.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sessions", type=Path, default=ROOT / "results/generated/mvp-dialogue-sessions")
    parser.add_argument("--output", type=Path, default=ROOT / "results/generated/dialogue-vpr-original-vs-adaptive-study-v1")
    args = parser.parse_args()
    output = args.output
    if output.exists():
        if any(output.iterdir()):
            raise SystemExit(f"output already exists and is not empty: {output}")
    else:
        output.mkdir(parents=True)

    inventory = [inventory_session(path) for path in sorted(args.sessions.glob("dialogue-*/session.json"))]
    official = {row["query_id"]: row for row in inventory if row["session_kind"] == "official"}
    assert set(official) == set(OFFICIAL_ORDER)
    adaptive = [row for row in inventory if row["session_kind"].startswith("experimental")]
    assert len(adaptive) == 2 and {row["source_query_id"] for row in adaptive} == {"H28"}
    assert all(row["session_hash_valid"] and row["rankings_valid"] and row["artifacts_complete"] for row in inventory)
    write_json(output / "session_inventory.json", inventory)
    (output / "SESSION_INVENTORY.md").write_text(markdown_inventory(inventory))

    a2 = [replay_a2(official[query_id]) for query_id in OFFICIAL_ORDER]
    write_json(output / "a2_offline_replay.json", a2)
    a2_qwen = sum(row["required_qwen_calls"] for row in a2)
    a2_ct2l = sum(row["required_ct2l_calls"] for row in a2)
    assert (a2_qwen, a2_ct2l) == (9, 9)

    matrix = {
        "schema_version": "1.0",
        "contract_version": "dialogue-original-vs-adaptive-a0-a3-plan-v1",
        "selection_frozen_before_new_models": True,
        "selection_rule": {
            "paired_scope": list(OFFICIAL_ORDER),
            "prospective_primary_scope": list(PROSPECTIVE_A3),
            "exploratory_scope": ["H28"],
            "reason": "All official terminal development sessions with intact input assets are retained. H28 is separated because it was used to debug and validate adaptive v1/v2; no metric or ranking selected cases.",
        },
        "arms": [
            {
                "id": "A0",
                "name": "CT2L initial",
                "definition": "Persisted official E0 en_cartographic-to-CT2L ranking before any answer.",
                "availability": "complete_existing_7_of_7",
                "new_models_required": False,
            },
            {
                "id": "A1",
                "name": "DialogueVPR original",
                "definition": "Persisted terminal ranking from the frozen official policy and its human transcript.",
                "availability": "complete_existing_7_of_7",
                "new_models_required": False,
                "caveat": "The final ranking can precede the last answer; it represents actual policy behavior, not all transcript information.",
            },
            {
                "id": "A2",
                "name": "Parser v2 with original dialogue",
                "definition": "Same official questions and answers, parsed offline by v2; eligible structured ES states require new Qwen and CT2L to become real rankings.",
                "offline_availability": "complete_existing_7_of_7",
                "ranking_availability": "pending_9_states",
                "new_models_required": True,
            },
            {
                "id": "A3",
                "name": "Full adaptive v2",
                "definition": "Parser v2, hybrid selector and post-final-answer retrieval policy with answers to its own questions.",
                "availability": "H28_exploratory_existing; 6 prospective sessions pending",
                "new_models_required": True,
            },
        ],
        "per_query": [
            {
                "query_id": query_id,
                "role": "exploratory_debugged" if query_id == "H28" else "prospective_primary",
                "A0": {"status": "existing", "ranking_sha256": official[query_id]["initial_ranking_sha256"]},
                "A1": {"status": "existing", "ranking_sha256": official[query_id]["final_ranking_sha256"]},
                "A2": {
                    "offline_status": "complete",
                    "ranking_status": "pending" if next(row for row in a2 if row["query_id"] == query_id)["required_ct2l_calls"] else "reuse_A0_no_new_information",
                    "pending_states": next(row for row in a2 if row["query_id"] == query_id)["required_ct2l_calls"],
                },
                "A3": {"status": "existing_exploratory" if query_id == "H28" else "pending_human_session"},
            }
            for query_id in OFFICIAL_ORDER
        ],
    }
    write_json(output / "a0_a3_matrix.json", matrix)

    executions = {
        "schema_version": "1.0",
        "contract_version": "dialogue-original-vs-adaptive-execution-plan-v1",
        "models_executed": False,
        "sessions_started": False,
        "executions": [
            {
                "execution_id": "A2-OFFICIAL-TRANSCRIPTS-V2-COUNTERFACTUAL-V1",
                "kind": "counterfactual_batch",
                "query_ids": list(OFFICIAL_ORDER),
                "objective": "Measure whether parser v2 exploits the same official human answers better, without changing questions or answers.",
                "maximum_questions": 0,
                "maximum_qwen_calls": 9,
                "maximum_ct2l_calls": 9,
                "automatic_retries": 0,
                "human_sessions": 0,
                "output": "results/generated/dialogue-vpr-original-vs-adaptive-a2-rankings-v1/",
                "dependencies": ["a2_offline_replay.json human review", "immutable runner and authorization", "stable-swap-v2"],
                "reuse": "A0 is reused for H27/H29/H31 and for any turn without new eligible information.",
                "status": "prepared_not_authorized",
            },
            {
                "execution_id": "A3-PROSPECTIVE-H27-H29-H31-H33-H36-H37-V1",
                "kind": "interactive_adaptive_sessions",
                "query_ids": list(PROSPECTIVE_A3),
                "objective": "Obtain paired full-v2 trajectories on all non-H28 official development queries.",
                "maximum_questions_per_session": 3,
                "maximum_questions_total": 18,
                "maximum_qwen_calls_per_session": 4,
                "maximum_qwen_calls_total": 24,
                "maximum_ct2l_calls_per_session": 4,
                "maximum_ct2l_calls_total": 24,
                "automatic_retries": 0,
                "human_sessions": 6,
                "maximum_human_answers": 18,
                "output": "results/generated/mvp-dialogue-sessions/ with distinct X-DIALOGUE-ADAPTIVE-HXX-V2-STUDY IDs",
                "dependencies": ["six immutable single-use authorizations", "operator answers", "stable-swap-v2 before each load"],
                "reuse": "H28 v2 is retained only as exploratory evidence and is not rerun.",
                "status": "prepared_not_authorized",
            },
        ],
        "maximum_new_calls": {"qwen": 33, "ct2l": 33, "human_sessions": 6, "human_answers": 18},
        "execution_order": ["A2-OFFICIAL-TRANSCRIPTS-V2-COUNTERFACTUAL-V1", "A3-PROSPECTIVE-H27-H29-H31-H33-H36-H37-V1"],
        "reason_for_order": "A2 needs no human interaction, costs 9+9, and directly tests parser value before committing to six costly adaptive sessions.",
    }
    write_json(output / "proposed_executions.json", executions)

    common_identity = {
        "answer_observation_parser_sha256": V2_PARSER_SHA,
        "hybrid_question_selector_sha256": V2_SELECTOR_SHA,
        "adaptive_executor_sha256": V2_EXECUTOR_SHA,
        "adaptive_policy_sha256": V2_POLICY_SHA,
        "qwen_model_id": "Qwen/Qwen3-8B",
        "qwen_revision": "b968826d9c46dd6066d109eabc6255188de91218",
        "qwen_artifact_manifest_sha256": "d95b2ee5a666c88adcb53094740c1002718f28e0dcabad56a508a9c66dce1570",
        "ct2l_runtime_config_sha256": "b3b0fa8d269b65fe03adb812fc0d0eb2f5c2da9e4022d68dacad36aa0df68db4",
        "ct2l_retriever_config_sha256": "38b845fb7aae7c855333c6e6db476923961ed4a75e97b7d1c2527cc2f84be935",
        "gallery_id": "madrid-50m",
        "candidate_count": 253,
        "memory_policy": "stable-swap-v2",
        "automatic_retries": 0,
        "ground_truth_permitted": False,
        "vlm_permitted": False,
        "h38_h61_permitted": False,
    }
    a2_authorization = {
        "schema_version": "1.0",
        "contract_version": "atlas-dialogue-counterfactual-batch-authorization-v1",
        "authorization_id": "atlas-dialogue-a2-official-transcripts-v2-counterfactual-v1",
        "status": "PENDING_OPERATOR_AUTHORIZATION",
        "approved": False,
        "scope_query_ids": list(OFFICIAL_ORDER),
        "offline_replay_sha256": sha256(output / "a2_offline_replay.json"),
        "exact_pending_es": [
            {
                "query_id": row["query_id"],
                "turn": state["turn"],
                "text_sha256": state["counterfactual_es"]["text_sha256"],
            }
            for row in a2
            for state in row["states"]
            if state["requires_counterfactual_qwen_ct2l"]
        ],
        "maximum_qwen_calls": 9,
        "maximum_ct2l_calls": 9,
        "maximum_questions": 0,
        "output_root": "results/generated/dialogue-vpr-original-vs-adaptive-a2-rankings-v1",
        "worker_sha256": "38daf4acb41005628a3d4f761106ed68e44b59ed529b650b73218c4a07f3feb9",
        "text_transform_sha256": "2df3cd707813117053f858c52a85697ae1bfd76d9cda9d8053e37f0fe3ae5b02",
        "runner_sha256": None,
        "blocking_requirements": ["freeze thin batch runner and output schema", "human review offline replay"],
        **common_identity,
    }
    a3_authorization = {
        "schema_version": "1.0",
        "contract_version": "atlas-dialogue-adaptive-study-authorization-plan-v1",
        "authorization_id": "atlas-dialogue-a3-prospective-six-session-plan-v1",
        "status": "PENDING_OPERATOR_AUTHORIZATION",
        "approved": False,
        "scope_query_ids": list(PROSPECTIVE_A3),
        "session_authorizations_required": 6,
        "authorization_reuse_permitted": False,
        "maximum_questions_per_session": 3,
        "maximum_qwen_calls_per_session": 4,
        "maximum_ct2l_calls_per_session": 4,
        "maximum_qwen_calls_total": 24,
        "maximum_ct2l_calls_total": 24,
        "output_root": "results/generated/mvp-dialogue-sessions",
        "blocking_requirements": ["materialize six ID/text/image-bound single-use authorization files", "operator authorization", "operator answers"],
        **common_identity,
    }
    write_json(output / "authorization_a2.request.json", a2_authorization)
    write_json(output / "authorization_a3.request.json", a3_authorization)
    for query_id in PROSPECTIVE_A3:
        source = official[query_id]
        single = {
            "schema_version": "1.0",
            "contract_version": "atlas-dialogue-adaptive-study-session-authorization-v1",
            "authorization_id": f"atlas-dialogue-a3-{query_id.casefold()}-v2-study-session-v1",
            "status": "PENDING_OPERATOR_AUTHORIZATION",
            "approved": False,
            "experimental_query_id": f"X-DIALOGUE-ADAPTIVE-{query_id}-V2-STUDY",
            "source_query_id": query_id,
            "description_sha256": json.loads((ROOT / source["path"]).read_text())["description_sha256"],
            "reference_image_filename": json.loads((ROOT / source["path"]).read_text())["image"]["filename"],
            "reference_image_sha256": json.loads((ROOT / source["path"]).read_text())["image"]["sha256"],
            "reference_image_role": "human_observation_only",
            "reference_image_for_inference": False,
            "policy_id": "post-final-answer-retrieval-v1",
            "maximum_questions": 3,
            "maximum_qwen_calls": 4,
            "maximum_ct2l_calls": 4,
            "reusable_for_other_session": False,
            "worker_sha256": "38daf4acb41005628a3d4f761106ed68e44b59ed529b650b73218c4a07f3feb9",
            "text_transform_sha256": "2df3cd707813117053f858c52a85697ae1bfd76d9cda9d8053e37f0fe3ae5b02",
            **common_identity,
        }
        write_json(output / f"authorization_a3_{query_id.lower()}.request.json", single)

    docs = {
        "README.md": """# Estudio DialogueVPR original frente a adaptativo v2

Este bundle congela el diseño antes de nuevas inferencias. Reutiliza nueve sesiones terminales, trata H28 v1/v2 como una sola consulta exploratoria y selecciona H27/H29/H31/H33/H36/H37 prospectivamente sin GT ni resultados de ranking.

Ya son posibles A0 frente a A1 en siete HXX, el análisis CPU A2 en siete HXX y la trayectoria A0/A1/A3 exploratoria de H28. Faltan nueve estados Qwen+CT2L para convertir A2 en rankings reales y seis sesiones humanas A3 para completar la cohorte principal.

Presupuesto máximo nuevo: 33 Qwen, 33 CT2L, seis sesiones y hasta 18 respuestas. Se ejecutará primero A2 (9+9, sin sesiones humanas). No se ejecutó ningún modelo al crear este bundle.
""",
        "EXPERIMENT_DESIGN.md": """# Diseño experimental

## Cohortes

- Principal prospectiva: H27, H29, H31, H33, H36 y H37.
- Exploratoria: H28, usada previamente para depuración funcional.
- La selección usa pertenencia a la cohorte oficial, integridad de activos y contaminación metodológica; no usa GT, coordenadas, métricas o calidad de rankings.

## Configuraciones

- A0: E0 oficial persistido, antes de respuestas.
- A1: ranking terminal realmente producido por la política original.
- A2: mismas preguntas/respuestas oficiales, parser v2 y consulta estructurada; el replay CPU no es un ranking.
- A3: parser v2, selector híbrido y recuperación post-A3; exige respuestas a sus propias preguntas.

H28 v1 y v2 no son réplicas independientes. A1 puede terminar antes de incorporar la última respuesta; se evalúa ese comportamiento real sin reinterpretarlo.
""",
        "ABLATION_PLAN.md": """# Plan de ablaciones

1. A0 vs A1: efecto observado del diálogo original.
2. A1 vs A2: efecto del parser/construcción v2 con el mismo transcript oficial. Las preguntas y respuestas son idénticas; cambia la explotación.
3. A1 vs A3: sistema original frente al adaptativo completo. No es causal respecto a un solo componente porque cambian preguntas y respuestas.
4. A2 vs A3: análisis descriptivo del selector/política, sin atribución causal pura.
5. Dentro de A3, ranking anterior y posterior a A3 sobre el mismo historial: efecto incremental de E3, cuando A3 sea elegible.

No se selecciona retrospectivamente una ronda. Una respuesta sin información elegible reutiliza el estado anterior y no consume una llamada artificial.
""",
        "EXECUTION_BUDGET.md": f"""# Presupuesto de ejecución

## Reutilización

- A0/A1: 0 llamadas nuevas, siete consultas completas.
- A3 H28: 0 llamadas nuevas; exploratorio ya congelado.
- A2 CPU: completado sin modelos sobre las siete sesiones oficiales.

## Pendiente

- A2 rankings: {a2_qwen} Qwen + {a2_ct2l} CT2L, cero sesiones humanas.
- A3 prospectivo: máximo 24 Qwen + 24 CT2L, seis sesiones, máximo 18 respuestas.
- Total máximo: 33 Qwen + 33 CT2L.

Las autorizaciones están pendientes. Cero retries; `stable-swap-v2` antes de cada carga. El consumo efectivo A3 puede ser menor si una respuesta no es elegible.
""",
        "METRICS_PROTOCOL.md": """# Protocolo de métricas

Los rankings se congelan antes de abrir la referencia development. Distancias en EPSG:25830 entre cámara proxy y centro candidato.

- Recall@1/5/10 exacto, con denominador exacto separado.
- GeoRecall@1/5/10 para 25/50/100 m.
- Rank exacto y MRR, con hueco de catálogo como cero declarado.
- Distancia Top-1 y mínima Top-10.
- Jaccard Top-10, acuerdo Top-1 y desplazamiento de ranks.
- Preguntas totales, respondibles, útiles y no redundantes.
- Observaciones nuevas/elegibles, inciertas, redundantes y descartadas.
- Latencia pared y medida Qwen/CT2L; llamadas y fallos.

La unidad pareada es HXX, no cada ronda. Se informan casos, medianas, medias y conteos mejora/empate/regresión. H28 se resume aparte. No se infiere generalización con n=6 development.
""",
        "SELECTION_CRITERIA.md": """# Criterio de selección final

Una configuración solo es elegible con cohorte completa, rankings íntegros, revisión semántica, cero truncación silenciosa, hashes fijados, cero retries y ausencia de GT en inferencia.

Regla lexicográfica sobre las seis consultas principales:

1. No perder aciertos netos de GeoRecall@10(50 m) frente a A1.
2. Maximizar GeoRecall@10(50 m).
3. Maximizar GeoRecall@10(100 m).
4. Maximizar Recall@10 exacto.
5. Minimizar mediana y después media de distancia mínima Top-10.
6. Minimizar regresiones por consulta.
7. En empate, menor coste: A1 antes que A2 y A2 antes que A3; después menor latencia/llamadas.

No se presume que A3 sea mejor. Si ningún brazo supera A1 sin regresión primaria, se conserva A1. H28 no decide la selección.
""",
        "NEXT_STEPS.md": """# Próximos pasos

1. Revisar humanamente `a2_offline_replay.json` sin GT.
2. Implementar/congelar solo el runner batch A2 necesario y completar su autorización inmutable.
3. Ejecutar A2 una vez: 9 Qwen + 9 CT2L; congelar rankings antes de evaluar.
4. Decidir si la evidencia A2 justifica el coste de seis sesiones A3; si continúa, materializar seis autorizaciones individuales y recoger respuestas humanas.
5. Congelar A3, evaluar la cohorte principal y aplicar el criterio predeclarado.
6. Congelar la configuración final y pasar a validación independiente P7.

La matriz de 48 queda intacta y posterior. Estimará longitud × transformación sobre descripciones estáticas; no se agregará a A0-A3 ni se usará para atribuir efectos de parser, selector o diálogo.
""",
    }
    for name, text in docs.items():
        (output / name).write_text(text)

    manifest = {
        "schema_version": "1.0",
        "contract_version": "dialogue-original-vs-adaptive-study-manifest-v1",
        "status": "DESIGNED_NOT_AUTHORIZED_NOT_EXECUTED",
        "inputs": {
            "session_tree": str(args.sessions.relative_to(ROOT)),
            "session_contractual_hashes": {row["session_id"]: row["session_sha256"] for row in inventory},
            "adaptive_v2_freeze_sha256": sha256(ROOT / "results/generated/dialogue-adaptive-h28-v2-evaluation-v1/release_candidate_freeze.json"),
            "length_matrix_sha256": sha256(ROOT / "results/generated/description-length-experiments/manifest.json"),
        },
        "controls": {
            "models_executed": False,
            "sessions_started": False,
            "sessions_modified": False,
            "ground_truth_used_for_selection_or_inference": False,
            "h38_h61_opened": False,
            "vlm_executed": False,
            "length_matrix_modified_or_executed": False,
        },
        "artifacts": {},
    }
    manifest["artifacts"] = {
        path.name: sha256(path) for path in sorted(output.iterdir()) if path.is_file() and path.name != "manifest.json"
    }
    write_json(output / "manifest.json", manifest)
    print(json.dumps({"output": str(output), "manifest_sha256": sha256(output / "manifest.json"), "a2_calls": [a2_qwen, a2_ct2l], "maximum_new_calls": executions["maximum_new_calls"]}, indent=2))


if __name__ == "__main__":
    main()
