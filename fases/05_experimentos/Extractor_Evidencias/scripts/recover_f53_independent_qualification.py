#!/usr/bin/env python3
"""Completa admisión y OSM desde un terminal F5.3 sellado, sin supervisor de lanzamiento."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from threading import Event
from time import monotonic

from scripts.prepare_f53_independent_qualification import BASE, ROOT, metrics as measure


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qualification", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--dependencies", type=Path, required=True,
                        help="site-packages independiente, después del entorno geoespacial")
    args = parser.parse_args()
    runtime = BASE / "native-ct2l-text-dq-phase-trace"
    source_root = ROOT.with_name(f"{ROOT.name}-maplibre-pgx")
    sys.path[:0] = [str(ROOT), str(runtime)]
    sys.path.append(str(args.dependencies.resolve(strict=True)))
    from src import tfg_phase0

    tfg_phase0.__path__.extend(map(str, (runtime / "src/tfg_phase0", source_root / "src/tfg_phase0")))
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from backend.atlas_api.dialogue_refinement_native import NativeRefinement
    from backend.atlas_api.dialogue_sessions import atomic
    from research.dq_pilot_stage_lease_v1 import StageLease
    from research.dq_supervised_qwen_cpu import validate_terminal
    from scripts.f53_independent_runtime import sha256
    from scripts.prepare_dq_pilot52_visual import digest, read, require
    from scripts.qwen_gb10_supervised_text import F53_PROFILE, validate_f53_result
    from src.tfg_phase0.expansion_profile import ExpansionProfile
    from src.tfg_phase0.f3_geometry import geometry_software_versions, validate_geometry_runtime

    validate_geometry_runtime()
    root = args.qualification.resolve(strict=True)
    scope = read(root / "authorization.request.json")
    request_path = root / "execution-request.json"
    authorization = read(request_path)
    require(authorization["approved_scope_sha256"] == digest(scope), "Alcance autorizado divergente")
    operation = scope["operation"]
    key = scope["operation_sha256"]
    directory = root / "operations" / operation["operation_id"]
    sealed = read(directory / "pending.json")
    expected, plan = sealed["expected"], sealed["plan"]
    require(key == digest(expected) and digest(plan) == scope["plan_sha256"]
            and plan["maximum_launches"] == 1 and plan["retries"] == 0,
            "El worker no corresponde al plan autorizado")
    decision_path = directory / "state" / key / "decision.json"
    decision = read(decision_path)
    terminal = read(directory / "inbox/terminals" / f"{operation['operation_id']}.json")
    validate_terminal(expected, terminal)
    release = read(StageLease.for_host().root / f"{key}.release.json")
    postflight = decision["postflight"]
    worker = read(directory / "execution/worker-cuda.json")
    identity = read(directory / "state" / key / "identity.json")
    require(terminal == decision["terminal"] and terminal["status"] == "SUCCEEDED"
            and key == worker["operation_sha256"] == release["lease"]["operation_sha256"]
            and identity == worker["identity"] and worker["generations"] == 1
            and terminal["evidence"]["worker_release_sha256"] == digest(worker)
            and release["terminal_sha256"] == digest(terminal)
            and digest(postflight) == release["postflight_sha256"]
            and release["cgroup_state"] == postflight["dq_post_exit"]["cgroup_state"] == "removed"
            and postflight["resource_release_verified"] is True and postflight["policy_compliant"] is True
            and postflight["cuda_pids"] == [] and postflight["worker_close_verified"] is True,
            "No se acreditó un terminal único y liberado")
    expanded = validate_f53_result(expected, worker, terminal["result"])

    class ArchivedExtraction:
        osm_runtime = type("Decoder", (), {"CONSTRAINED_DECODING": expected["input"]["constrained_decoding"]})
        decoder_root, f53_profile = None, F53_PROFILE

        def extract(self, current, handoff, extraction, directory, cancelled):
            inputs = NativeRefinement.extraction_inputs(self, handoff, extraction)
            require(current == operation and inputs == expected["input"] and not cancelled.is_set(),
                    "La verificación OSM no corresponde a la extracción sellada")
            return terminal["result"]["raw_output"], {
                "worker": worker, "postflight": postflight, "release_sha256": digest(release),
                "source_operation_sha256": key, "inferences_in_this_replay": 0,
            }

    prior = BASE / "f53-ordinario-offline-20261130"
    reference_path = prior / "qualification/ordinary-terminal.json"
    require(sha256(reference_path) == scope["ordinary_reference_sha256"]
            and sha256(prior / "replay.json") == scope["cpu_replay_sha256"],
            "Referencias de comparación divergentes")
    reference = read(reference_path)
    replay = read(prior / "replay.json")
    archive = read(BASE / "fase-04-f53-cache-estatica-20261130/expected.json")
    handoff = read(Path(archive["qwen_f53"]) / "handoff.json")
    require(digest(handoff) == scope["handoff_sha256"], "Handoff archivado divergente")
    profile = ExpansionProfile(ROOT, args.profile, scope["profile_sha256"])
    adapter = ExpansionRefinement(profile, None, ArchivedExtraction(), None, allow_network=False)
    started = monotonic()
    stage, telemetry = adapter.osm(operation, {"handoff": handoff}, directory, Event())
    replay_seconds = monotonic() - started
    observed = json.loads(json.dumps(asdict(stage)))
    previous = reference["result"]
    result = {
        "raw_json": observed["evidence"]["qwen_raw_output"] == previous["evidence"]["qwen_raw_output"],
        "expanded_json": digest(expanded) == replay["expanded_sha256"],
        "five_admission_decisions": observed["evidence"]["decisions"] == previous["evidence"]["decisions"]
                                    and len(observed["evidence"]["decisions"]) == 5,
        "50_osm_scores": observed["scores"] == previous["scores"] and len(observed["scores"]) == 50,
        "top50": observed["candidate_order"] == previous["candidate_order"],
        "top10": observed["candidate_order"][:10] == previous["candidate_order"][:10],
        "full_osm_result": digest(observed) == replay["result_sha256"],
    }
    prior_directory = prior / "qualification/operations" / reference["operation_id"]
    elapsed_estimate = (decision_path.stat().st_mtime_ns - request_path.stat().st_mtime_ns) / 1e9
    report = {
        "scope_sha256": digest(scope), "plan_sha256": digest(plan), "worker_terminal_sha256": digest(terminal),
        "inference_qualified_in_archived_scope": all(result.values()), "comparison": result,
        "timing_and_memory": {
            "independent": measure(directory, {**telemetry, "stage_wall_seconds": None}, read, sha256),
            "ordinary": measure(prior_directory, reference["telemetry"], read, sha256),
            "request_to_worker_terminal_estimated_wall_seconds": elapsed_estimate,
            "osm_replay_wall_seconds": replay_seconds,
            "osm_geometry_and_scoring_seconds": telemetry["geometry_and_scoring_seconds"],
        },
        "worker_launches": 1, "worker_retries": plan["retries"], "new_inferences_in_replay": 0,
        "runtime_origins": worker["independent_runtime"], "geometry_versions": dict(geometry_software_versions()),
        "release_sha256": digest(release), "combined_f53_osm_wall_seconds": None,
        "combined_qualification_mode": "supervised_f53_followed_by_offline_osm_replay",
    }
    atomic(root / "osm-recovered.json", observed)
    atomic(root / "qualification-recovered.json", report)
    print(json.dumps({key: report[key] for key in ("inference_qualified_in_archived_scope", "comparison",
                                                  "geometry_versions", "release_sha256")}, indent=2))
    return 0 if all(result.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
