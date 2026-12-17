import copy
from importlib import import_module
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

digest = import_module("fases.03_catalogo.Mapillary.mapillary_evidence_selector_v2").digest

mapillary_visual_signals_d115 = import_module("fases.05_experimentos.VLM.research.mapillary_visual_signals_d115")
D115SignalError = mapillary_visual_signals_d115.D115SignalError
association_representativeness_prediction = mapillary_visual_signals_d115.association_representativeness_prediction
duplicate_diversity_screen = mapillary_visual_signals_d115.duplicate_diversity_screen
metadata_relevance_prediction = mapillary_visual_signals_d115.metadata_relevance_prediction
reserve_order = mapillary_visual_signals_d115.reserve_order
run_s2a_offline = mapillary_visual_signals_d115.run_s2a_offline
validate_policy = mapillary_visual_signals_d115.validate_policy


ROOT = Path(__file__).resolve().parents[4]
D115 = json.loads((ROOT / "fases/05_experimentos/VLM/config/d115_mapillary_visual_signals_s2a.json").read_text())
D112 = json.loads((ROOT / "fases/03_catalogo/Mapillary/config/mapillary_evidence_selector_v2_d112.json").read_text())


def opp(cid, iid, *, sha=None, sequence="s1", inside=True, distance=0, phash=None):
    return {"candidate_id": cid, "image_id": iid, "image_sha256": sha or iid.zfill(64)[-64:], "inside_interior": inside, "on_boundary": False, "position_relation": "interior" if inside else "outside", "classification": "camera_inside_candidate" if inside else "camera_outside_view_compatible", "ambiguity_status": "spatially_unique", "surface_distance_m": distance, "center_distance_m": distance + 1, "fov_basis": "hypothetical_policy", "circular_difference_degrees": 0, "automatic_warnings": [], "quality_score": 0.5, "source_pixels": 100, "sequence_id": sequence, "perceptual_hash": phash, "geometry_compatibility": "supported"}


def signal(row, dimension, decision="PASS", label=None):
    labels = {"technical_quality": "acceptable", "stable_urban_relevance": "relevant_stable_environment", "cell_representativeness": "representative"}
    return {"candidate_id": row["candidate_id"], "image_id": row["image_id"], "image_sha256": row["image_sha256"], "dimension": dimension, "decision": decision, "predicted_label": labels[dimension] if decision == "PASS" else None, "abstention_reason": "dimension_not_implemented" if decision == "NOT_IMPLEMENTED" else "uncertain" if decision == "ABSTAIN" else None, "error_code": "error" if decision == "ERROR" else None, "prediction_id": "p"}


def run(rows, quality, relevance, representativeness, *, projection=False):
    candidates = [{"candidate_id": value} for value in sorted({row["candidate_id"] for row in rows})]
    sort_rows=lambda values:sorted(values,key=lambda row:(row["candidate_id"],row.get("image_id","")))
    hashes = {"candidate_scope_sha256": digest(candidates), "opportunities_sha256": digest(sort_rows(rows)), "quality_predictions_sha256": digest(sort_rows(quality)), "relevance_predictions_sha256": digest(sort_rows(relevance)), "representativeness_predictions_sha256": digest(sort_rows(representativeness)), "d112_policy_sha256": "a" * 64, "d115_policy_sha256": "b" * 64}
    return run_s2a_offline(candidates=candidates, opportunities=rows, quality_predictions=quality, relevance_predictions=relevance, representativeness_predictions=representativeness, d112_policy=D112, d115_policy=D115, input_hashes=hashes, projection_enabled=projection)


def test_policy_and_association_schema():
    validate_policy(D115)
    prediction = association_representativeness_prediction(candidate_id="c", image_id="i", image_sha256="a" * 64, geometry_source_sha256="b" * 64, policy_sha256="c" * 64)
    schema = json.loads((ROOT / "schemas/d115_association_visual_signal_prediction.schema.json").read_text())
    Draft202012Validator(schema).validate(prediction)
    assert prediction["decision"] == "NOT_IMPLEMENTED" and prediction["candidate_context_used"] is True and prediction["geometry_used"] is True
    other = association_representativeness_prediction(candidate_id="c2", image_id="i", image_sha256="a" * 64, geometry_source_sha256="b" * 64, policy_sha256="c" * 64)
    assert prediction["task_id"] != other["task_id"]


