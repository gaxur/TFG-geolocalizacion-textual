import json
from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from src.tfg_phase0 import dialogue_text_blocks as blocks, dq_iterative_context as context
from src.tfg_phase0.dq_question_admission import (
    classify_review, confirm_literal_main_review, literal_main_candidate, same_question_literal,
)
from src.tfg_phase0.dialogue_visual_candidate_policy import require_distinctive_support
from src.tfg_phase0.visual_claims_material_candidate import prefer_grounded_material
from src.tfg_phase0.visual_reranking import compile_atomic_claims_v2, qualify_visual_verdict


@pytest.mark.parametrize(("literal", "objects"), [
    ("Veo una fuente ornamental. Hay bancos para sentarse. Se ven setos.",
     ["ornamental_fountain", "bench", "hedge"]),
    ("Veo una fuente. Hay un banco.", []),
    ("¿Hay un monumento? Veo una fotografía de una fuente ornamental.", []),
    ("Tal vez haya una fuente ornamental. No veo un cenador.", []),
    ("Veo un monumento. Rectifico, veo un cenador.", []),
])
def test_explicit_visual_objects_preserve_literal_scope(literal, objects):
    from backend.atlas_api.dialogue_refinement import visual_claims

    source = SimpleNamespace(original_description=literal, human_answers=(), reviewed_text_blocks=None)
    results = visual_claims(source)

    assert [row["claim"]["value"]["object_type"] for row in results] == objects
    for row in results:
        assert row["source_turn"] == 0
        span = row["claim"]["evidence"]["span"]
        assert literal[span["start"]:span["end"]] == row["claim"]["evidence"]["text"]


@pytest.mark.parametrize("verdict", ["supported", "contradicted"])
def test_visual_verdict_requires_binding_to_the_same_element(verdict):
    claim = {"kind": "attribute", "claim_id": "claim", "value": {"subject_entity_id": "sign"}}
    qualified = {"verdict": verdict, "image_id": "photo", "status": "valid"}
    visible = {"claim_id": "claim", "image_sha256": "photo", "element": True, "attribute": True}
    assert qualify_visual_verdict(claim, qualified, grounding_review=visible)["verdict"] == "unverifiable"
    complete = {**visible, "attribute_binding": True}
    assert qualify_visual_verdict(claim, qualified, grounding_review=complete) == qualified
    assert qualify_visual_verdict(claim, qualified, grounding_review={**complete, "image_sha256": "other"})["verdict"] == "unverifiable"
    assert qualify_visual_verdict({**claim, "kind": "object_presence"}, qualified) == qualified
    assert qualify_visual_verdict(claim, {**qualified, "verdict": "unverifiable"})["verdict"] == "unverifiable"


@pytest.mark.parametrize("checks,expected", [
    ({}, "useful"), ({"minor_style": True}, "useful_minor_style"),
    ({"contrast": False}, "limited_discrimination"), ({"novel": False}, "redundant"),
    ({"grounded": False}, "unsupported_premise"), ({"answerable": False}, "unanswerable"),
    ({"methodological": False}, "methodological_violation"),
    ({"terminal": "STOPPED_MEMORY"}, "computational_failure"),
])
def test_dq_review_classification(checks, expected):
    review = dict(terminal="SUCCEEDED", methodological=True, answerable=True, grounded=True, novel=True, contrast=True)
    assert classify_review(**{**review, **checks}) == expected


@pytest.mark.parametrize("question, repeated", [
    ("¿Qué tipo de edificos se ven en la parte derecha de la calle?", True),
    ("¿QUE\u0301 tipo de  edificios se ven en la parte derecha de la calle?", True),
    ("¿Qué tipo de edificios se pueden observar en la parte derecha de la calle?", True),
    ("¿Qué tipo de edificios no se ven en la parte derecha de la calle?", False),
    ("¿Qué tipo de edificios se observan al final de la calle?", False),
    ("¿Qué tipo de edificios quedan ocultos en la parte derecha de la calle?", False),
    ("¿Qué tipo de edificos se ven en la parte izquierda de la calle?", False),
    ("¿Cuántos edificios se ven en la parte derecha de la calle?", False),
    ("¿Qué tipo de vehículos se ven en la parte derecha de la calle?", False),
])
def test_question_repetition_preserves_side_property_and_referent(question, repeated):
    prior = "¿Qué tipo de edificios se ven en la parte derecha de la calle?"
    assert same_question_literal(question, prior) is repeated


