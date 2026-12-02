#!/usr/bin/env python3
"""Congela panel H27 y request DQ-Pilot sin pesos completos ni GPU."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.dq_pilot_zero_shot_v1 import build_native_messages, canonical_sha256  # noqa: E402
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic  # noqa: E402

MODEL_REVISION = "cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40"
CODE_COMMIT = "61f101cd7078d97e592dc3730310c4187929ba12"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path: Path, document: dict) -> None:
    finalize_public_json_atomic(output_path=path, document=document)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--d109-package", type=Path, required=True)
    parser.add_argument("--d112-result", type=Path, required=True)
    parser.add_argument("--ranking", type=Path, required=True)
    parser.add_argument("--cache-root", type=Path, required=True)
    parser.add_argument("--code-root", type=Path, required=True)
    parser.add_argument("--model-root", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    if args.output_root.exists():
        raise SystemExit("output DQ-PILOT.2 preexistente")
    d109 = json.loads(args.d109_package.read_text(encoding="utf-8"))
    d112 = json.loads(args.d112_result.read_text(encoding="utf-8"))
    ranking = json.loads(args.ranking.read_text(encoding="utf-8"))
    panel = next(row for row in d109["panels"] if row["query_id"] == "H27")
    if d109.get("ground_truth_used") is not False or d112["protocol"].get("ground_truth_used") is not False:
        raise SystemExit("fuente H27 contiene GT")
    if ranking.get("protocol", {}).get("ground_truth_used") is not False or len(ranking.get("results", ())) != 253:
        raise SystemExit("ranking H27 incompatible")
    if [row["candidate_id"] for row in ranking["results"][:3]] != [row["candidate_id"] for row in panel["candidates"][:3]]:
        raise SystemExit("Top-3 H27 divergente")
    if len(panel["candidates"]) != 4:
        raise SystemExit("panel H27 no contiene cuatro candidatos")
    by_candidate = {row["candidate_id"]: row for row in d112["records"]}
    media = args.output_root / "blind/media"
    media.mkdir(parents=True)
    private_records = []
    blind_records = []
    for index, candidate in enumerate(panel["candidates"], 1):
        selected = by_candidate[candidate["candidate_id"]]
        if selected.get("status") != "selected" or not selected.get("primary"):
            raise SystemExit("D112 H27 no cubre 4/4")
        primary = selected["primary"]
        image_id = primary["image_id"]
        source = args.cache_root / "images" / f"{image_id}.jpg"
        if not source.is_file() or sha256(source) != primary["image_sha256"]:
            raise SystemExit("imagen H27 ausente o divergente")
        with Image.open(source) as image:
            image.verify()
        with Image.open(source) as image:
            resolution = [image.width, image.height]
        target = media / f"I{index}.jpg"
        shutil.copyfile(source, target)
        blind_records.append({"candidate_ref": f"C{index}", "image_ref": f"I{index}", "logical_path": f"media/{target.name}", "sha256": sha256(target), "size_bytes": target.stat().st_size, "resolution": resolution})
        private_records.append({"candidate_ref": f"C{index}", "image_ref": f"I{index}", "candidate_id": candidate["candidate_id"], "ct2l_rank": candidate["ct2l_rank"], "image_id": image_id, "image_sha256": primary["image_sha256"], "d112_evidence_role": primary["evidence_role"], "selection_reason": primary["selection_reason"]})

    history = "Witness: " + panel["description_es"]
    native = build_native_messages(image_refs=["I1", "I2", "I3", "I4"], dialogue_history=history, seed=42)
    request = {
        "schema_version": "1.0",
        "contract_version": "dq-pilot2-h27-native-request-v1",
        "status": "PREPARED_CHECKPOINT_WEIGHTS_MISSING_GPU_NOT_AUTHORIZED",
        "query_id": "H27",
        "model": {"model_id": "graysonggg/dlgpr", "revision": MODEL_REVISION, "code_commit": CODE_COMMIT},
        "images": blind_records,
        "native_messages": native["messages"],
        "native_prompt_identity": {key: native[key] for key in ("instruction_index", "instruction_sha256", "system_prompt_sha256", "seed")},
        "generation": {"temperature": 0.0, "max_tokens": 1024, "automatic_retries": 0, "fallbacks": 0, "batching": False},
        "constraints": {"native_stop_supported": False, "description_language": "es", "translation_performed": False, "ground_truth_used": False, "coordinates_sent": False, "ranks_sent": False, "scores_sent": False, "answerer_used": False, "cmpl_used": False, "question_templates_used": False},
    }
    request["request_id"] = "dq-pilot2-request-sha256-" + canonical_sha256(request)
    write(args.output_root / "request.json", request)
    write(args.output_root / "blind/package.json", {"schema_version": "1.0", "contract_version": "dq-pilot2-h27-blind-panel-v1", "query_id": "H27", "images": blind_records, "candidate_order": ["C1", "C2", "C3", "C4"], "image_order": ["I1", "I2", "I3", "I4"], "ground_truth_used": False, "ranking_scores_exposed": False, "automatic_approval": False})
    write(args.output_root / "private-lineage.json", {"schema_version": "1.0", "contract_version": "dq-pilot2-h27-private-lineage-v1", "query_id": "H27", "source_d109_sha256": sha256(args.d109_package), "source_d112_sha256": sha256(args.d112_result), "source_ranking_sha256": sha256(args.ranking), "records": private_records, "ground_truth_used": False})

    expected_shards = {
        "model-00001-of-00004.safetensors": {"size_bytes": 4968243304, "sha256": "0b1ad543bfb04df37e421d79d734d92bfc97e049cff29698ee0b40e229777b32"},
        "model-00002-of-00004.safetensors": {"size_bytes": 4991495816, "sha256": "006fcfec693e689d8a0897d8885c737afc79bd316b51d7d1c73f3807e9859137"},
        "model-00003-of-00004.safetensors": {"size_bytes": 4932751040, "sha256": "4085adf2f29ae496e13c3f5929d6054003c08e59f6fbc7ab915821ce1f44945a"},
        "model-00004-of-00004.safetensors": {"size_bytes": 1691924384, "sha256": "ca2531310ae63010c9022b57a4e7504ccc9924f73b040ecfab65d2dc15a7e65e"},
    }
    actual_shards = {}
    for name, expected in expected_shards.items():
        path = args.model_root / name
        actual_shards[name] = {"present": path.is_file(), "integrity_pass": path.is_file() and path.stat().st_size == expected["size_bytes"] and sha256(path) == expected["sha256"]}
    weights_complete = all(row["integrity_pass"] for row in actual_shards.values())
    code_head = __import__("subprocess").check_output(["git", "-C", str(args.code_root), "rev-parse", "HEAD"], text=True).strip()
    if code_head != CODE_COMMIT:
        raise SystemExit("checkout DlgPR divergente")
    manifest = {
        "schema_version": "1.0",
        "contract_version": "dq-pilot2-h27-preflight-v1",
        "status": "H27_PANEL_READY_CHECKPOINT_WEIGHTS_MISSING" if not weights_complete else "H27_PANEL_AND_CHECKPOINT_READY_GPU_NOT_AUTHORIZED",
        "code": {"path": str(args.code_root), "commit": code_head, "tree": "9b5c69311aa117e93a31a51906f3db9db2019a53", "license": "MIT"},
        "checkpoint": {"path": str(args.model_root), "revision": MODEL_REVISION, "expected_total_weight_bytes": 16584333312, "expected_shards": expected_shards, "actual_shards": actual_shards, "weights_complete": weights_complete},
        "request_sha256": sha256(args.output_root / "request.json"),
        "blind_package_sha256": sha256(args.output_root / "blind/package.json"),
        "private_lineage_sha256": sha256(args.output_root / "private-lineage.json"),
        "panel": {"candidate_count": 4, "image_count": 4, "d112_coverage": "4_of_4", "selection_uses_ground_truth": False, "ranking_modified": False},
        "execution": {"gpu_used": False, "inferences": 0, "training": False, "fine_tuning": False, "ct2l_e1": False, "h38_h61_opened": False, "i01_i20_used": False},
    }
    write(args.output_root / "manifest.json", manifest)
    authorization = {"schema_version": "1.0", "contract_version": "dq-pilot2-h27-gpu-authorization-request-v1", "status": "BLOCKED_CHECKPOINT_WEIGHTS_MISSING_NOT_AUTHORIZED", "approved": False, "gpu_authorized": False, "manifest_sha256": sha256(args.output_root / "manifest.json"), "request_sha256": manifest["request_sha256"], "proposed_budget_not_authorized": {"model_loads": 1, "inferences": 1, "images": 4, "rounds": 1, "temperature": 0.0, "max_tokens": 1024, "automatic_retries": 0, "fallbacks": 0, "batching": False, "training": False, "cmpl": False, "answerer": False}, "one_shot": True, "reusable": False}
    write(args.output_root / "authorization.request.json", authorization)
    print(json.dumps({"status": manifest["status"], "weights_complete": weights_complete, "manifest_sha256": sha256(args.output_root / "manifest.json")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
