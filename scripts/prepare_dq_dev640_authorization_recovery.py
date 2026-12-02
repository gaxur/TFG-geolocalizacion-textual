#!/usr/bin/env python3
"""Prepara package/profile V11 actualizado y recovery pending DQ-DEV.6.40."""
from __future__ import annotations
import argparse,hashlib,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.atomic_output_runtime import prepare_output_tree
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
SOURCE='f027f3f2b66d42b1a018f9fb412e01fadc4fedbdb71b08c82ebc539b65c5f617';RANKING='7c1f10ffcd50b2b7ff3c65a398508954e930400b4d1222250909d90e5df0f7a6'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-root',type=Path,required=True);p.add_argument('--ranking',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--future-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists() or a.future_root.exists():raise SystemExit('output DQ-DEV.6.40 existente')
 if sha(a.source_root/'manifest.json')!=SOURCE or sha(a.ranking)!=RANKING:raise SystemExit('source V9a divergente')
 a.output_root.mkdir(parents=True);package=a.output_root/'package';package.mkdir();source_package=a.source_root/'validate-package'
 for name in ('context.json','aliases.json','decision-schema.json','cache-manifest.json','request.json'):
  shutil.copyfile(source_package/name,package/name)
 profile=json.loads((source_package/'profile.json').read_text());profile.update({'profile_id':'dq-dev640-v9a-authorization-recovery','status':'PENDING_NEW_EXPLICIT_AUTHORIZATION','worker_sha256':sha(ROOT/'scripts/qwen3_vl_visual_question_worker_v11.py'),'worker_support_sha256':sha(ROOT/'research/dialoguevpr_visual_worker_v11.py'),'grounding_policy_sha256':sha(ROOT/'research/dialoguevpr_visual_v9a.py'),'outcome_policy_sha256':sha(ROOT/'src/tfg_phase0/question_policy_outcome_v2.py'),'authorization_policy_sha256':sha(ROOT/'src/tfg_phase0/visual_authorization_v9a.py')});write(package/'profile.json',profile)
 prepare_output_tree(a.future_root,(),uid=os.getuid(),gid=os.getgid(),mode=0o750)
 manifest={'schema_version':'1.0','contract_version':'dq-dev640-v9a-authorization-recovery-preparation-v1','decision':'PENDING_APPROVED_FIXTURE_SEAM','source_manifest_sha256':sha(a.source_root/'manifest.json'),'ranking_sha256':sha(a.ranking),'package':{name:sha(package/name) for name in ('context.json','aliases.json','decision-schema.json','cache-manifest.json','request.json','profile.json')},'identities':{'worker_sha256':profile['worker_sha256'],'worker_support_sha256':profile['worker_support_sha256'],'policy_sha256':profile['grounding_policy_sha256'],'outcome_policy_sha256':profile['outcome_policy_sha256'],'authorization_policy_sha256':profile['authorization_policy_sha256'],'command_generator_sha256':sha(ROOT/'scripts/dq_dev640_visual_runtime.py')},'future_root':str(a.future_root),'approved':False,'gpu_authorized':False,'maximum_calls':0,'maximum_model_loads':0,'attempt_created':False,'models_loaded':0,'physical_inferences':0,'ground_truth_used':False,'h38_h61_opened':False};write(a.output_root/'manifest.json',manifest)
 request={'schema_version':'1.0','contract_version':'dq-dev640-v9a-recovery-authorization-request-v1','status':'PENDING_NEW_EXPLICIT_AUTHORIZATION','approved':False,'gpu_authorized':False,'manifest_sha256':sha(a.output_root/'manifest.json'),'profile_sha256':sha(package/'profile.json'),'request_sha256':sha(package/'request.json'),'maximum_calls':0,'maximum_model_loads':0,'qwen_text_calls':0,'ct2l_calls':0,'qwen3_vl_calls':0,'proposed_future_limits_not_authorized':{'qwen3_vl_calls':1,'qwen3_vl_loads':1,'maximum_new_tokens':512},'automatic_retries':0,'fallback_permitted':False,'output_root':str(a.future_root),'previous_authorization_consumed_sha256':'a64ec0a920b8f2b36619d43a7d07770a0f818ebf6f2ff48d2cd75d4e8e3792be'};write(a.output_root/'authorization.request.json',request);print(json.dumps({'status':manifest['decision'],'manifest_sha256':sha(a.output_root/'manifest.json'),'profile_sha256':sha(package/'profile.json'),'request_sha256':sha(package/'request.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
