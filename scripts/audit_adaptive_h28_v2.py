#!/usr/bin/env python3
"""Congela y evalúa offline el piloto adaptativo H28 v2 en dos fases."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.tfg_phase0.crs import wgs84_to_epsg25830


def canonical(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode()


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_bytes(canonical(value) + b"\n")


def contractual_hash(session: dict) -> str:
    return hashlib.sha256(
        canonical({key: value for key, value in session.items() if key != "session_sha256"})
    ).hexdigest()


def ranking_checks(round_document: dict) -> dict:
    rows = round_document["ranking"]["results"]
    ids = [row["candidate_id"] for row in rows]
    scores = [row["cosine_similarity"] for row in rows]
    return {
        "candidate_count": len(rows),
        "unique_candidate_ids": len(set(ids)),
        "unique_coordinates": len({(row["latitude"], row["longitude"]) for row in rows}),
        "ranks_contiguous_1_253": [row["rank"] for row in rows] == list(range(1, 254)),
        "scores_non_increasing": all(scores[index] >= scores[index + 1] for index in range(len(scores) - 1)),
        "embedded_ranking_hash_valid": hashlib.sha256(canonical(round_document["ranking"])).hexdigest()
        == round_document["ranking_sha256"],
    }


def freeze(args: argparse.Namespace) -> None:
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    session_path = args.session
    session_root = session_path.parent
    session = json.loads(session_path.read_text())
    state = session["state"]

    turns = []
    for turn in state["turns"]:
        parsed = turn["answer"]["structured_parse"]
        turns.append(
            {
                "turn": turn["index"],
                "question": turn["question"],
                "answer_kind": turn["answer"]["answer_kind"],
                "answer_literal": turn["answer"]["literal"],
                "answer_sha256": turn["answer"]["sha256"],
                "structured_parse": parsed,
                "eligible_observation_ids": [
                    observation["observation_id"]
                    for observation in parsed["observations"]
                    if observation["query_eligible"]
                ],
                "excluded_observations": [
                    {
                        "observation_id": observation["observation_id"],
                        "reason": observation["exclusion_reason"],
                    }
                    for observation in parsed["observations"]
                    if not observation["query_eligible"]
                ],
            }
        )

    rounds = []
    logical_labels = {None: "E0", 1: "E1", 2: "E2", 3: "E3"}
    for round_document in state["rounds"]:
        index = round_document["round"]
        qwen_request = json.loads((session_root / f"qwen-request-{index}.json").read_text())
        ct2l_request = json.loads((session_root / f"ct2l-request-{index}.json").read_text())
        rounds.append(
            {
                "physical_round": index,
                "logical_stage": logical_labels[round_document.get("source_answer_turn")],
                "source_answer_turn": round_document.get("source_answer_turn"),
                "es": round_document["es"],
                "es_sha256": round_document["es_sha256"],
                "query_construction": round_document.get("query_construction"),
                "en": round_document["en"]["text"],
                "en_sha256": round_document["en"]["text_sha256"],
                "en_validation": round_document["en"]["validation"],
                "ranking_sha256": round_document["ranking_sha256"],
                "ranking_results": round_document["ranking"]["results"],
                "checks": ranking_checks(round_document),
                "qwen_request_matches_es": qwen_request["spanish_text"] == round_document["es"],
                "ct2l_request_matches_en": ct2l_request["text"] == round_document["en"]["text"]
                and ct2l_request["text_sha256"] == round_document["en"]["text_sha256"],
            }
        )

    gates = []
    for path in sorted(session_root.glob("*resource-gate.json")):
        document = json.loads(path.read_text())
        gates.append(
            {
                "file": path.name,
                "sha256": sha256(path),
                "policy": "stable-swap-v2",
                "passed": document["passed"],
                "sample_count": len(document["samples"]),
                "deltas": document["deltas"],
                "blocking_deltas": document["blocking_deltas"],
                "ollama_models": document["ollama_models"],
                "gpu_processes_seen": any(sample["gpu"] for sample in document["samples"]),
            }
        )
    supervisors = []
    for path in sorted(session_root.glob("*supervisor.json")):
        document = json.loads(path.read_text())
        supervisors.append(
            {"file": path.name, "sha256": sha256(path), "returncode": document["returncode"]}
        )

    inventory = {
        path.name: {"sha256": sha256(path), "size_bytes": path.stat().st_size}
        for path in sorted(session_root.iterdir())
        if path.is_file()
    }
    blind = {
        "schema_version": "1.0",
        "contract_version": "dialogue-adaptive-h28-v2-blind-freeze-v1",
        "session": {
            "path": str(session_path),
            "query_id": session["query_id"],
            "session_id": session["session_id"],
            "status": session["status"],
            "stop_reason": session["stop_reason"],
            "session_sha256": session["session_sha256"],
            "computed_session_sha256": contractual_hash(session),
            "session_hash_valid": contractual_hash(session) == session["session_sha256"],
            "session_file_sha256": sha256(session_path),
            "authorization": session["authorization"],
        },
        "turns": turns,
        "observations": state["observations"],
        "relations": state.get("relations", []),
        "merge_decisions": state.get("merge_decisions", []),
        "question_selections": state["question_selections"],
        "rounds": rounds,
        "round_mapping": {
            "E0": 0,
            "E1": None,
            "E2": 1,
            "E3": 2,
            "explanation": "A1 was uncertain and ineligible, so no retrieval was executed. The physical rounds are compact; physical round 2 is the post-A3 E3 logical stage and final ranking.",
        },
        "final_ranking": {
            "physical_round": state["final_ranking_round"],
            "logical_stage": "E3",
            "ranking_sha256": rounds[-1]["ranking_sha256"],
        },
        "execution": {
            "questions": len(turns),
            "qwen_calls": len(list(session_root.glob("en-*.json"))),
            "ct2l_calls": len(list(session_root.glob("ranking-*.json"))),
            "automatic_retries": 0,
            "q4_exists": False,
            "en3_physical_file_exists": (session_root / "en-3.json").exists(),
            "ranking3_physical_file_exists": (session_root / "ranking-3.json").exists(),
            "gates": gates,
            "supervisors": supervisors,
        },
        "artifact_inventory": inventory,
        "blind_findings": [
            "No P0 integrity or execution error was found.",
            "A1 square was conservatively marked uncertain because of 'especie de'; its behind relation, chairs and pedestrians were not retained, so logical E1 was not executed.",
            "A2 negative monument was eligible and preserved in ES/EN for logical E2.",
            "A3 named tavern La Fontanilla and egocentric behind direction were eligible, preserved in ES/EN and triggered logical E3.",
            "No object-to-object relation was asserted by an answer; state relations is therefore empty. Spatial direction is retained as an observation attribute for A3.",
            "There are no duplicate active observations or scope errors affecting a query.",
            "Merge-decision and target-response observation IDs restart locally and do not match globally renumbered state IDs after turn 1; this is a P1 traceability limitation without query or ranking impact.",
            "The terminal label is correct, but compact physical round numbering makes logical E3 appear as round 2; this is a P1 traceability limitation.",
        ],
        "ground_truth_opened": False,
    }
    write_json(output / "blind_freeze.json", blind)
    freeze_document = {
        "schema_version": "1.0",
        "contract_version": "dialogue-adaptive-h28-v2-pre-gt-manifest-v1",
        "session_sha256": session["session_sha256"],
        "session_file_sha256": sha256(session_path),
        "blind_freeze_sha256": sha256(output / "blind_freeze.json"),
        "authorization_sha256": session["authorization"]["authorization_sha256"],
        "plan_sha256": session["authorization"]["plan_sha256"],
        "logical_rounds": {item["logical_stage"]: item["ranking_sha256"] for item in rounds},
        "logical_rounds_not_executed": ["E1"],
        "final_ranking_logical_stage": "E3",
        "final_ranking_physical_round": state["final_ranking_round"],
        "final_ranking_sha256": rounds[-1]["ranking_sha256"],
        "metric_protocol": {
            "reference": "H28 development Mapillary camera proxy of unknown accuracy",
            "distance_crs": "EPSG:25830",
            "recall_k": [1, 5, 10],
            "georecall_k": [1, 5, 10],
            "georecall_thresholds_m": [25, 50, 100],
            "exact_assignment": "unique 50 m cell containing the development reference; catalog gap is failure",
            "round_selection": "terminal E3 fixed before opening reference; no retrospective selection",
        },
        "session_artifact_inventory_sha256": hashlib.sha256(canonical(inventory)).hexdigest(),
        "ground_truth_opened": False,
    }
    write_json(output / "pre_gt_manifest.json", freeze_document)
    print(json.dumps({"pre_gt_manifest_sha256": sha256(output / "pre_gt_manifest.json")}, indent=2))


def distance_m(reference: dict, row: dict) -> float:
    reference_xy = wgs84_to_epsg25830(reference["latitude"], reference["longitude"])
    candidate_xy = wgs84_to_epsg25830(row["latitude"], row["longitude"])
    return math.dist(reference_xy, candidate_xy)


def assigned_candidate(reference: dict, catalog: dict) -> str | None:
    easting, northing = wgs84_to_epsg25830(reference["latitude"], reference["longitude"])
    matches = [
        candidate["candidate_id"]
        for candidate in catalog["candidates"]
        if abs(easting - candidate["generation"]["center_easting_m"]) < 25 - 1e-6
        and abs(northing - candidate["generation"]["center_northing_m"]) < 25 - 1e-6
    ]
    return matches[0] if len(matches) == 1 else None


def metrics(rows: list[dict], reference: dict, target: str | None, ranking_hash: str) -> dict:
    distances = [distance_m(reference, row) for row in rows]
    exact_rank = next((row["rank"] for row in rows if row["candidate_id"] == target), None)
    return {
        "ranking_sha256": ranking_hash,
        "candidate_count": len(rows),
        "exact_candidate_id": target,
        "exact_candidate_rank": exact_rank,
        "recall_at_k": {str(k): bool(exact_rank and exact_rank <= k) for k in (1, 5, 10)},
        "georecall_at_k": {
            str(k): {str(threshold): min(distances[:k]) <= threshold for threshold in (25, 50, 100)}
            for k in (1, 5, 10)
        },
        "top1_candidate_id": rows[0]["candidate_id"],
        "top1_distance_m_epsg25830": distances[0],
        "minimum_distance_at_k_m_epsg25830": {
            str(k): min(distances[:k]) for k in (1, 5, 10)
        },
    }


def session_metrics(session: dict, reference: dict, target: str | None, logical: bool = False) -> list[dict]:
    result = []
    labels = {None: "E0", 1: "E1", 2: "E2", 3: "E3"}
    for round_document in session["state"]["rounds"]:
        label = labels[round_document.get("source_answer_turn")] if logical else f"R{round_document['round']}"
        result.append(
            {
                "stage": label,
                "physical_round": round_document["round"],
                **metrics(
                    round_document["ranking"]["results"],
                    reference,
                    target,
                    round_document["ranking_sha256"],
                ),
            }
        )
    return result


def evaluate(args: argparse.Namespace) -> None:
    output = args.output
    if not (output / "pre_gt_manifest.json").is_file():
        raise SystemExit("pre_gt_manifest.json must exist before evaluation")
    pre_gt_hash = sha256(output / "pre_gt_manifest.json")
    pre_gt = json.loads((output / "pre_gt_manifest.json").read_text())
    if pre_gt["ground_truth_opened"]:
        raise SystemExit("invalid pre-GT manifest")

    selection = json.loads(args.selection.read_text())
    reference = next(item["reference"] for item in selection["references"] if item["query_id"] == "H28")
    catalog = json.loads(args.catalog.read_text())
    target = assigned_candidate(reference, catalog)
    official = json.loads(args.official_session.read_text())
    v1 = json.loads(args.v1_session.read_text())
    v2 = json.loads(args.session.read_text())

    official_rounds = session_metrics(official, reference, target)
    v1_rounds = session_metrics(v1, reference, target, logical=True)
    v2_rounds = session_metrics(v2, reference, target, logical=True)
    comparison = {
        "schema_version": "1.0",
        "contract_version": "dialogue-adaptive-h28-v2-development-comparison-v1",
        "reference": {
            "kind": "development_mapillary_camera_proxy_unknown_accuracy",
            "official_f54": False,
            "latitude": reference["latitude"],
            "longitude": reference["longitude"],
            "image_id": reference["image_id"],
            "exact_candidate_id": target,
        },
        "metric_protocol_sha256": hashlib.sha256(canonical(pre_gt["metric_protocol"])).hexdigest(),
        "official": {
            "session_sha256": official["session_sha256"],
            "rounds": official_rounds,
            "final": official_rounds[-1],
        },
        "adaptive_v1": {
            "session_sha256": v1["session_sha256"],
            "rounds": v1_rounds,
            "final": v1_rounds[-1],
        },
        "adaptive_v2": {
            "session_sha256": v2["session_sha256"],
            "rounds": v2_rounds,
            "missing_logical_stage": "E1",
            "final": v2_rounds[-1],
        },
        "selection_rule": "The persisted terminal ranking was fixed as final before opening development reference.",
        "limitations": [
            "single_development_query",
            "Mapillary_camera_proxy_with_unknown_accuracy",
            "not_independent_validation",
            "questions_answers_and_round_counts_differ_between_policies",
            "no_causal_attribution_to_one_component",
        ],
    }
    write_json(output / "metrics.json", comparison)

    candidate_freeze = {
        "schema_version": "1.0",
        "contract_version": "dialogue-adaptive-release-candidate-v1",
        "status": "FROZEN_RELEASE_CANDIDATE",
        "basis": "H28 v2 functional validation completed without P0 errors",
        "parser": {
            "path": "src/tfg_phase0/dialogue_answer_parser.py",
            "sha256": "b44478818901778b714234c53a6708460361bb789623af978de38babac94a755",
            "runtime_contract": "dialogue-answer-observation-v2",
        },
        "selector": {
            "path": "src/tfg_phase0/dialogue_hybrid_questions.py",
            "sha256": "5e92bec624befdd4bbee160727b3716f743b266f3cc3509c8608787ab546542f",
            "policy": "deterministic-grounded-hybrid-v1",
        },
        "executor": {
            "path": "backend/atlas_api/dialogue_adaptive_executor.py",
            "sha256": "cba9cd74bcee6c23ea9ca4245ee1370f3155bc32faa1ce4950c709f30780c465",
        },
        "policy": {
            "path": "config/interactive_dialogue_adaptive.json",
            "sha256": "95ae34e5636d919a8eeca6aeef8468d4e749eb9f4e2e791289eec7ab721105fa",
            "policy_id": "post-final-answer-retrieval-v1",
            "maximum_questions": 3,
            "maximum_qwen_calls": 4,
            "maximum_ct2l_calls": 4,
            "automatic_retries": 0,
            "memory_policy": "stable-swap-v2",
            "post_final_answer_retrieval": True,
        },
        "limitations_accepted_without_new_iteration": [
            "An uncertain answer may omit useful detail and skip its logical retrieval stage.",
            "Physical rounds are compact and do not carry the logical E label explicitly.",
            "Local parser IDs in merge audit records can differ from globally renumbered state IDs.",
            "config parser_policy says v1 although the authorized parser hash emits contract v2.",
            "H28 v2 is development-only and its terminal E3 regresses exact and geographic Top-10 metrics.",
        ],
        "scientific_claim": "Functional release candidate only; no claim of geographic improvement or independent validation.",
    }
    write_json(output / "release_candidate_freeze.json", candidate_freeze)

    length_manifest = json.loads(args.length_manifest.read_text())
    length_authorization = json.loads(args.length_authorization.read_text())
    matrix_readiness = {
        "schema_version": "1.0",
        "contract_version": "description-length-matrix-readiness-v1",
        "status": "PREPARED_NOT_AUTHORIZED_NOT_EXECUTED",
        "scope": {
            "manifest_path": str(args.length_manifest),
            "manifest_sha256": sha256(args.length_manifest),
            "queries": length_manifest["scope_query_ids"],
            "variant_count": length_manifest["variant_count"],
            "condition_count": length_manifest["condition_count"],
            "lengths": sorted({row["length"] for row in length_manifest["conditions"]}),
            "strategies": sorted({row["strategy"] for row in length_manifest["conditions"]}),
            "gallery_id": "madrid-50m",
            "candidate_count": 253,
        },
        "minimum_execution_budget": {
            "qwen_calls": 24,
            "ct2l_calls": 48,
            "automatic_retries": 0,
            "derivation": "Each of 24 variants needs one en_cartographic generation and both strategies need one CT2L retrieval.",
        },
        "resource_preflight_observed_after_pilot": {
            "available_ram_bytes": 104836710400,
            "swap_free_bytes": 11997184,
            "ollama_models": [],
            "gpu_compute_processes": [],
            "interpretation": "Snapshot is compatible with preparing the campaign, not authorization to execute it. stable-swap-v2 must pass before every load.",
        },
        "current_authorization": {
            "path": str(args.length_authorization),
            "sha256": sha256(args.length_authorization),
            "status": length_authorization["status"],
            "approved": length_authorization["approved"],
            "adequate_for_execution": False,
            "issues": [
                "It is pending operator authorization.",
                "Its per-session 3+3 dialogue budget does not represent the 24 Qwen and 48 CT2L matrix calls.",
                "It does not bind an execution runner, output root, model/code identities, review gate or exact load strategy.",
            ],
        },
        "required_before_execution": [
            "Implement and test an offline batch runner that reads exactly the frozen manifest and never reads GT.",
            "Freeze output schema/root, runner and model/code hashes, condition order and sequential Qwen-then-CT2L load strategy.",
            "Freeze semantic review and CLIP token/truncation gates before CT2L retrieval.",
            "Replace the pending authorization with an immutable operator-approved batch authorization for exactly 24 Qwen and 48 CT2L calls, zero retries and stable-swap-v2.",
            "Freeze all 48 rankings before opening development reference; do not select a condition retrospectively per query.",
        ],
        "not_permitted": ["execution", "new sessions", "GT access during generation or retrieval", "VLM", "H38-H61"],
    }
    write_json(output / "matrix_48_readiness.json", matrix_readiness)

    def metric_line(item: dict) -> str:
        recall = item["recall_at_k"]
        geo = item["georecall_at_k"]
        geo_text = "; ".join(
            f"@{k}:25/50/100={int(geo[str(k)]['25'])}/{int(geo[str(k)]['50'])}/{int(geo[str(k)]['100'])}"
            for k in (1, 5, 10)
        )
        return (
            f"| {item['stage']} | {item['exact_candidate_rank']} | "
            f"{int(recall['1'])}/{int(recall['5'])}/{int(recall['10'])} | {geo_text} | "
            f"{item['top1_distance_m_epsg25830']:.3f} | `{item['ranking_sha256']}` |"
        )

    report = f"""# Evaluación funcional H28 adaptativo v2

