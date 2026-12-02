#!/usr/bin/env python3
"""Prepara H26/E0 visual con presupuesto 512 y semántica congelada."""
from __future__ import annotations
import argparse,hashlib,json,shutil,sys
from pathlib import Path
ROOT_BOOTSTRAP=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT_BOOTSTRAP))
from scripts.run_dq_dev66_visual_docker import tree_sha
ROOT=Path(__file__).resolve().parents[1];SEMANTIC=('aliases.json','cache-manifest.json','context.json','decision-schema.json','panel.json')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def write(p,d):p.write_bytes(canonical(d)+b'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--xgrammar-site',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output existente')
 a.output_root.mkdir(parents=True)
 for name in SEMANTIC:shutil.copyfile(a.source_root/name,a.output_root/name)
 request=json.loads((a.source_root/'request.json').read_text());request['generation']={'do_sample':False,'max_new_tokens':512,'automatic_retries':0};request['request_id']='dialoguevpr-visual-question-request-sha256-'+hashlib.sha256(canonical({k:v for k,v in request.items() if k!='request_id'})).hexdigest();write(a.output_root/'request.json',request)
 old=json.loads((a.source_root/'profile.json').read_text());profile={**old,'contract_version':'dialoguevpr-qwen3-vl-visual-profile-v2','profile_id':'dq-dev67-h26-visual-json-budget-v1','request_sha256':sha(a.output_root/'request.json'),'generation':{'do_sample':False,'max_new_tokens':512,'automatic_retries':0,'attention':'sdpa','dtype':'bfloat16'},'launcher_sha256':sha(ROOT/'scripts/run_dq_dev67_visual_docker.py'),'container_supervisor_sha256':sha(ROOT/'scripts/run_dq_dev67_visual_container.py'),'cache_policy_sha256':sha(ROOT/'config/dq_dev66_triton_cache_policy.json'),'worker_sha256':sha(ROOT/'scripts/qwen3_vl_visual_question_worker_v2.py'),'worker_support_sha256':sha(ROOT/'research/dialoguevpr_visual_worker_v2.py'),'xgrammar_read_only_mounts':{name:tree_sha(a.xgrammar_site/name) for name in ('xgrammar','xgrammar-0.2.1.dist-info','tvm_ffi','apache_tvm_ffi-0.1.9.dist-info')},'runtime':{'image':'crosstext2loc-gb10:f511','image_id':'sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72','network':False,'root_read_only':True,'resources_read_only':True,'output_writable':True,'capabilities_dropped':'ALL'}};write(a.output_root/'profile.json',profile)
 auth={'schema_version':'1.0','contract_version':'dq-dev67-visual-pilot-authorization-request-v1','status':'PENDING_OPERATOR_AUTHORIZATION','approved':False,'gpu_authorized':False,'profile_sha256':sha(a.output_root/'profile.json'),'request_sha256':sha(a.output_root/'request.json'),'launcher_sha256':profile['launcher_sha256'],'container_supervisor_sha256':profile['container_supervisor_sha256'],'worker_sha256':profile['worker_sha256'],'worker_support_sha256':profile['worker_support_sha256'],'cache_policy_sha256':profile['cache_policy_sha256'],'maximum_calls':1,'maximum_new_tokens':512,'automatic_retries':0};write(a.output_root/'authorization.request.json',auth)
 source=json.loads((a.source_root/'plan.json').read_text());plan={**source,'contract_version':'dq-dev67-h26-visual-json-budget-plan-v1','status':'PREPARED_NOT_AUTHORIZED','inferences_executed':0,'runtime_correction':{'cause':'json_incomplete_at_160_tokens','maximum_new_tokens':512,'raw_output_persisted_before_parse':True,'launcher_sha256':profile['launcher_sha256'],'worker_sha256':profile['worker_sha256']},'artifacts':{name:sha(a.output_root/name) for name in (*SEMANTIC,'request.json','profile.json','authorization.request.json')}};write(a.output_root/'plan.json',plan);print(json.dumps({'status':'PREPARED_NOT_AUTHORIZED','profile_sha256':sha(a.output_root/'profile.json'),'plan_sha256':sha(a.output_root/'plan.json'),'request_sha256':sha(a.output_root/'request.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
