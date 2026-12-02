#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,doc):finalize_public_json_atomic(output_path=path,document=doc)
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-root',type=Path,required=True);p.add_argument('--h27-context',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output DQ-DEV.6.57 preexistente')
 source=json.loads((a.source_root/'manifest.json').read_text());catalogue=json.loads((a.source_root/'catalogue.json').read_text());context=json.loads(a.h27_context.read_text())
 if source.get('status')!='PREPARED_NOT_AUTHORIZED' or source.get('query_id')!='H27' or catalogue.get('contrast_ready') is not False:raise SystemExit('source incremental incompatible')
 a.output_root.mkdir(parents=True)
 for alias in ('I1','I2'):write(a.output_root/f'{alias}.request.json',json.loads((a.source_root/f'{alias}.request.json').read_text()))
 reused=catalogue['reused_perceptions'][0];perception=json.loads(Path(reused['perception_path']).read_text());projected={**perception,'image_alias':'I3','source_perception_id':perception['perception_id'],'source_perception_sha256':reused['perception_sha256']}
 projected['observations']=[{**row,'image_alias':'I3'} for row in perception['observations']];projected['perception_id']='v9d-reused-perception-sha256-'+hashlib.sha256(json.dumps(projected,sort_keys=True,separators=(',',':')).encode()).hexdigest();write(a.output_root/'I3.reused-perception.json',projected)
 associations={**catalogue['host_associations'],'I3':{key:reused[key] for key in ('candidate_alias','candidate_id','candidate_rank','candidate_score','image_id','image_sha256')}};associations['I3']['reuse_status']='schema_exact_valid_reuse';host={'schema_version':'1.0','contract_version':'dq-dev657-h27-incremental-host-v1','query_id':'H27','description_original':context['description_original'],'description_sha256':hashlib.sha256(context['description_original'].encode()).hexdigest(),'associations':associations,'ranking_sha256':'ef27a1e149d9fec21ba90bf7cf3a65718a4c7970ee7ac9d0b3bd9ecd89d8806f','candidate_count':253,'protocol':{'ground_truth_used':False,'scores_sent_to_vlm':False,'reused_perception_not_reexecuted':True,'missing_coverage_neutral':True}};write(a.output_root/'host.json',host)
 budget={'maximum_model_loads':1,'maximum_new_perception_inferences':2,'maximum_generation_inferences':1,'maximum_physical_inferences':3,'maximum_perception_tokens_each':384,'maximum_generation_tokens':384,'maximum_total_new_tokens':1152,'automatic_retries':0,'fallback':False,'batching':False}
 manifest={'schema_version':'1.0','contract_version':'dq-dev657-h27-v9d-incremental-execution-v1','status':'PREPARED_NOT_AUTHORIZED','query_id':'H27','source_manifest_sha256':sha(a.source_root/'manifest.json'),'source_catalogue_sha256':sha(a.source_root/'catalogue.json'),'host_sha256':sha(a.output_root/'host.json'),'perception_requests':[{'image_alias':alias,'sha256':sha(a.output_root/f'{alias}.request.json')} for alias in ('I1','I2')],'reused_perception_sha256':sha(a.output_root/'I3.reused-perception.json'),'execution_order':['perception:I1','perception:I2','host:combine:I3','generation:conditional'],'budget':budget,'effective_budget':{'model_loads':0,'physical_inferences':0},'question_generation_owner':'Qwen3-VL-8B','templates_permitted':False,'ground_truth_used':False};write(a.output_root/'manifest.json',manifest);print(json.dumps({'status':manifest['status'],'sha256':sha(a.output_root/'manifest.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
