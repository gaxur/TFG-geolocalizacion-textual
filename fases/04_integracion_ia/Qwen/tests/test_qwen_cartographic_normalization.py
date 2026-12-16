import json
from copy import deepcopy
from types import SimpleNamespace

import pytest

from tfg_phase0 import qwen_cartographic_normalization as normalization
from tfg_phase0 import qwen_fidelity_lexical as profile
from tfg_phase0 import dialogue_fidelity_equivalence as fidelity
from tfg_phase0 import dialogue_observer_surface_aliases as surface


blocks = normalization.blocks


def native(*texts):
    return json.dumps([{"turn": 0, "units": [{"text": text, "replaces": []} for text in texts]}])


def e0(source, texts):
    inp = profile.operation_input(blocks.begin_cartographic("fixture", source), [])
    return normalization.assess(inp, native(*texts))


@pytest.mark.parametrize("source,before,after", [
    ("No distingo el paso subterráneo. Hay dos arcos.",
     "I don't see the passage. There are two arches.", "I don't see the underpass. There are two arches."),
    ("Hay dos surtidores de agua potable en el jardín. No hay torres.",
     "There are two water fountains in the garden. There are no towers.",
     "There are two drinking fountains in the garden. There are no towers."),
    ("La glorieta de tráfico está junto al puente.",
     "The road junction is beside the bridge.", "The roundabout is beside the bridge."),
    ("No puedo confirmar si hay una fuente ornamental en el parque.",
     "I cannot confirm whether there is a fountain in the park.",
     "I cannot confirm whether there is an ornamental fountain in the park."),
    ("Veo las sucursales bancarias.", "I see the banks.", "I see the bank branches."),
])
def test_held_out_explicit_types_are_corrected_with_literal_offsets(source, before, after):
    result = e0(source, [before])
    assert result["raw_output"] == native(before)
    assert result["original_verdict"]["decision"] == "terminal"
    assert result["changes_applied"] and result["admitted_units"] == [after]
    assert result["final_verdict"]["decision"] == "admit"
    change, = result["changes_proposed"]
    start, stop = change["source"]["span"]
    assert source[start:stop] == change["source"]["literal"]
    start, stop = change["span"]
    assert before[start:stop] == change["from"]
    assert before[:start] + change["to"] + before[stop:] == after


@pytest.mark.parametrize("source,text,accepted", [
    ("Veo el paso de peatones.", "I see the crosswalk.", True),
    ("Veo un banco para sentarse.", "I see a bench.", True),
    ("Veo una entidad bancaria.", "I see a bank.", True),
    ("Hay un banco.", "There is a bank.", False),
    ("No veo fuentes.", "I don't see springs.", False),
    ("Veo una sucursal bancaria.", "I see a branch office of a bank.", False),
    ("Veo un paso de peatones.", "I see a footpath.", False),
    ("Hay dos sucursales bancarias.", "There is a bank.", False),
    ("No hay dos sucursales bancarias.", "There are two banks.", False),
    ("No veo la sucursal bancaria.", "There is no bank.", False),
    ("No puedo confirmar si hay una sucursal bancaria.", "There is a bank.", False),
    ("La sucursal bancaria está detrás del puente.", "The bank is in front of the bridge.", False),
    ("Veo la sucursal bancaria.", "I see a bank.", False),
    ("Hay una sucursal bancaria. Hay una sucursal bancaria.", "There is a bank.", False),
    ("Hay una sucursal bancaria. Hay una entidad bancaria.", "There is a bank. There is a bank.", False),
])
def test_counterexamples_preserve_raw_and_abstain_when_needed(source, text, accepted):
    result = e0(source, [text])
    assert not result["changes_applied"] and result["corrected_output"] is None
    assert result["raw_output"] == native(text)
    assert result["admitted_units"] == ([text] if accepted else None)


def test_local_match_does_not_publish_when_another_proposition_is_invented():
    result = e0("Hay una sucursal bancaria. Veo un puente.",
                ["There is a bank. I see a bridge. The bridge is next to the tower."])
    assert len(result["changes_proposed"]) == 1 and result["proposed_output"] is not None
    assert result["final_verdict"]["reason"] == "SEMANTIC_MISMATCH"
    assert result["admitted_units"] is None and not result["changes_applied"]


@pytest.mark.parametrize(("answer", "translation"), [
    ("No sé.", "I don't know."),
    ("No lo sé.", "I do not know."),
    ("No estoy segura.", "I’m not sure."),
    ("No estoy seguro.", "I am not sure."),
    ("No puedo comprobarlo.", "I can't tell."),
])
def test_plain_uncertainty_preserves_literal_and_the_next_round(answer, translation):
    from tfg_phase0 import qwen_cartographic_blocks as cartographic

    original = "Veo una plaza."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a square.")))
    question = "¿Hay una fuente en la plaza?"
    early = cartographic.operation_input(state, [blocks.literal_turn(question, answer)], arm="flexible",
                                         units_only=True, units_prompt_version=blocks.SEGMENTED_UNITS_PROMPT_VERSION)
    raw = json.dumps([{"text": translation}])
    result = normalization.assess(early, raw)
    assert result["raw_output"] == raw and result["admitted_units"] == []
    assert result["final_verdict"]["reason"] == "NO_NEW_OBSERVATION"
    assert normalization.assess(early, json.dumps([{"text": "There is a fountain."}]))["admitted_units"] is None
    updated = accept_fixture(early, result)
    assert blocks.active_units(updated) == blocks.active_units(state)
    assert updated["events"][-1]["proposal"]["turns"][0]["answer"] == answer

    later = cartographic.operation_input(updated, [blocks.literal_turn("¿Qué ves?", "Veo un puente.")], arm="flexible",
                                         units_only=True, units_prompt_version=blocks.SEGMENTED_UNITS_PROMPT_VERSION)
    assert normalization.assess(later, '[{"text":"I see a bridge."}]')["admitted_units"] == ["I see a bridge."]


def test_uncertainty_with_an_additional_fact_requires_coverage():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una plaza."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a square.")))
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué ves?", "No estoy segura, pero veo un puente.")])
    assert normalization.assess(inp, '[{"text":"I am not sure."}]')["admitted_units"] is None


def test_sidewalk_pavement_uncertainty_preserves_the_observed_referent():
    original = "Veo una señal de paso de peatones y bolardos entre la acera y la calzada."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    state = accept_fixture(initial, normalization.assess(initial, native(
        "I see a pedestrian crossing sign and bollards between the sidewalk and the roadway.",
    )))
    question = "¿Qué tipo de pavimento hay en la acera?"
    answer = "No distingo el pavimento de la acera."
    inp = profile.operation_input(state, [blocks.literal_turn(question, answer)])
    raw = json.dumps([{"text": "The type of pavement on the sidewalk is not discernible."}])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw
    assert result["final_verdict"]["category"] == "observer_uncertainty"
    assert result["admitted_units"] == []
    updated = accept_fixture(inp, result)
    assert updated["events"][:-1] == state["events"]
    assert updated["events"][-1]["proposal"]["turns"][0]["answer"] == answer
    assert blocks.active_units(updated) == blocks.active_units(state)

    for translation in (
        "The type of pavement on the sidewalk is discernible.",
        "The pavement on the sidewalk is asphalt.",
        "The type of pavement on the roadway is not discernible.",
        "The type of pavement on the sidewalk is not discernible. It is asphalt.",
    ):
        assert normalization.assess(inp, json.dumps([{"text": translation}]))["admitted_units"] is None
    other_question = profile.operation_input(state, [blocks.literal_turn("¿De qué color es la acera?", answer)])
    assert normalization.assess(other_question, raw)["admitted_units"] is None
    missing_anchor = profile.operation_input(blocks.begin_cartographic("other", "Veo una plaza."), [])
    missing_state = accept_fixture(missing_anchor, normalization.assess(missing_anchor, native("I see a square.")))
    without_sidewalk = profile.operation_input(missing_state, [blocks.literal_turn(question, answer)])
    assert normalization.assess(without_sidewalk, raw)["admitted_units"] is None

    later = profile.operation_input(updated, [blocks.literal_turn("¿Qué ves?", "Veo un puente.")])
    assert normalization.assess(later, '[{"text":"I see a bridge."}]')["admitted_units"] == ["I see a bridge."]


def test_sidewalk_uncertainties_preserve_the_three_observer_turns():
    original = "Veo una señal de paso de peatones y bolardos entre la acera y la calzada."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    base = accept_fixture(initial, normalization.assess(initial, native(
        "I see a pedestrian crossing sign and bollards between the sidewalk and the roadway.",
    )))
    pavement = profile.operation_input(base, [blocks.literal_turn(
        "¿Qué tipo de pavimento hay en la acera?", "No distingo el pavimento de la acera.",
    )])
    state = accept_fixture(pavement, normalization.assess(pavement, '[{"text":'
        '"The type of pavement on the sidewalk is not discernible."}]'))
    question = "¿Cuál es la anchura aproximada de la acera en este lugar?"
    answer = "No puedo estimar la anchura de la acera."
    inp = profile.operation_input(state, [blocks.literal_turn(question, answer)])
    raw = json.dumps([{"text": "The width of the sidewalk cannot be estimated."}])
    result = normalization.assess(inp, raw)
    assert result["final_verdict"]["category"] == "observer_uncertainty"
    assert result["admitted_units"] == []
    updated = accept_fixture(inp, result)
    assert updated["events"][:-1] == state["events"]
    assert updated["events"][-1]["proposal"]["turns"][0]["answer"] == answer
    assert blocks.active_units(updated) == blocks.active_units(base)

    for translation in (
        "The width of the sidewalk can be estimated.",
        "The sidewalk is about two meters wide.",
        "The width of the roadway cannot be estimated.",
        "The width of the sidewalk cannot be estimated. It is two meters wide.",
    ):
        assert normalization.assess(inp, json.dumps([{"text": translation}]))["admitted_units"] is None
    other_question = profile.operation_input(state, [blocks.literal_turn("¿Cuál es la anchura de la calzada?", answer)])
    assert normalization.assess(other_question, raw)["admitted_units"] is None

    colour_question = "¿Qué color tiene la acera en este lugar?"
    colour_answer = "No puedo determinar el color de la acera."
    colour = profile.operation_input(updated, [blocks.literal_turn(colour_question, colour_answer)])
    colour_raw = json.dumps([{"text": "The color of the sidewalk cannot be determined."}])
    colour_result = normalization.assess(colour, colour_raw)
    assert colour_result["raw_output"] == colour_raw
    assert colour_result["final_verdict"]["category"] == "observer_uncertainty"
    assert colour_result["admitted_units"] == []
    final = accept_fixture(colour, colour_result)
    assert final["events"][:-1] == updated["events"]
    assert final["events"][-1]["proposal"]["turns"][0]["answer"] == colour_answer
    assert blocks.active_units(final) == blocks.active_units(base)

    for translation in (
        "The color of the sidewalk can be determined.",
        "The sidewalk is gray.",
        "The color of the roadway cannot be determined.",
        "The color of the sidewalk cannot be determined. It is gray.",
    ):
        assert normalization.assess(colour, json.dumps([{"text": translation}]))["admitted_units"] is None
    other_question = profile.operation_input(updated, [blocks.literal_turn("¿Qué color tiene la calzada?", colour_answer)])
    assert normalization.assess(other_question, colour_raw)["admitted_units"] is None


