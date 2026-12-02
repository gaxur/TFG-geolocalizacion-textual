#!/usr/bin/env python3
"""Reproduce una respuesta H26 con el parser corregido y difiere toda inferencia."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.dialogue_development import validate_response
from src.tfg_phase0.dialogue_en_cartographic_integration import AdaptiveEnCartographicDialogueOrchestrator
from src.tfg_phase0.dialogue_multiquery import canonical
from src.tfg_phase0.interactive_dialogue import DialoguePolicyConfig,F3EvidenceIndex
from src.tfg_phase0.interactive_dialogue_multiturn import RetrievalDeferred
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
class Deferred:
 gallery_id='madrid-50m'
 def __init__(self):self.compiled=[];self.requests=[]
 @property
 def metadata(self):return {'adapter':'h26-corrected-replay-deferred-v1','real_model_inference':False}
 def compile(self,source):self.compiled.append(source);raise RetrievalDeferred(f'Qwen EN{source.round_index} requires new authorization')
 def retrieve_full(self,**kwargs):self.requests.append(kwargs);raise RetrievalDeferred('CT2L requires new authorization')
def main():
 p=argparse.ArgumentParser();p.add_argument('--session',type=Path,required=True);p.add_argument('--turn-package',type=Path,required=True);p.add_argument('--response',type=Path,required=True);p.add_argument('--f3-bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();session=json.loads(a.session.read_text());package=json.loads(a.turn_package.read_text());response=json.loads(a.response.read_text());answer=validate_response(package,response);deferred=Deferred();policy=DialoguePolicyConfig(reserve_size=20,cluster_radius_m=75.0,minimum_hypotheses=2,minimum_supported_hypotheses=1,maximum_supported_fraction=.75,allow_qwen_question=False,enable_controlled_rewrite=False);engine=AdaptiveEnCartographicDialogueOrchestrator(retriever=deferred,compiler=deferred,evidence=F3EvidenceIndex.load_bundle(a.f3_bundle),policy=policy,max_questions=3)
 try:engine.answer(session,answer)
 except RetrievalDeferred as error:reason=str(error)
 else:raise RuntimeError('la respuesta corregida no alcanzó la frontera EN')
 if len(deferred.compiled)!=1 or deferred.requests:raise RuntimeError('replay no difirió exactamente antes de EN')
 source=deferred.compiled[0];previous_claims=session.get('claims',[]);interpretation=__import__('src.tfg_phase0.interactive_dialogue_multiturn',fromlist=['interpret_answer']).interpret_answer(answer,__import__('src.tfg_phase0.interactive_dialogue',fromlist=['QuestionIntent']).QuestionIntent('frozen-question',package['intent_family'],package['label'],(),(),(),package['question'],()),previous_claims);claim_id=f"claim-{package['turn_index']:03d}";document={'schema_version':'1.0','contract_version':'dialogue-development-h26-corrected-replay-v1','status':f'AWAITING_EN{source.round_index}_AUTHORIZATION','historical':{'session_sha256':digest(a.session),'turn_package_sha256':digest(a.turn_package),'response_sha256':digest(a.response),'unchanged':True},'query_id':'H26','turn_index':package['turn_index'],'answer_literal':answer,'answer_sha256':response['answer_sha256'],'interpretation':interpretation,'claim':{'claim_id':claim_id,'feature':package['intent_family'],'label':package['label'],'polarity':interpretation['polarity'],'active':True},'spanish_round':{'round':source.round_index,'spanish_text':source.spanish_text,'spanish_text_sha256':source.spanish_text_sha256,'available_turns':list(source.available_turns)},'inference':{'qwen_calls':0,'ct2l_calls':0,'en_generated':False,'ranking_generated':False,'deferred_reason':reason},'provenance':{'ground_truth_used':False,'references_used':False,'vlm_used':False,'h38_h61_opened':False,'parser_source_sha256':digest(ROOT/'src/tfg_phase0/interactive_dialogue_multiturn.py')}};document['replay_id']='dialogue-development-h26-corrected-replay-sha256-'+hashlib.sha256(canonical(document)).hexdigest();finalize_json_atomic(output_path=a.output,document=document);print(json.dumps({'status':document['status'],'replay_id':document['replay_id'],'spanish_text_sha256':source.spanish_text_sha256},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
