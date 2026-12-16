import json

import pytest

from tfg_phase0 import dialogue_text_blocks as blocks


def proposal(state, source, *texts):
    turns = [blocks.literal_turn("¿Qué observas en la plaza?", source)] if state["events"] else []
    arm = "flexible" if turns else "common"
    request = blocks.cartographic_request(state, turns, arm=arm, units_only=bool(turns))
    rows = [{"text": text} for text in texts]
    if not turns:
        rows = [{"turn": 0, "units": [{**row, "replaces": []} for row in rows]}]
    return blocks.cartographic_proposal(state, turns, request, raw_output=json.dumps(rows), producer="fixture")


def admit(state, source, *texts):
    value = proposal(state, source, *texts)
    evidence = blocks.operational_admission(state, value)
    assert evidence["human_semantic_review"] is False
    assert evidence["proposal_sha256"] == blocks.digest(value)
    arm = "flexible" if state["events"] else "common"
    return blocks.accept(state, value, evidence, arm=arm)


@pytest.fixture
def base():
    state = blocks.begin_cartographic("test", "Veo árboles en la plaza.")
    return admit(state, "", "I see trees in the plaza.")


def test_append_refines_and_preserves_negation_and_uncertainty(base):
    e1 = admit(base, "Hay dos árboles medianos en la plaza.", "There are two medium-sized trees in the plaza.")
    e2 = admit(e1, "No veo fuentes en la plaza.", "I cannot see fountains in the plaza.")
    e3 = admit(e2, "Parece que hay bancos en la plaza.", "There seem to be benches in the plaza.")
    assert e3["events"][:-1] == e2["events"]
    assert list(blocks.active_units(e3)) == ["0.1", "1.1", "2.1", "3.1"]
    audit = blocks.prepare_retrieval(e3, lambda text: len(text.split()))
    assert audit["status"] == "READY_FOR_CT2L" and audit["round"] == 3
    assert blocks.active_units(json.loads(json.dumps(e3))) == blocks.active_units(e3)


@pytest.mark.parametrize("source,output", [
    ("Hay dos fuentes en la plaza.", "There are three fountains in the plaza."),
    ("Hay dos fuentes en la plaza.", "There are two fountains beside the plaza."),
    ("Hay dos fuentes en la plaza.", "There are two fountains in the plaza. There are benches in the plaza."),
    ("Hay dos fuentes en la plaza. Hay bancos en la plaza.", "There are two fountains in the plaza."),
    ("Hay dos fuentes en la plaza?", "There are two fountains in the plaza."),
    ("No veo fuentes en la plaza.", "There are no fountains in the plaza."),
    ("Parece que hay bancos en la plaza.", "There are benches in the plaza."),
    ("No veo árboles en la plaza.", "I cannot see trees in the plaza."),
    ("En realidad solo veo bancos.", "I only see benches."),
    ("Esos son medianos.", "They are medium-sized."),
])
def test_unmatched_grounding_requires_review(base, source, output):
    assert blocks.operational_admission(base, proposal(base, source, output)) is None
    assert list(blocks.active_units(base)) == ["0.1"]


def test_unparsed_prior_referent_and_conflicting_value_require_review(base):
    count = admit(base, "Hay dos árboles en la plaza.", "There are two trees in the plaza.")
    candidate = proposal(count, "Hay tres árboles en la plaza.", "There are three trees in the plaza.")
    assert blocks.operational_admission(count, candidate) is None
    unresolved = blocks.begin_cartographic("scoped", "Veo arbolado solo en la calle vecina.")
    output = proposal(unresolved, "", "I only see trees in the adjacent street.")
    trusted = {"decision": "accepted", "proposal_sha256": blocks.digest(output), "reviewer": "fixture",
               "evidence": "observación adyacente", "checks": dict.fromkeys((*blocks.REVIEW_CHECKS, "cartographic_fidelity"), True)}
    unresolved = blocks.accept(unresolved, output, trusted, arm="common")
    candidate = proposal(unresolved, "Veo árboles en la plaza.", "I see trees in the plaza.")
    assert blocks.operational_admission(unresolved, candidate) is None


def test_tampered_evidence_and_duplicates_are_rejected(base):
    source = "Hay dos fuentes en la plaza."
    candidate = proposal(base, source, "There are two fountains in the plaza.")
    proof = blocks.operational_admission(base, candidate)
    for invalid in ({**proof, "human_semantic_review": True}, {**proof, "proposal_sha256": "0" * 64},
                    {**proof, "update_kind": "explicit_correction"}):
        with pytest.raises(blocks.BlockError, match="admisión operativa divergente"):
            blocks.accept(base, candidate, invalid, arm="flexible")
    duplicate = proposal(base, "Hay árboles en la plaza.", "There are trees in the plaza.")
    assert blocks.operational_admission(base, duplicate) is None
    with pytest.raises(blocks.BlockError, match="repitió"):
        proposal(base, "Veo árboles en la plaza.", "I see trees in the plaza.")
    turn = blocks.literal_turn("¿Qué observas?", source)
    request = blocks.cartographic_request(base, [turn], arm="flexible", units_only=True)
    with pytest.raises(blocks.BlockError, match="único campo text"):
        blocks.decode_cartographic(request, '[{"text":"There are two fountains in the plaza.","replaces":["0.1"]}]')


