"""Publicación JSON atómica, no-clobber y legible entre UIDs."""
from __future__ import annotations
import os,stat,tempfile
from pathlib import Path
from typing import Any,Mapping
from .append_jsonl_checkpoint import CheckpointError,canonical_bytes

PUBLIC_MODE=0o644
def _matches(path:Path,payload:bytes)->bool:
 try:info=path.lstat()
 except FileNotFoundError:return False
 if not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode)!=PUBLIC_MODE:raise CheckpointError('output existente no regular o modo divergente')
 if path.read_bytes()!=payload:raise CheckpointError('output existente diferente')
 return True
def finalize_public_json_atomic(*,output_path:Path,document:Mapping[str,Any])->None:
 payload=canonical_bytes(document)+b'\n';output_path.parent.mkdir(parents=True,exist_ok=True)
 if _matches(output_path,payload):return
 fd,name=tempfile.mkstemp(prefix=output_path.name+'.',suffix='.tmp',dir=output_path.parent)
 try:
  os.fchmod(fd,PUBLIC_MODE)
  if stat.S_IMODE(os.fstat(fd).st_mode)!=PUBLIC_MODE:raise CheckpointError('modo temporal divergente')
  with os.fdopen(fd,'wb') as stream:fd=-1;stream.write(payload);stream.flush();os.fsync(stream.fileno())
  try:os.link(name,output_path)
  except FileExistsError:
   if not _matches(output_path,payload):raise
  directory=os.open(output_path.parent,os.O_DIRECTORY)
  try:os.fsync(directory)
  finally:os.close(directory)
 finally:
  if fd>=0:os.close(fd)
  if os.path.exists(name):os.unlink(name)