def test_paving_fragment_requires_the_observed_square_and_the_exact_question():
    from backend.atlas_api.dialogue_refinement import visual_claims

    original = "Veo una plaza. Hay una torre con un reloj."
    state = blocks.begin_cartographic("fixture", original)
    e0_input = profile.operation_input(state, [])
    state = accept_fixture(e0_input, normalization.assess(
        e0_input, native("I see a plaza. There is a tower with a clock."),
    ))
    question = "¿Qué material se usa para la superficie de la plaza?"
    answer = "Losas de piedra clara."
    translated = "The plaza surface is made of light stone slabs."
    raw = json.dumps([{"text": translated}])
    inp = profile.operation_input(state, [blocks.literal_turn(question, answer)])
    result = normalization.assess(inp, raw)
    assert result["admitted_units"] == [translated] and result["source"] == answer
    assert result["literal_question_binding"]["question"] == question
    updated = accept_fixture(inp, result)
    next_input = profile.operation_input(updated, [blocks.literal_turn("¿De qué color es la puerta?", "No puedo confirmarlo.")])
    uncertainty = normalization.assess(next_input, '[{"text":"I cannot confirm."}]')
    assert uncertainty["admitted_units"] == []
    proposal = blocks.cartographic_proposal(updated, next_input["turns"], next_input["request"],
                                           raw_output=uncertainty["corrected_output"], producer="fixture")
    history, active = blocks._replay(updated)
    review = normalization.review(proposal, active, original, history)
    latest = blocks.accept(updated, proposal, review, arm=next_input["request"]["arm"])
    source = SimpleNamespace(original_description=original, human_answers=(answer, "No puedo confirmarlo."),
                             reviewed_text_blocks=latest)
    assert visual_claims(source) == visual_claims(SimpleNamespace(original_description=original, human_answers=()))
    assert normalization.assess(inp, raw.replace("light", "dark"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("plaza", "road"))["admitted_units"] is None
    other_question = profile.operation_input(state, [blocks.literal_turn("¿De qué es la torre?", answer)])
    assert normalization.assess(other_question, raw)["admitted_units"] is None
    multiple = blocks.begin_cartographic("several", "Veo dos plazas.")
    multiple_input = profile.operation_input(multiple, [])
    multiple = accept_fixture(multiple_input, normalization.assess(multiple_input, native("I see two plazas.")))
    ambiguous = profile.operation_input(multiple, [blocks.literal_turn(question, answer)])
    assert normalization.assess(ambiguous, raw)["admitted_units"] is None


def test_pavement_uncertainty_with_an_explicit_referent_keeps_the_old_content():
    original = "Veo un arco de piedra. Veo una plaza."
    e0_input = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    state = accept_fixture(e0_input, normalization.assess(e0_input, native("I see a stone arch. I see a square.")))
    answer = "No puedo confirmarlo."
    question = "¿Qué material tiene la superficie de la plaza?"
    inp = profile.operation_input(state, [blocks.literal_turn(question, answer)])
    raw = json.dumps([{"text": "No can confirm the material of the plaza's surface."}])
    result = normalization.assess(inp, raw)
    assert result["admitted_units"] == [] and result["corrected_output"] == "[]"
    assert result["source"] == answer and result["raw_output"] == raw
    updated = accept_fixture(inp, result)
    assert blocks._replay(state)[1] == blocks._replay(updated)[1]
    assert normalization.assess(inp, raw.replace("plaza", "road"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("surface.", "surface. I see a fountain."))["admitted_units"] is None
    other = profile.operation_input(state, [blocks.literal_turn("¿De qué color es el arco?", answer)])
    assert normalization.assess(other, raw)["admitted_units"] is None


@pytest.mark.parametrize("with_observed_relation,wrong_component", [
    (False, False), (True, False), (False, True),
])
def test_group_of_buildings_retains_observed_members_and_full_support(
        with_observed_relation, wrong_component):
    inp = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una plaza."), [])
    state = accept_fixture(inp, normalization.assess(inp, native("I see a square.")))
    relation = " que rodean la plaza" if with_observed_relation else ""
    answer = (
        f"Veo edificios de varias plantas con balcones{relation}. "
        "Uno tiene la fachada rojiza y numerosas ventanas blancas. "
        "A ambos lados hay soportales de piedra sobre columnas robustas."
    )
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué edificios se ven?", answer)])
    columns = "slender" if wrong_component else "robust"
    text = ("I see multi-story buildings with balconies surrounding the square. "
            "One has a reddish facade and numerous white windows. "
            f"On both sides there are stone porticos supported by {columns} columns.")
    raw = json.dumps([{"text": text}])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw
    if wrong_component:
        assert result["admitted_units"] is None and not result["changes_applied"]
    elif with_observed_relation:
        assert result["admitted_units"] == [text] and not result["changes_applied"]
    else:
        assert result["admitted_units"] == [text.replace(" surrounding the square", "")]
        change, = result["changes_proposed"]
        start, stop = change["span"]
        assert result["changes_applied"] and text[start:stop] == change["from"] == " surrounding the square"
    assert normalization.lexicon._parse(("One has a white facade.",), "en")[1]


def accept_fixture(inp, result):
    approved_raw = result["corrected_output"] or result["raw_output"]
    request, state, turns = (inp[key] for key in ("request", "state", "turns"))
    proposal = blocks.cartographic_proposal(state, turns, request, raw_output=approved_raw, producer="fixture")
    review = {"decision": "accepted", "reviewer": "fixture", "evidence": "Traducción comprobada en el control local",
              "proposal_sha256": blocks.digest(proposal), "update_kind": "append",
              "checks": dict.fromkeys((*blocks.REVIEW_CHECKS, "cartographic_fidelity"), True)}
    return blocks.accept(state, proposal, review, arm=request["arm"])


def test_e0_to_e3_preserve_structure_and_admitted_history():
    inp = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una torre."), [])
    state = accept_fixture(inp, normalization.assess(inp, native("I see a tower.")))
    steps = [
        ("Hay una sucursal bancaria.", "There is a bank.", "There is a bank branch."),
        ("No veo el paso subterráneo.", "I don't see the passage.", "I don't see the underpass."),
        ("Veo el paso de peatones.", "I see the pedestrian path.", "I see the pedestrian crossing."),
    ]
    for index, (source, before, after) in enumerate(steps, 1):
        turns = [blocks.literal_turn("¿Qué observas?", source)]
        inp = profile.operation_input(state, turns)
        raw = json.dumps([{"text": before}])
        state_before = blocks.digest(state)
        result = normalization.assess(inp, raw)
        assert result["turn"] == index and result["admitted_units"] == [after]
        assert not any(key in result["corrected_output"] for key in ('"replaces"', '"turn"'))
        assert blocks.digest(state) == state_before
        state = accept_fixture(inp, result)
        assert blocks.active_units(state)[f"{index}.1"] == after
    assert list(blocks.active_units(state).values()) == ["I see a tower.", *(after for _, _, after in steps)]


@pytest.mark.parametrize("answer,output,expected", [
    ("Veo una intersección de calles estrechas.",
     "I see narrow streets intersecting at the corner where the curved facade is located.",
     "I see narrow streets intersecting."),
    ("Distingo un cruce de calles anchas.", "I can see an intersection of wide streets.",
     "I can see an intersection of wide streets."),
    ("Veo una intersección de calles estrechas.",
     "I see wide streets intersecting at the corner where the curved facade is located.", None),
    ("Veo una intersección de calles estrechas.", "I am at an intersection of narrow streets.", None),
    ("No distingo una intersección de calles estrechas.", "I see narrow streets intersecting.", None),
    ("Veo una intersección de calles estrechas junto a la plaza.", "I see narrow streets intersecting.", None),
])
def test_visible_intersection_preserves_width_visibility_and_location(answer, output, expected):
    inp = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una fachada curva en una esquina."), [])
    state = accept_fixture(inp, normalization.assess(inp, native("I see a curved facade at a corner.")))
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de calles ves?", answer)])
    raw = json.dumps([{"text": output}])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw
    assert result["admitted_units"] == ([expected] if expected else None)
    assert result["changes_applied"] is bool(expected and expected != output)
    if result["changes_applied"]:
        change, = result["changes_proposed"]
        start, end = change["span"]
        assert output[:start] + output[end:] == expected
        assert change["source"]["literal"] in answer


def test_repeated_position_preserves_new_uncertainty(monkeypatch):
    monkeypatch.setattr(fidelity, "observer", surface)
    cross = "Delante de mí se alza una cruz de piedra sobre un pedestal."
    admitted_cross = "Ahead, a stone cross stands on a pedestal."
    inp = profile.operation_input(blocks.begin_cartographic("fixture", cross), [])
    state = accept_fixture(inp, normalization.assess(inp, native(admitted_cross)))
    source = cross + " No puedo identificar con seguridad otros elementos arquitectónicos u ornamentales en el entorno."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué observas?", source)])
    repeated = "A stone cross on a pedestal is visible ahead."
    uncertain = "I cannot identify with certainty other architectural or ornamental elements in the surroundings."
    raw = json.dumps([{"text": f"{repeated} {uncertain}"}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw
    assert receipt["original_verdict"]["reason"] == "DUPLICATE_OR_MIXED_TURN"
    assert receipt["admitted_units"] == [uncertain]
    reviewed = accept_fixture(inp, receipt)
    assert list(blocks.active_units(reviewed).values()) == [admitted_cross, uncertain]
    for changed in (repeated, f"{repeated} There are no other architectural elements."):
        invalid = normalization.assess(inp, json.dumps([{"text": changed}]))
        assert invalid["admitted_units"] is None
        assert not invalid["changes_applied"]


@pytest.mark.parametrize("model_text", [
    "No puedo confirmarlo.",
    "The witness states they cannot confirm the type of window on the tower.",
    "The witness cannot confirm the type of facade of the corner building at the top.",
    "No can confirm.",
    "No can confirm the type of clock.",
])
def test_unqualified_uncertainty_preserves_text_and_later_answer(model_text):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una torre."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a tower.")))
    prior = dict(blocks.active_units(state))
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de ventana tiene?", "No puedo confirmarlo.")])
    raw = json.dumps([{"text": model_text}])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw
    assert result["admitted_units"] == []
    assert normalization.assess(inp, "[]")["final_verdict"] == result["final_verdict"]
    for unsupported in ("The tower has rectangular windows.", model_text + " It is a tower with stone windows.",
                        "No can confirm the type of clock but it is analog.",
                        "The witness can confirm the type of facade.",
                        "The witness cannot confirm the type of facade because it is stone."):
        assert normalization.assess(inp, json.dumps([{"text": unsupported}]))["admitted_units"] is None

    updated = accept_fixture(inp, result)
    assert blocks.active_units(updated) == prior
    proposal = updated["events"][-1]["proposal"]
    history, active = blocks._replay(state)
    assert normalization.review(proposal, active, state["original"]["literal"], history)["verdict"] == result["final_verdict"]
    following = profile.operation_input(updated, [blocks.literal_turn("¿Hay una fuente?", "Hay una fuente ornamental.")])
    approved = normalization.assess(following, json.dumps([{"text": "There is an ornamental fountain."}]))
    assert approved["admitted_units"] == ["There is an ornamental fountain."]


def test_visual_projection_preserves_prior_claims_for_verified_empty_uncertainty():
    from backend.atlas_api.dialogue_refinement import visual_claims

    original = "Veo una plaza. Hay una torre con un reloj."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a plaza. There is a tower with a clock.")))
    answer = "No puedo confirmarlo."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de reloj se ve en la torre?", answer)])
    proposal = blocks.cartographic_proposal(state, inp["turns"], inp["request"], raw_output="[]", producer="fixture")
    history, active = blocks._replay(state)
    review = normalization.review(proposal, active, original, history)
    reviewed = blocks.accept(state, proposal, review, arm=inp["request"]["arm"])
    before = visual_claims(SimpleNamespace(original_description=original, human_answers=()))
    source = SimpleNamespace(original_description=original, human_answers=(answer,), reviewed_text_blocks=reviewed)
    assert len(before) == 2 and visual_claims(source) == before

    source.human_answers = ("No veo la torre.",)
    assert visual_claims(source) == []
    source.human_answers = (answer,)
    source.reviewed_text_blocks = deepcopy(reviewed)
    source.reviewed_text_blocks["events"][-1]["review"].pop("admission")
    assert visual_claims(source) == []


def test_pharmacy_visibility_survives_explicit_street_width_abstention():
    from backend.atlas_api.dialogue_refinement import visual_claims
    from src.tfg_phase0.visual_claims_material_candidate import grounded_visual_details

    original = "Veo una farmacia. La calle es asfaltada."
    inp = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    state = accept_fixture(inp, normalization.assess(inp, native("I see a pharmacy. The street is asphalted.")))
    question = "¿Cuál es la anchura de la calle donde se ve la farmacia?"
    answer = "No puedo confirmar la anchura de la calle."
    followup = profile.operation_input(state, [blocks.literal_turn(question, answer)])
    assessed = normalization.assess(followup, json.dumps([{
        "text": "The width of the street where the pharmacy is visible cannot be confirmed."
    }]))
    assert assessed["admitted_units"] == []
    proposal = blocks.cartographic_proposal(state, followup["turns"], followup["request"],
                                           raw_output=assessed["corrected_output"], producer="fixture")
    history, active = blocks._replay(state)
    review = normalization.review(proposal, active, original, history)
    state = blocks.accept(state, proposal, review, arm=followup["request"]["arm"])
    source = SimpleNamespace(original_description=original, human_answers=(answer,), reviewed_text_blocks=state)

    claims = visual_claims(source)

    assert [row["claim"]["value"]["object_type"] for row in claims] == ["pharmacy"]
    detail, = grounded_visual_details(source, claims)
    assert detail["source_turn"] == 0 and detail["status"] == "requires_image_grounding"
    assert detail["claim"]["value"]["attribute"] == "surface"
    assert detail["claim"]["value"]["attribute_value"] == "asphalt"
    assert detail["claim"]["evidence"]["text"] == "calle es asfaltada"


@pytest.mark.parametrize("bad", ['{"turn":0,"units":[]}', '[]',
                                '[{"turn":0,"units":[{"text":"There is a bank.","replaces":["0.1"]}]}]',
                                '[{"turn":0,"units":[{"text":"There is a bank.","text":"Other","replaces":[]}]}]'])
def test_structure_is_checked_before_proposing_changes(bad):
    inp = profile.operation_input(blocks.begin_cartographic("fixture", "Hay una sucursal bancaria."), [])
    result = normalization.assess(inp, bad)
    assert result["structural"]["decision"] == "reject"
    assert result["raw_output"] == bad and not result["changes_proposed"]


@pytest.mark.parametrize(("output", "admitted"), [
    ("No can confirm if trees are present in the immediate surroundings or identify their type with certainty.", True),
    ("No can confirm if trees are present in the immediate surroundings.", False),
    ("No can confirm if trees are present in the park or identify their type with certainty.", False),
    ("There are no trees in the immediate surroundings.", False),
])
def test_normalization_repairs_negation_only_when_both_uncertainties_are_preserved(output, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una torre."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a tower.")))
    source = "No puedo confirmar si hay árboles en el entorno cercano ni identificar su tipo con seguridad."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de árboles?", source)])
    original = json.dumps([{"text": output}])
    result = normalization.assess(inp, original)
    assert result["raw_output"] == original and result["changes_applied"] is admitted
    if admitted:
        assert result["admitted_units"][0].startswith("I cannot confirm")
        assert [fact["modality"] for fact in result["final_verdict"]["facts"]] == ["unconfirmed", "unconfirmed"]
    else:
        assert result["admitted_units"] is None


