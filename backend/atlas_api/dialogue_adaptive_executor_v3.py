"""Ejecutor v3 aislado para remediación P0; no reemplaza al ejecutor v2."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Mapping
from backend.atlas_api.dialogue_adaptive_executor import AdaptiveDialogueExecutor
from backend.atlas_api.dialogue_sessions import canonical
from src.tfg_phase0.dialogue_answer_parser_v3 import materialize_references_v3,parse_structured_answer_v3,render_observation_v3,render_relation_v3,semantic_merge_v3

class AdaptiveDialogueExecutorV3(AdaptiveDialogueExecutor):
    policy_id='post-final-answer-retrieval-v3';parser_policy='deterministic-structured-answer-v3';question_policy='deterministic-grounded-hybrid-v1';maximum_calls=4
    @property
    def identity(self):
        base=super().identity;root=Path(__file__).resolve().parents[2];base.update({'adaptive_executor_v3_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'answer_observation_parser_v3_sha256':hashlib.sha256((root/'src/tfg_phase0/dialogue_answer_parser_v3.py').read_bytes()).hexdigest(),'adaptive_policy_v3_sha256':hashlib.sha256((root/'config/interactive_dialogue_adaptive_v3.json').read_bytes()).hexdigest()});return base
    def start(self,*,query_id,description,session_root):
        value=super().start(query_id=query_id,description=description,session_root=session_root);value['contract_version']='atlas-dialogue-scientific-state-v3';value['policy_id']=self.policy_id;value['parser_policy']=self.parser_policy;value['corrections']=[];value['reference_materializations']=[];return value
    def _query_document(self,state):
        included=[];omitted=[];text=state['description_es'];seen=set()
        for item in [*state['observations'],*state.get('relations',[])]:
            rendered=(render_relation_v3(item) if 'predicate' in item else render_observation_v3(item)) if item.get('active',True) else None
            if not rendered:continue
            signature=hashlib.sha256(rendered.casefold().encode()).hexdigest();item_id=item.get('observation_id',item.get('relation_id'))
            if signature in seen:omitted.append({'item_id':item_id,'reason':'semantic_duplicate'});continue
            if len(text)+1+len(rendered)<=2400:text+=' '+rendered;included.append(item_id);seen.add(signature)
            else:omitted.append({'item_id':item_id,'reason':'character_budget'})
        return {'contract_version':'dialogue-adaptive-query-v3','text':text,'text_sha256':hashlib.sha256(text.encode()).hexdigest(),'character_count':len(text),'budget_characters':2400,'included_item_ids':included,'omitted_items':omitted,'original_preserved':text.startswith(state['description_es'])}
    def answer(self,*,state:Mapping[str,Any],answer,answer_kind,session_root):
        value=json.loads(json.dumps(state));turn=value['turns'][-1];parsed=parse_structured_answer_v3(answer,intent_feature=turn['question']['feature'].split('|')[0],intent_label=turn['question']['label'],submitted_kind=answer_kind,previous_observations=value['observations'])
        if parsed['dialogue_act']=='stop':turn['answer']={'literal':answer,'sha256':hashlib.sha256(answer.encode()).hexdigest(),'answer_kind':answer_kind,'structured_parse':parsed};value['answers'].append(turn['answer']);value['status']='completed';value['stop_reason']='human_requested_stop';return value
        merge=semantic_merge_v3(value['description_es'],value['observations'],parsed['observations']);parsed,merge,id_map=materialize_references_v3(parsed,merge,observation_offset=len(value['observations']),relation_offset=len(value['relations']));turn['answer']={'literal':answer,'sha256':hashlib.sha256(answer.encode()).hexdigest(),'answer_kind':answer_kind,'structured_parse':parsed};value['answers'].append(turn['answer']);accepted=[]
        value['merge_decisions'].append({'turn_index':turn['index'],'decisions':merge['decisions']});value['reference_materializations'].append({'turn_index':turn['index'],'id_map':id_map})
        for observation in merge['observations']:
            superseded=observation.get('supersedes')
            if superseded:
                matches=[x for x in value['observations'] if x.get('active',True) and x.get('observation_id')==superseded]
                if len(matches)!=1:observation['query_eligible']=False;observation['exclusion_reason']='unresolvable_correction_target'
                else:matches[0]['active']=False;matches[0]['superseded_by']=observation['observation_id']
            observation['round']=turn['index'];value['observations'].append(observation)
            if observation.get('query_eligible'):accepted.append(observation)
        for relation in parsed.get('relations',[]):
            relation['round']=turn['index'];relation['merge_status']='new' if relation.get('query_eligible') else 'uncertain';value['relations'].append(relation)
            if relation.get('query_eligible'):accepted.append(relation)
        value['corrections'].extend(parsed.get('corrections',[]))
        if parsed['dialogue_act']=='unobservable':value['blocked_features'].append(turn['question']['feature'].split('|')[0])
        self._validate_references(value);final_answer=len(value['turns'])>=self.max_questions
        if accepted:
            round_index=len(value['rounds']);query=self._query_document(value);es=query['text'];en=self._qwen(query_id=value['query_id'],round_index=round_index,spanish_text=es,root=session_root);ranking=self._ct2l(query_id=value['query_id'],round_index=round_index,english=en,root=session_root);value['rounds'].append({'round':round_index,'es':es,'es_sha256':hashlib.sha256(es.encode()).hexdigest(),'query_construction':query,'en':en,'ranking':ranking,'ranking_sha256':hashlib.sha256(canonical(ranking)).hexdigest(),'source_answer_turn':turn['index']})
        if final_answer:value['status']='completed';value['stop_reason']='max_questions_reached_after_final_retrieval' if accepted else 'max_questions_reached_no_new_information';value['final_ranking_round']=value['rounds'][-1]['round'];return value
        self._question(value);return value
    def _validate_references(self,state):
        ids={x['observation_id'] for x in state['observations']};active=[x for x in state['observations'] if x.get('active',True)]
        for relation in state['relations']:
            if relation.get('query_eligible') and (relation['subject'].get('observation_id') not in ids or relation['object'].get('observation_id') not in ids):raise ValueError('relación con referencia no resuelta')
        for correction in state['corrections']:
            if correction['previous_observation_id'] not in ids or correction['new_observation_id'] not in ids:raise ValueError('corrección con referencia no resuelta')
        for category in {x['entity']['category'] for x in active}:
            directions={x.get('relative_direction') for x in active if x['entity']['category']==category and x.get('relative_direction')}
            if 'left' in directions and 'right' in directions:raise ValueError('direcciones opuestas activas')
