#!/usr/bin/env python3
"""Materializa sidecar H26-H37 autorizado; no calcula métricas."""
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.config import load_region_config
from src.tfg_phase0.f4_validation import load_verified_f1_50m
from src.tfg_phase0.h26_h37_reference_access import consume_and_publish
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('validate-only','execute'),required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--materialized-root',type=Path,required=True);p.add_argument('--catalog',type=Path,default=ROOT/'data/processed/catalog/manifest-50m.json');p.add_argument('--region-config',type=Path,default=ROOT/'config/madrid.yaml');p.add_argument('--output',type=Path,required=True);a=p.parse_args();auth=json.loads(a.authorization.read_text());catalog=load_verified_f1_50m(a.catalog,load_region_config(a.region_config))
 if a.mode=='validate-only':
  if auth.get('status')!='PENDING_OPERATOR_AUTHORIZATION' or auth.get('approved') is not False or a.output.exists():raise ValueError('validate-only requiere autorización pending y output ausente')
  import hashlib;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
  if sha(a.materialized_root/'manifest.json')!=auth.get('materialization_manifest_sha256'):raise ValueError('manifest materializado divergente')
  print(json.dumps({'status':'REFERENCE_ACCESS_VALIDATION_PASS_NO_SOURCE_DESERIALIZATION','catalog_candidates':len(catalog.candidates),'files_deserialized':0,'coordinates_read':False,'metrics_computed':False}));return 0
 sidecar=consume_and_publish(authorization_path=a.authorization,materialized_root=a.materialized_root,catalog=catalog,output=a.output);print(json.dumps({'status':sidecar['status'],'records':len(sidecar['records']),'metrics_computed':False}));return 0
if __name__=='__main__':raise SystemExit(main())
