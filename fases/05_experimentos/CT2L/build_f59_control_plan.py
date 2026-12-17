#!/usr/bin/env python3
"""Combina cinco variantes estándar con el inglés humano independiente."""
from __future__ import annotations
from importlib import import_module
import argparse,json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[3]; sys.path.insert(0,str(ROOT))
f59_human_streetview = import_module("fases.05_experimentos.Evaluacion_humana.f59_human_streetview")
build_control_plan = f59_human_streetview.build_control_plan
canonical_bytes = f59_human_streetview.canonical_bytes
def main():
 p=argparse.ArgumentParser(description=__doc__); p.add_argument("--dataset",required=True,type=Path); p.add_argument("--sidecar",required=True,type=Path); p.add_argument("--transformation-run",required=True,type=Path); p.add_argument("--output",required=True,type=Path); a=p.parse_args(); plan=build_control_plan(json.loads(a.dataset.read_text()),json.loads(a.sidecar.read_text()),json.loads(a.transformation_run.read_text())); a.output.parent.mkdir(parents=True,exist_ok=True); a.output.write_bytes(canonical_bytes(plan)+b"\n"); print(json.dumps({"controls":len(plan["controls"]),"output":str(a.output)},sort_keys=True)); return 0
if __name__=="__main__": raise SystemExit(main())
