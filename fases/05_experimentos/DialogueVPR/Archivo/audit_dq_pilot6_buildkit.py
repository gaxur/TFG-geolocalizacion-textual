#!/usr/bin/env python3
"""Reconstruye en solo lectura las cadenas BuildKit de browser-check DQ-PILOT.6."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path


def parse_size(value: str) -> int:
    units = {"B":1,"kB":1000,"MB":1000**2,"GB":1000**3}
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(B|kB|MB|GB)", value)
    if not match:
        raise ValueError(f"tamaño BuildKit no reconocido: {value}")
    return round(float(match.group(1)) * units[match.group(2)])


def parse_du(text: str) -> dict[str, dict]:
    records = {}
    for block in re.split(r"\n\s*\n", text.strip()):
        id_match = re.search(r"^ID:\s+(\S+)", block, re.MULTILINE)
        if not id_match:
            continue
        record_id = id_match.group(1).rstrip("*")
        parents_match = re.search(r"^Parents:\s*\n((?:\s+-\s+\S+\s*\n?)+)", block, re.MULTILINE)
        parents = re.findall(r"-\s+(\S+)", parents_match.group(1)) if parents_match else []
        def field(name):
            match = re.search(rf"^{re.escape(name)}:\s+(.+)$", block, re.MULTILINE)
            return match.group(1).strip() if match else None
        size_text = field("Size")
        records[record_id] = {
            "record_id": record_id,
            "parents": parents,
            "created_at": field("Created at"),
            "mutable": field("Mutable") == "true",
            "reclaimable": field("Reclaimable") == "true",
            "shared": field("Shared") == "true",
            "size_text": size_text,
            "size_bytes": parse_size(size_text),
            "description": field("Description"),
            "usage_count": int(field("Usage count")),
            "last_used": field("Last used"),
            "type": field("Type"),
        }
    return records


def chain(records: dict[str, dict], terminal: str, stop: str) -> list[str]:
    result=[];current=terminal;seen=set()
    while True:
        if current in seen or current not in records:
            raise ValueError(f"cadena inválida en {current}")
        seen.add(current);result.append(current)
        if current == stop:
            return result
        parents=records[current]["parents"]
        if len(parents) != 1:
            raise ValueError(f"se esperaba un padre en {current}: {parents}")
        current=parents[0]


def canonical_sha256(document) -> str:
    return hashlib.sha256(json.dumps(document,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def main() -> int:
    parser=argparse.ArgumentParser();parser.add_argument("--roots",type=Path,required=True);parser.add_argument("--output",type=Path,required=True);args=parser.parse_args()
    if args.output.exists():raise SystemExit("output auditoría BuildKit preexistente")
    roots=json.loads(args.roots.read_text());raw=subprocess.check_output(["docker","buildx","du","--builder",roots["builder"],"--verbose"],text=True);records=parse_du(raw)
    stop=roots["common_protected_base_record"];chains=[];candidate_ids=set()
    for row in roots["removed_image_terminal_records"]:
        ids=chain(records,row["terminal_record_id"],stop)
        if len(ids)!=roots["expected_records_per_build_including_base"]:raise SystemExit(f"longitud de cadena divergente: {row['image_id']}")
        own=ids[:-1];candidate_ids.update(own);chains.append({**row,"record_ids_leaf_to_root":ids,"candidate_record_ids_leaf_to_root":own})
    protected=set()
    for terminal in roots["protected_terminal_records"]:protected.update(chain(records,terminal,stop))
    overlap=sorted(candidate_ids & protected)
    children={record_id:set() for record_id in records}
    for child,record in records.items():
        for parent in record["parents"]:children.setdefault(parent,set()).add(child)
    candidates=[]
    for record_id in sorted(candidate_ids):
        record=records[record_id];outside=sorted(children.get(record_id,set())-candidate_ids)
        candidates.append({**record,"external_children":outside,"protected_overlap":record_id in protected,"eligible":record["reclaimable"] and not record["shared"] and not outside and record_id not in protected})
    logical=sum(row["size_bytes"] for row in candidates);conservative=sum(row["size_bytes"] for row in candidates if row["usage_count"]==1)
    free=shutil.disk_usage("/").free;target=21953123664
    audit={"schema_version":"1.0","contract_version":"dq-pilot6-buildkit-audit-v1","status":"AUDIT_COMPLETE_NO_PRUNE_AUTHORIZED","builder":{"name":roots["builder"],"driver":"docker","buildkit_version":roots["buildkit_version"]},"roots_sha256":hashlib.sha256(args.roots.read_bytes()).hexdigest(),"record_count_total":len(records),"build_count":len(chains),"chains":chains,"candidate_record_count":len(candidates),"candidate_records":candidates,"common_protected_base_record":stop,"protected_record_count":len(protected),"protected_overlap":overlap,"all_candidates_eligible":all(row["eligible"] for row in candidates),"logical_candidate_bytes":logical,"conservative_candidate_bytes":conservative,"current_available_bytes":free,"target_available_bytes":target,"current_deficit_bytes":max(0,target-free),"projected_available_logical_bytes":free+logical,"projected_available_conservative_bytes":free+conservative,"physical_recovery_guaranteed":False,"execution":{"prune_run":False,"docker_modified":False,"weights_downloaded":False,"gpu_used":False}}
    audit["audit_id"]="dq-pilot6-buildkit-audit-sha256-"+canonical_sha256(audit);args.output.parent.mkdir(parents=True);args.output.write_text(json.dumps(audit,sort_keys=True,indent=2)+"\n");print(json.dumps({"status":audit["status"],"records":len(candidates),"eligible":audit["all_candidates_eligible"],"logical_bytes":logical,"conservative_bytes":conservative,"output_sha256":hashlib.sha256(args.output.read_bytes()).hexdigest()},sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
