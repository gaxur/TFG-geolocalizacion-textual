#!/usr/bin/env python3
"""Auditoría read-only de stable-swap-v1 y presión reciente para H26."""
from __future__ import annotations
import argparse,fcntl,json,os,re,stat,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_dialogue_v3_visual_worker_smoke import MAXIMUM_PSI_AVG10,MAXIMUM_RAM_DROP_BYTES,MINIMUM_RAM_BYTES,evaluate_memory_gate,memory_pressure,vmstat_counters
from scripts.run_qwen3_vl_8b_memory_smoke import atomic_write_json,compute_processes,system_memory
EXTRA=("pgscan_kswapd","pgsteal_kswapd")
BLOCKING_VMSTAT = ("pswpin", "pswpout", "pgscan_direct", "pgsteal_direct", "oom_kill")
DIAGNOSTIC_VMSTAT = ("pgmajfault",)
WORKER_UNIT = re.compile(r"atlas-dq56-[0-9a-f-]+\.service")
CONTAINER_MARKERS = ("dq-pilot", "crosstext2loc", "dialogue-worker")
WORKER_MARKERS = (
    b"run_dq_pilot17_generic_worker.py", b"run_dq_pilot20_resident_worker.py",
    b"qwen_e0_worker.py", b"exhaustive_ct2l_worker.py",
)

def observe_pipeline():
    """Read the shared lease and inference processes without acquiring a StageLease."""
    lease = ROOT / ".runtime" / "stagelease"
    proof = {"lease_free": False, "workers": {}, "running_pipeline_containers": [], "worker_pids": []}
    try:
        info = lease.lstat()
        if lease.resolve() != lease or not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
            raise ValueError("StageLease no verificable")
        with os.fdopen(os.open(lease / "lease.lock", os.O_RDONLY | os.O_NOFOLLOW), "rb") as lock:
            fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            proof["lease_free"] = not os.path.lexists(lease / "owner.json")
        user_cgroups = Path(f"/sys/fs/cgroup/user.slice/user-{os.getuid()}.slice")
        if not user_cgroups.is_dir():
            raise ValueError("Árbol de cgroups de usuario no verificable")
        def fail_walk(error):
            raise error
        for parent, names, _ in os.walk(user_cgroups, onerror=fail_walk):
            for name in names:
                if WORKER_UNIT.fullmatch(name):
                    group = Path(parent) / name
                    try:
                        events = dict(line.split() for line in (group / "cgroup.events").read_text().splitlines())
                        proof["workers"][str(group)] = {"populated": int(events["populated"])}
                    except FileNotFoundError:
                        if group.exists():
                            raise
        containers = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}\t{{.Image}}"],
            capture_output=True, text=True, check=True, timeout=2,
        )
        proof["running_pipeline_containers"] = [
            row for row in containers.stdout.splitlines()
            if any(marker in row.casefold() for marker in CONTAINER_MARKERS)
        ]
        for path in Path("/proc").glob("[0-9]*/cmdline"):
            try:
                args = path.read_bytes().split(b"\0")[1:]
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                continue
            if any(arg.endswith(WORKER_MARKERS) for arg in args):
                proof["worker_pids"].append(int(path.parent.name))
        proof["verified"] = True
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        proof.update(verified=False, error=str(error))
    return proof

def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def extra():
 wanted=set(EXTRA);return {key:int(value) for key,value in (line.split() for line in Path('/proc/vmstat').read_text().splitlines()) if key in wanted}
def swap_processes():
 rows=[]
 for path in Path('/proc').iterdir():
  if not path.name.isdigit():continue
  try:
   fields={line.split(':',1)[0]:line.split(':',1)[1].strip() for line in (path/'status').read_text().splitlines() if ':' in line};value=int(fields.get('VmSwap','0 kB').split()[0])*1024
   if value:rows.append({'pid':int(path.name),'name':fields.get('Name'),'uid':fields.get('Uid','').split()[0],'swap_bytes':value,'rss_bytes':int(fields.get('VmRSS','0 kB').split()[0])*1024})
  except (FileNotFoundError,PermissionError,ProcessLookupError):pass
 return sorted(rows,key=lambda row:row['swap_bytes'],reverse=True)
def ollama_status():
 result=subprocess.run(['ollama','ps'],capture_output=True,text=True,timeout=10)
 return 'no_model_resident' if result.returncode==0 and len(result.stdout.splitlines())<=1 else 'model_resident_or_unverified'
