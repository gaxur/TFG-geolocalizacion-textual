#!/usr/bin/env python3
"""Materializa ES(q,t) desde preguntas frozen y respuestas humanas revisadas."""
from __future__ import annotations
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
from src.tfg_phase0.dialogue_spanish_accumulation import build_from_packages
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--questions',type=Path,required=True);p.add_argument('--human-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();questions=json.loads(a.questions.read_text());human=json.loads(a.human_package.read_text());qhash=digest(a.questions);hhash=digest(a.human_package);query_ids=[x['query_id'] for x in questions.get('queries',[])]
 if query_ids!=[x.get('query_id') for x in human.get('submissions',[])]:raise ValueError('conjuntos u orden de consultas divergentes')
 artifacts=[build_from_packages(questions,human,query_id,question_package_sha256=qhash,human_package_sha256=hhash) for query_id in query_ids];document={'schema_version':'1.0','contract_version':'dialogue-spanish-accumulation-bundle-v1','status':'prepared_for_en_cartographic','question_package_sha256':qhash,'human_package_sha256':hhash,'query_order':query_ids,'artifacts':artifacts,'provenance':{'models_used':False,'rankings_used':False,'ground_truth_used':False,'english_chaining_used':False}};finalize_json_atomic(output_path=a.output,document=document);print(json.dumps({'status':document['status'],'queries':len(artifacts),'output':str(a.output)}));return 0
if __name__=='__main__':raise SystemExit(main())
