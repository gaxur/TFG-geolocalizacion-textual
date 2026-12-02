#!/usr/bin/env python3
"""Audita a solo lectura una salida F5.3 CPU de una sesión detenida."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.prepare_e3_refinement import install_environment, read, sha


def audit(case, environment, lease_root, workspace):
    install_environment(environment, workspace)
    from backend.atlas_api.dialogue_refinement import admit_osm_extraction, prepare_osm_extraction, refinement
    from backend.atlas_api.dialogue_refinement_native import F53CPUPort, cpu_completion, digest, qwen, require
    from research.dq_pilot53_supervisor import check_authorization
    from src.tfg_phase0.dialogue_text_blocks import text_digest

    scope = read(case / "scope.json")
    expected, plan, operation = scope["expected"], scope["native_plan"], scope["operation"]
    key = digest(expected)
    directory = case / "expanded/operations" / operation["operation_id"]
    output = directory / "execution"
    state = directory / "state" / key
    intent, identity, verdict, decision = (read(state / f"{name}.json") for name in (
        "intent", "identity", "verdict", "decision"))
    terminal, postflight = decision["terminal"], decision["postflight"]
    published_path = directory / "inbox/terminals" / f'{operation["operation_id"]}.json'
    release_path = lease_root / f"{key}.release.json"
    release = read(release_path)
    authorized = read(case / "user-authorization.json")
    approval = read(directory / "interactive-approval.json")
    require(plan["operation_id"] == expected["operation_id"] == operation["operation_id"]
            and key == plan["operation_sha256"] == identity["operation_sha256"]
            and expected["input_sha256"] == digest(expected["input"])
            and scope["native_plan_sha256"] == digest(plan) and intent["plan"] == plan
            and read(directory / "pending.json") == {"expected": expected, "plan": plan}
            and read(output / "expected.json") == expected
            and authorized == read(case / "consumed.json") and authorized["approved"] is True
            and authorized["scope_sha256"] == sha(case / "scope.json")
            and approval["approved_sha256"] == intent["lease"]["authorization_sha256"]
            and approval["authorization"]["plan_sha256"] == digest(plan)
            and intent["preflight"]["verified_plan_sha256"] == digest(plan),
            "Plan, identidad o autorización de origen divergentes")
    native_status = terminal["status"]
    require(terminal == read(published_path) and terminal["operation_sha256"] == key
            and native_status == verdict["status"] and native_status in {"STOPPED_MEMORY", "SUCCEEDED"}
            and postflight["memory_policy"] == verdict["memory_policy"]
            and release["lease"] == intent["lease"] and release["terminal_sha256"] == digest(terminal)
            and release["postflight_sha256"] == digest(postflight) == terminal["evidence"]["postflight_sha256"]
            and release["execution_id"] == identity["container_id"] and release["cgroup_state"] == "removed"
            and postflight["worker_close_verified"] is True and postflight["cuda_pids"] == [],
            "Terminal o liberación de origen divergentes")

    snapshot = Path(scope["source_snapshot"])
    original = read(snapshot)
    handoff = original["refinement_handoff"]
    preserved = scope["preservation"]
    require(all(sha(lease_root / f'{attempt["operation_sha256"]}.release.json') == attempt["release_sha256"]
                for attempt in preserved["previous_attempts"].values()),
            "Un recibo de liberación anterior difiere del alcance sellado")
    panel = original["panels"][-1]
    image_root = Path(panel["media_directory"])
    require(sha(snapshot) == preserved["snapshot_sha256"] and digest(handoff) == preserved["handoff_sha256"]
            and digest(handoff) == expected["input"]["handoff_sha256"]
            and digest(original["turns"]) == preserved["turns_sha256"]
            and digest(panel) == preserved["panel_sha256"] and len(preserved["panel_images"]) == 9
            and all(sha(image_root / row["path"]) == row["sha256"] for row in preserved["panel_images"])
            and digest(original["rankings"][-1]["reserve"]) == preserved["reserve_e3_sha256"]
            and [digest(row["ranking"]) for row in original["rankings"]] == preserved["rankings_sha256"]
            and [len(row["ranking"]["results"]) for row in original["rankings"]] == [1671] * 4,
            "Checkpoint de diálogo, rankings o JPEG divergentes")
    source = refinement(handoff)
    extraction = prepare_osm_extraction(source, operation["session_id"], version=expected["input"]["prompt_version"])
    require(expected["stage"] == "E3" and all(expected["input"][k] == v for k, v in extraction.items())
            and cpu_completion(expected, output), "Datos E3, EOS o JSON divergentes")
    raw = read(output / "result.json")["result"]["raw_output"]
    worker = read(output / "worker-cpu.json")
    evidence = admit_osm_extraction(source, extraction, raw)

    port = F53CPUPort(expected, plan, {"model": ".", "output": str(output)}, lease=None,
                      fetch_expected=None, cancelled=None)
    docker = port._inspect(identity["container_id"])["State"]
    check_authorization(plan, approval["authorization"], approval["approved_sha256"],
                        now=datetime.fromisoformat(docker["StartedAt"]))
    process = postflight["process"]
    require((docker["Status"], docker["ExitCode"], docker["OOMKilled"], docker["Pid"], docker["Running"],
             docker["Restarting"]) == ("exited", 0, False, 0, False, False)
            and process == terminal["process"] and process["exit_code"] == 0 and not process["oom_killed"],
            "La salida Docker actual no acredita el cierre histórico")
    if native_status == "SUCCEEDED":
        return audit_admission_failure(case, scope, directory, output, release_path, postflight, raw, worker, evidence, source)
    require(terminal["output_sha256"] is None and not postflight["policy_compliant"],
            "La parada histórica perdió su estado de memoria")
    memory = verdict["memory_policy"]
    missed = memory["stopped"]["sample"]
    group = missed["cgroup"]
    metrics = group["metrics"]
    last = memory["decisions"][-2]
    generated = next(read(path) for path in (output / "phases").glob("*-generate_returned.json"))
    eos_rss = generated["details"]["resources"]["status"]["VmRSS"]
    require(generated["details"]["stop_reason"] == worker["stop_reason"] == "eos"
            and generated["details"]["output_tokens"] == worker["output_tokens"]
            and generated["operation_sha256"] == key and generated["monotonic_ns"] < last["monotonic_ns"]
            and last["monotonic_ns"] < missed["timestamp"]["monotonic_ns"], "Secuencia RSS/EOS divergente")
    baseline = intent["preflight"]["policy_a_samples"][-1]
    policy = qwen.PolicyB(baseline, start_ns=last["monotonic_ns"], container_id=identity["container_id"])
    # Solo se comprueban las métricas que sí contiene la muestra histórica.
    # Una evaluación derivada no equivale al postflight operativo faltante.
    require(missed["errors"] == ["worker_rss: "] and missed["worker_rss_kib"] is None
            and group["available"] is True and group["errors"] == []
            and Path(group["path"]) == qwen.host.CGROUPS / identity["cgroup_path"].lstrip("/")
            and not memory["episodes"] and all(row["decision"] == "CONTINUE" for row in memory["decisions"][:-1])
            and not any(metrics["memory.events"].values()) and not any(metrics["memory.events.local"].values())
            and all(sample["vmstat"][name] == missed["counters"][name]
                    for sample in postflight["host_snapshot"]["samples"] for name in baseline["counters"]),
            "Telemetría histórica incompleta fuera del RSS o con infracción observada")
    replay = policy.evaluate({**missed, "errors": [], "worker_pid": None, "worker_rss_kib": 0,
                              "phase": "postflight"}, postflight=True)
    finished = datetime.fromisoformat(docker["FinishedAt"])
    sample_finished = datetime.fromisoformat(missed["timestamp_end"]["utc"])
    require(finished > sample_finished, "Orden temporal Docker/muestreo divergente")
    return {"contract": "atlas-f53-cpu-archive-audit/v1", "operation_id": operation["operation_id"],
            "origin_terminal": terminal["status"], "operationally_admitted": False,
            "verified_sha256": {"scope": sha(case / "scope.json"), "plan": digest(plan), "snapshot": sha(snapshot),
                                "literal": text_digest(raw), "result_bytes": sha(output / "result.json"),
                                "worker_bytes": sha(output / "worker-cpu.json"), "terminal": sha(published_path),
                                "postflight": digest(postflight), "release": sha(release_path)},
            "native_json": "valid", "worker_output_tokens": worker["output_tokens"], "stop_reason": "eos",
            "eos_rss": eos_rss, "eos_monotonic_ns": generated["monotonic_ns"], "last_valid_decision": last,
            "rss_missing": {"start": missed["timestamp"], "end": missed["timestamp_end"], "pid": missed["worker_pid"],
                            "errors": missed["errors"], "cgroup_events": metrics["memory.events"]},
            "docker": docker, "seconds_after_sample": (finished - sample_finished).total_seconds(),
            "postflight_samples": [s["monotonic_ns"] for s in postflight["host_snapshot"]["samples"]],
            "memory_replay_partial": replay, "cgroup_removed_and_lease_released": True,
            "memory_postflight_present": postflight["memory_postflight"] is not None,
            "evidence_validation": evidence["qwen"]["validation"], "grounding": evidence.get("grounding"),
            "eligible_osm_claim_ids": [row.claim_id for row in evidence["evidence"].decisions if row.status == "eligible"],
            "model_launches": 0, "downloads": 0}


def audit_admission_failure(case, scope, directory, output, release_path, postflight, raw, worker, evidence, source):
    from dataclasses import asdict
    from backend.atlas_api.dialogue_refinement_native import digest, require
    from src.tfg_phase0.f53_closure_evidence import polarity_scopes
    from src.tfg_phase0.osm_f53_adapter import observations_text
    from src.tfg_phase0.dialogue_text_blocks import text_digest

    session = read(case / "expanded/sessions" / f'{scope["operation"]["session_id"]}.json')
    report = read(case / "final-functional-report.json")
    validation = read(directory / "extraction-admission.json")
    require((session["status"], session["stop_code"]) == ("stopped", "INVALID_F53_EVIDENCE")
            and not session.get("final_ranking") and sha(case / "scope.json") == report["scope_sha256"]
            and sha(output / "result.json") == report["result_bytes_sha256"]
            and sha(output / "worker-cpu.json") == report["worker_receipt_bytes_sha256"]
            and sha(case / "expanded/sessions" / f'{session["id"]}.json') == report["snapshot_sha256"]
            and digest(postflight) == report["resources"]["postflight_sha256"]
            and postflight["policy_compliant"] is True and postflight["memory_postflight"]["phase"] == "postflight"
            and postflight["memory_policy"]["stopped"] is None and validation == report["admission"]
            and evidence["qwen"]["validation"] == validation["validation"]
            and evidence.get("grounding") == validation["grounding"], "Intento semántico archivado divergente")
    text = observations_text(source)
    native = json.loads(raw)
    observations = []
    for item in polarity_scopes(text):
        rows = [{"relation": f"r{index}", "predicate": row["p"], "evidence": row["q"],
                 "object_quotes": [native["e"][ref - 1]["q"] for ref in row["o"] if ref]}
                for index, row in enumerate(native["r"], 1)
                if text[item.marker_start:item.end] in row["q"]]
        observations.append({**asdict(item), "text": text[item.start:item.end], "generated_relations": rows,
                             "scoring_eligible": False})
    return {"contract": "atlas-f53-cpu-admission-audit/v1", "operation_id": scope["operation"]["operation_id"],
            "native_terminal": "SUCCEEDED", "session_terminal": session["stop_code"], "native_schema_valid": True,
            "verified_sha256": {"scope": sha(case / "scope.json"), "plan": scope["native_plan_sha256"],
                                "snapshot": report["snapshot_sha256"], "result_bytes": report["result_bytes_sha256"],
                                "result_literal": text_digest(raw), "postflight": digest(postflight),
                                "release": sha(release_path)},
            "tokens": worker["output_tokens"], "eos": worker["stop_reason"] == "eos", "resource_release": True,
            "as_generated": validation, "native_keys": sorted(native), "transcript_observations": observations,
            "global_admission": False, "derived_operation_created": False, "model_launches": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("case", "environment", "lease_root"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="atlas-f53-archive-") as temporary:
        print(json.dumps(audit(args.case, args.environment, args.lease_root, Path(temporary)), ensure_ascii=False, indent=2))
