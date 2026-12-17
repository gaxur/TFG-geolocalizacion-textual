#!/usr/bin/env python3
"""Materializador sucesor compatible con remote-mapillary-campaign-v2."""
from __future__ import annotations
from importlib import import_module
import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
from src.tfg_phase0.config import load_region_config
from src.tfg_phase0.f4_validation import load_verified_f1_50m

consume_and_publish_v2 = import_module("fases.05_experimentos.Evaluacion_factorial.h26_h37_reference_access_v2").consume_and_publish_v2
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate-only','execute'),required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--materialized-root',type=Path,required=True);p.add_argument('--catalog',type=Path,default=ROOT/'data/processed/catalog/manifest-50m.json');p.add_argument('--region-config',type=Path,default=ROOT/'config/madrid.yaml');p.add_argument('--output',type=Path,required=True);a=p.parse_args();auth=json.loads(a.authorization.read_text());catalog=load_verified_f1_50m(a.catalog,load_region_config(a.region_config))
 if a.mode=='validate-only':
  if auth.get('status')!='PENDING_OPERATOR_AUTHORIZATION' or auth.get('approved') is not False or a.output.exists():raise ValueError('validate-only sucesor requiere pending/output ausente')
  if hashlib.sha256((a.materialized_root/'manifest.json').read_bytes()).hexdigest()!=auth.get('materialization_manifest_sha256'):raise ValueError('materialización divergente')
  if auth.get('predecessor_manifest_sha256')!='cd1b8cc4e97a88f34108999446a9905bae6e1334462dd77d702f11c2d9b03f37' or auth.get('predecessor_authorization_consumed') is not True:raise ValueError('linaje sucesor divergente')
  print(json.dumps({'status':'REFERENCE_SIDECAR_SUCCESSOR_VALIDATION_PASS_NO_SOURCE_DESERIALIZATION','catalog_candidates':len(catalog.candidates),'files_deserialized':0,'metrics_computed':False}));return 0
 sidecar=consume_and_publish_v2(authorization_path=a.authorization,materialized_root=a.materialized_root,catalog=catalog,output=a.output);print(json.dumps({'status':sidecar['status'],'records':len(sidecar['records']),'metrics_computed':False}));return 0
if __name__=='__main__':raise SystemExit(main())