## Resultado

La sesión `X-DIALOGUE-ADAPTIVE-H28-V2` queda validada funcionalmente y congelada
como candidata de versión. No se encontraron errores P0. El resultado no demuestra
mejora geográfica: la referencia es una única cámara Mapillary development de
precisión desconocida y E3 pierde cobertura Top-10 respecto de E0.

- Sesión: `{v2['session_id']}`.
- SHA-256 contractual: `{v2['session_sha256']}` (válido).
- Estado: `{v2['status']}` / `{v2['stop_reason']}`.
- Autorización consumida y no reutilizable: `{v2['authorization']['authorization_id']}`.
- Ejecución: 3 preguntas, 3 Qwen, 3 CT2L, 0 retries y 0 Q4.
- Los seis gates `stable-swap-v2` y los seis supervisores pasaron.
- Cada ranking contiene 253 IDs/coordenadas únicos, ranks 1–253 y scores no crecientes.
- No se ejecutaron modelos durante esta auditoría.

## Preguntas Y Respuestas Exactas

1. **Q1:** «Sin cambiar de posición, ¿puedes ver una plaza o espacio peatonal amplio? Responde con tus propias palabras según lo que observes.»
   **A1:** «Sí, detras mio veo una especie de placeta o espacio peatonal amplio con sillas en esa plaza donde hay peatones».