@pytest.mark.parametrize(("output", "admitted"), [
    ("No can confirm if there is a water source visible in the plaza.", True),
    ("I cannot confirm whether there is a water fountain in the square.", True),
    ("No can confirm if there is a water source visible in the park.", False),
    ("There is no water source in the plaza.", False),
    ("I cannot confirm if there is a drinking fountain in the plaza.", False),
])
def test_fountain_normalization_preserves_uncertainty_scope_and_kind(output, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una plaza."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a square.")))
    turno = blocks.literal_turn("¿Hay alguna fuente de agua visible en la plaza?",
                                "No puedo confirmar si hay una fuente de agua en la plaza.")
    inp = profile.operation_input(state, [turno])
    original = json.dumps([{"text": output}])
    result = normalization.assess(inp, original)
    assert result["raw_output"] == original
    assert bool(result["admitted_units"]) is admitted
    if admitted:
        fact, = result["final_verdict"]["facts"]
        assert fact["modality"] == "unconfirmed" and fact["negated"] is False
        assert fact["arguments"][0] == "water_fountain" and fact["arguments"][-1] == "square"


@pytest.mark.parametrize(("tone", "ending", "admitted"), [
    ("light", "In the distance, an open area and a mural can be seen.", True),
    ("dark", "In the distance, an open area and a mural can be seen.", False),
    ("light", "Nearby, an open area and a mural can be seen.", False),
    ("light", "In the distance, an open area can be seen.", False),
])
def test_openness_repair_uses_the_comparison_from_the_literal(tone, ending, admitted):
    source = ("Veo una calle peatonal con adoquines claros y edificios de varias plantas. "
              "Al fondo se ve una zona más abierta y un mural.")
    first = f"A pedestrian street with {tone}-colored paving stones and multi-story buildings is visible."
    raw = native(f"{first} {ending}")
    inp = profile.operation_input(blocks.begin_cartographic("fixture", source), [])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw and result["changes_applied"] is admitted
    if admitted:
        assert result["admitted_units"] == [f"{first} In the distance, a more open area and a mural can be seen."]
        assert result["changes_proposed"][0]["source"]["literal"] == "una zona más abierta"
    else:
        assert result["admitted_units"] is None


def test_paver_uncertainty_keeps_the_previously_identified_street():
    initial = profile.operation_input(blocks.begin_cartographic(
        "fixture", "Veo una calle peatonal con adoquines claros y edificios de varias plantas.",
    ), [])
    state = accept_fixture(initial, normalization.assess(initial, native(
        "A pedestrian street with light-colored paving stones and multi-story buildings is visible.",
    )))
    inp = profile.operation_input(state, [blocks.literal_turn(
        "¿Qué tipo de adoquines hay en la calle peatonal?", "No puedo confirmar el tipo de adoquines de la calle.",
    )])
    raw = json.dumps([{"text": "No can confirm the type of paving stones in the pedestrian street."}])
    result = normalization.assess(inp, raw)
    assert result["admitted_units"] == ["I cannot confirm the type of paving stones in the pedestrian street."]
    assert result["raw_output"] == raw
    assert normalization.assess(inp, raw.replace("pedestrian street", "plaza"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("No can confirm", "I can confirm"))["admitted_units"] is None


def test_pedestrian_street_translation_preserves_direct_visibility_and_paver_tone():
    source = "Veo una calle peatonal con adoquines claros y edificios de varias plantas."
    target = "I see a pedestrian street with light-colored paving stones and multi-story buildings."
    assert e0(source, [target])["admitted_units"] == [target]
    assert e0(source, [target.replace("light-colored", "dark-colored")])["admitted_units"] is None
    assert e0(source, [target.removeprefix("I see ")])["admitted_units"] is None


@pytest.mark.parametrize(("side", "subject", "admitted"), [
    ("right", "a café", True),
    ("left", "a café", False),
    ("right", "a park", False),
])
def test_lateral_visibility_repair_preserves_side_and_referent(side, subject, admitted):
    source = "Veo un edificio de varias plantas. A mi derecha se ve una cafetería."
    raw = native(f"I see a multi-story building. To my {side}, there is {subject}.")
    inp = profile.operation_input(blocks.begin_cartographic("fixture", source), [])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw and result["changes_applied"] is admitted
    if admitted:
        assert result["admitted_units"] == ["I see a multi-story building. To my right, I can see a café."]
        assert result["changes_proposed"][0]["source"]["literal"] == "A mi derecha se ve"
    else:
        assert result["admitted_units"] is None


@pytest.mark.parametrize(("balcony", "building", "admitted"), [
    ("Above", "grey stone elements on the ground floor", True),
    ("Below", "grey stone elements on the ground floor", False),
    ("Above", "white stone elements on the ground floor", False),
    ("Above", "grey stone elements on the upper floors", False),
])
def test_architectural_normalization_preserves_material_scope_and_level(balcony, building, admitted):
    source = "Veo un edificio de varias plantas. A mi derecha se ve una cafetería."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", source), [])
    e0_raw = native("I see a multi-story building. To my right, I can see a café.")
    state = accept_fixture(initial, normalization.assess(initial, e0_raw))
    answer = ("La fachada del edificio es beige y en la planta baja hay elementos de piedra gris. "
              "Sobre la cafetería hay balcones con barandillas metálicas negras. "
              "No puedo confirmar el uso de las plantas superiores.")
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de edificios se ven?", answer)])
    target = (f"There is a multi-story building with a beige facade and {building}. "
              f"{balcony} the café, there are metal balconies with black railings. "
              "The use of the upper floors cannot be confirmed.")
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"] is admitted
    if admitted:
        expected = ("The building has a beige facade and grey stone elements on the ground floor. "
                    "Above the café, there are balconies with black metal railings. "
                    "The use of the upper floors cannot be confirmed.")
        assert receipt["admitted_units"] == [expected]
        assert len(receipt["changes_proposed"]) == 2
        edited = target
        for edit in receipt["changes_proposed"]:
            start, end = edit["span"]
            low, high = edit["source"]["span"]
            assert edited[start:end] == edit["from"] and answer[low:high] == edit["source"]["literal"]
            edited = edited[:start] + edit["to"] + edited[end:]
        assert edited == expected
    else:
        assert receipt["admitted_units"] is None


@pytest.mark.parametrize(("target", "admitted"), [
    ("The sidewalk is separated from the road by small metallic bollards.", True),
    ("The sidewalk is separated from the roadway by metal bollards.", False),
    ("There are small metal bollards beside the road.", False),
    ("The sidewalk is separated from a park by small metal bollards.", False),
])
def test_bollards_preserve_size_and_both_sides_of_the_boundary(target, admitted):
    source = "La acera está separada de la calzada por pequeños bolardos metálicos."
    assert bool(e0(source, [target])["admitted_units"]) is admitted


@pytest.mark.parametrize(("side", "admitted"), [("right", True), ("left", False)])
def test_bollards_recover_observer_direction_when_the_street_stretch_is_explicit(side, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "En el tramo de calle que continúa a mi derecha hay bolardos metálicos junto a las aceras."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué estructura se ve?", answer)])
    raw = json.dumps([{"text": f"Metallic bollards can be seen on the {side} side of the street alongside the sidewalks."}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"] is admitted
    if admitted:
        expected = "There are metal bollards along the sidewalks in the stretch of street continuing to my right."
        assert receipt["admitted_units"] == [expected]
        assert receipt["changes_proposed"][0]["source"]["literal"] + "." == answer
    else:
        assert receipt["admitted_units"] is None


def test_bollards_preserve_an_explicit_street_section_at_start_of_translation():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "En el tramo de calle que continúa a mi derecha hay bolardos metálicos junto a las aceras."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué estructura se ve?", answer)])
    target = "In the section of the street continuing to my right, there are metal bollards alongside the sidewalks."
    raw = json.dumps([{"text": target}])

    assert normalization.assess(inp, raw)["admitted_units"] == [target]
    assert normalization.assess(inp, raw.replace("right", "left"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("sidewalks", "bike lane"))["admitted_units"] is None


@pytest.mark.parametrize(("target", "admitted"), [
    ("On the right side of the street, there are multi-story buildings.", True),
    ("The street continues to the right between multi-story buildings.", True),
    ("The street continues to the left between multi-story buildings.", False),
    ("On the left side of the street, there are multi-story buildings.", False),
    ("On the right side of the plaza, there are multi-story buildings.", False),
    ("On the right side of the street, there are single-story buildings.", False),
    ("On the right side of the street, there are multi-story buildings. There is a tower.", False),
])
def test_street_continuation_repair_is_bound_to_the_observers_side_and_buildings(target, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una farmacia."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a pharmacy.")))
    answer = "A mi derecha, la calle continúa entre edificios de varias plantas."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué edificios se ven a la derecha?", answer)])
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"] is admitted
    if admitted:
        assert receipt["admitted_units"] == ["To my right, the street continues between multi-story buildings."]
        assert receipt["changes_proposed"][0]["source"]["literal"] + "." == answer
    else:
        assert receipt["admitted_units"] is None


def test_initial_street_continuation_recovers_the_observers_side():
    literal = "A mi derecha, la calle continúa entre edificios de varias plantas."
    inp = profile.operation_input(blocks.begin_cartographic("fixture", literal), [])
    raw = native("The street continues to the right between multi-story buildings.")
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == ["To my right, the street continues between multi-story buildings."]


@pytest.mark.parametrize(("targets", "admitted"), [
    (["No can confirm if there are trees on the street. Also cannot confirm their type or their relation to the architecture."],
     True),
    (["No can confirm if there are trees in the park. Also cannot confirm their type or their relation to the architecture."],
     False),
    (["I cannot confirm whether there are trees in the street. I can confirm their type and position relative to the buildings."],
     False),
    (["I cannot confirm whether there are trees in the street.",
      "I also cannot confirm their type or their position relative to the buildings."], False),
])
def test_tree_uncertainty_requires_the_same_antecedent_and_building_scope(targets, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle. Hay un paso de peatones."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street. There is a crosswalk.")))
    answer = ("No puedo confirmar si hay árboles en la calle. "
              "Tampoco puedo confirmar su tipo ni su posición respecto a los edificios.")
    inp = profile.operation_input(state, [blocks.literal_turn("¿Dónde se ven los árboles?", answer)])
    raw = json.dumps([{"text": target} for target in targets])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"] is admitted
    if admitted:
        expected = ("I cannot confirm if there are trees on the street. "
                    "I also cannot confirm their type or their position relative to the buildings.")
        assert receipt["admitted_units"] == [expected]
        assert len(receipt["changes_proposed"]) == 2
        assert {fact["modality"] for fact in receipt["final_verdict"]["facts"]} == {"unconfirmed"}
    else:
        assert receipt["admitted_units"] is None


@pytest.mark.parametrize(("target", "admitted"), [
    ("Trees are visible in the distance. I cannot confirm if they are along the street.", True),
    ("Trees are visible nearby. I cannot confirm if they are along the street.", False),
    ("Trees are visible in the distance. They are along the street.", False),
])
def test_visible_distant_trees_do_not_confirm_a_street_alignment(target, admitted):
    source = "Al fondo se ven árboles. No puedo confirmar si están a lo largo de la calle."
    assert bool(e0(source, [target])["admitted_units"]) is admitted


@pytest.mark.parametrize(("target", "admitted"), [
    ("I see trees, but I cannot confirm that they are large.", True),
    ("I can see trees, but I can't confirm whether they are large.", True),
    ("I see trees, but I cannot confirm that they are small.", False),
    ("I see large trees.", False),
    ("I see trees.", False),
    ("I cannot confirm whether there are trees or if they are large.", False),
])
def test_trees_remain_visible_while_size_is_unconfirmed(target, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "Veo árboles, pero no puedo confirmar que sean grandes."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Hay árboles grandes?", answer)])
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and not receipt["changes_applied"]
    assert bool(receipt["admitted_units"]) is admitted


@pytest.mark.parametrize(("target", "admitted", "corrected"), [
    ("The tower is a high red-brick tower.", True, True),
    ("It is a tall reddish brick tower.", True, False),
    ("It is a low red-brick tower.", False, False),
    ("It is a tall light-brick tower.", False, False),
    ("The tower is high and made of stone.", False, False),
    ("It is a tall red-brick building.", False, False),
])
def test_tower_translation_keeps_its_height_and_brick_tone(target, admitted, corrected):
    description = "Me encuentro en una plaza. Hay una torre con un reloj."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", description), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I am in a square. There is a tower with a clock.")))
    answer = "Es una torre alta de ladrillo rojizo."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de torre con un reloj se puede ver en la plaza?", answer)])
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"] is corrected
    assert bool(receipt["admitted_units"]) is admitted
    if corrected:
        assert receipt["admitted_units"] == ["The tower is a high reddish-brick tower."]
        assert receipt["changes_proposed"][0]["source"]["literal"] + "." == answer


