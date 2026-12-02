#!/usr/bin/env python3
"""Prune exacto y autorizado de records BuildKit DQ-PILOT.6."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

CONTRACT="dq-pilot6-buildkit-prune-authorization-v1"


def sha256(path:Path)->str:return hashlib.sha256(path.read_bytes()).hexdigest()


def load_authorization(path:Path,audit_path:Path,roots_path:Path)->dict:
    doc=json.loads(path.read_text())
    if (doc.get("contract_version")!=CONTRACT or doc.get("approved") is not True or
        doc.get("builder")!="default" or doc.get("audit_sha256")!=sha256(audit_path) or
        doc.get("roots_sha256")!=sha256(roots_path) or doc.get("allowed_record_count")!=189 or
        doc.get("prune_all_permitted") is not False or doc.get("global_prune_permitted") is not False or
        doc.get("images_permitted") is not False or doc.get("containers_permitted") is not False or
        doc.get("volumes_permitted") is not False or doc.get("other_records_permitted") is not False or
        doc.get("automatic_retries")!=0 or doc.get("one_shot") is not True or
        doc.get("reusable") is not False or doc.get("authorization_consumed") is not False):
        raise SystemExit("autorización BuildKit ausente o incompatible; no se ejecutó prune")
    return doc


def _field(text:str,name:str):
    for line in text.splitlines():
        if line.startswith(name+":"):return line.split(":",1)[1].strip()
    return None


def inspect_record(builder:str,record_id:str)->dict|None:
    result=subprocess.run(["docker","buildx","du","--builder",builder,"--filter",f"id={record_id}","--verbose"],capture_output=True,text=True)
    if result.returncode!=0:raise SystemExit(f"no se pudo inspeccionar record {record_id}")
    ids=[]
    for line in result.stdout.splitlines():
        if line.startswith("ID:"):ids.append(line.split(":",1)[1].strip().rstrip("*"))
    if not ids:return None
    if ids != [record_id]:raise SystemExit(f"filtro id no fue exclusivo para {record_id}: {ids}")
    parents=[];lines=result.stdout.splitlines()
    for index,line in enumerate(lines):
        if line.startswith("Parents:"):
            for nested in lines[index+1:]:
                if nested.startswith(" - "):parents.append(nested[3:].strip())
                else:break
            break
    return {"record_id":record_id,"parents":parents,"description":_field(result.stdout,"Description"),"size_text":_field(result.stdout,"Size"),"type":_field(result.stdout,"Type"),"reclaimable":_field(result.stdout,"Reclaimable")=="true","shared":_field(result.stdout,"Shared")=="true","raw":result.stdout}


def inspect_children(builder:str,record_id:str)->list[str]:
    result=subprocess.run(["docker","buildx","du","--builder",builder,"--filter",f"parents={record_id}","--verbose"],capture_output=True,text=True)
    if result.returncode!=0:raise SystemExit(f"no se pudieron inspeccionar hijos de {record_id}")
    return [line.split(":",1)[1].strip().rstrip("*") for line in result.stdout.splitlines() if line.startswith("ID:")]


def matches_frozen(record:dict,expected:dict)->bool:
    return (record["parents"]==expected["parents"] and record["description"]==expected["description"] and
            record["size_text"]==expected["size_text"] and record["type"]==expected["type"] and
            record["reclaimable"] is True and record["shared"] is False)


def ordered_records(audit:dict)->list[str]:
    seen=set();ordered=[]
    for chain in audit["chains"]:
        for record_id in chain["candidate_record_ids_leaf_to_root"]:
            if record_id not in seen:seen.add(record_id);ordered.append(record_id)
    return ordered


def main()->int:
    parser=argparse.ArgumentParser();parser.add_argument("--audit",type=Path,required=True);parser.add_argument("--roots",type=Path,required=True);parser.add_argument("--authorization",type=Path,required=True);parser.add_argument("--preflight-only",action="store_true");parser.add_argument("--execute",action="store_true");args=parser.parse_args()
    audit=json.loads(args.audit.read_text());roots=json.loads(args.roots.read_text());records=ordered_records(audit)
    if len(records)!=189 or set(records)!={row["record_id"] for row in audit["candidate_records"]}:raise SystemExit("lista BuildKit divergente")
    expected_by_id={row["record_id"]:row for row in audit["candidate_records"]};allowed=set(records);current=[];missing=[];blocked=[]
    for record_id in records:
        record=inspect_record(roots["builder"],record_id)
        if record is None:missing.append(record_id)
        elif not matches_frozen(record,expected_by_id[record_id]):blocked.append(record_id)
        elif set(inspect_children(roots["builder"],record_id))-allowed:blocked.append(record_id)
        else:current.append(record_id)
    report={"status":"PREFLIGHT_PASS" if not missing and not blocked else "PREFLIGHT_BLOCKED","candidate_count":len(records),"present_eligible":len(current),"missing":missing,"blocked":blocked,"free_bytes":shutil.disk_usage("/").free,"target_available_bytes":21953123664,"resources_modified":False}
    if args.preflight_only:print(json.dumps(report,sort_keys=True));return 0 if report["status"]=="PREFLIGHT_PASS" else 2
    if not args.execute:raise SystemExit("use --preflight-only o --execute; no se ejecutó prune")
    authorization=load_authorization(args.authorization,args.audit,args.roots)
    if report["status"]!="PREFLIGHT_PASS":raise SystemExit("preflight BuildKit bloqueado; no se ejecutó prune")
    target=int(authorization["target_available_bytes"]);before=shutil.disk_usage("/").free;removed=[]
    for record_id in records:
        free_now=shutil.disk_usage("/").free
        if free_now>=target:break
        current_record=inspect_record(roots["builder"],record_id)
        if current_record is None:continue
        if not matches_frozen(current_record,expected_by_id[record_id]):raise SystemExit(f"estado cambió en {record_id}")
        external_children=set(inspect_children(roots["builder"],record_id))-allowed
        if external_children:raise SystemExit(f"aparecieron hijos externos en {record_id}: {sorted(external_children)}")
        result=subprocess.run(["docker","buildx","prune","--builder",roots["builder"],"--filter",f"id={record_id}","--force"],capture_output=True,text=True,check=True)
        free_after=shutil.disk_usage("/").free;still_present=inspect_record(roots["builder"],record_id) is not None
        removed.append({"record_id":record_id,"free_bytes_before":free_now,"free_bytes_after":free_after,"physical_bytes_recovered":max(0,free_after-free_now),"record_still_present":still_present,"stdout":result.stdout.strip().splitlines(),"stderr":result.stderr.strip().splitlines(),"returncode":result.returncode})
    after=shutil.disk_usage("/").free;print(json.dumps({"status":"TARGET_REACHED" if after>=target else "AUTHORIZED_LIST_EXHAUSTED_TARGET_NOT_REACHED","free_bytes_before":before,"free_bytes_after":after,"target_available_bytes":target,"removed":removed,"images_modified":False,"containers_modified":False,"volumes_modified":False},sort_keys=True));return 0 if after>=target else 3


if __name__=="__main__":raise SystemExit(main())
