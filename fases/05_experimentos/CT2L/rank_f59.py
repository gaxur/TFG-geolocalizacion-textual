#!/usr/bin/env python3
"""Reproduce el ranking exhaustivo de una de las dos series F5.9."""
from importlib import import_module
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

f59_human_streetview = import_module("fases.05_experimentos.Evaluacion_humana.f59_human_streetview")
f59_oriented_extension = import_module("fases.05_experimentos.Evaluacion_humana.f59_oriented_extension")
from src.tfg_phase0.crosstext2loc_runtime import CrossText2LocRetriever, load_runtime_config

SERIES = {"exploratory": f59_human_streetview, "h03_h10": f59_oriented_extension}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--series", choices=SERIES, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--runtime-config", type=Path, default=ROOT / "config/madrid_f46_retriever.json")
    parser.add_argument("--cvg-utils-sha256", required=True)
    parser.add_argument("--clip-weights", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    series = SERIES[args.series]
    plan = json.loads(args.plan.read_bytes())
    model, galleries = load_runtime_config(args.runtime_config, project_root=ROOT,
                                          cvg_utils_sha256=args.cvg_utils_sha256,
                                          clip_weights_path=args.clip_weights)
    retriever = CrossText2LocRetriever.load(model_config=model, gallery_configs=galleries,
                                           region_config=ROOT / "config/madrid.yaml",
                                           deep_validate_visual_assets=False)
    try:
        report = series.run_rankings(plan, retriever)
    finally:
        retriever.close()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(series.canonical_bytes(report) + b"\n")
    print(json.dumps({"ranking_id": report["ranking_id"], "rankings": len(report["rows"]),
                      "output": str(args.output)}, sort_keys=True))


if __name__ == "__main__":
    main()
