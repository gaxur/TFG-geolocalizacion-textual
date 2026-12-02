#!/usr/bin/env python3
"""Materializa package residente H27+H28 con Mapillary real, sin modelo/GPU."""
from __future__ import annotations
import argparse,hashlib,json,os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from research.dq_pilot_gb10_runtime_v1 import GENERATION,load_and_validate_request  # noqa:E402
from research.dq_pilot_iterative_controller_v1 import canonical  # noqa:E402
from research.dq_pilot_zero_shot_v1 import build_native_messages  # noqa:E402
POLICY=ROOT/"config/dq_pilot19_resident_policy.json";RUNTIME=ROOT/"config/dq_pilot14_gb10_runtime.json";MODEL=Path("/home/dataai/models/hf/DQ-Pilot-cf5c7b8a79ce");H27=Path("/tmp/opencode/dq-pilot17-h27-phase-a-v2");COHORT=Path("/tmp/opencode/dq-dev620-v7-cohort-v1/cohort.json");H28_RANK=Path("/tmp/opencode/dq-dev59-h26-bundle-cohort-v1/pending/H28/A0-R0/run/ranking.json");H28_CONTEXT=Path("/tmp/opencode/dq-dev622-v7-campaign-v4/H28/context.json");H28_MEDIA=Path("/tmp/opencode/d111-mapillary-review-v1-repro/phase-1-blind/media")
IMAGE_FILES={"168740668486634":"VF66EC211E6.jpg","1092699311720728":"V54DA68CC4D.jpg","882691960559237":"V189A98592A.jpg","1103156960095151":"V19FA6CDE5B.jpg"}
def sha(path):
 h=hashlib.sha256();
 with Path(path).open("rb") as stream:
  for block in iter(lambda:stream.read(1024*1024),b""):h.update(block)
 return h.hexdigest()
def write(path,doc):
 payload=canonical(doc)+b"\n";tmp=path.with_name(f".{path.name}.{os.getpid()}.tmp");fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,"wb") as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path);os.chmod(path,0o600)
 finally:tmp.unlink(missing_ok=True)
def copy(source,dest,expected):
 if sha(source)!=expected:raise RuntimeError(f"source divergente {source}")
 with Path(source).open("rb") as src,Path(dest).open("xb") as out:shutil.copyfileobj(src,out);out.flush();os.fsync(out.fileno())
 os.chmod(dest,0o600)
 if sha(dest)!=expected:raise RuntimeError("copy divergente")
def h28(root):
 cohort=json.loads(COHORT.read_text());record=next(row for row in cohort["records"] if row["query_id"]=="H28");ranking=json.loads(H28_RANK.read_text());context=json.loads(H28_CONTEXT.read_text())
 if len(record["eligible_evidence"])!=4 or record["selection_protocol"]!={"evaluation_metrics_used":False,"ground_truth_used":False,"network_used":False,"pixels_used_for_selection":False,"ranking_scores_modified":False,"reference_images_used":False,"reserved_sets_used":False,"vlm_outputs_used_for_selection":False} or ranking["candidate_count"]!=253 or ranking["protocol"]!={"automatic_retries":0,"ground_truth_used":False,"h38_h61_used":False,"network_used":False,"references_used":False}:raise RuntimeError("freeze H28 incompatible")
 media=root/"media";media.mkdir(mode=0o700);images=[];candidates=[]
 for index,evidence in enumerate(record["eligible_evidence"],1):
  source=H28_MEDIA/IMAGE_FILES[evidence["image_id"]];dest=media/f"I{index}.jpg";copy(source,dest,evidence["image_sha256"]);images.append({"candidate_ref":f"C{index}","image_ref":f"I{index}","logical_path":f"media/I{index}.jpg","sha256":evidence["image_sha256"],"size_bytes":dest.stat().st_size});candidates.append({"candidate_ref":f"C{index}","candidate_id":evidence["candidate_id"],"ct2l_rank":evidence["ct2l_rank"],"image_ref":f"I{index}","image_id":evidence["image_id"],"sequence_id":evidence["sequence_id"],"association":evidence["association"]})
 panel={"schema_version":"1.0","contract_version":"dq-pilot20-v7-frozen-panel-v1","query_id":"H28","panel_status":"V7_FROZEN_PROXY_4_OF_4_NOT_D112_ACCEPTED_4_OF_4","development_reused":True,"scientific_independence":False,"candidates":candidates,"images":images,"ground_truth_used":False,"reference_images_used":False,"synthetic_human_answers_used":False,"ranking_modified":False,"source_cohort_sha256":sha(COHORT)};write(root/"panel.json",panel);copy(H28_RANK,root/"ranking.json",sha(H28_RANK));description=context["description_original"];history=f"Witness: {description}";native=build_native_messages(image_refs=["I1","I2","I3","I4"],dialogue_history=history,seed=42);request={"schema_version":"1.0","contract_version":"dq-pilot13-native-round-request-v1","session_id":"dq-pilot20-resident-h27-h28-v1","query_id":"H28","round_index":1,"source_ranking_sha256":sha(root/"ranking.json"),"source_panel_sha256":sha(root/"panel.json"),"history":{"native_text":history,"sha256":hashlib.sha256(history.encode()).hexdigest(),"turn_count":0,"prior_questions":[]},"images":images,"native_messages":native["messages"],"native_prompt_identity":{key:native[key] for key in ("instruction_index","instruction_sha256","system_prompt_sha256","seed")},"generation":GENERATION,"constraints":{"ground_truth_used":False,"coordinates_sent":False,"ranks_sent":False,"scores_sent":False,"answerer_used":False,"cmpl_used":False,"question_templates_used":False,"translation_performed":False},"processor_expectation":None,"source":{"freeze":"V7","cohort_sha256":sha(COHORT),"previous_uses":["V7","V8","V9a"],"content_changed_for_quality":False}};return request,panel
