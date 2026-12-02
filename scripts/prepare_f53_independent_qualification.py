#!/usr/bin/env python3
"""Sella una única calificación F5.3 y la ejecuta sólo con su alcance autorizado."""

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
from threading import Event
from uuid import uuid4


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".runtime/mvp-general-development"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--native", type=Path, default=BASE / "native-ct2l-text-dq-phase-trace")
    parser.add_argument("--source", type=Path, default=ROOT.with_name(f"{ROOT.name}-maplibre-pgx"))
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--support-site", type=Path, help="Dependencias de apoyo, después de los paquetes geoespaciales del supervisor")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify", action="store_true", help="Reconstruye el plan sin acceso al supervisor")
    mode.add_argument("--authorize-scope", help="SHA-256 canónico del alcance autorizado por el titular")
    args = parser.parse_args()
    native, source = (path.resolve(strict=True) for path in (args.native, args.source))
    out = args.out.resolve()
    sys.path[:0] = [str(ROOT), str(native)]
    if args.support_site:
        sys.path.append(str(args.support_site.resolve(strict=True)))
    from src import tfg_phase0

    tfg_phase0.__path__.extend(map(str, (native / "src/tfg_phase0", source / "src/tfg_phase0")))
    from backend.atlas_api.dialogue_native import NativeWorkers, StageLease, digest, read, require
    from backend.atlas_api.dialogue_refinement import ExpansionRefinement, refinement
    from backend.atlas_api.dialogue_refinement_native import NativeRefinement
    from backend.atlas_api.dialogue_sessions import atomic
    from scripts.f53_independent_runtime import sha256
    from scripts.qwen_gb10_supervised_text import F53_PROFILE, Port
    from src.tfg_phase0.compact_osm_extraction import COMPACT_PROMPT_VERSION
    from src.tfg_phase0.dialogue_osm_extraction import prepare_extraction
    from src.tfg_phase0.expansion_profile import ExpansionProfile
    from src.tfg_phase0.f3_geometry import geometry_software_versions, validate_geometry_runtime

    validate_geometry_runtime()

    archived = read(BASE / "fase-04-f53-cache-estatica-20261130/expected.json")
    archived_packet = Path(archived["qwen_f53"])
    checkpoint = Path(archived["checkpoint"])
    handoff = read(archived_packet / "handoff.json")
    archived_expected = read(archived_packet / "pending.json")["expected"]
    prior = BASE / "f53-ordinario-offline-20261130"
    reference_path = prior / "qualification/ordinary-terminal.json"
    reference = read(reference_path)
    replay = read(prior / "replay.json")
    profile = ExpansionProfile(ROOT, args.profile, read(prior / "qualification/scope.json")["profile_sha256"])
    independent = BASE / "python-dq56-f53-independiente-20261130"
    decoder_seal = independent / "decoder-seal.json"
    runtime = {"python": str(independent / "venv/bin/python"), "decoder_seal": str(decoder_seal),
               "decoder_seal_sha256": "fdb483c2d6a0fb58c78ef74428ca27160b9c9b57cf157fac82a1d0f289a6288c",
               "artifact_lock": str(ROOT / "config/python-dq56-aarch64-candidate.lock.txt")}

    class QualificationWorkers(NativeWorkers):
        def __init__(self):
            self.root = out / "operations"
            self.lease = StageLease.for_host() if args.authorize_scope else None

    class QualificationRefinement(NativeRefinement):
        def supervised(self, operation, expected, plan, *params, **kwargs):
            require(args.authorize_scope is not None and digest(plan) == scope["plan_sha256"]
                    and digest(expected) == scope["operation_sha256"], "Plan ordinario distinto del autorizado")
            return super().supervised(operation, expected, plan, *params, **kwargs)

    workers = QualificationWorkers()
    inference = QualificationRefinement(workers, source, native, f53_profile=F53_PROFILE,
                                       f53_independent_runtime=runtime, strict_worker_status=True)
    if args.verify or args.authorize_scope:
        saved = read(out / "authorization.request.json")
        operation = saved["operation"]
    else:
        operation = {"session_id": str(uuid4()), "operation_id": str(uuid4()), "stage": "osm",
                     "source": "real", "round": int(archived_expected["stage"][1:]),
                     "input_sha256": digest({"handoff": handoff})}
    directory = workers.root / operation["operation_id"]
    extraction = prepare_extraction(refinement(handoff), operation["session_id"], compact=True,
                                    compact_version=COMPACT_PROMPT_VERSION)
    inputs = inference.extraction_inputs(handoff, extraction)
    require(reference["status"] == "SUCCEEDED" and reference["released"]
            and digest(reference["result"]) == replay["result_sha256"]
            and archived["f53_static_cache"] == replay["cache"]
            and inputs["prompt_sha256"] == archived_expected["input"]["prompt_sha256"],
            "Referencia ordinaria o expediente archivado divergente")
    expected, plan = inference.prepare_cuda(operation, inputs, checkpoint,
                                            token_budget=(replay["cache"], replay["input_ids_sha256"]))
    port = Port(directory, expected, plan, lease=None, fetch_expected=lambda: expected, cancelled=Event())
    port.verify_packet()
    scope = {
        "status": "PENDING_OPERATOR_AUTHORIZATION", "operation": operation,
        "profile": plan["profile"], "profile_sha256": profile.seal, "plan_sha256": digest(plan),
        "operation_sha256": digest(expected), "archive_sha256": digest(archived_expected),
        "handoff_sha256": digest(handoff), "cpu_replay_sha256": sha256(prior / "replay.json"),
        "ordinary_reference_sha256": sha256(reference_path), "decoder_seal_sha256": runtime["decoder_seal_sha256"],
        "orchestration_sha256": {name: sha256(ROOT / name) for name in (
            "scripts/prepare_f53_independent_qualification.py",
            "backend/atlas_api/dialogue_refinement.py",
            "backend/atlas_api/dialogue_refinement_native.py",
            "backend/atlas_api/dialogue_native.py",
        )},
        "support_site": str(args.support_site.resolve()) if args.support_site else None,
        "supervisor_python": sys.executable,
        "supervisor_geometry_versions": dict(geometry_software_versions()),
        "maximum_launches": plan["maximum_launches"], "retries": plan["retries"],
        "comparison": ["raw_json", "expanded_json", "admission_decisions", "osm_scores", "top50", "top10",
                       "load", "prefill_ttft", "generation", "wall", "memory", "psi", "reclaim", "release",
                       "module_origins", "mapped_libraries"],
    }
    if not (args.verify or args.authorize_scope):
        out.mkdir(mode=0o700)
        directory.mkdir(mode=0o700, parents=True)
        workers.seal(directory, expected, plan)
        atomic(out / "runtime.json", runtime)
        atomic(out / "authorization.request.json", scope)
        print(json.dumps({**scope, "scope_sha256": digest(scope)}, indent=2))
        return 0
    require(saved == scope and read(directory / "pending.json") == {"expected": expected, "plan": plan},
            "El alcance o el plan preparados han cambiado")
    if args.verify:
        print(digest(scope))
        return 0
    require(args.authorize_scope == digest(scope), "La autorización no corresponde al alcance preparado")
    with (out / "execution-request.json").open("x") as request:
        json.dump({"approved_scope_sha256": args.authorize_scope}, request)
        request.flush()
        os.fsync(request.fileno())
    os.environ["ATLAS_QWEN_MODEL_PATH"] = str(checkpoint)
    adapter = ExpansionRefinement(profile, workers.root, inference, None, allow_network=False)
    terminal = adapter.run(operation, {"handoff": handoff}, Event())
    actual = asdict(terminal)
    atomic(out / "ordinary-terminal.json", actual)
    if terminal.status != "SUCCEEDED" or not terminal.released:
        return 2

    from scripts.qwen_gb10_ats_text import validate_f53_json

    prior_directory = prior / "qualification/operations" / reference["operation_id"]
    result, baseline = read(out / "ordinary-terminal.json")["result"], reference["result"]
    observed, original = terminal.telemetry, reference["telemetry"]
    raw = result["evidence"]["qwen_raw_output"]
    expanded = validate_f53_json(raw, inputs["native_schema"])
    comparisons = {
        "raw_json": raw == baseline["evidence"]["qwen_raw_output"],
        "expanded_json": digest(expanded) == replay["expanded_sha256"],
        "admission_decisions": result["evidence"]["decisions"] == baseline["evidence"]["decisions"]
                               and len(result["evidence"]["decisions"]) == 5,
        "osm_scores": result["scores"] == baseline["scores"] and len(result["scores"]) == 50,
        "top50": result["candidate_order"] == baseline["candidate_order"] and len(result["candidate_order"]) == 50,
        "top10": result["candidate_order"][:10] == baseline["candidate_order"][:10],
        "full_osm_result": digest(result) == replay["result_sha256"],
    }
    proof = observed["worker"]["independent_runtime"]
    postflight = observed["postflight"]
    identity = read(directory / "state" / scope["operation_sha256"] / "identity.json")
    comparisons["release_and_launch"] = (
        postflight["policy_compliant"] and postflight["resource_release_verified"]
        and not postflight["cuda_pids"] and postflight["dq_post_exit"]["cgroup_state"] == "removed"
        and identity == observed["worker"]["identity"] and observed["worker"]["generations"] == 1
        and read(workers.lease.root / f"{scope['operation_sha256']}.release.json")["cgroup_state"] == "removed"
    )
    report = {
        "scope_sha256": args.authorize_scope, "qualified_for_archived_operation": all(comparisons.values()),
        "comparison": comparisons, "runtime_origins": proof, "retries": plan["retries"],
        "timing_and_memory": {"independent": metrics(directory, observed, read, sha256),
                              "ordinary": metrics(prior_directory, original, read, sha256)},
        "release_sha256": observed["release_sha256"],
    }
    atomic(out / "qualification.json", report)
    print(json.dumps(report, indent=2))
    return 0 if all(comparisons.values()) else 3