@pytest.mark.parametrize(("color", "material", "side", "admitted"), [
    ("white", "stone", "left", True),
    ("beige", "stone", "left", False),
    ("white", "wooden", "left", False),
    ("white", "stone", "right", False),
])
def test_portico_translation_keeps_the_facade_column_material_and_observer_side(color, material, side, admitted):
    description = "Veo una plaza. Hay una torre con un reloj."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", description), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a plaza. There is a tower with a clock.")))
    answer = "A mi izquierda hay un edificio con fachada blanca, balcones y soportales con columnas de piedra."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué edificio ves?", answer)])
    target = f"A {color} building with balconies and porticos with {material} columns can be seen on the {side}."
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"] is admitted
    if admitted:
        expected = "To my left, there is a building with a white facade, balconies and porticos with stone columns."
        assert receipt["admitted_units"] == [expected]
    else:
        assert receipt["admitted_units"] is None


@pytest.mark.parametrize(("target", "admitted"), [
    ("A red building can be seen on the right side of the plaza.", True),
    ("A red building can be seen on the left side of the plaza.", False),
    ("A white building can be seen on the right side of the plaza.", False),
    ("A red tower can be seen on the right side of the plaza.", False),
])
def test_brick_building_restores_material_shade_and_observer_side(target, admitted):
    source = "Veo una plaza. Hay una torre con un reloj."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", source), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a plaza. There is a tower with a clock.")))
    answer = "A mi derecha se ve un edificio de ladrillo rojizo."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué edificios se ven?", answer)])
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"] is admitted
    if admitted:
        assert receipt["admitted_units"] == ["To my right, I can see a reddish brick building."]
        assert receipt["changes_proposed"][0]["source"]["literal"] + "." == answer
    else:
        assert receipt["admitted_units"] is None


@pytest.mark.parametrize(("target", "admitted", "corrected"), [
    ("No can confirm if there are trees near the stone arch in the square.", True, True),
    ("I cannot confirm whether there are trees near the stone arch in the plaza.", True, False),
    ("No can confirm if there are trees near the brick arch in the square.", False, False),
    ("No can confirm if there are trees near the stone arch in the street.", False, False),
    ("There are no trees near the stone arch in the square.", False, False),
])
def test_arch_tree_observation_keeps_uncertainty_and_referent(target, admitted, corrected):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo un arco de piedra. Veo una plaza."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a stone arch. I see a square.")))
    answer = "No puedo confirmar si hay árboles cerca del arco de piedra en la plaza."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Hay árboles cerca del arco?", answer)])
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"] is corrected
    assert bool(receipt["admitted_units"]) is admitted
    if corrected:
        assert receipt["admitted_units"] == ["I cannot confirm if there are trees near the stone arch in the square."]


@pytest.mark.parametrize(("target", "admitted", "corrected"), [
    ("The type of balconies cannot be confirmed.", True, True),
    ("I cannot confirm the type of the balconies visible on the street.", True, False),
    ("The type of balconies visible in the square cannot be confirmed.", False, False),
    ("The balconies are closed.", False, False),
])
def test_street_balcony_uncertainty_retains_the_literal_scope(target, admitted, corrected):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "No puedo confirmar el tipo de los balcones que se ven en la calle."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de balcones ves?", answer)])
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw
    assert receipt["changes_applied"] is corrected
    assert bool(receipt["admitted_units"]) is admitted
    if corrected:
        assert receipt["admitted_units"] == ["The type of the balconies visible on the street cannot be confirmed."]
        assert receipt["changes_proposed"][0]["source"]["literal"] + "." == answer


@pytest.mark.parametrize(("target", "admitted", "corrected"), [
    ("The buildings visible on the street are of several floors with light facades.", True, True),
    ("I see multi-story buildings with light-colored façades.", True, False),
    ("The buildings visible on the street are of several floors with dark facades.", False, False),
    ("The buildings visible on the street are of three floors with light facades.", False, False),
    ("The buildings visible in the plaza are of several floors with light facades.", False, False),
])
def test_facade_observation_keeps_height_tone_and_literal_scope(target, admitted, corrected):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "Veo edificios de varias plantas con fachadas claras."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué edificios ves?", answer)])
    raw = json.dumps([{"text": target}])
    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw
    assert receipt["changes_applied"] is corrected
    assert bool(receipt["admitted_units"]) is admitted
    if corrected:
        assert receipt["admitted_units"] == ["The buildings visible are of several floors with light facades."]
        assert receipt["changes_proposed"][0]["source"]["literal"] + "." == answer


@pytest.mark.parametrize(("target", "admitted"), [
    ("No can confirm if a traffic sign is visible or if it is an entry prohibition sign.", True),
    ("I cannot confirm whether a traffic sign can be seen or whether it is a no-entry sign.", True),
    ("I cannot confirm if a traffic sign is visible.", False),
    ("I cannot confirm if a traffic sign is visible or if it is a stop sign.", False),
    ("I can confirm that a no-entry sign is visible.", False),
])
def test_traffic_sign_uncertainty_preserves_visibility_and_type(target, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "No puedo confirmar si se ve una señal de tráfico ni si es de prohibición de entrada."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de señal ves?", answer)])
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)

    assert receipt["raw_output"] == raw
    assert bool(receipt["admitted_units"]) is admitted
    if target.startswith("No can confirm"):
        assert receipt["admitted_units"] == [
            "I cannot confirm if a traffic sign is visible or if it is an entry prohibition sign."
        ]


@pytest.mark.parametrize(("target", "admitted"), [
    ("I cannot confirm how the surface of the floor in the square is.", True),
    ("I cannot confirm what the surface of the plaza is like.", True),
    ("I cannot confirm what the surface of the street is like.", False),
    ("The surface of the square is paved.", False),
])
def test_square_surface_translation_preserves_referent_and_uncertainty(target, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una plaza."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a square.")))
    answer = "No puedo confirmar cómo es la superficie del suelo de la plaza."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Cómo describirías la superficie?", answer)])
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)

    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == ([target] if admitted else None)


def test_shop_window_type_uncertainty_preserves_kind_and_visibility():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "No puedo confirmar qué tipo de escaparate se ve."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de escaparate se ve?", answer)])
    raw = json.dumps([{"text": "No can confirm what type of shop window is visible."}])

    receipt = normalization.assess(inp, raw)

    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == ["I cannot confirm what type of shop window is visible."]
    assert normalization.assess(inp, raw.replace("shop window", "door"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("what type of shop window is visible", "whether a shop window is visible"))[
        "admitted_units"] is None


@pytest.mark.parametrize(("target", "admitted"), [
    ("A physical feature that stands out on the building's facade is an ornamental plaque.", True),
    ("An ornamental plaque is visible on the facade.", True),
    ("An ornamental plaque is visible inside the building.", False),
    ("A commercial sign is visible on the facade.", False),
])
def test_facade_plaque_translation_keeps_ornamental_type_and_position(target, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo un edificio."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a building.")))
    answer = "En la fachada se ve una placa ornamental."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué rasgo destaca en la fachada?", answer)])
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)

    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == ([target] if admitted else None)


