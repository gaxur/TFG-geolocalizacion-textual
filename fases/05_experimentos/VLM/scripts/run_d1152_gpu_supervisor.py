#!/usr/bin/env python3
"""Supervisor D115.2: prueba output RW antes de wrapper/XGrammar/Torch."""
from __future__ import annotations

import argparse,hashlib,json,os,runpy,sys,tempfile
from pathlib import Path


def sha(path: Path) -> str:return hashlib.sha256(path.read_bytes()).hexdigest()
def probe(path: Path) -> None:
    fd,name=tempfile.mkstemp(prefix='.d1152-output-probe-',dir=path);payload=b'd1152-output-probe-v1'
    try:
        with os.fdopen(fd,'wb') as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
        if Path(name).read_bytes()!=payload:raise SystemExit('readback output D115.2 incompatible')
    finally:Path(name).unlink(missing_ok=True)
def main() -> int:
    p=argparse.ArgumentParser(add_help=False);p.add_argument('--d1152-authorization',type=Path,required=True);p.add_argument('--d1152-authorization-sha256',required=True);p.add_argument('--runtime-output-parent',type=Path,required=True);a,remaining=p.parse_known_args()
    if 'torch' in sys.modules or 'xgrammar' in sys.modules:raise SystemExit('Torch/XGrammar importado antes de supervisor D115.2')
    auth=json.loads(a.d1152_authorization.read_text());self_path=Path(__file__)
    if sha(a.d1152_authorization)!=a.d1152_authorization_sha256 or not auth.get('approved') or not auth.get('gpu_authorized') or auth['components']['supervisor_sha256']!=sha(self_path):raise SystemExit('autorización/supervisor D115.2 incompatible')
    if not a.runtime_output_parent.is_dir() or a.runtime_output_parent.is_symlink():raise SystemExit('parent output D115.2 inválido')
    probe(a.runtime_output_parent)
    if 'torch' in sys.modules or 'xgrammar' in sys.modules:raise SystemExit('probe output importó runtime de modelo')
    wrapper=self_path.resolve().parents[4] / 'scripts/run_d1151_xgrammar_semantic_gpu_worker.py'
    if auth['components']['wrapper_sha256']!=sha(wrapper):raise SystemExit('wrapper D115.2 incompatible')
    sys.argv=[str(wrapper),*remaining];runpy.run_path(str(wrapper),run_name='__main__');return 0
if __name__=='__main__':raise SystemExit(main())
