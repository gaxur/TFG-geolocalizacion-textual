#!/usr/bin/env python3
"""Evalúa H03-H10 y materializa el agregado común H01-H10."""
from __future__ import annotations
from importlib import import_module
import argparse,hashlib,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]; sys.path.insert(0,str(ROOT))
f59_oriented_extension = import_module("fases.05_experimentos.Evaluacion_humana.f59_oriented_extension")
canonical_bytes = f59_oriented_extension.canonical_bytes
combine = f59_oriented_extension.combine
evaluate = f59_oriented_extension.evaluate
render_html = f59_oriented_extension.render_html
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument("--dataset",required=True,type=Path); p.add_argument("--plan",required=True,type=Path); p.add_argument("--rankings",required=True,type=Path); p.add_argument("--h01-h02-evaluation",required=True,type=Path); p.add_argument("--sidecar",required=True,type=Path); p.add_argument("--transformation-run",required=True,type=Path); p.add_argument("--output-root",required=True,type=Path); a=p.parse_args(); evaluation=evaluate(json.loads(a.dataset.read_text()),json.loads(a.rankings.read_text()),dataset_sha256=digest(a.dataset),plan_sha256=digest(a.plan),rankings_sha256=digest(a.rankings)); combined=combine(json.loads(a.h01_h02_evaluation.read_text()),evaluation,left_sha256=digest(a.h01_h02_evaluation),right_sha256=hashlib.sha256(canonical_bytes(evaluation)+b"\n").hexdigest()); a.output_root.mkdir(parents=True,exist_ok=True); ep=a.output_root/"evaluation-h03-h10.json"; cp=a.output_root/"evaluation-h01-h10.json"; eh=a.output_root/"report-h03-h10.html"; ch=a.output_root/"report-h01-h10.html"; ep.write_bytes(canonical_bytes(evaluation)+b"\n"); cp.write_bytes(canonical_bytes(combined)+b"\n"); render_html(evaluation,eh,"F5.9 H03-H10 orientado"); render_html(combined,ch,"F5.9 H01-H10 común"); artifacts={"dataset":a.dataset,"plan":a.plan,"rankings":a.rankings,"sidecar":a.sidecar,"transformation_run":a.transformation_run,"h01_h02_evaluation":a.h01_h02_evaluation,"h03_h10_evaluation":ep,"h01_h10_evaluation":cp,"h03_h10_report":eh,"h01_h10_report":ch}; manifest={"contract_version":"f59-oriented-final-manifest-v1","evaluation_ids":[evaluation["evaluation_id"],combined["evaluation_id"]],"artifacts":{name:{"logical_path":str(path.resolve().relative_to(ROOT)),"sha256":digest(path),"size_bytes":path.stat().st_size} for name,path in artifacts.items()},"official_f54_metrics":False,"coordinates_heading_pitch_used_for_retrieval":False,"provisional_execution":True}; (a.output_root/"manifest.json").write_bytes(canonical_bytes(manifest)+b"\n"); print(json.dumps({"h03_h10_evaluation_id":evaluation["evaluation_id"],"h01_h10_evaluation_id":combined["evaluation_id"],"rankings":evaluation["coverage"]["observed_rankings"]},sort_keys=True)); return 0
if __name__=="__main__": raise SystemExit(main())