def test_facade_position_repair_preserves_observer_sides_and_uncertainty():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = ("A mi derecha se ve una fachada gris ornamentada. "
              "No puedo confirmar qué rasgo destaca en la fachada de mi izquierda.")
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué distingue las fachadas?", answer)])
    target = "A right-facing facade is gray and ornate. I cannot confirm what feature distinguishes the left-facing facade."
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)

    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == ["To my right, an ornate gray facade is visible. "
                                        "I cannot confirm what feature stands out on the facade to my left."]
    assert receipt["changes_proposed"][0]["source"]["literal"] == answer
    assert normalization.assess(inp, raw.replace("right-facing", "left-facing"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("gray", "white"))["admitted_units"] is None
    affirmative = raw.replace("I cannot confirm what feature distinguishes the left-facing facade", "The left facade is ornate")
    assert normalization.assess(inp, affirmative)["admitted_units"] is None


@pytest.mark.parametrize(("change", "expected"), [
    (None, True),
    (("A right facade", "A left facade"), False),
    (("gray", "white"), False),
    (("black sign", "white sign"), False),
    (("large windows", "small windows"), False),
    (("entrance featuring a black sign", "black sign above the entrance"), False),
    (("the left facade", "the right facade"), False),
    (("I cannot confirm the appearance of the left facade", "The left facade is ornate"), False),
])
def test_facade_details_keep_their_side_and_the_other_side_uncertain(change, expected):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = ("A la derecha se ve una fachada gris ornamentada, con una entrada con cartel negro y ventanas grandes. "
              "No puedo confirmar cómo es la de la izquierda.")
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué distingue las fachadas?", answer)])
    target = ("A right facade is gray and ornate, with an entrance featuring a black sign and large windows. "
              "I cannot confirm the appearance of the left facade.")
    if change:
        target = target.replace(*change)

    receipt = normalization.assess(inp, json.dumps([{"text": target}]))

    canonical = ("To my right, an ornate gray facade is visible, with an entrance with a black sign and large windows. "
                 "I cannot confirm the appearance of the left facade.")
    assert receipt["admitted_units"] == ([canonical] if expected else None)
    if expected:
        edit, = receipt["changes_proposed"]
        start, end = edit["source"]["span"]
        assert answer[start:end] == edit["source"]["literal"]


@pytest.mark.parametrize("target", [
    "A feature distinguishing the walls of the facade is a large mural at the back of the street.",
    "A prominent visual feature at the back of the street is a large mural on a facade.",
])
def test_facade_mural_translation_preserves_size_and_street_end(target):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "Al fondo de la calle hay un mural grande en una fachada."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué rasgo distingue los muros?", answer)])
    raw = json.dumps([{"text": target}])

    assert normalization.assess(inp, raw)["admitted_units"] == [target]
    assert normalization.assess(inp, raw.replace("large", "small"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("at the back of the street", "behind the observer"))["admitted_units"] is None
    ambiguous = json.dumps([{"text": "There is a large mural at the far end of the street."}])
    assert normalization.assess(inp, ambiguous)["admitted_units"] is None


def test_multistorey_building_translation_keeps_black_on_railings():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "Veo edificios de varias plantas con balcones y barandillas negras."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de edificios observas?", answer)])
    target = "I see multi-story buildings with balconies and black railings."
    raw = json.dumps([{"text": target}])

    assert normalization.assess(inp, raw)["admitted_units"] == [target]
    assert normalization.assess(inp, raw.replace("black", "white"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("balconies and black railings", "black balconies and railings"))[
        "admitted_units"] is None


def test_building_group_keeps_attributes_on_one_referent_and_only_observed_scope():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una plaza."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a square.")))
    witness = ("Veo edificios de varias plantas con balcones. Uno tiene la fachada rojiza y numerosas ventanas blancas. "
               "A ambos lados hay soportales de piedra sobre columnas robustas.")
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de edificios rodean la plaza?", witness)])
    output = ("I see multi-story buildings with balconies surrounding the square. "
              "One has a reddish facade and numerous white windows. "
              "On both sides there are stone porticos supported by robust columns.")
    raw = json.dumps([{"text": output}])
    receipt = normalization.assess(inp, raw)
    corrected = output.replace(" surrounding the square", "")
    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == [corrected] and receipt["changes_applied"] is True
    change, = receipt["changes_proposed"]
    assert change["source"]["literal"] == witness.split(".", 1)[0]
    assert change["from"] == " surrounding the square" and change["to"] == ""
    for before, after in (("One has", "All have"), ("reddish", "white"), ("white windows", "black windows"),
                          ("numerous", "two"), ("both sides", "the left side"), ("stone", "brick"),
                          ("robust", "slender"), (" supported by robust columns", "")):
        assert normalization.assess(inp, raw.replace(before, after))["admitted_units"] is None
    unbound = json.dumps([{"text": corrected.split(". ", 1)[1]}])
    assert normalization.assess(inp, unbound)["admitted_units"] is None
    scoped = witness.replace("con balcones.", "con balcones en la calle.")
    scoped_input = profile.operation_input(state, [blocks.literal_turn("¿Qué observas?", scoped)])
    assert normalization.assess(scoped_input, raw)["admitted_units"] is None


def test_residential_building_observation_does_not_inherit_corner_from_question():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una plaza."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a square.")))
    question = "¿Qué tipo de edificio se encuentra en la esquina de la intersección?"
    witness = "Veo edificios residenciales de varias plantas."
    inp = profile.operation_input(state, [blocks.literal_turn(question, witness)])
    target = "The witness describes residential buildings of multiple floors at the corner of the intersection."
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == ["I see residential buildings of multiple floors."]
    assert receipt["changes_proposed"][0]["source"]["literal"] == witness
    for changed in (target.replace("residential", "commercial"),
                    target.replace("multiple floors", "one floor"),
                    target + " The square is empty.",
                    target.replace("buildings", "a building")):
        assert normalization.assess(inp, json.dumps([{"text": changed}]))["admitted_units"] is None
    other_question = profile.operation_input(state, [blocks.literal_turn("¿Qué se ve en la plaza?", witness)])
    assert normalization.assess(other_question, raw)["admitted_units"] is None


def test_historic_brick_building_does_not_inherit_plaza_location_from_question():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una plaza."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a square.")))
    question = "¿Qué tipo de edificio se puede ver en la plaza?"
    witness = "Se ve un gran edificio histórico de ladrillo rojizo."
    target = "A large red-brick historical building can be seen in the plaza."
    inp = profile.operation_input(state, [blocks.literal_turn(question, witness)])
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"]
    assert receipt["admitted_units"] == ["I can see a large historic building made of reddish brick."]
    assert receipt["changes_proposed"][0]["source"]["literal"] == witness
    for before, after in (("large", "small"), ("red-brick", "red stone"), ("historical", "modern"),
                          ("the plaza", "the street"), ("can be seen", "cannot be seen")):
        assert normalization.assess(inp, raw.replace(before, after))["admitted_units"] is None
    other_question = profile.operation_input(state, [blocks.literal_turn("¿Qué se ve en la plaza?", witness)])
    assert normalization.assess(other_question, raw)["admitted_units"] is None


def test_arch_report_only_repeats_material_when_the_active_arch_is_stone():
    def operation(arch, material):
        initial = profile.operation_input(blocks.begin_cartographic("fixture", f"Veo {arch}. Veo una plaza."), [])
        state = accept_fixture(initial, normalization.assess(initial, native(f"I see {material}.", "I see a square.")))
        answer = "Es un arco grande bajo un edificio de fachada amarilla. A través del arco se ve la plaza."
        return profile.operation_input(state, [blocks.literal_turn("¿Cómo es el arco?", answer)])

    inp = operation("un arco de piedra", "a stone arch")
    target = ("The stone arch is large and is located under a yellow facade building. "
              "Through the arch, the square can be seen.")
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"]
    assert receipt["admitted_units"] == [
        "It is a large arch under a yellow facade building. Through the arch, the square can be seen."
    ]
    assert receipt["changes_proposed"][0]["source"]["literal"] == "Es un arco grande bajo un edificio de fachada amarilla"
    assert normalization.assess(operation("un arco", "an arch"), raw)["admitted_units"] is None
    assert normalization.assess(operation("un arco de ladrillo", "a brick arch"), raw)["admitted_units"] is None
    for before, after in (("stone arch", "brick arch"), ("large", "small"), ("under", "beside"),
                          ("yellow", "white"), ("can be seen", "can be reached")):
        assert normalization.assess(inp, raw.replace(before, after))["admitted_units"] is None


def test_background_building_report_restores_literal_material_and_visibility():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "Al fondo veo edificios de ladrillo rojizo con balcones y un edificio monumental de piedra clara."
    question = "¿Qué tipo de edificios se pueden ver en la escena?"
    inp = profile.operation_input(state, [blocks.literal_turn(question, answer)])
    target = ("I see brick red buildings with balconies in the background "
              "and a monumental building made of light stone.")
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["changes_applied"]
    assert receipt["admitted_units"] == [
        "In the background, I see reddish brick buildings with balconies "
        "and a monumental building made of light-colored stone."
    ]
    assert receipt["changes_proposed"][0]["source"]["literal"] == answer.removesuffix(".")
    for before, after in (("brick red", "brick white"), ("with balconies", "with windows"),
                          ("the background", "the foreground"), ("a monumental building", "a monument"),
                          ("light stone", "dark stone"), ("and a monumental building made of light stone", "")):
        assert normalization.assess(inp, raw.replace(before, after))["admitted_units"] is None
    other_answer = answer.replace("ladrillo rojizo", "piedra rojiza")
    other_input = profile.operation_input(state, [blocks.literal_turn(question, other_answer)])
    assert normalization.assess(other_input, raw)["admitted_units"] is None


def test_commercial_closure_translation_preserves_side_color_and_floor():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "En la planta baja, a mi derecha, veo un local comercial con un cierre metálico verde."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de acceso hay?", answer)])
    target = "On the ground floor, to my right, I see a commercial unit with a green metal closure."
    raw = json.dumps([{"text": target}])

    assert normalization.assess(inp, raw)["admitted_units"] == [target]
    for before, after in (("right", "left"), ("green", "blue"), ("ground", "first"), ("metal", "wooden")):
        assert normalization.assess(inp, raw.replace(before, after))["admitted_units"] is None


def test_facade_tone_is_anchored_to_the_observer_and_needs_the_same_color():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "La fachada del edificio a mi derecha es de tono anaranjado."
    inp = profile.operation_input(state, [blocks.literal_turn("¿De qué color es la fachada?", answer)])
    raw = json.dumps([{"text": "The facade on the right of the corner is orange in tone."}])

    receipt = normalization.assess(inp, raw)

    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == ["The facade of the building to my right is orange in tone."]
    assert normalization.assess(inp, raw.replace("right", "left"))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace("orange", "reddish"))["admitted_units"] is None


def test_street_surface_preserves_asphalt_and_pharmacy():
    source = "Veo una farmacia. La calle es asfaltada."
    target = "I see a pharmacy. The street is asphalted."
    assert e0(source, [target])["admitted_units"] == [target]
    assert e0(source, [target.replace("asphalted", "cobbled")])["admitted_units"] is None
    assert e0(source, [target.replace("asphalted", "paved")])["admitted_units"] is None
    assert e0(source, [target.replace("pharmacy", "shop")])["admitted_units"] is None


@pytest.mark.parametrize("target", [
    "There is a pedestrian crosswalk in front of me, marked by white stripes.",
    "In front of me, there is a pedestrian crossing marked by white stripes.",
])
def test_crosswalk_translation_preserves_position_and_stripe_color(target):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "Delante de mí hay un paso de peatones formado por franjas blancas."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de paso de peatones ves?", answer)])
    without_stripes = target.split("marked by", 1)[0].rstrip(" ,") + "."

    assert e0(answer, [target])["admitted_units"] == [target]
    assert normalization.assess(inp, json.dumps([{"text": target}]))["admitted_units"] == [target]
    for altered in (target.replace("front of me", "back of me"), target.replace("white", "yellow"), without_stripes):
        assert e0(answer, [altered])["admitted_units"] is None
        assert normalization.assess(inp, json.dumps([{"text": altered}]))["admitted_units"] is None


