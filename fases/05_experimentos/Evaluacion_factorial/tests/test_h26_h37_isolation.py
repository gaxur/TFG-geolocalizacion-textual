from importlib import import_module
import json,tempfile
from pathlib import Path
import pytest

h26_h37_isolation = import_module("fases.05_experimentos.Evaluacion_factorial.h26_h37_isolation")
EXPECTED = h26_h37_isolation.EXPECTED
extract_prefix = h26_h37_isolation.extract_prefix
isolated_document = h26_h37_isolation.isolated_document
def container(path,*,chunk_padding=0):
 document={'schema_version':'1.0','inputs':{'fixture':True},'references':[{'query_id':qid,'partition':'development','value':index} for index,qid in enumerate(EXPECTED)]+[{'query_id':'H38','partition':'test_sealed','trap':'MUST_NOT_PARSE','padding':'x'*chunk_padding},{'query_id':'H61','partition':'test_sealed','trap':'MUST_NOT_PARSE'}]};path.write_text(json.dumps(document,separators=(',',':')))
def test_streaming_stops_before_heldout_and_eof():
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'container.json';container(path,chunk_padding=10000);metadata,rows,audit=extract_prefix(path,chunk_size=64);assert tuple(x['query_id'] for x in rows)==EXPECTED;assert audit['reserved_records_parsed'] is False and audit['stopped_after_query_id']=='H37' and audit['stopped_before_eof'];assert audit['bytes_read_from_container']<audit['container_size_bytes'];assert all('trap' not in x for x in rows)
def test_rejects_heldout_inside_first_twelve():
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'bad.json';document={'references':[{'query_id':qid,'partition':'development'} for qid in EXPECTED[:-1]]+[{'query_id':'H38','partition':'test_sealed'}]};path.write_text(json.dumps(document))
  with pytest.raises(ValueError,match='prefijo'):extract_prefix(path,chunk_size=32)
def test_isolated_document_contains_only_development_and_seal_commitment():
 with tempfile.TemporaryDirectory() as tmp:
  path=Path(tmp)/'container.json';container(path,chunk_padding=10000);metadata,rows,audit=extract_prefix(path,chunk_size=64);doc=isolated_document(source_logical_path='sealed/container.json',seal_document_sha256='a'*64,metadata=metadata,references=rows,audit=audit);assert doc['query_ids']==list(EXPECTED);assert doc['source_container']['full_sha256_source']=='trusted_seal_document_not_rehashed_during_extraction';assert doc['protocol']['reserved_records_parsed'] is False;assert 'H38' not in json.dumps(doc)
def test_strict_script_rejects_pending_before_container_read():
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);auth=root/'auth.json';auth.write_text(json.dumps({'status':'PENDING_OPERATOR_AUTHORIZATION','approved':False}));missing=root/'missing';import subprocess,sys;result=subprocess.run([sys.executable, '-m', 'fases.05_experimentos.VLM.scripts.extract_h26_h37_selection_strict','--container',str(missing),'--seal',str(missing),'--authorization',str(auth),'--output',str(root/'out')],capture_output=True,text=True);assert result.returncode!=0 and not (root/'out').exists()