def test_question_repetition_recognizes_the_singular_building_typo_in_a_type_question():
    prior = "¿Qué tipo de edificio se ve al fondo de la calle?"
    assert same_question_literal("¿Qué clase de edifico se ve al fondo de la calle?", prior)
    assert not same_question_literal("¿Qué tipo de edifico se ve al lado de la calle?", prior)
    assert not same_question_literal("¿Qué tipo de torre se ve al fondo de la calle?", prior)
    assert not same_question_literal("¿Dónde edifico un muro?", "¿Dónde edificio un muro?")


@pytest.mark.parametrize(("question", "repeated"), [
    ("¿Qué tipo de balconies puedo ver en esta calle?", True),
    ("¿Qué tipo de balconies puedo ver en esta plaza?", False),
    ("¿Qué tipo de balconies no puedo ver en esta calle?", False),
    ("¿Cuántos balcones puedo ver en esta calle?", False),
])
def test_question_repetition_recognizes_the_balcony_loanword_without_changing_scope(question, repeated):
    prior = "¿Qué tipo de balcones puedo ver en esta calle?"
    assert same_question_literal(question, prior) is repeated


def test_window_type_repetition_preserves_quantity_and_reference():
    previous = "¿Qué tipo de ventana tiene el edificio beige?"
    assert same_question_literal("¿Qué tipo de ventanas tiene el edificio beige?", previous)
    assert same_question_literal("¿Qué clase de ventanas presenta el edificio beige?", previous)
    assert not same_question_literal("¿Cuántas ventanas tiene el edificio beige?", previous)
    assert not same_question_literal("¿Qué tipo de ventanas tiene el edificio blanco?", previous)


def test_crossing_type_repetition_preserves_existence_quantity_and_location():
    previous = "¿Qué tipo de paso de peatones se observa en la calle?"
    assert same_question_literal("¿Qué tipo de pasos de peatones se observan en la calle?", previous)
    assert not same_question_literal("¿Se ve algún paso de peatones en la calle?", previous)
    assert not same_question_literal("¿Cuántos pasos de peatones se observan en la calle?", previous)
    assert not same_question_literal("¿Qué tipo de pasos de peatones se observan en la esquina?", previous)


def test_trailing_observation_clause_preserves_new_location_and_negation():
    previous = "¿Qué rasgo físico destaca en el edificio de varias plantas?"
    assert same_question_literal("¿Qué rasgo físico destaca en el edificio de varias plantas que ves?", previous)
    assert same_question_literal("¿Qué rasgo físico destaca en el edificio de varias plantas que se observa?", previous)
    assert not same_question_literal("¿Qué rasgo físico destaca en el edificio de varias plantas que ves a la izquierda?", previous)
    assert not same_question_literal("¿Qué rasgo físico destaca en el edificio de varias plantas que no ves?", previous)


def test_perfect_tense_observation_suffix_preserves_the_traffic_sign_referent():
    previous = "¿Ves una señal de tráfico roja en la calle?"
    assert same_question_literal("¿Ves una señal de tráfico roja en la calle que has visto?", previous)
    assert not same_question_literal("¿Ves una señal de tráfico roja en la calle que has visto a la derecha?", previous)
    assert not same_question_literal("¿Ves una señal de tráfico verde en la calle que has visto?", previous)


