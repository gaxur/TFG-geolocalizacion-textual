import copy
from importlib import import_module
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

mapillary_evidence_review_d111 = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_review_d111")
D111ReviewError = mapillary_evidence_review_d111.D111ReviewError
phase1_commitment = mapillary_evidence_review_d111.phase1_commitment
simulate = mapillary_evidence_review_d111.simulate
validate_phase1_review = mapillary_evidence_review_d111.validate_phase1_review
validate_phase2_review = mapillary_evidence_review_d111.validate_phase2_review

validate_d111_mapillary_review = import_module("fases.05_experimentos.VLM.scripts.validate_d111_mapillary_review")
validate_package = validate_d111_mapillary_review.validate_package


ROOT = Path("/tmp/opencode/d111-mapillary-review-v1")


def load(path): return json.loads(path.read_text(encoding="utf-8"))


def phase1_review(fixture):
    doc={"schema_version":"1.0","contract_version":"d111-mapillary-phase1-human-review-v1","fixture_id":fixture["fixture_id"],"status":"locked","reviewer_pseudonym":"human-a","locked_at_utc":"2026-11-17T12:00:00Z","records":[],"phase1_commitment":None}
    for candidate in fixture["candidates"]:
        views=[{"view_ref":v["view_ref"],"technical_quality":"acceptable","relevance":"generic_but_usable","representativeness":"representative","decision":"accept","reason_codes":[],"notes_es":None} for v in candidate["views"]]
        complementarity=[{"view_ref":v["view_ref"],"assessment":"adds_information","notes_es":None} for v in candidate["views"][1:]]
        doc["records"].append({"candidate_ref":candidate["candidate_ref"],"views":views,"complementarity":complementarity})
    doc["phase1_commitment"]=phase1_commitment(doc);return doc


def phase2_review(fixture,phase1):
    doc={"schema_version":"1.0","contract_version":"d111-mapillary-phase2-human-review-v1","fixture_id":fixture["fixture_id"],"phase1_commitment":phase1["phase1_commitment"],"status":"reviewed","reviewer_pseudonym":"human-a","reviewed_at_utc":"2026-11-17T13:00:00Z","records":[]}
    for candidate in fixture["candidates"]:
        views=[{"view_ref":v["view_ref"],"geometry_compatibility":"supported","final_decision":"accept","changed_after_geometry":False,"change_justification_es":None,"notes_es":None} for v in candidate["views"]]
        doc["records"].append({"candidate_ref":candidate["candidate_ref"],"views":views,"coverage_status":"accepted_multiview" if len(views)>1 else "accepted_single_view","candidate_notes_es":None})
    return doc


def test_prepared_package_is_private_complete_and_pending():
    result=validate_package(ROOT);assert result=={"package_id":"d111-package-sha256-38d13ebd624ac54b32548d9edcb30c6edeaf02d2a9800efb65dfbc6c86a52b28","candidates":18,"views":50,"human_reviews":0,"privacy_leaks":0}
    package=load(ROOT/"package.json");assert package["summary"]["alternatives"]==32;assert package["summary"]["candidates_without_alternatives"]==2


def test_phase1_and_phase2_validators_accept_complete_human_documents():
    f1=load(ROOT/"phase-1-blind/fixture.json");r1=phase1_review(f1);validate_phase1_review(r1,f1)
    f2=load(ROOT/"phase-2-geometry/fixture.json");r2=phase2_review(f2,r1);validate_phase2_review(r2,f2,r1)


def test_phase1_schema_accepts_free_human_reasons_exported_by_ui():
    fixture=load(ROOT/"phase-1-blind/fixture.json");review=phase1_review(fixture)
    review["records"][0]["views"][0].update(decision="review",reason_codes=["La vista ofrece poco contexto visual"])
    review["phase1_commitment"]=phase1_commitment(review)
    schema=load(Path("schemas/mapillary_evidence_review_d111.schema.json"))
    Draft202012Validator(schema).validate(review);validate_phase1_review(review,fixture)


