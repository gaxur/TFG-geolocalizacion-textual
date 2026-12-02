"""Selección híbrida experimental con grounding y auditoría determinista."""
from __future__ import annotations
import hashlib,json,re,unicodedata
from typing import Any,Mapping,Sequence
from .interactive_dialogue import DialoguePolicyConfig,FEATURE_TERMS,QUESTION_LABELS,SPECIFICITY,QuestionIntent,SpatialHypothesis

POLICY='deterministic-grounded-hybrid-v1'
def _fold(value):return ''.join(c for c in unicodedata.normalize('NFKD',value.casefold()) if not unicodedata.combining(c))
def _tokens(value):return set(re.findall(r'[a-z0-9]+',_fold(value)))
def _sha(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def select_hybrid_question(description:str,hypotheses:Sequence[SpatialHypothesis],config:DialoguePolicyConfig,*,used_intent_keys:Sequence[str]=(),blocked_features:Sequence[str]=(),reliable_heading_available:bool=False)->dict[str,Any]:
 used=set(used_intent_keys);blocked=set(blocked_features);tokens=_tokens(description);options=[]
 by_feature={}
 for hypothesis in hypotheses:
  for feature in hypothesis.features:
   if not feature.ambiguous:by_feature.setdefault(feature.feature,[]).append((hypothesis,feature))
 for feature in sorted(QUESTION_LABELS):
  key=f'closed_presence:{feature}';supported=by_feature.get(feature,[]);supported_ids=sorted({x[0].hypothesis_id for x in supported});unknown=sorted(x.hypothesis_id for x in hypotheses if x.hypothesis_id not in supported_ids);fraction=len(supported_ids)/len(hypotheses) if hypotheses else 0;reason=None
  if feature=='intersection':reason='unsupported_f3_semantics'
  elif key in used:reason='already_used'
  elif feature in blocked:reason='blocked_after_unknown'
  elif tokens & {_fold(x) for x in FEATURE_TERMS[feature]}:reason='already_present_in_human_text'
  elif len(hypotheses)<config.minimum_hypotheses:reason='insufficient_hypotheses'
  elif len(supported_ids)<config.minimum_supported_hypotheses:reason='insufficient_supported_hypotheses'
  elif not unknown:reason='no_unknown_hypotheses'
  elif fraction>config.maximum_supported_fraction:reason='supported_fraction_exceeded'
  refs=sorted({ref for _,value in supported for ref in value.source_refs});balance=min(len(supported_ids),len(unknown))/len(hypotheses) if hypotheses else 0;rank_weight=sum(1/x[0].best_rank for x in supported);utility=(1,balance,rank_weight,len(refs),SPECIFICITY[feature],key)
  options.append({'intent_key':key,'question_type':'closed_presence','feature':feature,'status':'discarded' if reason else 'eligible','discard_reason':reason,'supported_hypothesis_ids':supported_ids,'unknown_hypothesis_ids':unknown,'evidence_refs':refs,'utility':list(utility)})
 mentioned=[feature for feature in sorted(FEATURE_TERMS) if tokens & {_fold(x) for x in FEATURE_TERMS[feature]} and feature in by_feature and feature not in blocked]
 for i,left in enumerate(mentioned):
  for right in mentioned[i+1:]:
   key=f'open_spatial:{left}|{right}';reason='already_used' if key in used else None;utility=(2,0,0,len(by_feature[left])+len(by_feature[right]),SPECIFICITY[left]+SPECIFICITY[right],key);options.append({'intent_key':key,'question_type':'open_spatial','feature':f'{left}|{right}','status':'discarded' if reason else 'eligible','discard_reason':reason,'supported_hypothesis_ids':sorted({x[0].hypothesis_id for x in by_feature[left]+by_feature[right]}),'unknown_hypothesis_ids':[],'evidence_refs':sorted({ref for _,v in by_feature[left]+by_feature[right] for ref in v.source_refs}),'utility':list(utility)})
 cue=re.search(r'\b(a mi derecha|a mi izquierda|delante de mi|detras de mi|enfrente|al fondo)\b',_fold(description))
 heading=re.search(r'\b(?:miro|orientad[oa])\s+(?:hacia\s+)?(?:el\s+)?(norte|sur|este|oeste)\b',_fold(description))
 if cue:
  key='clarification:observer_heading:'+hashlib.sha256(cue.group(0).encode()).hexdigest();reason='already_used' if key in used else 'observer_heading_already_explicit' if heading else 'not_answerable_from_image_without_heading_metadata' if not reliable_heading_available else None;options.append({'intent_key':key,'question_type':'clarification','feature':'observer_heading','status':'discarded' if reason else 'eligible','discard_reason':reason,'supported_hypothesis_ids':[],'unknown_hypothesis_ids':[],'evidence_refs':[],'human_span':cue.group(0),'utility':[1,0,0,1,0,key]})
 eligible=[x for x in options if x['status']=='eligible'];selected=max(eligible,key=lambda x:tuple(x['utility'])) if eligible else None
 intent=None
 if selected:
  if selected['question_type']=='closed_presence':question=f"Sin cambiar de posición, ¿puedes ver {QUESTION_LABELS[selected['feature']]}? Responde con tus propias palabras según lo que observes."
  elif selected['question_type']=='open_spatial':
   left,right=selected['feature'].split('|');question=f"Si puedes observar {QUESTION_LABELS[left]} y {QUESTION_LABELS[right]}, ¿cómo están situados uno respecto del otro? Describe solo lo que observas o indica que no puedes comprobarlo."
  else:question=f"Para interpretar «{selected['human_span']}», ¿hacia qué dirección estabas mirando? Si no lo sabes, indícalo."
  identity={'policy':POLICY,'intent_key':selected['intent_key'],'question':question,'refs':selected['evidence_refs']};intent=QuestionIntent('question-intent-sha256-'+_sha(identity),selected['feature'],QUESTION_LABELS.get(selected['feature'],selected['feature']),tuple(selected['supported_hypothesis_ids']),tuple(selected['unknown_hypothesis_ids']),tuple(selected['evidence_refs']),question,tuple(selected['utility'][:-1]))
 return {'schema_version':'1.0','contract_version':'dialogue-question-selection-audit-v1','policy_version':POLICY,'used_intent_keys':sorted(used),'blocked_features':sorted(blocked),'options':options,'selected_intent_key':selected['intent_key'] if selected else None,'selected_question_type':selected['question_type'] if selected else None,'selected_intent':intent}
