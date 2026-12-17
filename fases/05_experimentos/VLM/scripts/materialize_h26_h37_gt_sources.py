#!/usr/bin/env python3
"""Copia tres fuentes como bytes opacos; no deserializa GT."""
from __future__ import annotations
from importlib import import_module
import argparse,hashlib,json,os,shutil,uuid
from datetime import datetime,timezone
from pathlib import Path

rename_noreplace = import_module("fases.04_integracion_ia.DialogueVPR.dialogue_phased_runtime").rename_noreplace
EXPECTED={
 'selection.json':('results/generated/mapillary/h26-h37-calibration-v1/selection.json','6118ce8b014657eb50c14f631ac34d8df25927e33589ea3a938749707b004f2e'),
 'remote-campaign-annotations.frozen.json':('results/generated/mapillary/h26-h37-calibration-v1/remote-campaign-annotations.frozen.json','da6ffbd65297fe36812fcd4d9826c836124a5d6998ece2f29e2a7091fdb351ed'),
 'h38-h61-container-seal.json':('results/generated/mapillary/h26-h37-calibration-v1/h38-h61-container-seal.json','f6b51f12f7a22c8d9c18e30e6e00f259b88dbdfb0375587b67e556dde63210fd')}
def digest(path):
 value=hashlib.sha256()
 with path.open('rb') as stream:
  for block in iter(lambda:stream.read(1024*1024),b''):value.update(block)
 return value.hexdigest()
def copy_opaque(source,destination):
 value=hashlib.sha256();size=0
 with source.open('rb') as src,destination.open('xb') as dst:
  for block in iter(lambda:src.read(1024*1024),b''):dst.write(block);value.update(block);size+=len(block)
  dst.flush();os.fsync(dst.fileno())
 return size,value.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--original-root',type=Path,required=True);p.add_argument('--output-root',type=Path,required=True);p.add_argument('--approved-by',required=True);a=p.parse_args();original=a.original_root.resolve();output=a.output_root.absolute()
 if a.approved_by!='operator-local':raise ValueError('operador no coincide con aprobación')
 if output.exists():raise ValueError('output ya existe')
 output.parent.mkdir(parents=True,exist_ok=True);stage=output.parent/f'.{output.name}.stage-{uuid.uuid4().hex}';stage.mkdir();files=[]
 try:
  for name,(relative,expected) in EXPECTED.items():
   source=original/relative
   if source.is_symlink() or not source.is_file() or original not in source.resolve().parents:raise ValueError('fuente no regular o fuera de root')
   before=digest(source)
   if before!=expected:raise ValueError(f'hash origen divergente: {name}')
   size,copied=copy_opaque(source,stage/name);after=digest(source);destination=digest(stage/name)
   if not before==copied==after==destination==expected:raise ValueError(f'copia divergente: {name}')
   files.append({'name':name,'source_path':str(source),'destination_relative_path':name,'size_bytes':size,'source_sha256_before':before,'source_sha256_after':after,'destination_sha256':destination,'deserialized':False})
  document={'schema_version':'1.0','contract_version':'h26-h37-opaque-source-materialization-v1','status':'MATERIALIZED_BYTES_NOT_AUTHORIZED_FOR_REFERENCE_ACCESS','approved_by':a.approved_by,'materialized_at_utc':datetime.now(timezone.utc).isoformat().replace('+00:00','Z'),'source_checkout':str(original),'files':files,'total_bytes':sum(x['size_bytes'] for x in files),'controls':{'source_modified':False,'files_deserialized':0,'coordinates_read':False,'shared_container_copied':False,'h38_h61_opened':False,'metrics_computed':False,'models_executed':False}}
  (stage/'SOURCE_PROVENANCE.json').write_text(json.dumps(document,sort_keys=True,separators=(',',':'))+'\n');
  for path in stage.iterdir():
   if path.is_file():
    with path.open('rb') as handle:os.fsync(handle.fileno())
  fd=os.open(stage,os.O_RDONLY);os.fsync(fd);os.close(fd);rename_noreplace(stage,output);fd=os.open(output.parent,os.O_RDONLY);os.fsync(fd);os.close(fd);print(json.dumps({'status':document['status'],'files':len(files),'total_bytes':document['total_bytes']}));return 0
 finally:
  if stage.exists():shutil.rmtree(stage)
if __name__=='__main__':raise SystemExit(main())
