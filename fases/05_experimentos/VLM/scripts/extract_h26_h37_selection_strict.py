#!/usr/bin/env python3
"""Extrae development tras autorización; nunca lee más allá de H37 por diseño."""
from __future__ import annotations
from importlib import import_module
import argparse,json
from pathlib import Path

h26_h37_isolation = import_module("fases.05_experimentos.Evaluacion_factorial.h26_h37_isolation")
extract_prefix = h26_h37_isolation.extract_prefix
isolated_document = h26_h37_isolation.isolated_document
def main():
 p=argparse.ArgumentParser();p.add_argument('--container',type=Path,required=True);p.add_argument('--seal',type=Path,required=True);p.add_argument('--authorization',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();auth=json.loads(a.authorization.read_text())
 if auth.get('status')!='OPERATOR_AUTHORIZED' or auth.get('approved') is not True or auth.get('allow_read_h26_h37_reference_values') is not True or auth.get('h38_h61_permitted') is not False:raise ValueError('autorización de lectura development ausente')
 import hashlib;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 if auth.get('seal_sha256')!=sha(a.seal) or auth.get('container_path')!=str(a.container):raise ValueError('seal/ruta no autorizados')
 metadata,references,audit=extract_prefix(a.container);document=isolated_document(source_logical_path=str(a.container),seal_document_sha256=sha(a.seal),metadata=metadata,references=references,audit=audit)
 if a.output.exists():raise ValueError('output ya existe')
 a.output.parent.mkdir(parents=True);a.output.write_text(json.dumps(document,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({'selection_id':document['selection_id'],'audit':document['protocol']}));return 0
if __name__=='__main__':raise SystemExit(main())
