import hashlib,json,subprocess,tempfile,unittest
from pathlib import Path
from src.tfg_phase0.dialogue_development_runtime import build_compiled_artifact,f511_worker_command,run_h26_sequential,sha256_file,validate_compiled_artifact
from src.tfg_phase0.dialogue_en_cartographic_integration import CompiledRetrievalQuery,SpanishRoundSource
from src.tfg_phase0.dialogue_spanish_accumulation import sha
ROOT=Path(__file__).resolve().parents[4]
DESCRIPTION='Estoy en una intersección.'
def artifact():
 source=SpanishRoundSource('H26',0,DESCRIPTION,sha(DESCRIPTION),(),None);text='I am at a street intersection.';compiled=CompiledRetrievalQuery('H26-E0',0,'en_cartographic',text,'en',sha(text),source.spanish_text_sha256,{'adapter':'fake'}, {'structurally_valid':True});return build_compiled_artifact(source,compiled,worker_sha256='a'*64,image_id='sha256:image')
def session(doc):
 ranking={'gallery_id':'madrid-50m','gallery_count':253,'requested_k':253,'effective_k':253,'ranking_method':'exhaustive_cosine','tie_break':'candidate_id_ascending','results':[{'rank':i+1,'candidate_id':f'c{i:03d}','latitude':40+i/10000,'longitude':-3,'cosine_similarity':1-i/1000} for i in range(253)]};return {'query_id':'H26','status':'awaiting_answer','run_id':'run','rounds':[{'round':0,'compiled_query':doc['compiled_query'],'ranking':ranking,'ranking_sha256':sha(json.dumps(ranking,sort_keys=True,separators=(',',':')))}],'turns':[{'index':1,'question':{'question':'¿Ves una plaza?'},'answer':None}],'rankings_frozen_before_reference_access':True,'sequential_runtime':{'qwen_artifact_sha256':None}}
class RuntimeTests(unittest.TestCase):
 def test_qwen_worker_source_round_sequence_is_declared(self):
  source=(ROOT/'scripts/run_dialogue_development_qwen_worker.py').read_text();self.assertIn("request.get('round') in {1,2}",source);self.assertIn("tuple(range(1,round_index+1))",source)
 def test_ct2l_worker_accepts_authorized_answer_rounds(self):
  source=(ROOT/'scripts/run_dialogue_development_ct2l_worker.py').read_text();self.assertIn("request.get('round') in {1,2}",source);self.assertIn("expected_rounds=request.get('round',0)+1",source)
 def test_workers_take_query_id_from_authorized_request(self):
  for name in ('run_dialogue_development_qwen_worker.py','run_dialogue_development_ct2l_worker.py'):
   source=(ROOT/'scripts'/name).read_text();self.assertIn("query_id=request.get('query_id')",source)
 def test_command_is_offline_read_only_and_ephemeral(self):
  cmd=f511_worker_command(image='img',project_root=ROOT,output_root=ROOT,worker='worker.py',arguments=[],use_gpu=False);joined=' '.join(cmd);self.assertIn('--network none',joined);self.assertIn('--read-only',cmd);self.assertIn('/workspace/project:ro',joined);self.assertIn('--rm',cmd)
 def test_artifact_hash_and_en0_are_validated(self):
  doc=artifact();self.assertEqual(validate_compiled_artifact(doc).text,'I am at a street intersection.');doc['compiled_query']['text']='changed';self.assertRaises(ValueError,validate_compiled_artifact,doc)
 def test_compiled_artifact_supports_explicit_later_round(self):
  source=SpanishRoundSource('H26',1,DESCRIPTION+' No puedo ver un monumento.',sha(DESCRIPTION+' No puedo ver un monumento.'),(1,),None);text='I cannot see a monument.';compiled=CompiledRetrievalQuery('H26-E1',1,'en_cartographic',text,'en',sha(text),source.spanish_text_sha256,{'adapter':'fake'},{'structurally_valid':True});doc=build_compiled_artifact(source,compiled,worker_sha256='a'*64,image_id='sha256:image');self.assertEqual(validate_compiled_artifact(doc,expected_round=1).round_index,1)
 def test_sequential_order_and_no_simultaneous_workers(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
   base=Path(tmp);out=base/'out';cohort={'queries':[{'query_id':'H26','description_es':DESCRIPTION,'description_sha256':sha(DESCRIPTION)}]};plan={'query_id':'H26','action':'start','description_sha256':sha(DESCRIPTION),'runtime':{'backend':'f511-ephemeral-sequential-v1','qwen_timeout_seconds':1,'ct2l_timeout_seconds':1}};calls=[]
   def execute(cmd,**kwargs):
    calls.append(cmd);self.assertEqual(len(calls),1 if 'qwen_worker' in ' '.join(cmd) else 2)
    if 'qwen_worker' in ' '.join(cmd):(out/'compiled-query.json').write_text(json.dumps(artifact()))
    else:
     doc=artifact();s=session(doc);s['sequential_runtime']['qwen_artifact_sha256']=sha256_file(out/'compiled-query.json');(out/'H26-state.json').write_text(json.dumps(s))
    return subprocess.CompletedProcess(cmd,0,'','')
   result=run_h26_sequential(cohort=cohort,plan=plan,output_root=out,image='img',project_root=ROOT,qwen_model_path=base,clip_cache=base,f3_bundle=ROOT/'data',runtime_config=ROOT/'config/madrid_f46_retriever.json',region_config=ROOT/'config/madrid.yaml',cvg_utils_sha256='a'*64,executor=execute,use_gpu=False);self.assertEqual(len(calls),2);self.assertIn('qwen_worker', ' '.join(calls[0]));self.assertIn('ct2l_worker',' '.join(calls[1]));self.assertEqual(result['session']['rounds'][0]['compiled_query']['text'],'I am at a street intersection.')
 def test_ct2l_not_run_if_qwen_fails(self):
  with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
   base=Path(tmp);calls=[];cohort={'queries':[{'query_id':'H26','description_es':DESCRIPTION,'description_sha256':sha(DESCRIPTION)}]};plan={'query_id':'H26','action':'start','description_sha256':sha(DESCRIPTION),'runtime':{'backend':'f511-ephemeral-sequential-v1','qwen_timeout_seconds':1,'ct2l_timeout_seconds':1}}
   def execute(cmd,**kwargs):calls.append(cmd);return subprocess.CompletedProcess(cmd,2,'','failed')
   with self.assertRaisesRegex(ValueError,'CT2L no ejecutado'):run_h26_sequential(cohort=cohort,plan=plan,output_root=base/'out',image='img',project_root=ROOT,qwen_model_path=base,clip_cache=base,f3_bundle=ROOT/'data',runtime_config=ROOT/'config/madrid_f46_retriever.json',region_config=ROOT/'config/madrid.yaml',cvg_utils_sha256='a'*64,executor=execute,use_gpu=False)
   self.assertEqual(len(calls),1)
if __name__=='__main__':unittest.main()
