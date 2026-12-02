#!/usr/bin/env python3
"""Valida revisiones bilingües sin inferir decisiones humanas ni promover automáticamente."""
from __future__ import annotations
import argparse,hashlib,json
from pathlib import Path
DIMENSIONS={"polarity_preserved","alternatives_preserved","spatial_relations_preserved","proper_names_preserved","uncertainty_preserved","discriminative_content_preserved","no_added_information","no_deleted_constraints","single_clear_question","natural_spanish"}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def validate_cases(document,expected_ids):
 rows=document.get("cases",[])
 if len(rows)!=12 or {row.get("case_id") for row in rows}!=set(expected_ids):raise ValueError("casos de revisión incompletos")
 for row in rows:
  checks=row.get("checks")
  if not isinstance(checks,dict) or set(checks)!=DIMENSIONS or any(type(value)is not bool for value in checks.values()):raise ValueError(f"rúbrica incompleta: {row.get('case_id')}")
  if row.get("decision") not in {"acceptable","reject","unresolved"} or not isinstance(row.get("justification"),str) or not row["justification"].strip():raise ValueError(f"decisión/justificación ausente: {row.get('case_id')}")
 return rows
def main():
 p=argparse.ArgumentParser();p.add_argument("--run-root",type=Path,required=True);p.add_argument("--user-supplement",type=Path,required=True);p.add_argument("--independent-review",type=Path,required=True);p.add_argument("--output",type=Path);a=p.parse_args();holistic=a.run_root/"user-holistic-review.json";report=a.run_root/"report.json"
 first=json.loads(a.user_supplement.read_text());second=json.loads(a.independent_review.read_text())
 if first.get("holistic_review_sha256")!=sha(holistic) or first.get("independent_reviewer") is not False:raise ValueError("suplemento de usuario no ligado")
 first_rows=validate_cases(first,[f"T{i:02}" for i in range(1,13)])
 reviewer=second.get("reviewer",{})
 if reviewer.get("independent_from_model_generation") is not True or reviewer.get("independent_from_first_reviewer") is not True or not reviewer.get("reviewer_id") or not reviewer.get("bilingual_competence_basis") or not reviewer.get("reviewed_at_utc"):raise ValueError("segunda revisión no es independiente/completa")
 bindings=second.get("bindings",{})
 if bindings.get("run_report_sha256")!=sha(report) or bindings.get("user_holistic_review_sha256")!=sha(holistic):raise ValueError("segunda revisión no ligada")
 second_rows=validate_cases(second,[f"R{i:02}" for i in range(1,13)])
 if any(row["decision"]=="unresolved" for row in first_rows+second_rows):status="ADJUDICATION_REQUIRED"
 elif any(row["decision"]=="reject" or not all(row["checks"].values()) for row in first_rows+second_rows):status="TRANSLATOR_REJECTED"
 else:status="TWO_REVIEWS_COMPLETE_PROMOTION_DECISION_REQUIRED"
 result={"schema_version":"1.0","contract_version":"dq-pilot26-bilingual-review-validation-v1","status":status,"run_report_sha256":sha(report),"user_holistic_review_sha256":sha(holistic),"user_supplement_sha256":sha(a.user_supplement),"independent_review_sha256":sha(a.independent_review),"automatic_promotion":False}
 if a.output:a.output.write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
 print(json.dumps(result,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