def test_metadata_relevance_is_never_pass():
    prediction = metadata_relevance_prediction(candidate_id="c", image_id="i", image_sha256="a" * 64, policy_sha256="b" * 64)
    assert prediction["decision"] == "NOT_IMPLEMENTED" and prediction["predicted_label"] is None


def test_missing_semantic_dimensions_yields_explicit_insufficiency():
    row = opp("c", "1")
    result = run([row], [signal(row, "technical_quality")], [signal(row, "stable_urban_relevance", "NOT_IMPLEMENTED")], [signal(row, "cell_representativeness", "NOT_IMPLEMENTED")])
    assert result["summary"]["selected"] == 0 and result["summary"]["insufficient"] == 1
    reasons = result["records"][0]["attempted_opportunities"][0]["reason_codes"]
    assert "stable_urban_relevance:not_implemented" in reasons and "cell_representativeness:not_implemented" in reasons


@pytest.mark.parametrize("dimension,state", [("technical_quality", "ABSTAIN"), ("stable_urban_relevance", "ERROR"), ("cell_representativeness", "FAIL")])
def test_any_required_nonpass_is_ineligible(dimension, state):
    row = opp("c", "1")
    signals = {name: signal(row, name, state if name == dimension else "PASS") for name in ("technical_quality", "stable_urban_relevance", "cell_representativeness")}
    result = run([row], [signals["technical_quality"]], [signals["stable_urban_relevance"]], [signals["cell_representativeness"]], projection=True)
    assert result["summary"]["selected"] == 0


def test_quality_abstain_skips_to_complete_alternative():
    first, second = opp("c", "1", sequence="s1"), opp("c", "2", sequence="s2")
    quality = [signal(first, "technical_quality", "ABSTAIN"), signal(second, "technical_quality")]
    relevance = [signal(first, "stable_urban_relevance"), signal(second, "stable_urban_relevance")]
    representativeness = [signal(first, "cell_representativeness"), signal(second, "cell_representativeness")]
    result = run([first, second], quality, relevance, representativeness, projection=True)
    assert result["records"][0]["primary"]["image_id"] == "2"


def test_complete_signals_project_to_unchanged_d112_core():
    row = opp("c", "1")
    result = run([row], [signal(row, "technical_quality")], [signal(row, "stable_urban_relevance")], [signal(row, "cell_representativeness")], projection=True)
    assert result["summary"]["selected"] == 1
    assert result["records"][0]["primary"]["image_id"] == "1"
    assert result["protocol"]["d112_core_modified"] is False and result["records"][0]["ranking_effect"] == "none"


def test_sequence_round_robin_orders_reserves_without_claiming_complementarity():
    rows = [opp("c", "1", sequence="s1"), opp("c", "2", sequence="s1"), opp("c", "3", sequence="s2")]
    diversity = duplicate_diversity_screen(rows)
    order = [row["image_id"] for row in reserve_order(rows, diversity)["c"]]
    assert order == ["1", "3", "2"]


def test_near_duplicate_is_abstain_screen_but_not_primary_gate():
    rows = [opp("c", "1", phash="0000000000000000"), opp("c", "2", phash="0000000000000001")]
    diversity = duplicate_diversity_screen(rows)
    assert [row["decision"] for row in diversity] == ["PASS", "ABSTAIN"]
    signals = {name: [signal(row, name) for row in rows] for name in ("technical_quality", "stable_urban_relevance", "cell_representativeness")}
    result = run(rows, signals["technical_quality"], signals["stable_urban_relevance"], signals["cell_representativeness"], projection=True)
    assert result["summary"]["selected"] == 1


def test_permutation_invariance_and_forbidden_fields():
    rows = [opp("a", "1"), opp("b", "2")]
    signals = {name: [signal(row, name) for row in rows] for name in ("technical_quality", "stable_urban_relevance", "cell_representativeness")}
    left = run(rows, signals["technical_quality"], signals["stable_urban_relevance"], signals["cell_representativeness"], projection=True)
    right = run(list(reversed(rows)), list(reversed(signals["technical_quality"])), list(reversed(signals["stable_urban_relevance"])), list(reversed(signals["cell_representativeness"])), projection=True)
    assert left == right
    bad = copy.deepcopy(rows); bad[0]["ct2l_rank"] = 1
    with pytest.raises(Exception, match="prohibido"):
        run(bad, signals["technical_quality"], signals["stable_urban_relevance"], signals["cell_representativeness"])