def test_pharmacy_signs_keep_the_displayed_word_and_count():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una farmacia."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a pharmacy.")))
    answer = "La farmacia tiene dos letreros que indican «Farmacia»."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué propiedad observas en la fachada?", answer)])
    target = "The pharmacy has two signs indicating «Farmacia»."
    raw = json.dumps([{"text": target + " "}])

    receipt = normalization.assess(inp, raw)

    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == [target]
    assert receipt["changes_applied"]
    assert json.loads(receipt["corrected_output"]) == [{"text": target}]
    assert receipt["original_verdict"] == receipt["final_verdict"]
    updated = accept_fixture(inp, receipt)
    assert target in blocks.active_units(updated).values()
    for changed in (
        target.replace("two", "three"),
        target.replace("«Farmacia»", "«Pharmacy»"),
        target.replace("pharmacy", "hospital"),
        "The pharmacy has two signs.",
    ):
        assert normalization.assess(inp, json.dumps([{"text": changed}]))["admitted_units"] is None


def test_pharmacy_signs_with_a_written_word_preserve_the_inscription_literally():
    opening = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una farmacia."), [])
    state = accept_fixture(opening, normalization.assess(opening, native("I see a pharmacy.")))
    answer = "La farmacia tiene dos letreros con la palabra «Farmacia»."
    turn = blocks.literal_turn("¿Qué rasgo físico distingue a la farmacia?", answer)
    inp = profile.operation_input(state, [turn])
    target = "The pharmacy has two signs with the word «Farmacia»."

    receipt = normalization.assess(inp, json.dumps([{"text": target}]))
    assert receipt["admitted_units"] == [target]
    assert not receipt["changes_applied"]
    fact, = receipt["final_verdict"]["facts"]
    assert fact["predicate"] == "displayed_sign_word"
    assert fact["arguments"] == ["pharmacy", "Farmacia"] and fact["quantity"] == "2"

    for changed in (
        target.replace("two", "three"),
        target.replace("Farmacia", "farmacia"),
        target.replace("Farmacia", "Farmacía"),
        target.replace("Farmacia", "Pharmacy"),
        target.replace("pharmacy", "shop"),
        "The pharmacy has two signs.",
    ):
        assert normalization.assess(inp, json.dumps([{"text": changed}]))["admitted_units"] is None


@pytest.mark.parametrize(("sign_es", "text_es", "sign_en", "text_en", "prefix"), [
    ("azul", "blanco", "blue", "white", "No can confirm if"),
    ("negro", "verde", "black", "green", "I cannot confirm whether"),
])
def test_pharmacy_sign_abstention_preserves_the_turn_and_prior_units(sign_es, text_es, sign_en, text_en, prefix):
    opening = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una farmacia."), [])
    state = accept_fixture(opening, normalization.assess(opening, native("I see a pharmacy.")))
    prior = profile.operation_input(state, [blocks.literal_turn("¿Hay bolardos?", "No puedo confirmarlo.")])
    state = accept_fixture(prior, normalization.assess(prior, "[]"))
    signs = blocks.literal_turn("¿Qué rasgo físico distingue a la farmacia?",
                                "La farmacia tiene dos letreros con la palabra «Farmacia».")
    inp = profile.operation_input(state, [signs])
    state = accept_fixture(inp, normalization.assess(inp, json.dumps([
        {"text": "The pharmacy has two signs with the word «Farmacia»."},
    ])))
    claim = f"hay un letrero {sign_es} con texto en {text_es} en la fachada de la farmacia"
    turn = blocks.literal_turn(f"¿{claim.capitalize()}?", f"No puedo confirmar si {claim}.")
    inp = profile.operation_input(state, [turn])
    proposition = f"there is a {sign_en} sign with {text_en} text on the facade of the pharmacy"
    raw = json.dumps([{"text": f"{prefix} {proposition}."}])

    receipt = normalization.assess(inp, raw)
    assert receipt["raw_output"] == raw and receipt["admitted_units"] == []
    assert receipt["final_verdict"]["reason"] == "NO_NEW_OBSERVATION"
    updated = accept_fixture(inp, receipt)
    assert blocks.active_units(updated) == blocks.active_units(state)
    assert blocks._replay(updated)[0][-1] == turn

    swapped = f"{prefix} there is a {text_en} sign with {sign_en} text on the facade of the pharmacy."
    for changed in (swapped, f"{proposition.capitalize()}.", f"{prefix} {proposition.replace('pharmacy', 'shop')}."):
        assert normalization.assess(inp, json.dumps([{"text": changed}]))["admitted_units"] is None


def test_stone_facade_preserves_material_color_laterality_and_referent():
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una calle."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a street.")))
    answer = "A la derecha se ve una fachada de piedra gris."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de fachadas se ven?", answer)])
    target = "A gray stone facade is visible on the right."
    raw = json.dumps([{"text": target}])

    assert normalization.assess(inp, raw)["admitted_units"] == [target]
    for before, after in (("right", "left"), ("gray", "white"), ("stone", "brick"), ("facade", "building")):
        assert normalization.assess(inp, raw.replace(before, after))["admitted_units"] is None
    assert normalization.assess(inp, raw.replace(" on the right", ""))["admitted_units"] is None


@pytest.mark.parametrize(("target", "admitted"), [
    ("There is a covered passage slightly to the left in front, with stone columns.", True),
    ("There is a covered passage slightly to the right in front, with stone columns.", False),
    ("There is a covered passage slightly to the left in front, with brick columns.", False),
    ("There is a covered passage slightly to the left in front.", False),
])
def test_covered_passage_preserves_slight_direction_and_column_material(target, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo un edificio."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a building.")))
    answer = "Delante, ligeramente a la izquierda, hay un pasaje cubierto con columnas de piedra."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Hay algún pasaje cubierto?", answer)])
    raw = json.dumps([{"text": target}])

    receipt = normalization.assess(inp, raw)

    assert receipt["raw_output"] == raw
    assert receipt["admitted_units"] == ([target] if admitted else None)


@pytest.mark.parametrize(("observation", "accepted"), [
    ("The balconies are on buildings with multiple floors. I cannot specify how they are arranged.", True),
    ("I cannot specify how they are arranged.", False),
    ("The balconies are on buildings with multiple floors. They are in a row.", False),
    ("The balconies are on buildings with multiple floors. I cannot specify their material.", False),
    ("The balconies with metal railings are on buildings with multiple floors. I cannot specify how they are arranged.", False),
])
def test_balcony_arrangement_preserves_prior_material_and_uncertainty(observation, accepted):
    original = "Estoy en una calle estrecha y asfaltada. Veo balcones con barandillas metálicas."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    first = native("I am on a narrow asphalted street. I see balconies with metal railings.")
    state = accept_fixture(initial, normalization.assess(initial, first))
    answer = ("Veo balcones con barandillas metálicas en edificios de varias plantas. "
              "No puedo precisar cómo están distribuidos.")
    inp = profile.operation_input(state, [blocks.literal_turn("¿Cómo están dispuestos los balcones?", answer)])
    raw = json.dumps([{"text": observation}])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw
    assert result["admitted_units"] == ([observation] if accepted else None)
    if accepted:
        assert not result["changes_applied"]
        assert {fact["predicate"] for fact in result["final_verdict"]["facts"]} == {
            "visible_multistorey_building_group", "observable_arrangement",
        }


@pytest.mark.parametrize(("known_railings", "target", "expected"), [
    (True, "The type of balconies with metal railings cannot be specified.",
     "The type of balconies cannot be specified."),
    (False, "The type of balconies with metal railings cannot be specified.", None),
    (True, "The type of balconies with stone railings cannot be specified.", None),
    (True, "The type of balconies with metal railings can be specified.", None),
    (True, "The balconies with metal railings are enclosed.", None),
])
def test_balcony_type_uncertainty_does_not_add_railings(known_railings, target, expected):
    source = "Estoy en una calle estrecha y asfaltada."
    translated = "I am on a narrow asphalted street."
    if known_railings:
        source += " Veo balcones con barandillas metálicas."
        translated += " I see balconies with metal railings."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", source), [])
    state = accept_fixture(initial, normalization.assess(initial, native(translated)))
    turn = blocks.literal_turn("¿Qué tipo de balcones ves?", "No puedo precisar el tipo de balcón.")
    inp = profile.operation_input(state, [turn])

    receipt = normalization.assess(inp, json.dumps([{"text": target}]))

    assert receipt["admitted_units"] == ([expected] if expected else None)
    if expected:
        assert receipt["changes_proposed"][0]["from"] == " with metal railings"
        assert [fact["modality"] for fact in receipt["final_verdict"]["facts"]] == ["unconfirmed"]


@pytest.mark.parametrize(("question", "construction", "expected"), [
    ("¿Qué tipo de construcción se observa en la calle?",
     "The type of construction observed on the street is multi-story buildings with light facades.",
     "I can see multi-story buildings with light facades."),
    ("¿Qué tipo de construcción se observa en la calle?",
     "The type of construction observed on the street is multi-story buildings with dark facades.", None),
    ("¿Qué tipo de construcción se observa en la calle?",
     "The type of construction observed in the square is multi-story buildings with light facades.", None),
    ("¿Ves edificios?", "The type of construction observed on the street is multi-story buildings with light facades.", None),
])
def test_facade_observation_omits_a_repeated_question_frame(question, construction, expected):
    source = "Estoy en una calle estrecha y asfaltada. Veo balcones con barandillas metálicas."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", source), [])
    first = native("I am on a narrow asphalted street. I see balconies with metal railings.")
    state = accept_fixture(initial, normalization.assess(initial, first))
    inp = profile.operation_input(state, [blocks.literal_turn(question, "Veo edificios de varias plantas con fachadas claras.")])

    receipt = normalization.assess(inp, json.dumps([{"text": construction}]))

    assert receipt["admitted_units"] == ([expected] if expected else None)

