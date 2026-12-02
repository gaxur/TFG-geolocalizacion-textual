"""Ejecutor experimental con respuestas libres, selector híbrido y E3 opcional."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,Mapping
from src.tfg_phase0.dialogue_answer_parser import parse_structured_answer,render_observation_for_query,render_relation_for_query,semantic_merge
from src.tfg_phase0.dialogue_hybrid_questions import select_hybrid_question
from src.tfg_phase0.interactive_dialogue import cluster_ranked_candidates
from .dialogue_executor import SequentialDialogueExecutor
from .dialogue_sessions import canonical

class AdaptiveDialogueExecutor(SequentialDialogueExecutor):
    policy_id='post-final-answer-retrieval-v1';parser_policy='deterministic-structured-answer-v1';question_policy='deterministic-grounded-hybrid-v1';maximum_calls=4
    @property
    def identity(self):
        base=super().identity;root=Path(__file__).resolve().parents[2];base.update({'adaptive_executor_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'answer_observation_parser_sha256':hashlib.sha256((root/'src/tfg_phase0/dialogue_answer_parser.py').read_bytes()).hexdigest(),'hybrid_question_selector_sha256':hashlib.sha256((root/'src/tfg_phase0/dialogue_hybrid_questions.py').read_bytes()).hexdigest(),'adaptive_policy_sha256':hashlib.sha256((root/'config/interactive_dialogue_adaptive.json').read_bytes()).hexdigest()});return base
    def _query_document(self,state):
        included=[];omitted=[];text=state['description_es'];seen=set()
        for observation in [*state['observations'],*state.get('relations',[])]:
            rendered=(render_relation_for_query(observation) if 'predicate' in observation else render_observation_for_query(observation)) if observation.get('active',True) else None
            if not rendered:continue
            signature=hashlib.sha256(rendered.casefold().encode()).hexdigest();item_id=observation.get('observation_id',observation.get('relation_id'))
            if signature in seen:omitted.append({'item_id':item_id,'reason':'semantic_duplicate'});continue
            if len(text)+1+len(rendered)<=2400:text+=' '+rendered;included.append(item_id);seen.add(signature)
            else:omitted.append({'item_id':item_id,'reason':'character_budget'})
        return {'contract_version':'dialogue-adaptive-query-v1','text':text,'text_sha256':hashlib.sha256(text.encode()).hexdigest(),'character_count':len(text),'budget_characters':2400,'included_observation_ids':included,'omitted_observations':omitted,'original_preserved':text.startswith(state['description_es'])}
    def _query(self,state):return self._query_document(state)['text']
    def _question(self,state):
        ranking=state['rounds'][-1]['ranking'];hypotheses=cluster_ranked_candidates(ranking,self.evidence,reserve_size=self.policy.reserve_size,radius_m=self.policy.cluster_radius_m);selection=select_hybrid_question(self._query(state),hypotheses,self.policy,used_intent_keys=[x['question']['intent_key'] for x in state['turns']],blocked_features=state['blocked_features'],reliable_heading_available=False);intent=selection.pop('selected_intent');state['question_selections'].append(selection)
        if intent is None:state['status']='completed';state['stop_reason']='no_discriminative_question';return
        qtype=selection['selected_question_type'];text=intent.deterministic_question;state['turns'].append({'index':len(state['turns'])+1,'question':{'question_type':qtype,'intent_key':selection['selected_intent_key'],'feature':intent.feature,'label':intent.label,'question':text,'question_sha256':hashlib.sha256(text.encode()).hexdigest()},'answer':None})
    def start(self,*,query_id,description,session_root):
        en=self._qwen(query_id=query_id,round_index=0,spanish_text=description,root=session_root);ranking=self._ct2l(query_id=query_id,round_index=0,english=en,root=session_root);state={'contract_version':'atlas-dialogue-scientific-state-v2','policy_id':self.policy_id,'parser_policy':self.parser_policy,'question_policy':self.question_policy,'status':'awaiting_answer','stop_reason':None,'query_id':query_id,'description_es':description,'observations':[],'relations':[],'merge_decisions':[],'blocked_features':[],'answers':[],'turns':[],'question_selections':[],'rounds':[{'round':0,'es':description,'es_sha256':hashlib.sha256(description.encode()).hexdigest(),'en':en,'ranking':ranking,'ranking_sha256':hashlib.sha256(canonical(ranking)).hexdigest()}]};self._question(state);return state
    def answer(self,*,state:Mapping[str,Any],answer,answer_kind,session_root):
        value=json.loads(json.dumps(state));turn=value['turns'][-1];parsed=parse_structured_answer(answer,intent_feature=turn['question']['feature'].split('|')[0],intent_label=turn['question']['label'],submitted_kind=answer_kind,previous_observations=value['observations']);turn['answer']={'literal':answer,'sha256':hashlib.sha256(answer.encode()).hexdigest(),'answer_kind':answer_kind,'structured_parse':parsed};value['answers'].append(turn['answer'])
        if parsed['dialogue_act']=='stop':value['status']='completed';value['stop_reason']='human_requested_stop';return value
        merge=semantic_merge(value['description_es'],value['observations'],parsed['observations']);accepted=[]
        value['merge_decisions'].append({'turn_index':turn['index'],'decisions':merge['decisions']})
        for observation in merge['observations']:
            superseded=observation.get('supersedes')
            if superseded:
                for previous in value['observations']:
                    if previous.get('observation_id')==superseded:previous['active']=False;previous['superseded_by']=observation['observation_id']
            observation['round']=turn['index'];observation['observation_id']=f"observation-{len(value['observations'])+1:03d}";value['observations'].append(observation)
            if observation['query_eligible']:accepted.append(observation)
        for relation in parsed.get('relations',[]):
            relation['round']=turn['index'];relation['relation_id']=f"relation-{len(value['relations'])+1:03d}";relation['merge_status']='new' if relation.get('query_eligible') else 'uncertain';value['relations'].append(relation)
            if relation.get('query_eligible'):accepted.append(relation)
        if parsed['dialogue_act']=='unobservable':value['blocked_features'].append(turn['question']['feature'].split('|')[0])
        final_answer=len(value['turns'])>=self.max_questions
        if accepted:
            round_index=len(value['rounds']);query=self._query_document(value);es=query['text'];en=self._qwen(query_id=value['query_id'],round_index=round_index,spanish_text=es,root=session_root);ranking=self._ct2l(query_id=value['query_id'],round_index=round_index,english=en,root=session_root);value['rounds'].append({'round':round_index,'es':es,'es_sha256':hashlib.sha256(es.encode()).hexdigest(),'query_construction':query,'en':en,'ranking':ranking,'ranking_sha256':hashlib.sha256(canonical(ranking)).hexdigest(),'source_answer_turn':turn['index']})
        if final_answer:value['status']='completed';value['stop_reason']='max_questions_reached_after_final_retrieval' if accepted else 'max_questions_reached_no_new_information';value['final_ranking_round']=value['rounds'][-1]['round'];return value
        self._question(value);return value
