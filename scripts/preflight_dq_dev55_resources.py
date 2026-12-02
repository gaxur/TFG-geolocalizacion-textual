#!/usr/bin/env python3
"""Gate stable-swap-v2 tras detener Atlas; no carga modelos ni CUDA."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_dialogue_v3_visual_worker_smoke import collect_stable_swap_samples
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def compute():
 out=subprocess.run(['nvidia-smi','--query-compute-apps=pid,process_name,used_memory','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True,timeout=15).stdout;return [x.strip() for x in out.splitlines() if x.strip()]
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 if a.output.exists():raise ValueError('preflight ya existe')
 before=compute();ollama=subprocess.run(['ollama','ps'],capture_output=True,text=True,timeout=15);ollama_safe=ollama.returncode==0 and len(ollama.stdout.splitlines())<=1;samples=collect_stable_swap_samples(count=5,interval_seconds=2);first,last=samples[0],samples[-1];d={k:last['vmstat'][k]-first['vmstat'][k] for k in first['vmstat']};ram=[x['system']['ram_available_bytes'] for x in samples];reasons=[]
 if before or any(x['compute_processes'] for x in samples):reasons.append('compute_process_present')
 if not ollama_safe:reasons.append('ollama_not_empty')
 if min(ram)<40*1024**3 or max(ram)-min(ram)>1024**3:reasons.append('ram_stability_failed')
 if any(x['memory_pressure'].get('status')!='VERIFIED' or x['memory_pressure'][kind]['avg10']>=.10 for x in samples for kind in ('some','full')):reasons.append('memory_pressure_failed')
 if any(d[k]!=0 for k in ('pswpin','pswpout','pgscan_direct','pgsteal_direct','oom_kill')):reasons.append('active_swap_reclaim_or_oom')
 stopped=subprocess.run(['docker','inspect','-f','{{.State.Status}}','f8d9f5e13bd5','01465c8a4c70','c924cd13ecd6'],capture_output=True,text=True,timeout=15);containers_stopped=stopped.returncode==0 and stopped.stdout.split()==['exited','exited','exited']
 if not containers_stopped:reasons.append('authorized_containers_not_stopped')
 doc={'schema_version':'1.0','contract_version':'dq-dev55-resource-preflight-v1','status':'PASS' if not reasons else 'BLOCKED','recorded_at_utc':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),'memory_policy':'stable-swap-v2','authorized_containers_stopped':containers_stopped,'compute_processes_before':before,'ollama_safe':ollama_safe,'samples':samples,'gate':{'passed':not reasons,'blocking_reasons':reasons,'deltas':d,'diagnostic_major_fault_delta':d.get('pgmajfault'),'ram_available_min_bytes':min(ram),'ram_available_max_bytes':max(ram),'ram_span_bytes':max(ram)-min(ram)},'gpu_capacity_total_free':'NOT_VERIFIED_GB10_UNIFIED_MEMORY','models_loaded':False,'cuda_initialized':False,'ct2l_calls':0};finalize_json_atomic(output_path=a.output,document=doc);print(json.dumps({'status':doc['status'],'reasons':reasons,'preflight_sha256':sha(a.output)}));return 0 if not reasons else 2
if __name__=='__main__':raise SystemExit(main())
