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
 cmd=['docker','run','--rm','--user',f'{os.getuid()}:{os.getgid()}']+([] if validate else ['--gpus','all'])+['--network','none','--read-only','--cap-drop','ALL'];cmd+=tmpfs_arguments()+environment_arguments()+['-e','PYTHONPATH=/workspace/code','-v',f'{ROOT.resolve()}:/workspace/code:ro','-v',f'{a.campaign_root.resolve()}:/campaign:ro','-v',f'{a.authorization.resolve()}:/authorization/authorization.json:ro','-v',f'{a.images.resolve()}:/authorized-images:ro','-v',f'{a.model.resolve()}:/model:ro','-v',f'{a.output_root.resolve()}:/run-output:rw','-w','/workspace/code','--entrypoint','python',IMAGE,'/workspace/code/scripts/qwen3_vl_v9d_incremental_worker.py','--campaign-root','/campaign','--authorization','/authorization/authorization.json','--authorized-images','/authorized-images','--model-root','/model','--output-root','/run-output/worker']
 if validate:cmd+=['--validate-only']
 return cmd
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate','execute'),required=True);p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--preflight',type=Path,required=True);p.add_argument('--images',type=Path,required=True);p.add_argument('--model',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args();auth=json.loads(a.authorization.read_text());pre=json.loads(a.preflight.read_text())
 if auth.get('manifest_sha256')!=sha(a.campaign_root/'manifest.json') or auth.get('worker_sha256')!=sha(ROOT/'scripts/qwen3_vl_v9d_incremental_worker.py') or auth.get('authorization_consumed') is not False or pre.get('status')!='PASS':raise SystemExit('autorización/preflight DQ-DEV.6.57 incompatible')
 if processes():raise SystemExit('GPU ocupada antes de DQ-DEV.6.57')
 if a.output_root.exists():raise SystemExit('output DQ-DEV.6.57 preexistente')
 a.output_root.mkdir(parents=True);cmd=command(a,a.mode=='validate')
 if a.mode=='validate':
  r=subprocess.run(cmd,capture_output=True,text=True);a.output_root.rmdir();print(r.stdout.strip() or r.stderr.strip());return r.returncode
 atomic(a.output_root/'attempt.json',{'schema_version':'1.0','contract_version':'dq-dev657-attempt-v1','authorization_sha256':sha(a.authorization),'authorization_id':auth['authorization_id'],'campaign_sha256':sha(a.campaign_root/'manifest.json'),'preflight_sha256':sha(a.preflight),'authorization_consumed':True,'maximum_model_loads':1,'maximum_physical_inferences':3,'reused_perception_inferences':0,'automatic_retries':0});started=time.perf_counter();proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);snaps=[]
 while proc.poll() is None:
  snaps.append({'elapsed_ms':(time.perf_counter()-started)*1000,'processes':processes()})
  if time.perf_counter()-started>480:proc.kill();break
  time.sleep(1)
 out,err=proc.communicate();worker=a.output_root/'worker';outcome=json.loads((worker/'outcome.json').read_text()) if (worker/'outcome.json').is_file() else None;telemetry=json.loads((worker/'telemetry.json').read_text()) if (worker/'telemetry.json').is_file() else None;observed=[x for s in snaps for x in s['processes']];count=len(telemetry.get('inferences',[])) if telemetry else 0;valid=proc.returncode==0 and outcome is not None and count in {2,3};doc={'schema_version':'1.0','contract_version':'dq-dev657-supervisor-v1','status':'COMPLETED' if valid else 'FAILED_NO_RETRY','returncode':proc.returncode,'duration_ms':(time.perf_counter()-started)*1000,'stdout':out[-8192:],'stderr':err[-8192:],'outcome':outcome,'physical_inferences_observed':count,'reused_perceptions':telemetry.get('reused_perceptions',0) if telemetry else 0,'model_loads_observed':telemetry.get('model_loads',0) if telemetry else 0,'telemetry_sha256':sha(worker/'telemetry.json') if telemetry else None,'gpu_monitor':{'sample_count':len(snaps),'maximum_reported_memory_mib':max((int(x['used_memory_mib']) for x in observed if x['used_memory_mib'].isdigit()),default=None),'snapshots':snaps},'automatic_retries':0,'fallback':False,'ct2l_calls':0,'ground_truth_used':False};atomic(a.output_root/'supervisor.json',doc);print(json.dumps({'status':doc['status'],'physical_inferences':count,'outcome_status':outcome.get('status') if outcome else None,'sha256':sha(a.output_root/'supervisor.json')},sort_keys=True));return 0 if valid else 2
if __name__=='__main__':raise SystemExit(main())
