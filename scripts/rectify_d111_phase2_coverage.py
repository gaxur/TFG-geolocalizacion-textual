#!/usr/bin/env python3
"""Materializa la única rectificación humana autorizada de D111 fase 2."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


CANDIDATE_REF = "KF67767F51E"
OLD_VALUE = "accepted_multiview"
NEW_VALUE = "insufficient_visual_evidence"


def canonical_bytes(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def differences(left, right, path=""):
    if type(left) is not type(right): return [{"path": path, "before": left, "after": right}]
    if isinstance(left, dict):
        output=[]
        for key in sorted(set(left)|set(right)):
            if key not in left or key not in right:output.append({"path":f"{path}/{key}","before":left.get(key),"after":right.get(key)})
            else:output.extend(differences(left[key],right[key],f"{path}/{key}"))
        return output
    if isinstance(left, list):
        if len(left)!=len(right):return [{"path":path,"before_length":len(left),"after_length":len(right)}]
        output=[]
        for index,(a,b) in enumerate(zip(left,right)):output.extend(differences(a,b,f"{path}/{index}"))
        return output
    return [] if left==right else [{"path":path,"before":left,"after":right}]


def main():
    parser=argparse.ArgumentParser();parser.add_argument("--phase1",type=Path,required=True);parser.add_argument("--source",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);parser.add_argument("--report",type=Path,required=True);args=parser.parse_args()
    if args.output.exists() or args.report.exists():raise ValueError("salida de rectificación ya existe")
    phase1=json.loads(args.phase1.read_text(encoding="utf-8"));source=json.loads(args.source.read_text(encoding="utf-8"));derived=json.loads(args.source.read_text(encoding="utf-8"))
    if source.get("phase1_commitment")!=phase1.get("phase1_commitment"):raise ValueError("fase 2 no enlaza fase 1")
    rows=[row for row in derived.get("records",[]) if row.get("candidate_ref")==CANDIDATE_REF]
    if len(rows)!=1 or rows[0].get("coverage_status")!=OLD_VALUE:raise ValueError("rectificación no aplicable al source")
    if any(view.get("final_decision")=="accept" for view in rows[0]["views"]):raise ValueError("candidato tiene vista accept; requiere nueva decisión humana")
    rows[0]["coverage_status"]=NEW_VALUE
    diff=differences(source,derived)
    expected_path=f"/records/{next(i for i,row in enumerate(source['records']) if row['candidate_ref']==CANDIDATE_REF)}/coverage_status"
    expected=[{"path":expected_path,"before":OLD_VALUE,"after":NEW_VALUE}]
    if diff!=expected:raise ValueError(f"diff no autorizado: {diff}")
    args.output.write_text(json.dumps(derived,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    report={"schema_version":"1.0","contract_version":"d111-phase2-authorized-rectification-v1","status":"materialized","authorization":"explicit_user_confirmation_in_conversation","correction_kind":"human_form_completion_error_not_new_visual_review","source":{"phase1_sha256":sha(args.phase1),"phase2_v1_sha256":sha(args.source)},"target":{"candidate_ref":CANDIDATE_REF,"field":"coverage_status","old_value":OLD_VALUE,"new_value":NEW_VALUE},"structured_diff":diff,"preservation":{"individual_view_decisions_modified":False,"justifications_modified":False,"timestamps_modified":False,"references_modified":False,"phase1_commitment_modified":False},"output":{"logical_path":args.output.name,"sha256":sha(args.output)}}
    report["report_id"]="d111-rectification-sha256-"+hashlib.sha256(canonical_bytes(report)).hexdigest();args.report.write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n",encoding="utf-8");print(json.dumps({"report_id":report["report_id"],"output_sha256":report["output"]["sha256"],"diff":diff},ensure_ascii=False,sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
