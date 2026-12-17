#!/usr/bin/env python3
"""Simula S0-S3 de D111 con criterios mecánicos o revisión humana validada."""

from __future__ import annotations

from importlib import import_module
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

mapillary_evidence_review_d111 = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_review_d111")
canonical_bytes = mapillary_evidence_review_d111.canonical_bytes
simulate = mapillary_evidence_review_d111.simulate
validate_phase1_review = mapillary_evidence_review_d111.validate_phase1_review
validate_phase2_review = mapillary_evidence_review_d111.validate_phase2_review


def load(path): return json.loads(path.read_text(encoding="utf-8"))


def main():
    p=argparse.ArgumentParser();p.add_argument("--package-root",type=Path,required=True);p.add_argument("--phase1-review",type=Path);p.add_argument("--phase2-review",type=Path);p.add_argument("--output",type=Path,required=True);a=p.parse_args();package=load(a.package_root/"package.json");phase2=None
    if bool(a.phase1_review)!=bool(a.phase2_review):raise ValueError("la simulación humana requiere ambas fases")
    if a.phase1_review:
        phase1=load(a.phase1_review);phase2=load(a.phase2_review);validate_phase1_review(phase1,load(a.package_root/"phase-1-blind/fixture.json"));validate_phase2_review(phase2,load(a.package_root/"phase-2-geometry/fixture.json"),phase1)
    result=simulate(package,phase2);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(canonical_bytes(result)+b"\n");print(json.dumps({"status":result["status"],"summary":result["summary"]},sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