def main():
 p=argparse.ArgumentParser();p.add_argument("--package-root",type=Path,required=True);p.add_argument("--future-output-root",type=Path,required=True);a=p.parse_args()
 if a.package_root.exists() or a.future_output_root.exists():raise SystemExit("package/output preexistente")
 a.package_root.mkdir(parents=True,mode=0o700);os.chmod(a.package_root,0o700);r1=a.package_root/"request-1";r2=a.package_root/"request-2";r1.mkdir(mode=0o700);r2.mkdir(mode=0o700)
 # H27 scientific input is copied from the validated Phase A package.
 old=json.loads((H27/"request.json").read_text());old["session_id"]="dq-pilot20-resident-h27-h28-v1";old["round_index"]=0;old.pop("request_id",None);old["request_id"]="dq-pilot13-round-request-sha256-"+hashlib.sha256(canonical(old)).hexdigest();write(r1/"request.json",old);copy(H27/"source-panel.json",r1/"panel.json",sha(H27/"source-panel.json"));copy(H27/"source-ranking.json",r1/"ranking.json",sha(H27/"source-ranking.json"));copy(H27/"source-private-lineage.json",r1/"lineage.json",sha(H27/"source-private-lineage.json"));(r1/"media").mkdir(mode=0o700)
 for row in old["images"]:copy(H27/row["logical_path"],r1/row["logical_path"],row["sha256"])
 request2,panel2=h28(r2);write(r2/"request.template.json",request2)
 copy(RUNTIME,a.package_root/"runtime.json",sha(RUNTIME));copy(MODEL/"atlas-checkpoint-manifest.json",a.package_root/"checkpoint-manifest.json",sha(MODEL/"atlas-checkpoint-manifest.json"));copy(POLICY,a.package_root/"monitor-policy.json",sha(POLICY))
 draft={"schema_version":"1.0","contract_version":"dq-pilot20-real-panels-draft-v1","status":"AWAITING_H28_CPU_PROCESSOR_PREFLIGHT","session_id":"dq-pilot20-resident-h27-h28-v1","request_1":{"query_id":"H27","request_sha256":sha(r1/"request.json"),"panel_sha256":sha(r1/"panel.json"),"ranking_sha256":sha(r1/"ranking.json"),"lineage_sha256":sha(r1/"lineage.json")},"request_2":{"query_id":"H28","template_sha256":sha(r2/"request.template.json"),"panel_sha256":sha(r2/"panel.json"),"ranking_sha256":sha(r2/"ranking.json"),"panel_status":panel2["panel_status"]},"runtime_sha256":sha(a.package_root/"runtime.json"),"checkpoint_manifest_sha256":sha(a.package_root/"checkpoint-manifest.json"),"monitor_policy_sha256":sha(a.package_root/"monitor-policy.json"),"future_output_root":str(a.future_output_root),"approved":False,"gpu_authorized":False,"gpu_used":False,"inferences":0,"h33_used":False,"h38_h61_opened":False};write(a.package_root/"draft-manifest.json",draft);print(json.dumps({"status":draft["status"],"package_root":str(a.package_root),"draft_sha256":sha(a.package_root/"draft-manifest.json"),"gpu_used":False,"inferences":0},sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
