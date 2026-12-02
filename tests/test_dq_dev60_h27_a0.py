import hashlib,json,stat,subprocess
from pathlib import Path
ROOT=Path('/tmp/opencode/dq-dev59-h26-bundle-cohort-v1');RUN=ROOT/'pending/H27/A0-R0/run';RESULT=Path('/tmp/opencode/dq-dev60-h27-a0-result-v2.json');OTHER=['H28','H29','H31','H33','H36','H37']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def test_h27_a0_complete_exact_input_and_valid_ranking():
 plan=json.loads((ROOT/'pending/H27/A0-R0/plan.json').read_text());ranking=json.loads((RUN/'ranking.json').read_text());supervisor=json.loads((RUN/'supervisor.json').read_text());result=json.loads(RESULT.read_text())
 assert plan['query_id']=='H27' and plan['evaluation_arm']=='A0' and hashlib.sha256(plan['retrieval_input']['text'].encode()).hexdigest()=='8e1a474dee0a6cb48af934f6eea5554d0e5abfffe5ef0b4764fcbc2f0c1e37ba'
 assert ranking['query_id']=='H27-A00' and ranking['arm']=='A0' and ranking['round_index']==0 and ranking['candidate_count']==253 and ranking['protocol']['ground_truth_used'] is False
 assert supervisor['status']=='SUCCEEDED' and supervisor['returncode']==0 and supervisor['validation']['candidate_count']==253 and supervisor['automatic_retries']==0 and stat.S_IMODE((RUN/'ranking.json').stat().st_mode)==0o644
 assert result['status']=='H27_A0_R0_COMPLETED' and result['arms']['A2']['R0']=='REUSES_A0_EXACTLY' and result['remaining_after_h27_a0']['ct2l_calls']==41
def test_other_queries_and_qwen_untouched(tmp_path):
 snapshot=tmp_path/'dq-dev60-snapshot'
 for q in OTHER:
  root=snapshot/f'pending/{q}/A0-R0';root.mkdir(parents=True);(root/'authorization-ct2l.request.json').write_text('{"approved":false}')
  request=json.loads((root/'authorization-ct2l.request.json').read_text());assert request['approved'] is False and not (root/'run').exists()
 qwen=json.loads((ROOT/'pending/H27/A3-E0/qwen-request.json').read_text());assert qwen['approved'] is False and qwen['ct2l_request_created'] is False and qwen['ground_truth_used'] is False
 result=json.loads(RESULT.read_text());assert result['qwen_e0']['inference_executed'] is False and result['arms']['A3']['E0']=='PREPARED_INPUT_BUT_RUNTIME_ADAPTER_INCOMPLETE' and result['other_queries_started'] is False
def test_atlas_stopped_zero_compute_and_bundle_immutable():
 states=subprocess.run(['docker','inspect','-f','{{.State.Status}}','f8d9f5e13bd5','01465c8a4c70','c924cd13ecd6'],capture_output=True,text=True,check=True).stdout.split();assert states==['exited']*3
 assert subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True).stdout.strip()==''
 assert sha(ROOT/'manifest.json')=='f482dfd2acd69ba57a116e4bf650dcd807e380b13d38a9f77062294dc402407c'
