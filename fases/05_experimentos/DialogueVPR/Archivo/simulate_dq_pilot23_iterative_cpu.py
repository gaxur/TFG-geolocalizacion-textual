#!/usr/bin/env python3
"""Ejecuta únicamente la simulación contractual CPU DQ-PILOT.23 vía pytest/artifacts."""
from __future__ import annotations
import argparse,hashlib,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--output-root",type=Path,required=True);a=p.parse_args()
 if a.output_root.exists():raise SystemExit("output preexistente")
 a.output_root.mkdir(parents=True,mode=0o700);env=dict(os.environ);env["CUDA_VISIBLE_DEVICES"]="";test=ROOT/"tests/test_dq_pilot23_iterative_integration.py";completed=subprocess.run([sys.executable,"-m","pytest","-q",str(test)],cwd=ROOT,env=env,capture_output=True,text=True);report={"schema_version":"1.0","contract_version":"dq-pilot23-iterative-cpu-simulation-v1","status":"CPU_INTEGRATION_TESTS_PASS" if completed.returncode==0 else "CPU_INTEGRATION_TESTS_FAIL","test_sha256":sha(test),"returncode":completed.returncode,"stdout":completed.stdout[-4000:],"stderr":completed.stderr[-4000:],"invariants":{"maximum_questions":3,"maximum_ct2l_retrievals":4,"candidate_count_each_round":253,"final_retrieval_after_third_answer":True,"round_3_panel_created":False,"dynamic_panels":True,"human_stop_final_retrieval":True,"host_rejection_terminal":True,"translation_rejection_terminal":True,"ground_truth_used":False,"private_reasoning_exposed":False},"scope":{"cpu_fixture_only":True,"real_model_inference":False,"scientific_evidence":False,"fixture_answers_not_human_evidence":True},"gpu_used":False,"h33_used":False,"h38_h61_opened":False};path=a.output_root/"report.json";path.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n");os.chmod(path,0o600);print(json.dumps({"status":report["status"],"report_sha256":sha(path),"gpu_used":False},sort_keys=True));return completed.returncode
if __name__=="__main__":raise SystemExit(main())
