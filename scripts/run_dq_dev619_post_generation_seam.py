#!/usr/bin/env python3
"""Seam CPU V9 que usa el finalizador real con policy V7."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_visual_worker_v9 import finalize_generated_v9
from research.visual_question_telemetry_v1 import TelemetryRecorder
def load(path):return json.loads(path.read_text())
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--raw-fixture',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output seam V9 existente')
 a.output_root.mkdir(parents=True);request=load(a.root/'request.json');context=load(a.root/'context.json');aliases=load(a.root/'aliases.json');schema=load(a.root/'decision-schema.json');fixture=load(a.raw_fixture);identity={'profile_sha256':'cpu-v9-'+'a'*57,'authorization_sha256':'cpu-v9-'+'b'*57,'request_id':request['request_id']};rec=TelemetryRecorder(a.output_root/'telemetry.json',profile_identity=identity,request_id=request['request_id'],context_id=context['context_id']);rec.record_generation_limit(512);rec.record_input(image_count=len(request['images']));rec.start_stage('generation');rec.record_tokens(fixture['output_tokens']);rec.stream_ended();rec.complete_stage('generation')
 try:d=finalize_generated_v9(output_root=a.output_root,raw=fixture['raw_output'],output_tokens=fixture['output_tokens'],maximum_new_tokens=512,termination_reason=fixture['termination_reason'],identity=identity,request=request,context=context,history=context.get('history',[]),aliases=aliases,schema=schema,model={'model_id':'cpu-v9','revision':'fixture','snapshot_sha256':'0'*64,'real_model_inference':False},recorder=rec);print(json.dumps({'status':'COMPLETED','decision_status':d['status']},sort_keys=True));return 0
 except Exception as e:print(json.dumps({'status':'FAILED','error_type':type(e).__name__,'raw_preserved':(a.output_root/'raw-output.json').is_file()},sort_keys=True));return 2
if __name__=='__main__':raise SystemExit(main())