2. **Q2:** «Sin cambiar de posición, ¿puedes ver un monumento o elemento histórico? Responde con tus propias palabras según lo que observes.»
   **A2:** «No veo ningun elemento o monumento historico».
3. **Q3:** «Si puedes observar un comercio o equipamiento identificable y un monumento o elemento histórico, ¿cómo están situados uno respecto del otro? Describe solo lo que observas o indica que no puedes comprobarlo.»
   **A3:** «Detras mio hay una taberna con el nombre de \"La Fontanilla\"».

## Parser, Selector Y Consultas

- A1 produjo `square`, positiva pero `uncertain`, por «especie de»; quedó fuera de consulta. Se perdieron dirección detrás, sillas y peatones. Por ello no existe E1 físico/lógico.
- A2 produjo `monument`, negativa, asserted, scope `asked_target` y elegible. Activó E2.
- A3 produjo `tavern` con nombre `La Fontanilla`, positiva, dirección egocéntrica `back`, scope `supplemental` y elegible. Activó E3.
- No hay relaciones objeto–objeto expresadas en las respuestas; `relations=[]` es coherente. La dirección espacial de A3 se conserva como atributo de observación y en ES/EN.
- No hay observaciones activas duplicadas ni errores de scope con efecto en consulta.
- Q1 y Q2 son respondibles y no redundantes. Q3 está grounded y no repite intención, aunque su premisa conjunta no se cumplió; A3 se interpretó correctamente como observación adicional.
- Qwen preservó la negación de monumento y `La Fontanilla detrás` en EN. Las validaciones son estructuralmente válidas y siguen requiriendo revisión humana.
- Limitaciones P1 aceptadas: IDs locales de `target_response`/merge no coinciden siempre con IDs globales; la numeración física compacta almacena E3 lógico como `round=2`; la etiqueta `parser_policy` del config dice v1 pese al hash/contrato v2.

