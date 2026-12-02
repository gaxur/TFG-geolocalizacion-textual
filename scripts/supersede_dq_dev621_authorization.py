#!/usr/bin/env python3
"""Supersede autorización no consumida tras corrección pre-execution del runner."""
from __future__ import annotations
import argparse,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.public_json_artifact import finalize_public_json_atomic
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
def main():
 p=argparse.ArgumentParser();p.add_argument('--source-authorization',type=Path,required=True);p.add_argument('--campaign-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);a=p.parse_args()
 if a.output_root.exists() or (a.campaign_root/'runs').exists() or (a.campaign_root/'campaign-run.json').exists():raise SystemExit('source consumida o output existente')
 source=json.loads(a.source_authorization.read_text())
 if source['status']!='OPERATOR_AUTHORIZED' or source['approved'] is not True or source['gpu_authorized'] is not True or source['manifest_sha256']!=sha(a.campaign_root/'manifest.json'):raise SystemExit('source incompatible')
 corrected={**source,'contract_version':'dq-dev621-v7-campaign-authorization-v2','approved_at_utc':now(),'execution_supervisor_sha256':sha(Path(__file__).with_name('run_dq_dev621_visual_campaign.py')),'supersedes_unconsumed_authorization_sha256':sha(a.source_authorization),'supersession_reason':'pre_execution_pythonpath_bootstrap_fix_no_attempt_created'};a.output_root.mkdir(parents=True);finalize_public_json_atomic(output_path=a.output_root/'authorization.approved.json',document=corrected);print(json.dumps({'status':'AUTHORIZED_NOT_CONSUMED','sha256':sha(a.output_root/'authorization.approved.json')},sort_keys=True));return 0
if __name__=='__main__':raise SystemExit(main())