@pytest.mark.parametrize(("target", "decision"), [
    ("It is a large arch under a yellow facade building. Through the arch, the square can be seen.", "admit"),
    ("It is a large arch below a building with a yellow facade. The square is visible through the arch.", "admit"),
    ("It is a small arch under a yellow facade building. Through the arch, the square can be seen.", "terminal"),
    ("It is a large arch under a white facade building. Through the arch, the square can be seen.", "terminal"),
    ("It is a large arch under a yellow facade building. Through the arch, the square can be reached.", "terminal"),
    ("It is a large arch under a yellow facade building. Through the arch, the square cannot be seen.", "terminal"),
    ("It is a large arch under a yellow facade building.", "terminal"),
])
def test_arch_composition_preserves_size_facade_and_sightline(target, decision):
    source = "Es un arco grande bajo un edificio de fachada amarilla. A través del arco se ve la plaza."
    assert fidelity.assess(source, (target,))["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("The café has a black sign.", "admit"),
    ("The cafe has a white sign.", "terminal"),
    ("The restaurant has a black sign.", "terminal"),
    ("The café has two black signs.", "terminal"),
    ("The café does not have a black sign.", "terminal"),
    ("The café has a black facade.", "terminal"),
    ("The café has a black sign on the door.", "terminal"),
])
def test_cafe_sign_has_the_stated_establishment_color_and_quantity(target, decision):
    source = "La cafetería tiene un letrero negro."
    prior = ("Veo un edificio de varias plantas. A mi derecha se ve una cafetería.",)
    active = {"0.1": "I see a multi-story building.", "0.2": "To my right, I can see a café."}
    assert fidelity.assess(source, (target,), prior_sources=prior, active_units=active)["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("The building has a beige facade with gray stone elements on the ground floor.", "admit"),
    ("The building has a beige façade and grey stone elements on the ground floor.", "admit"),
    ("The building has a white facade with gray stone elements on the ground floor.", "terminal"),
    ("The building has a beige facade with black stone elements on the ground floor.", "terminal"),
    ("The building has a beige facade with gray brick elements on the ground floor.", "terminal"),
    ("The building has a beige facade with gray stone elements on the first floor.", "terminal"),
    ("The building has a beige facade with gray stone elements.", "terminal"),
    ("The building might have a beige facade with gray stone elements on the ground floor.", "terminal"),
    ("The building's facade is beige, with gray stone elements on the ground floor.", "admit"),
    ("The building’s façade is beige, with grey stone elements on the ground floor.", "admit"),
    ("The building's facade is white, with gray stone elements on the ground floor.", "terminal"),
    ("The building's facade is beige, with gray stone elements on the first floor.", "terminal"),
])
def test_facade_elements_preserve_material_color_and_floor(target, decision):
    source = "La fachada del edificio es beige, con elementos de piedra gris en la planta baja."
    assert fidelity.assess(source, (target,))["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("The buildings are multi-story with light facades.", "admit"),
    ("The buildings are of several floors, with light façades.", "admit"),
    ("The buildings are multi-story with dark facades.", "terminal"),
    ("The buildings are four-story with light facades.", "terminal"),
    ("I see multi-story buildings with light facades.", "terminal"),
])
def test_described_building_facades_preserve_tone_and_kind_of_observation(target, decision):
    source = "Son edificios de varias plantas, con fachadas claras."
    assert fidelity.assess(source, (target,))["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("I see a trash can.", "admit"),
    ("I can see a litter bin.", "admit"),
    ("I see two trash cans.", "terminal"),
    ("I do not see a trash can.", "terminal"),
    ("I see a recycling bin.", "terminal"),
    ("I see a trash can to my right.", "terminal"),
])
def test_visible_litter_bin_preserves_type_number_polarity_and_location(target, decision):
    assert fidelity.assess("Veo una papelera.", (target,))["decision"] == decision


@pytest.mark.parametrize(("target", "admitted"), [
    ("Above the arch there is a window with a balcony and a black railing. "
     "I cannot confirm that it is wrought iron.", True),
    ("Below the arch there is a window with a balcony and a black railing. "
     "I cannot confirm that it is wrought iron.", False),
    ("Above the bridge there is a window with a balcony and a black railing. "
     "I cannot confirm that it is wrought iron.", False),
    ("Above the arch there is a window with a balcony and a white railing. "
     "I cannot confirm that it is wrought iron.", False),
    ("Above the arch there is a window with a balcony and a black railing. It is wrought iron.", False),
    ("Above the arch there is a window with a balcony and a black railing.", False),
    ("I cannot confirm that it is wrought iron. "
     "Above the arch there is a window with a balcony and a black railing.", False),
])
def test_uncertain_wrought_iron_preserves_the_preceding_observation(target, admitted):
    source = ("Encima del arco hay una ventana con balcón y barandilla negra. "
              "No puedo confirmar que sea de hierro forjado.")
    result = fidelity.assess(source, (target,))
    assert (result["decision"] == "admit") == admitted


def test_wrought_iron_without_local_antecedent_is_unverified():
    result = fidelity.assess("No puedo confirmar que sea de hierro forjado.",
                             ("I cannot confirm that it is wrought iron.",))
    assert result["category"] == "lack_of_coverage"


@pytest.mark.parametrize(("question", "target", "admitted"), [
    ("¿Cuántas plantas tiene la torre con el reloj en la plaza?",
     "The number of plants on the clock tower in the square cannot be confirmed.", True),
    ("¿Cuántas plantas tiene la torre con un reloj en la plaza?",
     "The number of floors in the clock tower in the square cannot be confirmed.", True),
    ("¿Cuántas plantas tiene la torre con el reloj en la plaza?",
     "The number of plants on the clock tower in the square cannot be confirmed. It has two balconies.", False),
    ("¿Cuántas plantas tiene la torre con el reloj en la plaza?",
     "The number of floors in the building in the square cannot be confirmed.", False),
    ("¿Qué forma tiene la torre con el reloj en la plaza?",
     "The number of plants on the clock tower in the square cannot be confirmed.", False),
])
def test_clock_tower_floor_question_drops_only_an_unconfirmed_echo(question, target, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una torre."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a tower.")))
    inp = profile.operation_input(state, [blocks.literal_turn(question, "No puedo confirmarlo.")])
    raw = json.dumps([{"text": target}])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw
    if admitted:
        assert result["admitted_units"] == []
        assert result["final_verdict"]["reason"] == "NO_NEW_OBSERVATION"
        assert blocks.active_units(accept_fixture(inp, result)) == blocks.active_units(state)
    else:
        assert result["admitted_units"] is None
        assert not result["changes_applied"]


def test_clock_tower_visibility_preserves_unconfirmed_square_position():
    proposed = profile.operation_input(blocks.begin_cartographic("fixture", "Me encuentro en una plaza."), [])
    state = accept_fixture(proposed, normalization.assess(proposed, native("I am in a square.")))
    answer = ("Veo al fondo una torre alta de ladrillo rojizo con un reloj. "
              "No puedo confirmar que esté dentro de la plaza.")
    inp = profile.operation_input(state, [blocks.literal_turn("¿Hay alguna torre con reloj en la plaza?", answer)])
    raw = json.dumps([{"text": "There is a tall red brick tower with a clock at the back. "
                                "I cannot confirm it is within the square."}])
    receipt = normalization.assess(inp, raw)
    assert receipt["changes_applied"]
    assert receipt["admitted_units"] == ["I can see a tall reddish brick tower with a clock at the back. "
                                         "I cannot confirm it is within the square."]
    assert [row["modality"] for row in receipt["final_verdict"]["facts"]] == ["asserted", "unconfirmed"]
    for before, after in (("red brick", "white brick"), ("at the back", "to my right"),
                          ("tall", "low"), ("I cannot confirm it is within", "It is within")):
        assert normalization.assess(inp, raw.replace(before, after))["admitted_units"] is None


def test_visible_facade_details_drop_only_the_question_scope():
    proposed = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una plaza."), [])
    state = accept_fixture(proposed, normalization.assess(proposed, native("I see a square.")))
    answer = "Veo un edificio de fachada rojiza con numerosas ventanas blancas y balcones."
    inp = profile.operation_input(state, [blocks.literal_turn("¿Qué tipo de edificio se ve en la plaza?", answer)])
    raw = json.dumps([{"text": "The building seen in the square has a reddish facade with numerous white windows and balconies."}])
    receipt = normalization.assess(inp, raw)
    assert receipt["changes_applied"]
    assert receipt["admitted_units"] == ["I can see a building with a reddish facade with numerous white windows and balconies."]
    for before, after in (("reddish", "white"), ("white windows", "green windows"), ("numerous", "few"),
                          (" and balconies", ""), ("in the square", "on the left")):
        assert normalization.assess(inp, raw.replace(before, after))["admitted_units"] is None


@pytest.mark.parametrize(("target", "admitted"), [
    ([], True),
    (["The building at the corner cannot be confirmed as a specific type."], True),
    (["The tower at the corner cannot be confirmed as a specific type."], False),
    (["I cannot confirm the presence of the building at the corner."], False),
    (["The building at the corner cannot be confirmed as a specific type. It has a clock."], False),
])
def test_corner_building_abstention_preserves_the_literal_without_adding_facts(target, admitted):
    original = "Estoy en una intersección de calles estrechas. Delante, un edificio de esquina tiene la fachada curva."
    opening = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    translation = native("I am at an intersection of narrow streets. Ahead, a corner building has a curved facade.")
    state = accept_fixture(opening, normalization.assess(opening, translation))
    turn = blocks.literal_turn("¿Qué tipo de edificio se encuentra en la esquina de la intersección?",
                               "No puedo confirmar el uso del edificio de la esquina.")
    inp = profile.operation_input(state, [turn])
    raw = json.dumps([{"text": unit} for unit in target])
    receipt = normalization.assess(inp, raw)
    if not admitted:
        assert receipt["admitted_units"] is None
        return

    assert receipt["admitted_units"] == [] and receipt["final_verdict"]["reason"] == "NO_NEW_OBSERVATION"
    proposal = blocks.cartographic_proposal(state, [turn], inp["request"],
                                           raw_output=receipt["corrected_output"] or raw, producer="fixture")
    history, active = blocks._replay(state)
    review = normalization.review(proposal, active, original, history)
    retained = blocks.accept(state, proposal, review, arm=inp["request"]["arm"])
    assert blocks._replay(retained) == ([turn], active)


@pytest.mark.parametrize(("literal", "report", "admitted"), [
    ("Al fondo sobresale una torre alta de ladrillo rojizo con un reloj.",
     "A tall red brick tower with a clock is visible in the distance.",
     "A tall reddish brick tower with a clock stands out in the background."),
    ("Al fondo destaca una torre baja de ladrillo rojo con un reloj.",
     "A low red brick tower with a clock is visible in the distance.",
     "A low red brick tower with a clock stands out in the background."),
    ("Al fondo sobresale una torre alta de ladrillo rojizo con un reloj.",
     "A low red brick tower with a clock is visible in the distance.", None),
    ("Al fondo sobresale una torre alta de ladrillo rojizo con un reloj.",
     "A tall red brick tower with a clock is visible within the square.", None),
])
def test_prominent_clock_tower_restoration_is_limited_to_the_attested_attributes(literal, report, admitted):
    opening = profile.operation_input(blocks.begin_cartographic("fixture", "Me encuentro en una plaza."), [])
    state = accept_fixture(opening, normalization.assess(opening, native("I am in a square.")))
    turn = blocks.literal_turn("¿Qué se ve al fondo?", literal)
    inp = profile.operation_input(state, [turn])
    receipt = normalization.assess(inp, json.dumps([{"text": report}]))
    if admitted is None:
        assert receipt["admitted_units"] is None and not receipt["changes_applied"]
        return
    assert receipt["admitted_units"] == [admitted]
    change, = receipt["changes_proposed"]
    assert change["source"]["literal"] == literal and change["from"] == report
    assert [row["predicate"] for row in receipt["final_verdict"]["facts"]] == ["prominent_background_clock_tower"]

@pytest.mark.parametrize(("change", "admitted"), [
    (None, True),
    (("to my right", "to my left"), False),
    (("exactly three", "exactly four"), False),
    (("I cannot confirm that any of them have", "One of them has"), False),
])
def test_street_continuation_keeps_the_linked_building_description_unconfirmed(change, admitted):
    original = "Veo una farmacia. La calle es asfaltada."
    opening = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    state = accept_fixture(opening, normalization.assess(opening, native("I see a pharmacy. The street is asphalted.")))
    turn = blocks.literal_turn(
        "¿Hay algún edificio de tres plantas con ventanas grandes y balcones en la calle asfaltada?",
        "A mi derecha la calle continúa entre edificios de varias plantas. "
        "No puedo confirmar que alguno tenga exactamente tres plantas, ventanas grandes y balcones.",
    )
    inp = profile.operation_input(state, [turn])
    english = ("The street continues to my right between buildings of multiple floors. "
               "I cannot confirm that any of them have exactly three floors, large windows, and balconies.")
    if change:
        english = english.replace(*change)
    receipt = normalization.assess(inp, json.dumps([{"text": english}]))
    if not admitted:
        assert receipt["admitted_units"] is None
        return
    assert receipt["admitted_units"] == [english]
    assert not receipt["changes_applied"]
    facts = receipt["final_verdict"]["facts"]
    assert [(row["predicate"], row["modality"]) for row in facts] == [
        ("street_continuation", "asserted"), ("street_building_feature_combination", "unconfirmed"),
    ]


