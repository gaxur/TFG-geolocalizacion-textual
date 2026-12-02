#!/usr/bin/env python3
"""Materializa la cohorte DialogueVPR development sin rankings ni referencias geográficas."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import canonical_bytes
from src.tfg_phase0.dialogue_development import build_cohort
def main():
 p=argparse.ArgumentParser();p.add_argument('--selection',type=Path,default=ROOT/'config/dialogue_development_h26_h37_cohort.json');p.add_argument('--output',type=Path,required=True);a=p.parse_args();selection=json.loads(a.selection.read_text());annotations=json.loads((ROOT/selection['source_annotations']).read_text());assets=json.loads((ROOT/selection['source_asset_manifest']).read_text());doc=build_cohort(selection,annotations,assets);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(canonical_bytes(doc)+b'\n');print(json.dumps({'cohort_id':doc['cohort_id'],'queries':len(doc['queries']),'output':str(a.output)}));return 0
if __name__=='__main__':raise SystemExit(main())