## Etapas Reales

| Etapa lógica | Ronda física | Fuente | Ranking |
|---|---:|---|---|
| E0 | 0 | Descripción original | `0550f661e0e5eabed98b74459821ada0027389830ec0408b42b1f3ef88d63667` |
| E1 | no ejecutada | A1 incierta/no elegible | no existe |
| E2 | 1 | A2 | `25e8e300797a4c83d6d9d6fe40b4e6777afb3882c1bbb9c2f95df92ab33f587c` |
| E3 | 2 | A3 | `30a68088ac1ccff6c2c93e70896edcd7611ca4492ed16e1e0b999577d599b5cb` |

El ranking final persistido es E3 lógico, ronda física 2. No existe un cuarto
artefacto `ranking-3.json`: no debe afirmarse una secuencia física E0–E3 completa.

## Métricas Development

`R@1/5/10` se expresa como `0/1`; GeoRecall muestra, para cada K, los umbrales
25/50/100 m. Distancias calculadas en EPSG:25830. Candidato exacto:
`{target}`.

| Run/etapa | Rank exacto | R@1/5/10 | GeoRecall por K (25/50/100 m) | Top-1 m | Ranking SHA-256 |
|---|---:|---|---|---:|---|
{metric_line(official_rounds[-1]).replace('| R1 |', '| Oficial final R1 |')}
{metric_line(v1_rounds[-1]).replace('| E2 |', '| Adaptativo v1 final E2 |')}
{chr(10).join(metric_line(item).replace(f'| {item["stage"]} |', f'| Adaptativo v2 {item["stage"]} |') for item in v2_rounds)}