def test_question_with_alternate_scope_requires_review(base):
    turn = blocks.literal_turn("¿Hay árboles en la otra plaza?", "Hay dos árboles en la plaza.")
    request = blocks.cartographic_request(base, [turn], arm="flexible", units_only=True)
    p = blocks.cartographic_proposal(base, [turn], request,
        raw_output='[{"text":"There are two trees in the plaza."}]', producer="fixture")
    assert blocks.operational_admission(base, p) is None


@pytest.mark.parametrize("source,text", [
    ("Los edificios tienen fachadas de ladrillo.", "The buildings have brick facades."),
    ("Dos calles estrechas salen de esquinas opuestas.", "Two narrow streets leave from opposite corners."),
    ("La torre queda detrás del mercado.", "The tower stands behind the market."),
    ("No hay pasos de peatones junto a la entrada.", "There are no crosswalks by the entrance."),
    ("Parece que la fachada es de piedra.", "The facade appears to be made of stone."),
    ("Sí, hay árboles pegados a la fachada.", "There are trees next to the facade."),
])
def test_general_append_is_replayable_and_preserves_units(base, source, text):
    value = proposal(base, source, text)
    assert blocks.operational_admission(base, value, mode="bounded") is None
    assert blocks.operational_admission(base, value, mode="strict") is None
    evidence = blocks.operational_admission(base, value, mode="general")
    assert evidence["admission"] == "dialogue-general-append-v1"
    assert evidence["decision"] == "admitted"
    assert evidence["literal_sha256"] == blocks.text_digest(source)
    assert "absence_of_contradictions" in evidence["checks_not_established"]
    accepted = blocks.accept(base, value, evidence, arm="flexible")
    assert accepted["events"][:-1] == base["events"]
    assert blocks.active_units(json.loads(json.dumps(accepted))) == {**blocks.active_units(base), "1.1": text}
    assert blocks.prepare_retrieval(accepted, lambda text: len(text.split()))["status"] == "READY_FOR_CT2L"


def test_general_reuses_bounded_receipt(base):
    value = proposal(base, "Hay dos fuentes en la plaza.", "There are two fountains in the plaza.")
    assert blocks.operational_admission(base, value, mode="general") == blocks.operational_admission(base, value)


@pytest.mark.parametrize("source,text,decision,reason", [
    ("Me equivoqué, la fachada es de piedra.", "The facade is made of stone.", "explicit_correction",
     "literal_correction_marker"),
    ("No veo árboles en la plaza.", "I cannot see trees in the plaza.", "detected_conflict", "incompatible_patterns"),
    ("No estoy segura.", "I am not sure.", "human_review", "ambiguous_reference_or_answer"),
    ("Esos quedan a la derecha.", "They are on the right.", "human_review", "ambiguous_reference_or_answer"),
    ("Parece que es de ladrillo.", "It is made of brick.", "human_review", "ambiguous_reference_or_answer"),
    ("Quizás la fachada sea de ladrillo.", "The facade is made of brick.", "human_review",
     "uncertainty_marker_mismatch"),
    ("No hay comercios.", "There are shops.", "human_review", "negation_marker_mismatch"),
    ("Hay un comercio junto al portal.", None, "human_review", "empty_output_unverified"),
])
def test_general_keeps_exceptional_updates_out_of_active_units(base, source, text, decision, reason):
    value = proposal(base, source, *([text] if text else []))
    evidence = blocks.operational_admission(base, value, mode="general")
    assert (evidence["decision"], evidence["reason"]) == (decision, reason)
    with pytest.raises(blocks.BlockError, match="admisión operativa divergente"):
        blocks.accept(base, value, evidence, arm="flexible")
    assert list(blocks.active_units(base)) == ["0.1"]


def test_general_detects_unrestricted_lexical_conflict():
    state = blocks.begin_cartographic("building", "La torre está detrás del mercado.")
    value = proposal(state, "", "The tower is behind the market.")
    state = blocks.accept(state, value, blocks.operational_admission(state, value, mode="general"), arm="common")
    value = proposal(state, "La torre no está detrás del mercado.", "The tower is not behind the market.")
    assert blocks.operational_admission(state, value, mode="general")["decision"] == "detected_conflict"


def test_general_rejects_duplicate_and_invalid_units(base):
    source = "La fachada es de piedra."
    text = "The facade is made of stone."
    for value in (proposal(base, source, text, text),
                  proposal(base, source, "<|endoftext|>")):
        with pytest.raises(blocks.BlockError):
            blocks.operational_admission(base, value, mode="general")
    value = proposal(base, source, text)
    evidence = blocks.operational_admission(base, value, mode="general")
    with pytest.raises(blocks.BlockError, match="admisión operativa divergente"):
        blocks.accept(base, value, {**evidence, "checks_not_established": []}, arm="flexible")
