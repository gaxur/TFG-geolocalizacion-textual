#!/usr/bin/env python3
"""Comprueba CVG-Text Git dentro de F511 sin GPU, Torch o modelos."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.append_jsonl_checkpoint import finalize_json_atomic
IMAGE='crosstext2loc-gb10:f511';IMAGE_ID='sha256:0775ff6757f13f28c9950eff2d2ee6a2bf9f8f6bb465e2946453dce8f1caff72';EXPECTED='6910d2747a94fbe985309bde60cd4732bcbbf50f';SAFE='/workspace/resources/external/CVG-Text'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def run_preflight(*,project_root:Path,output:Path,executor=subprocess.run,expected_commit:str=EXPECTED):
 if output.exists():raise ValueError('preflight output ya existe')
 command=['docker','run','--rm','--network','none','--read-only','--tmpfs','/tmp:rw,noexec,nosuid,size=64m','-e','HOME=/tmp','-e','GIT_CONFIG_COUNT=1','-e','GIT_CONFIG_KEY_0=safe.directory','-e',f'GIT_CONFIG_VALUE_0={SAFE}','-v',f'{project_root.resolve()}:/workspace/resources:ro','-w','/workspace/project','--entrypoint','git',IMAGE,'-C',SAFE,'rev-parse','HEAD'];started=time.perf_counter();result=executor(command,capture_output=True,text=True,timeout=30);commit=result.stdout.strip();doc={'schema_version':'1.0','contract_version':'dq-dev53-cvg-git-preflight-v1','status':'PASS' if result.returncode==0 and commit==expected_commit else 'FAIL','recorded_at_utc':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),'image':IMAGE,'image_id':IMAGE_ID,'command':command,'safe_directory':SAFE,'global_git_config_modified':False,'wildcard_safe_directory_used':False,'returncode':result.returncode,'stdout':result.stdout,'stdout_sha256':hashlib.sha256(result.stdout.encode()).hexdigest(),'stderr':result.stderr,'stderr_sha256':hashlib.sha256(result.stderr.encode()).hexdigest(),'duration_ms':(time.perf_counter()-started)*1000,'observed_commit':commit,'expected_commit':expected_commit,'commit_matches':commit==expected_commit,'gpu_requested':False,'torch_imported':False,'cuda_initialized':False,'models_loaded':False,'network_used':False};finalize_json_atomic(output_path=output,document=doc);return doc
def main():
 p=argparse.ArgumentParser();p.add_argument('--project-root',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
 doc=run_preflight(project_root=a.project_root,output=a.output);print(json.dumps({'status':doc['status'],'returncode':doc['returncode'],'commit':doc['observed_commit'],'output_sha256':sha(a.output)}));return 0 if doc['status']=='PASS' else 2
if __name__=='__main__':raise SystemExit(main())