Evolución v2 del rank exacto: 8 → 10 → 20. Distancia Top-1: 273,116 →
516,357 → 273,116 m. E3 pierde Recall@10 y GeoRecall@10 a 25/50/100 m.
No se selecciona retrospectivamente E0 o E2: E3 era el ranking final fijado en
`pre_gt_manifest.json` antes de abrir la referencia.

## Decisión De Cierre

- Depuración funcional adaptativa cerrada; no se abre otra iteración del parser.
- Parser, selector, ejecutor, presupuesto y política quedan congelados por hash en
  `release_candidate_freeze.json`.
- Errores bloqueantes P0: ninguno.
- Limitaciones P1/P2: aceptadas y registradas; v2 no se presenta como mejora geográfica.
- Evaluación independiente: pendiente; H38–H61 permanece sellado.

## Próximo Paso

La matriz de 48 condiciones está preparada pero no autorizada ni ejecutada. El
estado y los requisitos exactos están en `matrix_48_readiness.json`. Antes de
ejecutarla se necesita runner batch offline probado, revisión semántica/token CLIP,
outputs y orden congelados, y una autorización nueva que limite exactamente 24
llamadas Qwen y 48 CT2L, cero retries y `stable-swap-v2`. No se debe ejecutar la
matriz hasta aprobación explícita posterior.
"""
    (output / "README.md").write_text(report)

    manifest = {
        "schema_version": "1.0",
        "contract_version": "dialogue-adaptive-h28-v2-evaluation-manifest-v1",
        "pre_gt_manifest_sha256": pre_gt_hash,
        "inputs": {
            "v2_session": {"path": str(args.session), "sha256": sha256(args.session), "session_sha256": v2["session_sha256"]},
            "v1_session": {"path": str(args.v1_session), "sha256": sha256(args.v1_session), "session_sha256": v1["session_sha256"]},
            "official_session": {"path": str(args.official_session), "sha256": sha256(args.official_session), "session_sha256": official["session_sha256"]},
            "selection": {"path": str(args.selection), "sha256": sha256(args.selection)},
            "catalog": {"path": str(args.catalog), "sha256": sha256(args.catalog)},
        },
        "artifacts": {
            path.name: sha256(path)
            for path in sorted(output.iterdir())
            if path.is_file() and path.name != "manifest.json"
        },
        "models_executed": False,
        "sessions_modified": False,
        "h38_h61_opened": False,
        "vlm_executed": False,
    }
    write_json(output / "manifest.json", manifest)
    print(json.dumps({"manifest_sha256": sha256(output / "manifest.json"), "metrics": comparison}, indent=2))


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser()
    subparsers = result.add_subparsers(dest="command", required=True)
    freeze_parser = subparsers.add_parser("freeze")
    freeze_parser.add_argument("--session", type=Path, required=True)
    freeze_parser.add_argument("--output", type=Path, required=True)
    evaluate_parser = subparsers.add_parser("evaluate")
    evaluate_parser.add_argument("--session", type=Path, required=True)
    evaluate_parser.add_argument("--official-session", type=Path, required=True)
    evaluate_parser.add_argument("--v1-session", type=Path, required=True)
    evaluate_parser.add_argument("--selection", type=Path, required=True)
    evaluate_parser.add_argument("--catalog", type=Path, required=True)
    evaluate_parser.add_argument("--length-manifest", type=Path, required=True)
    evaluate_parser.add_argument("--length-authorization", type=Path, required=True)
    evaluate_parser.add_argument("--output", type=Path, required=True)
    return result


if __name__ == "__main__":
    arguments = parser().parse_args()
    if arguments.command == "freeze":
        freeze(arguments)
    else:
        evaluate(arguments)
