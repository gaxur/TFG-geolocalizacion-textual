"""Contratos CPU del piloto semántico pareado FreeText v1/v2."""
from __future__ import annotations
import hashlib,inspect,json
from pathlib import Path
from typing import Any,Mapping
from src.tfg_phase0.dialogue_freetext_v1 import build_freetext_prompt
from src.tfg_phase0.dialogue_freetext_v2 import build_strict_prompt,validate_semantic_fidelity
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha_bytes(v):return hashlib.sha256(v).hexdigest()
def sha(path):return sha_bytes(path.read_bytes())
BUILDERS={'freetext_v1':build_freetext_prompt,'freetext_v2':build_strict_prompt}
def build_schedule(dataset:Mapping[str,Any],randomization:Mapping[str,Any])->dict[str,Any]:
 records={x['input_id']:x for x in dataset['records']};alloc={x['input_id']:x for x in randomization['allocation']};groups={('freetext_v1','group0'):[],('freetext_v2','group0'):[],('freetext_v2','group1'):[],('freetext_v1','group1'):[]}
 for input_id in dataset['input_order']:
  order=alloc[input_id]['execution_order'];group='group0' if order==['freetext_v1','freetext_v2'] else 'group1'
  for arm in order:groups[(arm,group)].append(input_id)
 load_order=[('freetext_v1','group0'),('freetext_v2','group0'),('freetext_v2','group1'),('freetext_v1','group1')];attempts=[];ordinal=0;loads=[]
 for load_ordinal,key in enumerate(load_order,1):
  jobs=[]
  for within,input_id in enumerate(groups[key],1):
   ordinal+=1;record=records[input_id];prompt=BUILDERS[key[0]](record['transcript']);attempt={'global_attempt_ordinal':ordinal,'load_ordinal':load_ordinal,'within_load_ordinal':within,'opaque_case_id':alloc[input_id]['opaque_case_id'],'input_id':input_id,'source_kind':record['source_kind'],'arm':key[0],'transcript_sha256':record['transcript_sha256'],'prompt_sha256':sha_bytes(prompt.encode()),'attempt_id':f"semantic:{randomization['plan_id']}:{alloc[input_id]['opaque_case_id']}:{key[0]}:{ordinal:03d}"};attempts.append(attempt);jobs.append(attempt['attempt_id'])
  loads.append({'load_ordinal':load_ordinal,'arm':key[0],'group':key[1],'attempt_ids':jobs})
 assert ordinal==24 and len({x['attempt_id'] for x in attempts})==24 and sum(x['arm']=='freetext_v1' for x in attempts)==12 and sum(x['arm']=='freetext_v2' for x in attempts)==12
 return {'schema_version':'1.0','contract_version':'dialogue-freetext-semantic-pilot-schedule-v1','plan_id':randomization['plan_id'],'load_count':4,'attempt_count':24,'loads':loads,'attempts':attempts}
def validate_package(root:Path)->dict[str,Any]:
 manifest=json.loads((root/'manifest.json').read_text());dataset=json.loads((root/'input_dataset.json').read_text());plan=json.loads((root/'experiment_plan.json').read_text());randomization=json.loads((root/'randomization_manifest.json').read_text());authorization=json.loads((root/'AUTHORIZATION_REQUEST.json').read_text())
 assert dataset['input_count']==12 and dataset['human_input_count']==10 and dataset['synthetic_input_count']==2 and not dataset['h27_included'];assert sha(root/'input_dataset.json')==plan['input_dataset_sha256']==authorization['input_manifest_sha256'];assert sha(root/'experiment_plan.json')==authorization['plan_sha256'];assert sha(root/'randomization_manifest.json')==plan['randomization_manifest_sha256']==authorization['randomization_manifest_sha256']
 for arm,builder in BUILDERS.items():
  frozen=plan['arms'][arm];module_path=Path(frozen['module']);assert sha(module_path)==frozen['source_file_sha256'];assert sha_bytes(inspect.getsource(builder).encode())==frozen['callable_source_sha256'];assert sha_bytes(builder('{TRANSCRIPT}').encode())==frozen['prompt_template_sha256']
 schedule=build_schedule(dataset,randomization);return {'manifest':manifest,'dataset':dataset,'plan':plan,'randomization':randomization,'authorization':authorization,'schedule':schedule,'verifier_source_sha256':sha(Path('src/tfg_phase0/dialogue_freetext_v2.py')),'verifier_callable_sha256':sha_bytes(inspect.getsource(validate_semantic_fidelity).encode())}
