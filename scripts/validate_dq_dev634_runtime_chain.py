#!/usr/bin/env python3
"""Valida comandos efectivos CT2L/V10 y la cadena contractual sin inferencias."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.dq_dev634_docker_runtime import ct2l_command,visual_command
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
QWEN='be46bc4136ad9431672c36602f36b0f0307783b6fa0f8f10e07f268ba95b2992'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run(command):
 started=time.perf_counter();result=subprocess.run(command,capture_output=True,text=True,timeout=120);return result,(time.perf_counter()-started)*1000
def main():
 p=argparse.ArgumentParser();p.add_argument('--seam-root',type=Path,required=True);p.add_argument('--artifact-root',type=Path,required=True);p.add_argument('--resources',type=Path,required=True);p.add_argument('--clip',type=Path,required=True);p.add_argument('--cache',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--xgrammar-site',type=Path,required=True);p.add_argument('--qwen-output',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():raise SystemExit('validation DQ-DEV.6.34 existente')
 plan=json.loads((a.artifact_root/'plan.json').read_text());auth=json.loads((a.artifact_root/'authorization.request.json').read_text());q=json.loads(a.qwen_output.read_text());root=a.seam_root
 checks={'qwen_sha':sha(a.qwen_output)==QWEN,'qwen_real':q.get('model',{}).get('real_model_inference') is True,'qwen_text_match':q.get('text_sha256')==hashlib.sha256(q.get('text','').encode()).hexdigest(),'authorization_pending':auth.get('approved') is False and auth.get('gpu_authorized') is False and auth.get('maximum_calls')==0 and auth.get('maximum_model_loads')==0,'ct2l_request_match':json.loads((root/'ct2l/request.json').read_text()).get('text_sha256')==q.get('text_sha256'),'fixture_marked':plan['visual']['fixture_not_real_h28_e0'] is True}
 if not all(checks.values()):raise SystemExit('prechecks DQ-DEV.6.34 fallidos')
 ct=ct2l_command(mode='validate',request=root/'ct2l/request.json',output=root/'ct2l/ranking.validate-must-not-exist.json',resources=a.resources,clip=a.clip);cr,ct_ms=run(ct)
 vl=visual_command(mode='validate',package=root/'visual/package',authorization=root/'visual/authorization.request.json',output_root=root/'visual',cache=a.cache,model=a.model,xgrammar_site=a.xgrammar_site);vr,vl_ms=run(vl)
 checks.update({'ct2l_returncode':cr.returncode==0,'ct2l_marker':'DQ_DEV634_CT2L_DOCKER_PREFLIGHT_PASS' in cr.stdout,'ct2l_no_output':not (root/'ct2l/ranking.validate-must-not-exist.json').exists(),'visual_returncode':vr.returncode==0,'visual_marker':'VALIDATION_PASS' in vr.stdout,'visual_no_output':not (root/'visual/worker').exists(),'commands_no_gpu':'--gpus' not in ct and '--gpus' not in vl})
 decision={'schema_version':'1.0','contract_version':'dq-dev634-validate-only-question-policy-decision-v1','action':'ABSTAIN','reason':'VALIDATE_ONLY_NO_MODEL_DECISION','question':None,'fixture_only':True,'not_h28_model_output':True,'raw':None,'telemetry':{'ct2l_models_loaded':0,'ct2l_retrievals':0,'visual_models_loaded':0,'visual_inferences':0},'lineage':{'qwen_output_sha256':sha(a.qwen_output),'ct2l_request_sha256':sha(root/'ct2l/request.json'),'ranking_fixture_sha256':plan['visual']['fixture_ranking_sha256'],'visual_request_sha256':sha(root/'visual/package/request.json')}};finalize_public_json_atomic(output_path=root/'validate-only-decision.fixture.json',document=decision)
 report={'schema_version':'1.0','contract_version':'dq-dev634-docker-runtime-chain-validation-v1','status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'commands':{'ct2l':ct,'visual':vl},'ct2l':{'duration_ms':ct_ms,'stdout':cr.stdout[-16384:],'stderr':cr.stderr[-16384:]},'visual':{'duration_ms':vl_ms,'stdout':vr.stdout[-16384:],'stderr':vr.stderr[-16384:]},'fixture_decision_sha256':sha(root/'validate-only-decision.fixture.json'),'models_loaded':0,'physical_inferences':0,'ct2l_retrievals':0,'questions_generated':0,'authorization_consumed':False,'limitations':['ranking_fixture_not_real_H28_E0','validate_only_decision_not_model_output','qwen_E0_reused_without_inference']};finalize_public_json_atomic(output_path=a.output,document=report);print(json.dumps({'status':report['status'],'validation_sha256':sha(a.output)},sort_keys=True));return 0 if report['status']=='PASS' else 2
if __name__=='__main__':raise SystemExit(main())
