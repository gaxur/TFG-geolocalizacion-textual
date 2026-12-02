import hashlib,json,stat,subprocess
from pathlib import Path
ROOT=Path('/tmp/opencode/dq-dev57-a2-r1-recovery-v1');DRY=Path('/tmp/opencode/dq-dev57-a2-r1-dry-run-v1');A0=Path('/tmp/opencode/dq-dev55-a0-recovery-v1/run/ranking.json')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def test_a0_preserved_and_a2_pending_with_human_lineage():
 m=json.loads((ROOT/'manifest.json').read_text());p=json.loads((ROOT/'plan.json').read_text());r=json.loads((ROOT/'authorization-ct2l.request.json').read_text())
 assert sha(A0)=='592a9d4ba32ca0421d33f73a3b95b9aa725c2ffa0a1cd691e76846beeecff6a7' and stat.S_IMODE(A0.stat().st_mode)==0o644
 assert m['status']=='PENDING_OPERATOR_AUTHORIZATION' and m['approved'] is False and m['ct2l_executed'] is False and r['approved'] is False
 assert m['plan_sha256']==sha(ROOT/'plan.json') and m['request_sha256']==sha(ROOT/'authorization-ct2l.request.json')
 assert p['evaluation_arm']=='A2' and p['target_round']==1 and p['calls'][0]['input_sha256']=='301031230e3aa42e65fd77a2c6943322fcc0f4085f05b2f7e2c859eb91e62fa4'
 assert p['human_lineage']['answer_literal']=='No, no veo ningún monumento o elemento histórico.' and p['human_lineage']['answer_sha256']=='c8e9d83e8cc0c3bcaa9a0f6613d6f443876f5b7ae09a71bf4f5e6ea25ceea4a6' and p['human_lineage']['response_modified'] is False
 assert p['round_zero_reuse']['a2_r0_reuses_a0'] is True and p['round_zero_reuse']['a0_ranking_sha256']==sha(A0) and p['round_zero_reuse']['ct2l_calls']==0
 assert r['call']['maximum_calls']==1 and r['call']['automatic_retries']==0 and r['restrictions']['ground_truth'] is False
def test_publication_contract_and_dry_run():
 p=json.loads((ROOT/'plan.json').read_text());d=json.loads((DRY/'dry-run.json').read_text());assert p['implementation']['publication_contract']=='atomic-no-clobber-public-json-0644-v1';assert d['status']=='DRY_RUN_PASS' and d['authorization_consumed'] is False and d['subprocess_started'] is False
 assert not (DRY/'attempt.json').exists() and not (DRY/'supervisor.json').exists()
 if (ROOT/'run').exists():
  supervisor=json.loads((ROOT/'run/supervisor.json').read_text());ranking=json.loads((ROOT/'run/ranking.json').read_text());assert supervisor['status']=='SUCCEEDED' and ranking['publication']['mode']=='0644' and stat.S_IMODE((ROOT/'run/ranking.json').stat().st_mode)==0o644
def test_atlas_stopped_and_zero_compute():
 states=subprocess.run(['docker','inspect','-f','{{.State.Status}}','f8d9f5e13bd5','01465c8a4c70','c924cd13ecd6'],capture_output=True,text=True,check=True).stdout.split();assert states==['exited']*3
 assert subprocess.run(['nvidia-smi','--query-compute-apps=pid','--format=csv,noheader,nounits'],capture_output=True,text=True,check=True).stdout.strip()==''
