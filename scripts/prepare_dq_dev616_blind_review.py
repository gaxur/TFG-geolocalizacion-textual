#!/usr/bin/env python3
"""Prepara paquete ciego H27 ASK sin GT, coordenadas, ranks o IDs reales."""
from __future__ import annotations
import argparse,hashlib,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--run-root',type=Path,required=True);p.add_argument('--prepared-root',type=Path,required=True);p.add_argument('--validation',type=Path,required=True);p.add_argument('--cache-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('blind review output existente')
 validation=json.loads(a.validation.read_text());response=json.loads((a.run_root/'worker/response.json').read_text());aliases=json.loads((a.prepared_root/'aliases.json').read_text());cache=json.loads((a.prepared_root/'cache-manifest.json').read_text());rubric=json.loads((a.prepared_root/'review-rubric.json').read_text())
 if validation['status']!='ASK_READY_FOR_BLIND_REVIEW' or response['decision']['status']!='ask':raise SystemExit('ASK no elegible para paquete ciego')
 a.output_root.mkdir(parents=True);media=a.output_root/'media';media.mkdir();selected=[]
 for index,row in enumerate(response['decision']['selected_evidence'],1):
  alias=row['image_ref'];asset=cache['assets'][alias];source=a.cache_root/asset['logical_path'];target=media/f'V{index}.jpg';os.symlink(source,target);candidate=row['candidate_ref'];categories=sorted({aliases['osm_descriptions'][ref]['feature'] for ref in row['osm_refs']});selected.append({'view_ref':f'V{index}','image_sha256':asset['sha256'],'image_size_bytes':asset['size_bytes'],'osm_feature_categories':categories,'proxy_evidence':True,'visibility_not_claimed':True})
 package={'schema_version':'1.0','contract_version':'dq-dev616-h27-v8-blind-review-package-v1','status':'PENDING_INDEPENDENT_REVIEW','question':response['decision']['question'],'question_sha256':response['decision']['question_sha256'],'views':selected,'rubric':rubric,'blindness':{'ground_truth_visible':False,'coordinates_visible':False,'candidate_ids_visible':False,'ranking_scores_visible':False,'ranks_visible':False,'historical_results_visible':False},'scope':{'review_question_quality':True,'answer_question':False,'advance_e1':False},'run_identity':{'authorization_sha256':json.loads((a.run_root/'attempt.json').read_text())['authorization_sha256'],'response_sha256':sha(a.run_root/'worker/response.json'),'validation_sha256':sha(a.validation)}};finalize_public_json_atomic(output_path=a.output_root/'package.json',document=package);checks={'status':'READY','package_sha256':sha(a.output_root/'package.json'),'media':[{'view_ref':row['view_ref'],'sha256':sha(media/f"{row['view_ref']}.jpg")} for row in selected]};finalize_public_json_atomic(output_path=a.output_root/'manifest.json',document=checks);print(json.dumps(checks,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
