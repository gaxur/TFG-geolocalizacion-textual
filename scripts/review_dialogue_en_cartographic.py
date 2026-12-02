#!/usr/bin/env python3
"""Congela un bundle E0-E3 tras verificar cuatro reviews humanas externas."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.dialogue_en_cartographic import review_composed_bundle
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--review',type=Path,action='append',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();reviewed=review_composed_bundle(a.bundle,a.review);finalize_json_atomic(output_path=a.output,document=reviewed);print(json.dumps({'status':reviewed['status'],'output':str(a.output),'reviews':len(a.review)}));return 0
if __name__=='__main__':raise SystemExit(main())
