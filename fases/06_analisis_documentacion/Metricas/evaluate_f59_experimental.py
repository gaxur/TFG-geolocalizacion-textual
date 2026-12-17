#!/usr/bin/env python3
"""Evalúa H01/H02 contra la coordenada de panorama y genera informe/manifest."""

from __future__ import annotations

from importlib import import_module
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

f59_human_streetview = import_module("fases.05_experimentos.Evaluacion_humana.f59_human_streetview")
canonical_bytes = f59_human_streetview.canonical_bytes
evaluate = f59_human_streetview.evaluate
render_html = f59_human_streetview.render_html


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--rankings", required=True, type=Path)
    parser.add_argument("--sidecar", required=True, type=Path)
    parser.add_argument("--transformation-run", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    args = parser.parse_args()
    report = evaluate(
        json.loads(args.dataset.read_text()),
        json.loads(args.rankings.read_text()),
        dataset_sha256=digest(args.dataset),
        plan_sha256=digest(args.plan),
        rankings_sha256=digest(args.rankings),
    )
    args.output_root.mkdir(parents=True, exist_ok=True)
    evaluation = args.output_root / "evaluation.json"
    html = args.output_root / "report.html"
    evaluation.write_bytes(canonical_bytes(report) + b"\n")
    render_html(report, html)
    artifacts = {
        "dataset": args.dataset, "control_plan": args.plan, "qwen_sidecar": args.sidecar,
        "transformation_run": args.transformation_run, "rankings": args.rankings, "evaluation": evaluation,
        "html_report": html,
    }
    manifest = {
        "contract_version": "f59-final-manifest-v1",
        "evaluation_id": report["evaluation_id"],
        "artifacts": {
            name: {"logical_path": str(path.resolve().relative_to(ROOT)), "sha256": digest(path),
                   "size_bytes": path.stat().st_size}
            for name, path in artifacts.items()
        },
        "official_f54_metrics": False,
        "reference_kind": "streetview_panorama_coordinate_unknown_uncertainty",
        "coordinates_used_for_retrieval": False,
        "human_english_control": True,
        "provisional_execution": True,
    }
    (args.output_root / "manifest.json").write_bytes(canonical_bytes(manifest) + b"\n")
    print(json.dumps({"evaluation_id": report["evaluation_id"],
                      "rankings": report["coverage"]["observed_rankings"],
                      "output": str(args.output_root)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
