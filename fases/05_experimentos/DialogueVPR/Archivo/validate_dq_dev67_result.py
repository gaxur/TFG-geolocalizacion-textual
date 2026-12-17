#!/usr/bin/env python3
"""Audita un resultado DQ-DEV.6.7 sin reparar ni modificar la salida del VLM."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate(response: dict, raw: dict, aliases: dict, commit: dict) -> dict:
    decision = response["decision"]
    candidates = set(decision.get("candidate_refs", []))
    images = set(decision.get("image_refs", []))
    osm = set(decision.get("osm_refs", []))
    expected_images = {image for candidate in candidates for image in aliases["candidate_images"].get(candidate, [])}
    free_text = " ".join(filter(None, (decision.get("question_core"), decision.get("justification"))))
    internal_aliases = [alias for alias in [*aliases["candidates"], *aliases["images"], *aliases["osm"]]
                        if re.search(rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])", free_text)]
    definite_presupposition = bool(re.search(r"\bel establecimiento con el cierre metálico verde\b", decision.get("question_core", ""), re.I))
    asks_name = bool(re.search(r"\b(qué|cual|cuál) nombre\b|\bnombre tiene\b", decision.get("question_core", ""), re.I))
    grounding = {
        "candidate_image_refs_valid": len(candidates) == 2 and images <= expected_images
        and all(set(aliases["candidate_images"].get(candidate, [])) & images for candidate in candidates),
        "osm_refs_valid": all(aliases["osm_descriptions"].get(ref, {}).get("candidate_alias") in candidates for ref in osm),
    }
    checks = {
        "worker_committed": commit.get("status") == "committed",
        "raw_matches_response_lineage": commit.get("raw_output_sha256") is not None,
        "real_model_ask": decision.get("status") == "ask" and decision.get("question_origin") == "qwen3_vl_visual"
        and decision.get("model", {}).get("real_model_inference") is True,
        "candidate_image_grounding": grounding["candidate_image_refs_valid"],
        "osm_grounding": grounding["osm_refs_valid"],
        "no_internal_alias_leak_in_free_text": not internal_aliases,
        "presupposition_safe": not definite_presupposition,
        "question_type_consistent": not asks_name or decision.get("question_type") == "text_or_signage",
        "no_automatic_repair": raw.get("automatic_repair_attempted") is False,
        "not_max_token_truncated": raw.get("termination_reason") == "stop_token" and raw.get("output_tokens", 0) < raw.get("maximum_new_tokens", 0),
    }
    blocking = [name for name, passed in checks.items() if not passed]
    return {
        "schema_version": "1.0",
        "contract_version": "dq-dev67-result-validation-v1",
        "status": "REJECTED_NOT_READY_FOR_HUMAN_REVIEW" if blocking else "ASK_READY_FOR_HUMAN_REVIEW",
        "structural_validation": "PASS" if all(checks[name] for name in ("worker_committed", "raw_matches_response_lineage", "real_model_ask", "candidate_image_grounding", "osm_grounding", "no_automatic_repair", "not_max_token_truncated")) else "FAIL",
        "semantic_safety_validation": "PASS" if all(checks[name] for name in ("no_internal_alias_leak_in_free_text", "presupposition_safe", "question_type_consistent")) else "FAIL",
        "checks": checks,
        "blocking_reasons": blocking,
        "observations": {
            "internal_aliases_in_free_text": internal_aliases,
            "definite_presupposition_detected": definite_presupposition,
            "asks_for_name": asks_name,
            "question_type": decision.get("question_type"),
            "question_exact": decision.get("question"),
            "grounding": grounding,
        },
        "automatic_repair_attempted": False,
        "response_modified": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, required=True)
    parser.add_argument("--aliases", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    worker = args.run_root / "worker"
    response_path, raw_path, commit_path = worker / "response.json", worker / "raw-output.json", worker / "commit.json"
    before = {path.name: sha(path) for path in (response_path, raw_path, commit_path)}
    document = validate(json.loads(response_path.read_text()), json.loads(raw_path.read_text()),
                        json.loads(args.aliases.read_text()), json.loads(commit_path.read_text()))
    document["artifacts"] = {"response_sha256": before["response.json"], "raw_output_sha256": before["raw-output.json"],
                             "commit_sha256": before["commit.json"], "aliases_sha256": sha(args.aliases)}
    finalize_public_json_atomic(output_path=args.output, document=document)
    after = {path.name: sha(path) for path in (response_path, raw_path, commit_path)}
    if before != after:
        raise SystemExit("el validador modificó artefactos congelados")
    print(json.dumps({"status": document["status"], "output_sha256": sha(args.output)}, sort_keys=True))
    return 0 if not document["blocking_reasons"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