def test_phase1_rejects_missing_decision_and_metadata_leak():
    fixture=load(ROOT/"phase-1-blind/fixture.json");review=phase1_review(fixture);review["records"][0]["views"][0]["decision"]="";review["phase1_commitment"]=phase1_commitment(review)
    with pytest.raises(D111ReviewError,match="decisión"):validate_phase1_review(review,fixture)
    review=phase1_review(fixture);review["candidate_id"]="forbidden";review["phase1_commitment"]=phase1_commitment(review)
    with pytest.raises(D111ReviewError,match="metadatos"):validate_phase1_review(review,fixture)


def test_phase1_commitment_detects_edit():
    fixture=load(ROOT/"phase-1-blind/fixture.json");review=phase1_review(fixture);review["records"][0]["views"][0]["notes_es"]="editado"
    with pytest.raises(D111ReviewError,match="compromiso"):validate_phase1_review(review,fixture)


def test_phase2_requires_change_justification():
    f1=load(ROOT/"phase-1-blind/fixture.json");r1=phase1_review(f1);f2=load(ROOT/"phase-2-geometry/fixture.json");r2=phase2_review(f2,r1);r2["records"][0]["views"][0]["changed_after_geometry"]=True
    with pytest.raises(D111ReviewError,match="justificación"):validate_phase2_review(r2,f2,r1)


def test_phase2_rejects_incoherent_coverage_and_change_flag():
    f1=load(ROOT/"phase-1-blind/fixture.json");r1=phase1_review(f1);f2=load(ROOT/"phase-2-geometry/fixture.json");r2=phase2_review(f2,r1)
    first=r2["records"][0];first["views"][0]["final_decision"]="reject";first["views"][0]["changed_after_geometry"]=True;first["views"][0]["change_justification_es"]="Geometría incompatible"
    first["views"][1]["final_decision"]="reject";first["views"][1]["changed_after_geometry"]=True;first["views"][1]["change_justification_es"]="Geometría incompatible"
    first["views"][2]["final_decision"]="review";first["views"][2]["changed_after_geometry"]=True;first["views"][2]["change_justification_es"]="Geometría dudosa"
    with pytest.raises(D111ReviewError,match="coverage_status incoherente"):validate_phase2_review(r2,f2,r1)
    r2=phase2_review(f2,r1);r2["records"][0]["views"][0]["changed_after_geometry"]=True;r2["records"][0]["views"][0]["change_justification_es"]="Sin cambio real"
    with pytest.raises(D111ReviewError,match="flag de cambio"):validate_phase2_review(r2,f2,r1)


def test_provisional_simulation_never_claims_human_acceptance():
    result=simulate(load(ROOT/"package.json"));assert result["status"]=="provisional_mechanical_no_human_acceptance";assert result["human_review_used"] is False
    assert result["summary"]["S0"]["candidates_with_evidence"]==18;assert result["summary"]["S2"]["candidates_with_evidence"]==16;assert result["summary"]["S3"]["selected_views"]==32


def test_human_simulation_uses_final_decisions():
    package=load(ROOT/"package.json");f1=load(ROOT/"phase-1-blind/fixture.json");r1=phase1_review(f1);f2=load(ROOT/"phase-2-geometry/fixture.json");r2=phase2_review(f2,r1);result=simulate(package,r2);assert result["status"]=="human_reviewed";assert result["human_review_used"] is True


def test_d109_and_d110_inputs_are_hash_bound_and_unchanged():
    package=load(ROOT/"package.json");assert package["inputs"]["d109_sha256"]=="31c0b027a9cb0d9eb230daaf74a41890d2c200e930b8d7eb59044de86f3de54f";assert package["inputs"]["d110_sha256"]=="b29032bab18c01e8238fcfa49f1b8523001b7939dd94f90592749768ca9b795a"
