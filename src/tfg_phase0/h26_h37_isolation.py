"""Extracción streaming que se detiene tras H37 sin leer registros reservados."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
from typing import Any,BinaryIO
EXPECTED=tuple(f'H{i:02d}' for i in range(26,38))
class TrackingText:
 def __init__(self,stream:BinaryIO):self.stream=stream;self.buffer='';self.bytes_read=0
 def read_more(self,size=4096):
  raw=self.stream.read(size);self.bytes_read+=len(raw);self.buffer+=raw.decode();return bool(raw)
def extract_prefix(path:Path,*,chunk_size:int=4096)->tuple[dict[str,Any],list[dict[str,Any]],dict[str,Any]]:
 decoder=json.JSONDecoder();digest=hashlib.sha256()
 with path.open('rb') as raw:
  tracker=TrackingText(raw);marker='"references"'
  while marker not in tracker.buffer:
   before=tracker.bytes_read
   if not tracker.read_more(chunk_size):raise ValueError('contenedor sin references')
   digest.update(tracker.buffer.encode()[-(tracker.bytes_read-before):])
  marker_index=tracker.buffer.index(marker);metadata=json.loads(tracker.buffer[:marker_index]+'"references":[]}');position=tracker.buffer.index('[',marker_index+len(marker))+1;references=[]
  while len(references)<len(EXPECTED):
   while True:
    while position<len(tracker.buffer) and tracker.buffer[position] in ' \r\n\t,':position+=1
    try:row,position=decoder.raw_decode(tracker.buffer,position);break
    except json.JSONDecodeError:
     before=tracker.bytes_read
     if not tracker.read_more(chunk_size):raise ValueError('contenedor truncado antes de H37')
     digest.update(tracker.buffer.encode()[-(tracker.bytes_read-before):])
   references.append(row)
  if tuple(x.get('query_id') for x in references)!=EXPECTED or any(x.get('partition')!='development' for x in references):raise ValueError('prefijo no es H26-H37 development')
  # position marca el final JSON de H37; no se solicita otro chunk.
  consumed_prefix=tracker.buffer[:position].encode();commitment=hashlib.sha256(consumed_prefix).hexdigest()
  return metadata,references,{'reserved_records_parsed':False,'stopped_after_query_id':'H37','bytes_read_from_container':tracker.bytes_read,'container_size_bytes':path.stat().st_size,'stopped_before_eof':tracker.bytes_read<path.stat().st_size,'parsed_prefix_sha256':commitment}
def isolated_document(*,source_logical_path:str,seal_document_sha256:str,metadata:dict[str,Any],references:list[dict[str,Any]],audit:dict[str,Any])->dict[str,Any]:
 document={'schema_version':'1.0','contract_version':'h26-h37-isolated-selection-v2','status':'isolated_pending_reference_read_authorization','source_container':{'logical_path':source_logical_path,'full_sha256_source':'trusted_seal_document_not_rehashed_during_extraction','seal_document_sha256':seal_document_sha256},'inputs':metadata.get('inputs'),'partition':'development','query_ids':list(EXPECTED),'references':references,'protocol':{**audit,'ground_truth_used':False,'rankings_used':False,'vlm_outputs_used':False}}
 document['selection_id']='h26-h37-isolated-selection-v2-sha256-'+hashlib.sha256(json.dumps({k:v for k,v in document.items() if k!='selection_id'},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest();return document
