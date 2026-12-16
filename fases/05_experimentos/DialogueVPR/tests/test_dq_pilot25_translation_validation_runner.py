import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def test_translation_runner_validate_only_never_imports_or_uses_gpu(tmp_path):
 command=[sys.executable,str(ROOT/"scripts/run_dq_pilot25_qwen_translation_validation.py"),"--plan",str(ROOT/"fases/05_experimentos/DialogueVPR/config/dq_pilot25_qwen_translation_validation.pending.json"),"--corpus",str(ROOT/"config/dq_pilot24_translation_corpus_v1.json"),"--model-path",str(Path.home()/"models/hf/Qwen3-8B-b968826d9c46"),"--validate-only"]
 result=subprocess.run(command,cwd=ROOT,text=True,capture_output=True,check=True);document=json.loads(result.stdout);assert document=={"case_count":12,"gpu_used":False,"inferences":0,"model_loads":0,"status":"DQ_PILOT25_QWEN_TRANSLATION_VALIDATE_ONLY_PASS"}
def test_first_interaction_is_blocked_and_sequential():
 plan=json.loads((ROOT/"fases/05_experimentos/DialogueVPR/config/dq_pilot25_first_real_interaction.pending.json").read_text());assert plan["status"]=="BLOCKED_NOT_AUTHORIZED";assert [row["id"] for row in plan["stages"]]==["qwen_e0","ct2l_e0","dq_pilot_round0","translation_round0","human_answer","qwen_e1","ct2l_e1"];assert plan["constraints"]["simultaneous_model_residency_assumed"] is False and plan["constraints"]["real_dialoguevpr_working_claimed"] is False
def test_translation_authorization_remains_pending_and_bounded():
 authorization=json.loads((ROOT/"fases/05_experimentos/DialogueVPR/config/dq_pilot25_qwen_translation_validation.authorization.pending.json").read_text());assert authorization["status"]=="PENDING_OPERATOR_AUTHORIZATION" and authorization["approved"] is False and authorization["gpu_authorized"] is False;assert authorization["maximum_model_loads"]==1 and authorization["maximum_inferences"]==12 and authorization["automatic_retries"]==authorization["fallbacks"]==0;assert authorization["h33_permitted"] is False and authorization["h38_h61_permitted"] is False
