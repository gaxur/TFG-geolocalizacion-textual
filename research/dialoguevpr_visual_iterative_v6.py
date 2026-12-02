"""Adaptador de estado iterativo para decisiones V6, sin activar runtime."""
from __future__ import annotations
from typing import Any,Mapping
def turn_from_v6(decision:Mapping[str,Any],index:int)->dict[str,Any]:
 if decision.get('status')!='ask':raise ValueError('V6 turn requiere ASK')
 return {'index':index,'question':{'literal':decision['question'],'sha256':decision['question_sha256'],'origin':decision['question_origin'],'type':None,'decision_id':decision['decision_id'],'candidate_refs':list(decision['candidate_refs']),'image_refs':list(decision['image_refs']),'osm_refs':list(decision['osm_refs']),'selected_evidence':[dict(row) for row in decision['selected_evidence']]},'answer':None}
def terminal_from_v6(decision:Mapping[str,Any])->dict[str,Any]:
 if decision.get('status')!='abstained':raise ValueError('V6 terminal requiere abstención')
 return {'status':'completed','stop_reason':'visual_questioner_'+decision.get('abstention_kind','abstained'),'abstention_reason':decision.get('abstention_reason')}