def evaluate_extended_window(rows):
 required=BLOCKING_VMSTAT + DIAGNOSTIC_VMSTAT;extra_required=EXTRA;reasons=[]
 if len(rows)!=31:reasons.append('extended_sample_count_invalid')
 if any(key not in row['vmstat'] for row in rows for key in required) or any(key not in row['extra_vmstat'] for row in rows for key in extra_required):reasons.append('memory_metrics_missing')
 first,last=rows[0],rows[-1];deltas={key:last['vmstat'].get(key,0)-first['vmstat'].get(key,0) for key in required};extra_deltas={key:last['extra_vmstat'].get(key,0)-first['extra_vmstat'].get(key,0) for key in extra_required};active=sorted(key for key,value in {**deltas,**extra_deltas}.items() if value!=0)
 if any(deltas[key] != 0 for key in BLOCKING_VMSTAT):reasons.append('mandatory_counter_activity')
 if any(extra_deltas.values()):reasons.append('kswapd_reclaim_activity')
 psi_verified=all(row['memory_pressure'].get('status')=='VERIFIED' for row in rows);psi_max={kind:max((row['memory_pressure'].get(kind) or {}).get('avg10',float('inf')) for row in rows) for kind in ('some','full')}
 if not psi_verified or any(value>=MAXIMUM_PSI_AVG10 for value in psi_max.values()):reasons.append('memory_pressure_not_safe_or_unverified')
 ram=[row['system']['ram_available_bytes'] for row in rows];ram_min=min(ram);ram_max=max(ram);ram_span=ram_max-ram_min
 if ram_min<MINIMUM_RAM_BYTES or ram_span>MAXIMUM_RAM_DROP_BYTES:reasons.append('ram_stability_failed')
 gpu_safe=all(not row['compute_processes'] for row in rows)
 if not gpu_safe:reasons.append('foreign_compute_process_present')
 if any("pipeline" in row for row in rows):
  pipeline_clear = all(
   (proof := row.get("pipeline", {})).get("verified") and proof["lease_free"]
   and not proof["running_pipeline_containers"] and not proof["worker_pids"]
   and all(worker["populated"] == 0 for worker in proof["workers"].values())
   for row in rows
  )
  if not pipeline_clear:reasons.append('stagelease_or_residual_worker_not_clear')
 ollama_safe=all(row['ollama_status']=='no_model_resident' for row in rows)
 if not ollama_safe:reasons.append('ollama_status_not_safe_or_unverified')
 return {'status':'MEMORY_WINDOW_STABLE' if not reasons else 'MEMORY_WINDOW_UNSTABLE','passed':not reasons,'blocking_reasons':reasons,'sample_count':len(rows),'expected_sample_count':31,'interval_seconds':2,'nominal_duration_seconds':60,'mandatory_deltas':{key:deltas[key] for key in BLOCKING_VMSTAT},'diagnostic_major_fault_delta':deltas['pgmajfault'],'kswapd_deltas':extra_deltas,'active_counters':active,'psi_avg10_max':psi_max,'ram_available_min_bytes':ram_min,'ram_available_max_bytes':ram_max,'ram_span_bytes':ram_span,'gpu_safe_all_samples':gpu_safe,'ollama_safe_all_samples':ollama_safe,'swap_occupancy_is_not_automatic_failure':True}
def main():
 p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--samples',type=int,default=10);p.add_argument('--interval-seconds',type=float,default=2);p.add_argument('--extended-60s',action='store_true');a=p.parse_args();rows=[]
 if a.extended_60s and (a.samples!=31 or a.interval_seconds!=2):raise ValueError('ventana extendida exige 31 muestras cada 2 segundos')
 start=time.monotonic()
 for index in range(a.samples):
  if a.extended_60s:time.sleep(max(0, start + index*a.interval_seconds - time.monotonic()))
  elapsed=time.monotonic()-start
  rows.append({'index':index+1,'recorded_at_utc':now(),'system':system_memory(),'memory_pressure':memory_pressure(),'vmstat':vmstat_counters(),'extra_vmstat':extra(),'compute_processes':compute_processes(),'ollama_status':ollama_status()})
  if a.extended_60s:
   rows[-1].update(elapsed_seconds=elapsed, pipeline=observe_pipeline())
  elif index<a.samples-1:
   time.sleep(a.interval_seconds)
 gate=evaluate_memory_gate(policy='stable-swap-v2' if a.extended_60s else 'stable-swap',host_compute_process_count=len(rows[0]['compute_processes']),host_ollama_status=rows[0]['ollama_status'],samples=rows[:5]) if len(rows)>=5 else None;first,last=rows[0],rows[-1];deltas={key:last['vmstat'][key]-first['vmstat'][key] for key in first['vmstat']};extra_deltas={key:last['extra_vmstat'][key]-first['extra_vmstat'][key] for key in first['extra_vmstat']};processes=[] if a.extended_60s else swap_processes();extended=evaluate_extended_window(rows) if a.extended_60s else None;status=extended['status'] if extended else 'READ_ONLY_AUDIT_COMPLETE';doc={'schema_version':'1.0','contract_version':'h26-extended-memory-window-v1' if extended else 'h26-stable-swap-diagnostic-v1','status':status,'samples':rows,'interval_seconds':a.interval_seconds,'observed_span_seconds':last['elapsed_seconds']-first['elapsed_seconds'] if a.extended_60s else (a.samples-1)*a.interval_seconds,'full_window_deltas':deltas,'full_window_extra_deltas':extra_deltas,'stable_swap_first_five_gate':gate,'extended_evaluation':extended,'swap_processes':{'count':len(processes),'total_bytes':sum(row['swap_bytes'] for row in processes),'top':processes[:40]},'oom_events':{'vmstat_delta':deltas.get('oom_kill'),'kernel_journal_query':'not_repeated_in_this_window','dmesg_access':'permission_denied'},'interpretation':{'swap_occupancy_is_not_itself_gate_failure':True,'direct_reclaim_is_gate_failure':deltas.get('pgscan_direct',0)!=0 or deltas.get('pgsteal_direct',0)!=0,'swap_io_is_gate_failure':deltas.get('pswpin',0)!=0 or deltas.get('pswpout',0)!=0,'major_fault_is_gate_failure':not a.extended_60s and deltas.get('pgmajfault',0)!=0,'oom_is_gate_failure':deltas.get('oom_kill',0)!=0,'kswapd_activity_is_extended_window_failure':bool(extended and any(extended['kswapd_deltas'].values()))},'host_modified':False,'models_executed':False,'cuda_initialized':False,'authorizations_created':False,'attempt_002_prepared':False,'h38_h61_opened':False};atomic_write_json(a.output,doc);print(json.dumps({'status':doc['status'],'deltas':deltas,'extra_deltas':extra_deltas,'output':str(a.output)},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
