#!/usr/bin/env python3
"""CLI genérica DQ-DEV.2 para answer, retrieval y paired; sin modelos embebidos."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dialogue_transition_runner_dqdev2 import DialogueTransitionError,TransitionStore,execute_answer,execute_paired,execute_retrieval


class FakeCompiler:
    def __init__(self):self.calls=[]
    def compile(self,*,call,spanish_source):self.calls.append(call.call_id);text='EN '+spanish_source['spanish_text'];return {'call_id':call.call_id,'query_id':f"{call.query_id}-E{call.round_index}",'text':text,'text_sha256':__import__('hashlib').sha256(text.encode()).hexdigest(),'source_spanish_sha256':spanish_source['spanish_text_sha256'],'real_model_inference':False}
class FakeRetriever:
    def __init__(self):self.calls=[]
    def retrieve(self,*,call,query_id,text,language):
        self.calls.append(call.call_id);return {'call_id':call.call_id,'query_id':query_id,'gallery_id':'madrid-50m','ranking_method':'exhaustive_cosine','results':[{'rank':i,'candidate_id':f'c{i:03d}','latitude':40+i/10000,'longitude':-3-i/10000,'cosine_similarity':1-i/300} for i in range(1,254)],'real_model_inference':False}
class ArtifactCompiler:
    def __init__(self,root):self.root=root
    def compile(self,*,call,spanish_source):return self._load(call)
    def _load(self,call):
        value=json.loads((self.root/f'{call.call_id}.json').read_text())
        if value.get('call_id')!=call.call_id:raise DialogueTransitionError('artefacto compiler pertenece a otra call')
        return value
class ArtifactRetriever(ArtifactCompiler):
    def retrieve(self,*,call,query_id,text,language):return self._load(call)
def load(path):return json.loads(path.read_text())
def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('answer','retrieval','paired'));p.add_argument('--plan',type=Path,required=True);p.add_argument('--station-root',type=Path,required=True);p.add_argument('--ports',choices=('fake','external-artifact'),required=True);p.add_argument('--artifact-root',type=Path);p.add_argument('--authorization',type=Path,action='append',default=[]);p.add_argument('--session',type=Path);p.add_argument('--turn-package',type=Path);p.add_argument('--response',type=Path);p.add_argument('--spanish-source',type=Path);p.add_argument('--accumulation',type=Path);a=p.parse_args();plan=load(a.plan)
    if a.ports=='fake' and plan.get('execution_profile')!='test_fake':raise ValueError('puertos fake requieren plan test_fake')
    compiler=FakeCompiler() if a.ports=='fake' else ArtifactCompiler(a.artifact_root);retriever=FakeRetriever() if a.ports=='fake' else ArtifactRetriever(a.artifact_root);store=TransitionStore(a.station_root);auths={load(path)['call']['call_key']:load(path) for path in a.authorization}
    if a.mode=='answer':
        if not all((a.session,a.turn_package,a.response,a.spanish_source)):raise ValueError('answer requiere inputs completos')
        result=execute_answer(plan=plan,parent_state=load(a.session),turn_package=load(a.turn_package),response=load(a.response),spanish_source=load(a.spanish_source),store=store)
    elif a.mode=='retrieval':
        if len(auths)!=1:raise ValueError('retrieval requiere una autorización')
        result=execute_retrieval(plan=plan,authorization=next(iter(auths.values())),retriever=retriever,store=store)
    else:
        if a.accumulation is None:raise ValueError('paired requiere accumulation')
        result=execute_paired(plan=plan,accumulation=load(a.accumulation),authorizations=auths,compiler=compiler,literal_retriever=retriever,en_retriever=retriever,store=store)
    print(json.dumps({'status':result['status'],'transition_id':result['transition_id'],'executed_calls':result['executed_calls'],'recovered_calls':result['recovered_calls'],'result':str(a.station_root/'transition-result.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
