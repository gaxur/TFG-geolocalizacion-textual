#!/usr/bin/env python3
"""Evalúa baselines CPU D113 frente a D111 sin ajustar umbrales ni modelos."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.tfg_phase0.visual_statistics import wilson_interval


def load(path): return json.loads(path.read_text(encoding="utf-8"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def canonical(value): return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def interval(successes,total):
    low,high=wilson_interval(successes,total);return [low,high]


def confusion(rows):
    tp=sum(x["prediction"]=="PASS" and x["reference"]=="positive" for x in rows);fp=sum(x["prediction"]=="PASS" and x["reference"]=="negative" for x in rows);tn=sum(x["prediction"]=="FAIL" and x["reference"]=="negative" for x in rows);fn=sum(x["prediction"]=="FAIL" and x["reference"]=="positive" for x in rows);abstain=sum(x["prediction"]=="ABSTAIN" for x in rows);error=sum(x["prediction"]=="ERROR" for x in rows);unresolved=sum(x["reference"]=="unresolved" for x in rows);decided=tp+fp+tn+fn
    return {"total":len(rows),"tp":tp,"fp":fp,"tn":tn,"fn":fn,"abstain":abstain,"error":error,"unresolved_reference":unresolved,"decision_coverage":decided/len(rows),"abstention_rate":abstain/len(rows),"false_pass_count":fp,"unsafe_pass_rate":fp/len(rows),"unsafe_pass_wilson_95":interval(fp,len(rows)),"pass_precision":tp/(tp+fp) if tp+fp else None,"selective_accuracy":(tp+tn)/decided if decided else None}


def main():
    p=argparse.ArgumentParser();p.add_argument("--plan",type=Path,required=True);p.add_argument("--package-root",type=Path,required=True);p.add_argument("--phase1",type=Path,required=True);p.add_argument("--phase2",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();plan=load(a.plan);package=load(a.package_root/"package.json");p1=load(a.phase1);p2=load(a.phase2)
    private={(c["candidate_ref"],v["view_ref"]):(c,v) for c in package["candidates"] for v in c["views"]};h1={(c["candidate_ref"],v["view_ref"]):v for c in p1["records"] for v in c["views"]};h2={(c["candidate_ref"],v["view_ref"]):v for c in p2["records"] for v in c["views"]}
    if set(private)!=set(h1) or set(private)!=set(h2) or len(private)!=50:raise ValueError("join D111 incompleto")
    technical=[];quality_groups={};geometry=[]
    for key,(candidate,view) in sorted(private.items()):
        human=h1[key];human2=h2[key];label="positive" if human["technical_quality"]=="acceptable" else "negative" if human["technical_quality"] in {"limited","reject"} else "unresolved";prediction="FAIL" if view["technical_screen"]["automatic_warnings"] else "PASS"
        technical.append({"candidate_ref":key[0],"view_ref":key[1],"prediction":prediction,"reference":label,"warnings":view["technical_screen"]["automatic_warnings"]})
        quality_groups.setdefault(human["technical_quality"],[]).append(view["quality_score"])
        geometry.append({"candidate_ref":key[0],"view_ref":key[1],"strict_interior":view["strict_interior"],"surface_distance_m":view["surface_distance_m"],"automatic_ambiguity":view["ambiguity_status"],"human_geometry":human2["geometry_compatibility"],"human_final":human2["final_decision"]})
    pass_all=[{**row,"prediction":"PASS"} for row in technical];abstain_all=[{**row,"prediction":"ABSTAIN"} for row in technical]
    quality_descriptive={label:{"n":len(values),"min":min(values),"median":statistics.median(values),"mean":statistics.fmean(values),"max":max(values)} for label,values in sorted(quality_groups.items())}
    report={"schema_version":"1.0","contract_version":"d113-cpu-signal-baseline-report-v1","report_id":"","status":"completed_cpu_descriptive_no_model_execution","inputs":{"plan_sha256":sha(a.plan),"package_sha256":sha(a.package_root/"package.json"),"phase1_sha256":sha(a.phase1),"phase2_sha256":sha(a.phase2)},"protocol":{"views":50,"candidates":18,"single_reviewer":True,"reused_development":True,"threshold_tuning_used":False,"ground_truth_used":False,"gpu_used":False,"models_run":False,"network_used":False},"technical_quality":{"reference_counts":{"positive":sum(x["reference"]=="positive" for x in technical),"negative":sum(x["reference"]=="negative" for x in technical),"unresolved":sum(x["reference"]=="unresolved" for x in technical)},"abstain_all":confusion(abstain_all),"pass_all":confusion(pass_all),"d110_cpu_warning_screen":confusion(technical),"records":technical},"mapillary_quality_score":{"status":"descriptive_only_no_threshold","by_human_technical_label":quality_descriptive,"limitations":["provider_score_semantics_uncalibrated","no_threshold_selected"]},"geometry_descriptive":{"records":geometry,"interior_accept":sum(x["strict_interior"] and x["human_final"]=="accept" for x in geometry),"interior_total":sum(x["strict_interior"] for x in geometry),"exterior_accept":sum(not x["strict_interior"] and x["human_final"]=="accept" for x in geometry),"exterior_total":sum(not x["strict_interior"] for x in geometry),"note":"automatic_geometry_is_not_visual_representativeness"},"unimplemented_dimensions":{"stable_urban_relevance":"no_automatic_evaluator_validated","cell_representativeness":"no_automatic_evaluator_validated","occlusion":"qwen_quality_contract_exists_but_has_zero_real_validation_runs"},"limitations":["single_reviewer","development_reuse","cpu_warnings_are_screening_only","no_independent_validation","no_questioner_or_selector_automatic_evaluation"]};report["report_id"]="d113-cpu-report-sha256-"+hashlib.sha256(canonical({k:v for k,v in report.items() if k!="report_id"})).hexdigest();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8");print(json.dumps({"report_id":report["report_id"],"technical_reference":report["technical_quality"]["reference_counts"],"cpu_screen":report["technical_quality"]["d110_cpu_warning_screen"],"quality_score":quality_descriptive},sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
