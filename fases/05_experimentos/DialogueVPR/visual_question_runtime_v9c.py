"""Builder host V9c: asociaciones deterministas y requests de una sola imagen."""
from __future__ import annotations
import hashlib
from pathlib import Path
from typing import Any,Mapping,Sequence
from research.dialoguevpr_visual_v9c import canonical,perception_prompt,perception_schema
class VisualContextBuilderV9c:
 def __init__(self,*,evidence:Sequence[Mapping[str,Any]],cache_root:Path):self.evidence=[dict(row) for row in evidence];self.cache_root=cache_root.resolve()
 def __call__(self,*,original_description:str,literal_history:Sequence[Mapping[str,Any]],ranking:Mapping[str,Any],stage:str,remaining_questions:int)->Mapping[str,Any]:
  rows=ranking.get('results',[]);by_id={row['candidate_id']:row for row in rows}
  if len(rows)!=253 or stage not in {'E0','E1','E2'}:raise ValueError('ranking/stage V9c incompatible')
  associations={};requests=[]
  for index,evidence in enumerate(self.evidence,1):
   candidate=by_id.get(evidence['candidate_id']);alias=f'I{index}'
   path=(self.cache_root/evidence['logical_path']).resolve()
   if candidate is None or self.cache_root not in path.parents or not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=evidence['image_sha256'] or path.stat().st_size!=evidence['size_bytes']:raise ValueError('asociación/evidencia V9c divergente')
   associations[alias]={'candidate_alias':f'C{index}','candidate_id':candidate['candidate_id'],'candidate_rank':candidate['rank'],'candidate_score':candidate['cosine_similarity'],'image_id':evidence['image_id'],'image_sha256':evidence['image_sha256'],'logical_path':evidence['logical_path'],'size_bytes':evidence['size_bytes']}
   prompt=perception_prompt(alias);requests.append({'schema_version':'1.0','contract_version':'dialoguevpr-v9c-perception-request-v1','image_alias':alias,'image_sha256':evidence['image_sha256'],'prompt':prompt,'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'schema':perception_schema()})
  ranking_sha=hashlib.sha256(canonical(ranking)).hexdigest()
  def associate(perceptions):
   from research.dialoguevpr_visual_v9c import associate_perceptions
   return associate_perceptions(associations=associations,perceptions=perceptions)
  return {'ranking_sha256':ranking_sha,'requests':requests,'associations':associations,'associate':associate,'public_context':{'stage':stage,'remaining_questions':remaining_questions,'ranking_sha256':ranking_sha,'candidate_count':253,'image_count':len(requests),'ground_truth_used':False,'ranking_modified':False,'scores_sent_to_vlm':False}}
