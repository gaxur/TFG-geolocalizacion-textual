#!/usr/bin/env python3
"""Seam CPU que ejecuta el finalizador V8 real sin modelo ni CUDA."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialoguevpr_visual_worker_v8 import finalize_generated_v8
from research.visual_question_telemetry_v1 import TelemetryRecorder
def load(path):return json.loads(path.read_text())
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--raw-fixture',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('seam output existente')
 a.output_root.mkdir(parents=True);request=load(a.root/'request.json');context=load(a.root/'context.json');aliases=load(a.root/'aliases.json');schema=load(a.root/'decision-schema.json');fixture=load(a.raw_fixture);identity={'profile_sha256':'cpu-seam-'+'a'*55,'authorization_sha256':'cpu-seam-'+'b'*55,'request_id':request['request_id']};recorder=TelemetryRecorder(a.output_root/'telemetry.json',profile_identity=identity,request_id=request['request_id'],context_id=context['context_id']);recorder.record_generation_limit(512);recorder.record_input(image_count=len(request['images']));recorder.start_stage('generation');recorder.record_tokens(fixture['output_tokens']);recorder.stream_ended();recorder.complete_stage('generation')
 try:decision=finalize_generated_v8(output_root=a.output_root,raw=fixture['raw_output'],output_tokens=fixture['output_tokens'],maximum_new_tokens=512,termination_reason=fixture['termination_reason'],identity=identity,request=request,context=context,history=context.get('history',[]),aliases=aliases,schema=schema,model={'model_id':'cpu-seam','revision':'fixture','snapshot_sha256':'0'*64,'real_model_inference':False},recorder=recorder);print(json.dumps({'status':'COMPLETED','decision_status':decision['status']},sort_keys=True));return 0
 except Exception as error:print(json.dumps({'status':'FAILED','error_type':type(error).__name__,'raw_preserved':(a.output_root/'raw-output.json').is_file()},sort_keys=True));return 2
if __name__=='__main__':raise SystemExit(main())
