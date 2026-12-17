#!/usr/bin/env python3
"""Ejecuta campaña CT2L secuencial, una llamada por consulta y stop-on-failure."""
from __future__ import annotations
import argparse,json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def main():
 p=argparse.ArgumentParser();p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--resource-preflight',type=Path,required=True);p.add_argument('--resource-root',type=Path,required=True);p.add_argument('--clip-weights',type=Path,required=True);a=p.parse_args();derived=json.loads((a.campaign_root/'derived-authorizations.json').read_text())
 if derived['status']!='AUTHORIZED_NOT_CONSUMED' or derived['maximum_calls']!=6 or derived['automatic_retries']!=0:raise SystemExit('derived authorizations incompatible')
 results=[]
 for row in derived['records']:
  output=Path(row['output_root']);command=[sys.executable,str(ROOT/'scripts/run_dq_dev53_ct2l_adapter.py'),'--plan',row['plan_path'],'--authorization',row['authorization_path'],'--resource-preflight',str(a.resource_preflight),'--resource-root',str(a.resource_root),'--clip-weights',str(a.clip_weights),'--output-root',str(output)];started=time.perf_counter();result=subprocess.run(command,capture_output=True,text=True);record={'query_id':row['query_id'],'call_id':row['call_id'],'returncode':result.returncode,'duration_ms':(time.perf_counter()-started)*1000,'stdout':result.stdout[-4096:],'stderr':result.stderr[-4096:],'ranking_exists':(output/'ranking.json').is_file(),'supervisor_exists':(output/'supervisor.json').is_file()};results.append(record)
  if result.returncode:break
 summary={'schema_version':'1.0','contract_version':'dq-dev620-ct2l-campaign-run-v1','status':'SUCCEEDED' if len(results)==6 and all(x['returncode']==0 for x in results) else 'FAILED_STOP_NO_RETRY','records':results,'automatic_retries':0,'calls_started':len(results)};(a.campaign_root/'campaign-run.json').write_text(json.dumps(summary,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'status':summary['status'],'calls_started':len(results)},sort_keys=True));return 0 if summary['status']=='SUCCEEDED' else 1
if __name__=='__main__':raise SystemExit(main())