def test_candidate_preserves_the_main_literal_under_unchanged_native_validator():
    pytest.importorskip("research.dq_pilot_flexible_v1")
    request = {"round_index": 0, "history": {"prior_questions": [], "turn_count": 0},
               "request_id": "unit", "source_panel_sha256": "a" * 64, "source_ranking_sha256": "b" * 64}
    raw = "<think>Contraste del panel.</think><question>¿Qué forma tiene la fuente? ¿Cuánto mide?</question>"
    kwargs = dict(request=request, request_sha256="c" * 64, terminal="SUCCEEDED")
    proposal = literal_main_candidate(raw, **kwargs)
    start, end = proposal["span"]
    assert proposal["literal"] == raw[start:end] == "¿Qué forma tiene la fuente?"
    assert proposal["projection"]["public_question"] == proposal["literal"]
    assert proposal["automatic_approval"] is False
    assert literal_main_candidate(raw.replace("la fuente", "la foto"), **kwargs) is None
    assert literal_main_candidate(raw, **{**kwargs, "terminal": "STOPPED_MEMORY"}) is None


@pytest.mark.parametrize("clarification,cause", [
    ("¿Es de", "question:incomplete"),
    ("¿Es la fuente de la foto I2?", "question:internal_or_ambiguous_reference"),
    ("¿Qué forma tiene la fuente?", "question:redundant"),
])
def test_literal_main_survives_a_defect_only_in_the_clarification(clarification, cause):
    pytest.importorskip("research.dq_pilot_flexible_v1")
    request = {"round_index": 0, "history": {"prior_questions": [], "turn_count": 0},
               "request_id": "unit", "source_panel_sha256": "a" * 64, "source_ranking_sha256": "b" * 64}
    main = "¿Qué forma tiene la fuente?"
    raw = f"<think>Contraste del panel.</think><question>{main} {clarification}</question>"
    candidate = literal_main_candidate(raw, request=request, request_sha256="c" * 64, terminal="SUCCEEDED")
    assert candidate["literal"] == candidate["projection"]["main_question"] == main
    assert candidate["discarded"] == [clarification]
    assert candidate["validator"] == cause
    assert candidate["automatic_approval"] is False


def test_directed_recovery_verifies_exact_main_without_inheriting_failed_clarification():
    flexible = pytest.importorskip("research.dq_pilot_flexible_v1")
    main = "¿De qué material es el pavimento?"
    clarity = "¿Es de piedra?"
    projection = {"main_question": main, "clarifications": [clarity],
                  "public_question": f"{main} {clarity}", "native_output_sha256": "a" * 64}
    checks = dict.fromkeys(("same_visual_referent", "nonredundant", "grounded_options_or_neutral",
                           "discriminative", "human_answerable"), True)
    review = {"reviewer": "Codex", "ground_truth_used": False, "checks": checks,
              "round_sha256": flexible.canonical_sha256({**projection, "clarifications": [],
                                                         "public_question": main})}
    receipt = {"reviewer": "Codex", "ground_truth_used": False, "main_only_review": review}
    assert confirm_literal_main_review(projection, receipt, flexible.confirm_flexible_review)
    assert projection["clarifications"] == [clarity]
    with pytest.raises(flexible.DQPilotHostError):
        confirm_literal_main_review({**projection, "native_output_sha256": "b" * 64}, receipt,
                                    flexible.confirm_flexible_review)


def test_contrast_prompt_keeps_panel_and_adds_accumulated_description():
    request = {"round_index": 0, "accumulated_description": "There is a stone tower.",
               "history": {"native_text": "Witness: Hay una torre de piedra."}}
    image = {"type": "image", "image_ref": "I1"}
    native = {"messages": [{"content": "Instrucciones base"}, {"content": [image]}]}
    task = context.contrasting_observer_prompt(native, request)
    content = native["messages"][1]["content"]
    assert content[1] is image
    assert request["accumulated_description"] in content[-1]["text"]
    assert "dos referencias" in task and "estados distintos" in task
    assert "propiedad física fija" in task and "luz ambiental" in task


