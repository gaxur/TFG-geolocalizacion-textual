#!/usr/bin/env python3
from __future__ import annotations
import argparse,json
from pathlib import Path
from research.dialoguevpr_holistic_perception_v1 import compare
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def main():
 p=argparse.ArgumentParser();p.add_argument('--run-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();left=json.loads((a.run_root/'I1/perception.json').read_text());right=json.loads((a.run_root/'I2/perception.json').read_text());result=compare(left=left,right=right);document={'schema_version':'1.0','contract_version':'dq-dev663-h37-holistic-result-v1','status':'CONTRAST_ADMITTED_GENERATION_PREPARABLE' if result['admitted'] else 'STOP_NO_ADMITTED_HOLISTIC_CONTRAST','perceptions':{'I1':left,'I2':right},'contrast_review':result,'generation_executed':False,'ground_truth_used':False};finalize_public_json_atomic(output_path=a.output,document=document);return 0
if __name__=='__main__':raise SystemExit(main())