def metrics(directory, telemetry, read, sha256):
    worker = telemetry["worker"]
    phases = {row["phase"]: row for path in (directory / "execution/phases").glob("*.json")
              for row in (read(path),)}
    monitor = directory / "dq56-control/monitor.jsonl"
    samples = [json.loads(line) for line in monitor.read_text().splitlines()]
    cgroup = [row for row in samples if row.get("cgroup_memory")]
    host_pressure = [row["host_memory_pressure"] for row in samples if row.get("host_memory_pressure")]
    local_pressure = [row["cgroup_memory"]["pressure"] for row in cgroup if row["cgroup_memory"].get("pressure")]

    def range_deltas(rows):
        return {key: rows[-1][key]["total_us"] - rows[0][key]["total_us"] for key in ("some", "full")} if rows else None

    def maximum(rows, key):
        return max((row[key] for row in rows if isinstance(row.get(key), (int, float))), default=None)

    reclaim = [row["cgroup_memory"]["stat"] for row in cgroup if row["cgroup_memory"].get("stat")]
    return {
        "load_seconds": worker["load_seconds"],
        "prefill_to_first_token_seconds": (
            phases["first_token"]["monotonic_ns"] - phases["prefill_start"]["monotonic_ns"]) / 1e9,
        "ttft_seconds": worker["ttft_seconds"], "generation_seconds": worker["generation_seconds"],
        "stage_wall_seconds": telemetry["stage_wall_seconds"],
        "cuda_peak_allocated": worker["cuda_peak_allocated"],
        "cgroup_sample_peak_bytes": maximum(samples, "cgroup_memory_current"),
        "process_rss_sample_peak_bytes": maximum(samples, "process_rss_bytes"),
        "host_psi_delta_us": range_deltas(host_pressure), "cgroup_psi_delta_us": range_deltas(local_pressure),
        "direct_reclaim_cgroup_delta": (
            reclaim[-1]["pgscan_direct"] - reclaim[0]["pgscan_direct"] if reclaim else None),
        "blocking_vmstat_delta_max": {
            key: maximum([row["blocking_vmstat_deltas"] for row in samples], key)
            for key in sorted({key for row in samples for key in row["blocking_vmstat_deltas"]})
        },
        "phase_resources": {key: value["resources"] for key, value in phases.items()},
        "monitor_sha256": sha256(monitor), "monitor_samples": len(samples),
        "postflight": telemetry["postflight"],
    }


if __name__ == "__main__":
    raise SystemExit(main())
