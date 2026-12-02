#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json,re
from pathlib import Path
FORM='dq-dev669-blind-two-view-form-v1';CONTRACT='dq-dev669-h37-human-review-export-v1';DECISIONS={'A_CLEAR_PERMANENT_DIFFERENCE','B_NO_SUFFICIENT_DIFFERENCE','C_INSUFFICIENT_TO_DECIDE'};ENUMS={'permanent_A':{'yes','no','uncertain'},'permanent_B':{'yes','no','uncertain'},'observable_A':{'yes','no','uncertain'},'observable_B':{'yes','no','uncertain'},'perspective_safe':{'safe','dependent','uncertain'},'may_coexist':{'yes','no','uncertain'},'uncertainty':{'low','medium','high'},'potentially_discriminative':{'yes','no','uncertain'}}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def validate(doc,package_sha):
 if doc.get('contract_version')!=CONTRACT or doc.get('form_version')!=FORM or doc.get('package_sha256')!=package_sha or doc.get('automatic_approval') is not False or 'ground_truth_used' in doc:raise ValueError('identidad/seguridad de revisión incompatible')
 if doc.get('status') not in {'draft','reviewed'} or not isinstance(doc.get('candidate_differences'),list):raise ValueError('estado/lista inválidos')
 ids=[row.get('difference_id') for row in doc['candidate_differences']]
 if any(not re.fullmatch(r'D[0-9]{2}',str(x)) for x in ids) or len(ids)!=len(set(ids)):raise ValueError('IDs de diferencias inválidos')
 for row in doc['candidate_differences']:
  for key,values in ENUMS.items():
   if row.get(key) is not None and row[key] not in values:raise ValueError(f'enum inválido: {key}')
 if doc['status']=='draft':return {'status':'VALID_DRAFT','differences':len(ids),'decision':doc.get('overall_decision')}
 if not doc.get('reviewer') or doc.get('overall_decision') not in DECISIONS or not doc.get('reviewed_at_utc'):raise ValueError('revisión final incompleta')
 if doc['overall_decision']=='A_CLEAR_PERMANENT_DIFFERENCE':
  valid=[]
  for row in doc['candidate_differences']:
   text=all(row.get(key) for key in ('evidence_A_es','evidence_B_es','same_referent_es','incompatibility_es'))
   flags=row.get('permanent_A')==row.get('permanent_B')=='yes' and row.get('observable_A')==row.get('observable_B')=='yes' and row.get('perspective_safe')=='safe' and row.get('may_coexist')=='no' and row.get('potentially_discriminative')=='yes'
   if text and flags:valid.append(row['difference_id'])
  if not valid:raise ValueError('decisión A sin diferencia bilateral completa y exclusiva')
 if doc['overall_decision'] in {'B_NO_SUFFICIENT_DIFFERENCE','C_INSUFFICIENT_TO_DECIDE'} and doc.get('notes_es') is None:raise ValueError('decisión B/C requiere nota general')
 return {'status':'VALID_REVIEWED','differences':len(ids),'decision':doc['overall_decision']}
def main():
 p=argparse.ArgumentParser();p.add_argument('--blind-root',type=Path,required=True);p.add_argument('--review',type=Path,required=True);a=p.parse_args();package_sha=sha(a.blind_root/'package.json');doc=json.loads(a.review.read_text());result=validate(doc,package_sha);print(json.dumps(result,ensure_ascii=False,sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
