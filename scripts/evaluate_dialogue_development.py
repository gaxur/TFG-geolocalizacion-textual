#!/usr/bin/env python3
"""Evalúa rankings congelados; abre referencias solo tras validar autorización."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.dialogue_development import evaluate_frozen_trajectories,validate_authorization
def main():
 p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--trajectories',type=Path,required=True);p.add_argument('--references',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args();validate_authorization(json.loads(a.authorization.read_text()),stage='post_freeze_evaluation',plan_path=a.plan,runner_path=ROOT/'scripts/run_dialogue_development.py',output_root=a.output_root,project_root=ROOT);trajectories=json.loads(a.trajectories.read_text());refs=json.loads(a.references.read_text());report=evaluate_frozen_trajectories(trajectories['trajectories'],{x['query_id']:x for x in refs['references']});a.output_root.mkdir(parents=True,exist_ok=True);target=a.output_root/'evaluation.json'
 if target.exists():raise ValueError('evaluation.json ya existe')
 target.write_bytes(canonical_bytes(report)+b'\n');print(json.dumps({'evaluation_id':report['evaluation_id'],'queries':report['aggregate']['query_count']}));return 0
if __name__=='__main__':raise SystemExit(main())
