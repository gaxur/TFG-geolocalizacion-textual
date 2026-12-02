#!/usr/bin/env python3
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,time
from pathlib import Path
from scripts.dq_dev622_environment import environment_arguments,tmpfs_arguments
from scripts.run_dq_dev622_visual_campaign import atomic
ROOT=Path(__file__).resolve().parents[1];IMAGE='qwen3-vl-dialogue-worker:xgrammar-0.2.1-d1141-v1'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def processes():
 r=subprocess.run(['nvidia-smi','--query-compute-apps=pid,process_name,used_memory','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True);out=[]
 for line in r.stdout.splitlines():
  f=[x.strip() for x in line.split(',')]
  if len(f)==3 and f[0]:out.append({'pid':f[0],'process_name':f[1],'used_memory_mib':f[2]})
 return out
def command(a,validate=False):
 cmd=['docker','run','--rm','--user',f'{os.getuid()}:{os.getgid()}']+([] if validate else ['--gpus','all'])+['--network','none','--read-only','--cap-drop','ALL'];cmd+=tmpfs_arguments()+environment_arguments()+['-e','PYTHONPATH=/workspace/code','-v',f'{ROOT.resolve()}:/workspace/code:ro','-v',f'{(a.preparation_root/"package").resolve()}:/pilot:ro','-v',f'{a.authorization.resolve()}:/authorization/authorization.json:ro','-v',f'{a.images.resolve()}:/authorized-images:ro','-v',f'{a.model.resolve()}:/model:ro','-v',f'{a.output_root.resolve()}:/run-output:rw','-w','/workspace/code','--entrypoint','python',IMAGE,'/workspace/code/scripts/qwen3_vl_visual_question_worker_v12.py','--profile','/pilot/profile.json','--authorization','/authorization/authorization.json','--root','/pilot','--authorized-images','/authorized-images','--model-root','/model','--output-root','/run-output/worker']
 if validate:cmd+=['--validate-only']
 return cmd
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate','execute'),required=True);p.add_argument('--preparation-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--images',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args();auth=json.loads(a.authorization.read_text());pre=json.loads(a.preflight.read_text());package=a.preparation_root/'package'
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('query_id')!='H31' or auth.get('profile_sha256')!=sha(package/'profile.json') or auth.get('request_sha256')!=sha(package/'request.json') or auth.get('worker_sha256')!=sha(ROOT/'scripts/qwen3_vl_visual_question_worker_v12.py') or auth.get('policy_sha256')!=sha(ROOT/'research/dialoguevpr_visual_v9b.py') or auth.get('authorization_consumed') is not False or pre.get('status')!='PASS':raise SystemExit('autorización/preflight H31 incompatible')
 if processes():raise SystemExit('GPU ocupada antes de H31')
 if a.output_root.exists():raise SystemExit('output H31 preexistente')
 a.output_root.mkdir(parents=True);cmd=command(a,a.mode=='validate')
 if a.mode=='validate':
  r=subprocess.run(cmd,capture_output=True,text=True);a.output_root.rmdir();print(r.stdout.strip() or r.stderr.strip());return r.returncode
 atomic(a.output_root/'attempt.json',{'schema_version':'1.0','contract_version':'dq-dev650-h31-attempt-v1','authorization_sha256':sha(a.authorization),'authorization_id':auth['authorization_id'],'preparation_manifest_sha256':sha(a.preparation_root/'manifest.json'),'preflight_sha256':sha(a.preflight),'authorization_consumed':True,'automatic_retries':0});started=time.perf_counter();proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);snaps=[]
 while proc.poll() is None:
  snaps.append({'elapsed_ms':(time.perf_counter()-started)*1000,'processes':processes()})
  if time.perf_counter()-started>300:proc.kill();break
  time.sleep(1)
 out,err=proc.communicate();worker=a.output_root/'worker';outcome=json.loads((worker/'outcome.json').read_text()) if (worker/'outcome.json').is_file() else None;observed=[x for s in snaps for x in s['processes']];doc={'schema_version':'1.0','contract_version':'dq-dev650-h31-supervisor-v1','status':'COMPLETED' if outcome and outcome.get('final_outcome') in {'PUBLISHED_ASK','STOP','ABSTAIN','VALIDATION_REJECTED'} else 'FAILED_NO_RETRY','returncode':proc.returncode,'duration_ms':(time.perf_counter()-started)*1000,'stdout':out[-8192:],'stderr':err[-8192:],'final_outcome':outcome.get('final_outcome') if outcome else None,'outcome_sha256':sha(worker/'outcome.json') if outcome else None,'raw_preserved':(worker/'raw-output.json').is_file(),'gpu_monitor':{'sample_count':len(snaps),'maximum_reported_memory_mib':max((int(x['used_memory_mib']) for x in observed if x['used_memory_mib'].isdigit()),default=None),'snapshots':snaps},'automatic_retries':0,'fallback':False,'ct2l_calls':0,'ground_truth_used':False};atomic(a.output_root/'supervisor.json',doc);print(json.dumps({'status':doc['status'],'final_outcome':doc['final_outcome'],'sha256':sha(a.output_root/'supervisor.json')},sort_keys=True));return 0 if doc['status']=='COMPLETED' else 2
if __name__=='__main__':raise SystemExit(main())