@pytest.mark.parametrize(("change", "admitted"), [
    (None, True),
    (("beige facade", "gray facade"), False),
    (("ground floor", "second floor"), False),
])
def test_facade_detail_keeps_only_the_height_already_attested_in_e0(change, admitted):
    original = "Veo un edificio de varias plantas. A mi derecha se ve una cafetería."
    opening = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    english_e0 = "I see a multi-story building. To my right, I can see a café."
    state = accept_fixture(opening, normalization.assess(opening, native(english_e0)))
    answer = "El edificio tiene fachada de color beige y elementos de piedra gris en la planta baja."
    turn = blocks.literal_turn("¿Qué rasgo físico destaca en el edificio de varias plantas?", answer)
    inp = profile.operation_input(state, [turn])
    english = "The multi-story building has a beige facade with gray stone elements on the ground floor."
    if change:
        english = english.replace(*change)
    receipt = normalization.assess(inp, json.dumps([{"text": english}]))
    if not admitted:
        assert receipt["admitted_units"] is None
        return
    assert receipt["admitted_units"] == ["The building has a beige facade with gray stone elements on the ground floor."]
    normalized, = receipt["changes_proposed"]
    assert normalized["from"] == " multi-story" and normalized["to"] == ""
    assert normalized["source"]["e0"]["original_sha256"] == blocks.text_digest(original)


@pytest.mark.parametrize(("translation", "admitted"), [
    ("There are white letters above the street, supported by cables.", True),
    ("There are black letters above the street, supported by cables.", False),
    ("There are white letters below the street, supported by cables.", False),
    ("There are white letters above the street, supported by ropes.", False),
    ("There are white letters above the street.", False),
    ("There are no white letters above the street, supported by cables.", False),
])
def test_suspended_letters_preserve_color_position_support_and_polarity(translation, admitted):
    original = "Veo una calle peatonal con adoquines claros y edificios de varias plantas."
    opening = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    english_e0 = "I see a pedestrian street with light-colored cobblestones and multi-story buildings."
    state = accept_fixture(opening, normalization.assess(opening, native(english_e0)))
    turn = blocks.literal_turn("¿Qué elemento urbano puedes ver en la calle?",
                               "Sobre la calle hay letras blancas sostenidas por cables.")
    inp = profile.operation_input(state, [turn])
    receipt = normalization.assess(inp, json.dumps([{"text": translation}]))
    assert receipt["admitted_units"] == ([translation] if admitted else None)
    assert not receipt["changes_applied"]



@pytest.mark.parametrize(("output", "admitted"), [
    ("The color of the sidewalk on the street where the pharmacy is seen cannot be confirmed.", True),
    ("The colour of the footway of the street where the pharmacy is visible cannot be confirmed.", True),
    ("The color of the sidewalk on the street cannot be confirmed.", False),
    ("The color of the sidewalk on the street where the cafe is seen cannot be confirmed.", False),
    ("The width of the sidewalk on the street where the pharmacy is seen cannot be confirmed.", False),
    ("The color of the pavement on the street where the pharmacy is seen cannot be confirmed.", False),
    ("The color of the sidewalk on the street where the pharmacy is seen is gray.", False),
    ("The color of the sidewalk on the street where the pharmacy is seen cannot be confirmed. It is gray.", False),
])
def test_passive_sidewalk_colour_uncertainty_requires_the_question_scope(output, admitted):
    state = blocks.begin_cartographic("fixture", "Veo una farmacia. La calle es asfaltada.")
    initial = profile.operation_input(state, [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a pharmacy. The street is asphalted.")))
    question = "¿Qué color es la acera en la calle donde ves la farmacia?"
    inp = profile.operation_input(state, [blocks.literal_turn(question, "No puedo confirmarlo.")])
    raw = json.dumps([{"text": output}])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw
    assert (result["admitted_units"] is not None) is admitted
    if admitted:
        assert result["admitted_units"] == []
        assert result["final_verdict"]["category"] == "observer_uncertainty"
        updated = accept_fixture(inp, result)
        assert blocks.active_units(updated) == blocks.active_units(state)
        assert updated["events"][0] == state["events"][0]


@pytest.mark.parametrize(("output", "admitted"), [
    ("The width of the street where the pharmacy is located cannot be confirmed.", True),
    ("The width of the street where I see the pharmacy cannot be confirmed.", True),
    ("The width of the street where the cafe is located cannot be confirmed.", False),
    ("The width of the street cannot be confirmed.", False),
    ("The street where the pharmacy is located is narrow.", False),
    ("The width of the street where the pharmacy is located cannot be confirmed. It is narrow.", False),
])
def test_pharmacy_street_width_preserves_uncertainty_without_an_unobserved_width(output, admitted):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", "Veo una farmacia. La calle es asfaltada."), [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a pharmacy. The street is asphalted.")))
    turn = blocks.literal_turn("¿Qué tan ancha es la calle donde se encuentra la farmacia?",
                               "No puedo confirmar la anchura de la calle.")
    inp = profile.operation_input(state, [turn])
    receipt = normalization.assess(inp, json.dumps([{"text": output}]))
    assert receipt["admitted_units"] == ([] if admitted else None)
    if admitted:
        updated = accept_fixture(inp, receipt)
        assert blocks.active_units(updated) == blocks.active_units(state)
        assert normalization.anchored_abstention(state["original"]["literal"], turn, blocks.active_units(updated))


@pytest.mark.parametrize(("output", "admitted"), [
    ("The street's alignment cannot be confirmed.", True),
    ("The alignment of the street cannot be confirmed.", True),
    ("The alignment of the side street cannot be confirmed.", False),
    ("The street's surface cannot be confirmed.", False),
    ("The street's alignment is straight.", False),
])
def test_street_alignment_uncertainty_preserves_prior_facts_and_turns(output, admitted):
    original = "Estoy en una calle estrecha y asfaltada. Veo balcones con barandillas metálicas."
    initial = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    english = "I am on a narrow asphalted street. I see balconies with metal railings."
    state = accept_fixture(initial, normalization.assess(initial, native(english)))
    first = blocks.literal_turn("¿Hay alguna fuente de agua cerca de la acera en este lugar?", "No puedo confirmarlo.")
    inp = profile.operation_input(state, [first])
    state = accept_fixture(inp, normalization.assess(inp, '[{"text": "No can confirm it."}]'))
    second = blocks.literal_turn("¿La calle tiene un trazado recto o curvo?", "No puedo confirmarlo.")
    inp = profile.operation_input(state, [second])
    receipt = normalization.assess(inp, json.dumps([{"text": output}]))
    assert receipt["admitted_units"] == ([] if admitted else None)
    if admitted:
        updated = accept_fixture(inp, receipt)
        assert blocks.active_units(updated) == blocks.active_units(state)
        assert updated["events"][:2] == state["events"]



@pytest.mark.parametrize(("output", "admitted"), [
    ("No can confirm access method to the multi-story building from outside.", True),
    ("I cannot determine access to the multi-storey building from the exterior.", True),
    ("I cannot determine access to the tower from outside.", False),
    ("No can confirm access method to the multi-story building from inside.", False),
    ("No can confirm access method to the multi-story building from outside. It has a ramp.", False),
    ("There is no access to the multi-story building from outside.", False),
])
def test_multistorey_access_uncertainty_requires_same_referent_and_scope(output, admitted):
    state = blocks.begin_cartographic("fixture", "Veo un edificio de varias plantas.")
    initial = profile.operation_input(state, [])
    state = accept_fixture(initial, normalization.assess(initial, native("I see a multi-story building.")))
    question = "¿Cómo se accede al edificio de varias plantas desde afuera?"
    inp = profile.operation_input(state, [blocks.literal_turn(question, "No puedo confirmarlo.")])
    result = normalization.assess(inp, json.dumps([{"text": output}]))
    assert (result["admitted_units"] is not None) is admitted
    if admitted:
        assert result["admitted_units"] == []
        assert result["final_verdict"]["category"] == "observer_uncertainty"
        updated = accept_fixture(inp, result)
        assert blocks.active_units(updated) == blocks.active_units(state)
        assert updated["events"][0] == state["events"][0]


@pytest.mark.parametrize(("original", "english", "question", "echo", "altered_echo"), [
    (
        "Veo una calle peatonal con adoquines claros y edificios de varias plantas.",
        "I see a pedestrian street with light-colored cobblestones and multi-story buildings.",
        "¿Cuál es la anchura de la calle peatonal con adoquines claros y edificios de varias plantas?",
        "The width of the pedestrian street with light-colored paving stones and multi-story buildings cannot be confirmed.",
        ("light-colored", "dark"),
    ),
    (
        "Veo una farmacia. La calle es asfaltada.",
        "I see a pharmacy. The street is asphalted.",
        "¿Cuántos carriles tiene la calle donde ves la farmacia?",
        "The street where I see the pharmacy has an unspecified number of lanes.",
        ("an unspecified number of", "two"),
    ),
])
def test_street_uncertainty_keeps_the_literal_and_admits_no_new_units(original, english, question, echo, altered_echo):
    initial = profile.operation_input(blocks.begin_cartographic("fixture", original), [])
    state = accept_fixture(initial, normalization.assess(initial, native(english)))
    turn = blocks.literal_turn(question, "No puedo confirmarlo.")
    inp = profile.operation_input(state, [turn])
    raw = json.dumps([{"text": echo}])
    result = normalization.assess(inp, raw)
    assert result["raw_output"] == raw
    assert result["admitted_units"] == []
    assert result["final_verdict"]["category"] == "observer_uncertainty"
    updated = accept_fixture(inp, result)
    assert updated["events"][0] == state["events"][0]
    assert updated["events"][1]["proposal"]["turns"] == [turn]
    assert blocks.active_units(updated) == blocks.active_units(state)

    for changed in (echo.replace(*altered_echo), echo + " The street is very narrow."):
        assert normalization.assess(inp, json.dumps([{"text": changed}]))["admitted_units"] is None


PARK_SOURCE = ("Estoy dentro de un parque. Veo una fuente ornamental. "
               "Veo un edificio con balcones. La fachada del edificio es de ladrillo.")
PARK_TARGET = ("I am inside a park. I see an ornamental fountain. "
               "I see a building with balconies. The building's facade is made of brick.")


def test_admit_explicit_park_and_attached_material_without_editing():
    result = e0(PARK_SOURCE, [PARK_TARGET])
    assert result["admitted_units"] == [PARK_TARGET]
    assert not result["changes_applied"] and result["corrected_output"] is None
    facts = {f["predicate"]: f for f in result["final_verdict"]["facts"]}
    assert facts["observer_inside"]["arguments"] == ["park"]
    assert facts["building_component_material"]["arguments"] == ["building", "facade", "brick"]


@pytest.mark.parametrize("old,new", [
    ("inside", "outside"), ("inside", "not inside"), ("inside", "near"), ("a park", "a square"),
    ("ornamental fountain", "drinking fountain"), ("brick", "stone"), ("made", "not made"),
    ("The building's facade", "The building"), ("The building's facade", "The fountain"),
    ("is made", "may be made"), ("a building", "two buildings"),
    ("I am inside a park. ", ""), (" The building's facade is made of brick.", ""),
])
def test_park_or_material_change_is_never_admitted(old, new):
    assert e0(PARK_SOURCE, [PARK_TARGET.replace(old, new)])["admitted_units"] is None


@pytest.mark.parametrize("before,translation", [
    ("", ""), ("Veo dos edificios. ", "I see two buildings. "),
    ("Veo un edificio. Veo un árbol. ", "I see a building. I see a tree. "),
    ("Veo un edificio. Veo un edificio con balcones. ", "I see a building. I see a building with balconies. "),
])
def test_building_facade_requires_single_adjacent_anchor(before, translation):
    result = e0(before + "La fachada del edificio es de ladrillo.",
                [translation + "The building's facade is made of brick."])
    assert result["admitted_units"] is None
