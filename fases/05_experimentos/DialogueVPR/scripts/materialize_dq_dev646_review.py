#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from research.ndev_syn_visual_annotation_v1 import build_review_package
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
import json

ROOT = Path(__file__).resolve().parents[4]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--campaign-root", type=Path, required=True)
    parser.add_argument("--assets", type=Path, default=ROOT / "config/ndev_syn_v1_visual_generation_assets.json")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package = build_review_package(campaign_root=args.campaign_root, assets=json.loads(args.assets.read_text()))
    finalize_public_json_atomic(output_path=args.output, document=package)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
