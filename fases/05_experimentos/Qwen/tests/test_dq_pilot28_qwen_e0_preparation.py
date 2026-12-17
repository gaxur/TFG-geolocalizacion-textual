import json,subprocess,sys
from pathlib import Path
from backend.atlas_api.dq_iterative_sessions import IterativeDialogueSessionService
ROOT=Path(__file__).resolve().parents[4]
def test_prepares_hash_bound_qwen_e0_without_gpu(tmp_path):
 service=IterativeDialogueSessionService(session_root=tmp_path/'sessions',enabled=True);session,_=service.prepare_waiting_authorization('Descripción humana preparada desde navegador.','op-1','op-1');out=tmp_path/'out';result=subprocess.run([sys.executable,"-m","fases.05_experimentos.Qwen.scripts.prepare_dq_pilot28_qwen_e0_authorization",'--session-root',str(tmp_path/'sessions'),'--session-id',session['session_id'],'--output-root',str(out)],cwd=ROOT,text=True,capture_output=True,check=True);summary=json.loads(result.stdout);auth=json.loads((out/'authorization.pending.json').read_text());assert summary['gpu_used'] is False;assert auth['approved'] is False and auth['gpu_authorized'] is False and auth['maximum_inferences']==1 and auth['automatic_retries']==0;request=json.loads((out/'request.json').read_text());assert request['description_sha256']==session['description_sha256'] and request['constraints']['ground_truth_used'] is False