def test_generic_only_visual_support_does_not_change_frozen_aggregate():
    generic = {"claim_id": "g", "state": "supported"}
    distinctive = {"claim_id": "d", "state": "supported"}
    missing = {"claim_id": "d", "state": "unverifiable"}
    rows = [{"candidate_id": "a", "positive_evidence": .5, "claims": [generic, missing]},
            {"candidate_id": "b", "positive_evidence": .8, "claims": [generic, distinctive]},
            {"candidate_id": "c", "positive_evidence": 0, "claims": [missing]}]
    gated, decisions = require_distinctive_support({"candidates": rows}, [
        {"claim_id": "g", "specificity": "generic"}, {"claim_id": "d", "specificity": "distinctive"}])
    assert [row["positive_evidence"] for row in gated["candidates"]] == [0, .8, 0]
    assert decisions[0]["supporting_claim_ids"] == ["g"] and rows[0]["positive_evidence"] == .5


def test_ordinary_f53_admission_rejects_an_explicit_unconfirmed_relation(monkeypatch):
    pytest.importorskip("src.tfg_phase0.osm_candidate_scoring")
    from backend.atlas_api import dialogue_refinement as adapter

    @dataclass(frozen=True)
    class Evidence:
        decisions: tuple = ("would-be eligible",)

    text = "No puedo confirmar si estoy dentro de un parque."
    quote = "dentro de un parque"
    start = text.index(quote)
    extraction = {"entities": [], "relations": [{"negated": False, "evidence": {"support": "explicit",
                   "span": {"start": start, "end": start + len(quote)}}}]}
    audit = {"qwen": {"validation": {"semantically_valid": True, "issues": []},
                      "evidence": SimpleNamespace(extraction=extraction)}, "evidence": Evidence()}
    monkeypatch.setattr(adapter, "_literal_admission", lambda *args: audit)
    monkeypatch.setattr(adapter, "observations_text", lambda _: text)
    checked = adapter.admit_osm_extraction(None, {"prompt_version": "literal-control"}, "{}")
    assert checked["evidence"].decisions == ()
    assert checked["qwen"]["validation"]["issues"][0]["code"] == "f53_uncertainty_asserted"


@pytest.mark.parametrize("literal,translated,kind", [
    ("Veo una torre de piedra.", "I see a stone tower.", "attribute"),
    ("Hay un edificio de ladrillo.", "There is a brick building.", "attribute"),
    ("No veo una torre de piedra.", "I cannot see a stone tower.", "object_presence"),
    ("Veo una torre. Hay un banco de piedra.", "I see a tower. There is a stone bench.", "object_presence"),
])
def test_only_affirmative_material_assigned_to_the_same_entity_replaces_presence(literal, translated, kind):
    state = blocks.begin_cartographic("fixture", literal)
    request = blocks.cartographic_request(state, (), arm="common")
    proposal = blocks.cartographic_proposal(state, [], request, raw_output=json.dumps([
        {"turn": 0, "units": [{"text": translated, "replaces": []}]}]), producer="fixture")
    review = {"decision": "accepted", "reviewer": "fixture", "evidence": "Traducción verificada para el control",
              "proposal_sha256": blocks.digest(proposal), "update_kind": "append",
              "checks": dict.fromkeys((*blocks.REVIEW_CHECKS, "cartographic_fidelity"), True)}
    state = blocks.accept(state, proposal, review, arm="common")
    objects = [r for r in compile_atomic_claims_v2(literal)["claims"] if r["kind"] == "object_presence"]
    assert objects
    source = SimpleNamespace(reviewed_text_blocks=state, original_description=literal, human_answers=())
    rows = prefer_grounded_material(source, [{"claim": objects[0], "source_turn": 0, "review_ref": "fixture"}])
    assert rows[0]["claim"]["kind"] == kind
    if kind == "attribute":
        assert " de " in rows[0]["claim"]["evidence"]["text"]
