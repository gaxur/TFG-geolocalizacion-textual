#!/usr/bin/env python3
"""Materializa trayectorias fixture DQ-PILOT.12 sin modelos ni GPU."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_iterative_controller_v1 import IterativeDialogueController,IterativeRunStore,digest

def ranking(r):return {'contract_version':'simulation-ranking-v1','ground_truth_used':False,'results':[{'rank':i,'candidate_id':f'r{r}-c{i:03d}','cosine_similarity':1-i/1000-r/10000} for i in range(1,254)]}
class Interpreter:
 def interpret(self,**k):return {'contract_version':'simulation-llm-v1','text':f"round {k['round_index']} {k['accumulated_description']}",'ground_truth_used':False}
class Retriever:
 def retrieve(self,**k):return ranking(k['round_index'])
class Panel:
 def build(self,**k):
  ids=[x['candidate_id'] for x in k['reserve'][:4]];return {'contract_version':'simulation-panel-v1','status':'ready','round_index':k['round_index'],'source_ranking_sha256':digest(k['ranking']),'candidate_ids':ids,'candidates':[{'candidate_id':x} for x in ids],'images':[{'image_ref':f'I{i}','candidate_id':x} for i,x in enumerate(ids,1)],'ground_truth_used':False}
class Questioner:
 identity={'adapter_id':'simulation-questioner'}
 def generate(self,**k):return {'contract_version':'simulation-dq-v1','status':'generated','question':f'What differs in round {k["round_index"]}?','panel_sha256':digest(k['panel']),'source_ranking_sha256':k['panel']['source_ranking_sha256'],'ground_truth_used':False}
class Validator:
 identity={'adapter_id':'simulation-validator'}
 def validate(self,**k):return {'contract_version':'simulation-validation-v1','status':'valid','question':k['generation']['question'],'generation_sha256':digest(k['generation']),'panel_sha256':digest(k['panel']),'automatic_approval':False}
class Translator:
 identity={'translator_id':'simulation-local','version':'1.0','local':True}
 def translate(self,**k):return {'contract_version':'simulation-translation-v1','source_question':k['question'],'translated_question':f'¿Qué diferencia hay en la ronda {k["round_index"]}?','semantic_repair_performed':False}
def controller():return IterativeDialogueController(interpreter=Interpreter(),retriever=Retriever(),panel=Panel(),questioner=Questioner(),validator=Validator(),translator=Translator(),top_n=20)
def run(root,stop=False):
 store=IterativeRunStore.prepare(root,session_id=root.name,query_id='FIXTURE',original_description='Descripción original.',top_n=20,identities={'all':'fixtures'});c=controller();state=c.start(store)
 if stop:return c.answer(store,answer_literal='Finalizo.',user_requests_stop=True)
 for answer in ('Respuesta uno.','Respuesta dos.','Respuesta tres.'):state=c.answer(store,answer_literal=answer)
 return state
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit('output simulación preexistente')
 a.output_root.mkdir();full=run(a.output_root/'full-three-questions');early=run(a.output_root/'early-stop-after-answer-1',True)
 report={'schema_version':'1.0','contract_version':'dq-pilot12-cpu-simulation-v1','status':'CPU_SIMULATION_PASS','models_used':False,'gpu_used':False,'ground_truth_used':False,'full':{'status':full['controller_state'],'questions_asked':full['questions_asked'],'rounds':[x['round_index'] for x in full['rounds']],'final_round':full['round_index'],'stop_reason':full['stop_reason'],'state_sha256':sha(a.output_root/'full-three-questions/state.json')},'early':{'status':early['controller_state'],'questions_asked':early['questions_asked'],'rounds':[x['round_index'] for x in early['rounds']],'final_round':early['round_index'],'stop_reason':early['stop_reason'],'state_sha256':sha(a.output_root/'early-stop-after-answer-1/state.json')}}
 (a.output_root/'report.json').write_text(json.dumps(report,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'status':report['status'],'sha256':sha(a.output_root/'report.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
