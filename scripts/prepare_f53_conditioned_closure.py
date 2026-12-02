#!/usr/bin/env python3
"""Sella o verifica el alcance de cierre determinista de E3, sin ejecutarlo."""

import argparse
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import sys
from uuid import NAMESPACE_URL, uuid5

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.audit_f53_architecture_offline import ARCHIVE, CONTROLS, RUNTIME, checksum, read

CASE = RUNTIME / "f53-e3-conditioned-closure-offline-20261201"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sealed_scope():
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "" or os.environ.get("HF_HUB_OFFLINE") != "1":
        raise ValueError("Se requiere preparación local con CUDA oculta")
    controls = read(CONTROLS / "controls.json")
    sys.path.append(controls["native_root"])
    from src import tfg_phase0

    tfg_phase0.__path__.extend(str(Path(controls[key]) / "src/tfg_phase0") for key in ("native_root", "pgx_root"))
    from backend.atlas_api.dialogue_refinement import refinement, visual_claims
    from backend.atlas_api.dialogue_refinement_conditioned import admit_conditioned_extraction, prepare_conditioned_extraction
    from backend.atlas_api.dialogue_workers import operation_for
    from scripts.prepare_dq_pilot52_visual import digest
    from src.tfg_phase0 import f53_hybrid as hybrid

    archive = read(ARCHIVE / "scope.json")
    previous = read(ARCHIVE / "final-functional-report.json")
    session = archive["operation"]["session_id"]
    snapshot = ARCHIVE / "expanded/sessions" / f"{session}.json"
    snapshot_hash = checksum(snapshot)
    require(snapshot_hash == previous["artifact_hashes"][snapshot.name], "Snapshot terminal histórico divergente")
    state = read(snapshot)
    handoff = state["refinement_handoff"]
    source = refinement(handoff)
    require(state["status"] == "stopped" and state["round"] == 3 and not state.get("final_ranking")
            and state["stop_code"] == previous["session_stop_code"] and not state.get("pending")
            and handoff["provenance"]["ground_truth_used"] is False
            and state["interactive_modules"] == {"dialogue": True, "osm": True, "vlm": True},
            "Estado fuente fuera del alcance de cierre")
    rankings = state["rankings"]
    expected = archive["preservation"]
    require(len(rankings) == len(state["queries"]) == 4 and len(state["turns"]) == 3
            and all(len(row["ranking"]["results"]) == 1671 and len(row["reserve"]) == 50
                    and row["reserve"] == row["ranking"]["results"][:50] for row in rankings)
            and [digest(row["ranking"]) for row in rankings] == expected["rankings_sha256"]
            and digest(rankings[-1]["reserve"]) == expected["reserve_e3_sha256"]
            and tuple(row["candidate_id"] for row in rankings[-1]["reserve"]) == source.reserve_top_n
            and digest(handoff) == expected["handoff_sha256"] and digest(state["turns"]) == expected["turns_sha256"],
            "Testimonio, preguntas, rankings o reserva divergentes")
    panel = state["panels"][-1]
    media = Path(panel["media_directory"])
    require(digest(panel) == expected["panel_sha256"] and len(panel["images"]) == 9
            and all(checksum(media / image["logical_path"]) == image["sha256"] for image in panel["images"]),
            "Panel histórico divergente")
    release = ROOT / ".runtime/stagelease" / f"{previous['operation_sha256']}.release.json"
    require(checksum(release) == previous["resources"]["lease_receipt_bytes_sha256"]
            and read(ARCHIVE / "consumed.json") == read(ARCHIVE / "user-authorization.json"),
            "Recibo de liberación o autorización consumida divergente")
    audit_path = CASE / "audit.json"
    audit = read(audit_path)
    recorded = audit["cases"]["e3"]
    prepared = prepare_conditioned_extraction(source, session)
    result = admit_conditioned_extraction(source, session)
    require(prepared["version"] == audit["version"] == hybrid.VERSION and recorded["coverage_accredited"]
            and result["status"] == "admitted" and result["coverage_accredited"] and result["route"] == "deterministic"
            and prepared["selection"] is None and not result["coverage"]["pending"]
            and recorded["coverage"] == result["coverage"] and recorded["wire"] == prepared["plan"]["wire"]
            and recorded["validation"] == result["audit"]["qwen"]["validation"]
            and not any(item.status == "eligible" for item in result["decisions"])
            and visual_claims(source) == [], "La admisión reconstruida diverge o requiere otra operación")

    operation = operation_for(session, "osm", 3, state["source"], {"handoff": handoff})
    operation["operation_id"] = str(uuid5(NAMESPACE_URL, f"{snapshot_hash}/{hybrid.VERSION}/deterministic-closure"))
    require(operation["input_sha256"] == archive["operation"]["input_sha256"], "Entrada histórica F5.3 divergente")
    files = ("backend.atlas_api.dialogue_refinement", "backend.atlas_api.dialogue_refinement_conditioned",
             "backend.atlas_api.dialogue_catalogs", "backend.atlas_api.dialogue_sessions",
             "src.tfg_phase0.f53_hybrid", "src.tfg_phase0.f53_literal_plan", "src.tfg_phase0.f53_budgeted_contract",
             "src.tfg_phase0.f53_self_contained", "src.tfg_phase0.f53_closure_evidence",
             "src.tfg_phase0.f5_geographic_extraction", "src.tfg_phase0.hybrid_osm_extraction",
             "src.tfg_phase0.osm_f53_adapter", "src.tfg_phase0.osm_geometry_verifier",
             "src.tfg_phase0.osm_candidate_scoring", "src.tfg_phase0.dialogue_visual_refinement",
             "src.tfg_phase0.refinement_pipeline", "src.tfg_phase0.spatial_top10")
    return {
        "contract": "atlas-e3-conditioned-closure-offline/v1", "status": "PENDING_OPERATOR_AUTHORIZATION",
        "operation": operation, "refinement": {"version": hybrid.VERSION, "route": "deterministic"},
        "source_snapshot": str(snapshot), "source_snapshot_sha256": snapshot_hash,
        "audit_sha256": checksum(audit_path), "handoff_sha256": expected["handoff_sha256"],
        "rankings_sha256": expected["rankings_sha256"], "reserve_sha256": expected["reserve_e3_sha256"],
        "reserved_candidates": 50, "turns_sha256": expected["turns_sha256"],
        "panel_images": expected["panel_images"], "previous_release_sha256": checksum(release),
        "catalog_sha256": archive["catalog_sha256"], "wire_sha256": sha256(hybrid.compact(recorded["wire"]).encode()).hexdigest(),
        "validation_sha256": digest(recorded["validation"]), "coverage_sha256": digest(recorded["coverage"]),
        "source_observations_sha256": recorded["observations_sha256"],
        "pipeline_sha256": {name: checksum(Path(import_module(name).__file__)) for name in files},
        "sealer_sha256": checksum(Path(__file__)),
        "limits": {"operations": 1, "retries": 0, "qwen_inferences": 0, "vlm_inferences": 0, "downloads": 0,
                   "ground_truth_used": False, "ordinary_service_port_8080_changes": False},
        "expected": {"osm_eligible": 0, "osm_fallback": "no_eligible_osm_claim", "visual_claims": 0,
                     "visual_fallback": "no_admitted_visual_claim", "preserve_top50_order": True},
        "authorized_action_to_request": [
            "Revalidar el sello y la custodia en un expediente privado separado",
            "Admitir F5.3 determinista en CPU y ejecutar OSM y la política visual vigente sobre la reserva sellada",
            "Registrar puntuaciones, Top-10 final y agrupamiento espacial",
            "Verificar API, SSE, Chromium, MapLibre, cierre del servicio privado y liberación de recursos",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "verify"))
    args = parser.parse_args()
    scope = sealed_scope()
    data = (json.dumps(scope, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()
    path = CASE / "scope.json"
    if args.action == "prepare":
        with path.open("xb") as stream:
            stream.write(data)
    else:
        require(path.read_bytes() == data, "Alcance de cierre divergente")
    print(sha256(data).hexdigest())


if __name__ == "__main__":
    main()
