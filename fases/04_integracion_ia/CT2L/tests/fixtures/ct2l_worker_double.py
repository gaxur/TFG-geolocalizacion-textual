#!/usr/bin/env python3
import argparse,json,os,sys,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--scenario',required=True);p.add_argument('--request',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--candidate-ids',type=Path,required=True);a=p.parse_args();req=json.loads(a.request.read_text());ids=json.loads(a.candidate_ids.read_text())
if a.scenario=='pre_model_failure':print('pre-model failure',file=sys.stderr);raise SystemExit(1)
if a.scenario=='model_init_failure':print('MODEL_INIT_STARTED\nmodel init failure',file=sys.stderr);raise SystemExit(1)
if a.scenario=='nonzero_no_stderr':raise SystemExit(7)
if a.scenario=='interrupted':os.kill(os.getpid(),2)
if a.scenario=='missing_output':raise SystemExit(0)
if a.scenario=='partial_output':a.output.write_text('{');raise SystemExit(0)
rows=[{'rank':i+1,'candidate_id':cid,'latitude':40.0,'longitude':-3.0,'cosine_similarity':1-(i/300)} for i,cid in enumerate(ids)]
if a.scenario=='short_ranking':rows=rows[:-1]
if a.scenario=='divergent_universe':rows[-1]={**rows[-1],'candidate_id':'divergent'}
doc={'call_id':req['call_id'],'candidate_count':len(rows),'results':rows};a.output.write_text(json.dumps(doc,sort_keys=True)+'\n')
