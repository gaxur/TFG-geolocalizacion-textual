import json

import pytest

from tfg_phase0 import dialogue_text_blocks as blocks


def unit(text, *targets):
    return {"text": text, "replaces": list(targets)}


def row(turn, *units):
    return {"turn": turn, "units": list(units)}


def checked(payload, *, replacements=None, **checks):
    return {"decision": "accepted", "reviewer": "fixture", "evidence": "comparación con los literales",
            "proposal_sha256": blocks.digest(payload),
            "checks": {**dict.fromkeys(blocks.REVIEW_CHECKS, True), **checks},
            **({"replacements": replacements} if replacements is not None else {})}


def correction(replacement_id, target, old_text, answer):
    return {replacement_id: {
        "answer_excerpt": answer, "targets": {target: blocks.text_digest(old_text)},
        "explicit_correction": True, "uncontradicted_facts_preserved": True,
        "justification": "El testigo corrige el color de la misma torre. Se conservan sus otros atributos.",
    }}


def admin(state, turns, output):
    return blocks.proposal(state, turns, output,
                           origin={"kind": "administrative_translation", "producer": "fixture"})


@pytest.fixture
def base():
    state = blocks.begin("case", "Veo una torre roja. Hay una calle a su izquierda.")
    payload = admin(state, [], [row(0, unit("A red tower is visible."), unit("A street is to its left."))])
    return blocks.accept(state, payload, checked(payload), arm="common")


@pytest.fixture
def turns():
    return [
        blocks.literal_turn("¿Qué ves en la entrada de la torre?", "Parece que hay columnas. No veo banderas."),
        blocks.literal_turn("¿Algún otro detalle?", "La calle está pavimentada."),
        blocks.literal_turn("¿Alguna corrección?", "La torre es marrón, no roja."),
    ]


def test_flexible_preserves_history_and_applies_correction(base, turns):
    outputs = [
        row(1, unit("There seem to be columns at the tower entrance."), unit("I cannot see flags at the tower entrance.")),
        row(2, unit("The street is paved.")),
        row(3, unit("A brown tower is visible.", "0.1")),
    ]
    state = base
    for index, (turn, output) in enumerate(zip(turns, outputs, strict=True), 1):
        previous = state
        payload = admin(state, [turn], [output])
        evidence = correction("3.1", "0.1", "A red tower is visible.", turn["answer"]) if index == 3 else None
        state = blocks.accept(state, payload, checked(payload, replacements=evidence), arm="flexible")
        report = blocks.prepare_retrieval(state, lambda text: len(text.split()))
        assert state["events"][:-1] == previous["events"]
        assert report["round"] == index
        assert "There seem to be columns at the tower entrance." in report["text"]
        assert "I cannot see flags at the tower entrance." in report["text"]
    assert state["original"] == base["original"]
    assert "A red tower" not in report["text"]
    assert report["active_unit_ids"] == ["0.2", "1.1", "1.2", "2.1", "3.1"]
    assert blocks.prepare_retrieval(json.loads(json.dumps(state)), lambda text: len(text.split())) == report


def test_batch_has_one_contextual_request_and_one_projection(base, turns):
    request = blocks.answer_request(base, turns, arm="batch")
    for turn in turns:
        assert turn["answer"] in request["prompt"]
        assert turn["question"] in request["prompt"]
    assert "0.1" in request["prompt"]
    raw = json.dumps([
        row(1, unit("There seem to be columns at the tower entrance."), unit("I cannot see flags at the tower entrance.")),
        row(2, unit("The street is paved.")),
        row(3, unit("A brown tower is visible.", "0.1")),
    ])
    calls = []

    def generate(prompt):
        calls.append(prompt)
        return raw

    payload = blocks.interpret_answers(base, turns, arm="batch", generate=generate, producer="test fixture")
    assert calls == [request["prompt"]]
    assert payload["origin"]["native_output_sha256"] == blocks.text_digest(raw)
    assert payload["origin"]["prompt_sha256"] == request["prompt_sha256"]
    state = blocks.accept(base, payload, checked(payload, replacements=correction(
        "3.1", "0.1", "A red tower is visible.", turns[2]["answer"],
    )), arm="batch")
    assert len(state["events"]) == 2
    assert blocks.prepare_retrieval(state, lambda _: 1)["round"] == 3
    with pytest.raises(blocks.BlockError):
        blocks.answer_request(state, turns[:1], arm="batch")
    with pytest.raises(blocks.BlockError):
        blocks.answer_request(state, turns[:1], arm="flexible")


def test_rejects_conflicts_duplicates_and_stale_review(base, turns):
    payload = admin(base, turns[:1], [row(1, unit("A tower is green."))])
    with pytest.raises(blocks.BlockError, match="revisión"):
        blocks.accept(base, payload, checked(payload, corrections_and_conflicts=False), arm="flexible")
    invalid = admin(base, turns[:1], [row(1, unit("A tower is green.", "1.1"))])
    with pytest.raises(blocks.BlockError, match="corrección"):
        blocks.accept(base, invalid, checked(invalid), arm="flexible")
    duplicate = admin(base, turns[:1], [row(1, unit("A RED tower is visible."))])
    with pytest.raises(blocks.BlockError, match="duplicada"):
        blocks.accept(base, duplicate, checked(duplicate), arm="flexible")
    noop = admin(base, turns[:1], [row(1)])
    with pytest.raises(blocks.BlockError, match="revisión"):
        blocks.accept(base, noop, checked(payload), arm="flexible")
    state = blocks.accept(base, noop, checked(noop), arm="flexible")
    assert blocks.prepare_retrieval(state, lambda _: 1)["text"] == blocks.prepare_retrieval(base, lambda _: 1)["text"]


def test_budget_counts_specials_without_reducing(base, turns):
    payload = admin(base, turns[:1], [row(1, unit("The entrance might have columns."))])
    state = blocks.accept(base, payload, checked(payload), arm="flexible")
    report = blocks.prepare_retrieval(state, lambda _: 298)
    assert report["accumulated"]["positions"] == 300
    assert report["status"] == "READY_FOR_CT2L"
    blocked = blocks.prepare_retrieval(state, lambda _: 299)
    assert blocked["accumulated"]["positions"] == 301
    assert blocked["answer_blocks"][0]["special_tokens"] == 2
    assert blocked["status"] == "BLOCKED_TEXT_BUDGET"
    assert blocked["text"] == report["text"]


def test_cartographic_common_base_and_recovery_require_native_provenance(turns):
    from tfg_phase0.f5_text_transform import CARTOGRAPHIC_INSTRUCTIONS, TextTransformationError

    base = blocks.begin_cartographic("case", "Estoy en Plaza Mayor, junto a una torre roja.")
    e0 = blocks.cartographic_request(base, [], arm="common", protected_toponyms={0: ["Plaza Mayor"]})
    assert e0["turn_indices"] == [0]
    request = blocks.cartographic_request(
        base, turns[:1], arm="flexible", recover_base=True, protected_toponyms={0: ["Plaza Mayor"]},
    )
    assert CARTOGRAPHIC_INSTRUCTIONS in request["prompt"]
    assert "no implica ausencia" in request["prompt"]
    assert "aunque OSM no los registre" in request["prompt"]
    raw = json.dumps([
        row(0, unit("I am in __TOPONYM_000__, next to a red tower.")),
        row(1, unit("The tower entrance seems to have columns."), unit("I cannot see flags from here.")),
    ])
    with pytest.raises(TextTransformationError):
        blocks.decode_cartographic(request, raw.replace("__TOPONYM_000__", "Main Square"))
    original = blocks.cartographic_proposal(base, [], request, raw_output=raw, producer="fixture")
    with pytest.raises(blocks.BlockError, match="revisión en_cartographic"):
        blocks.accept(base, original, checked(original), arm="common")
    common = blocks.accept(base, original, checked(original, cartographic_fidelity=True), arm="common")
    with pytest.raises(blocks.BlockError, match="literales"):
        blocks.cartographic_proposal(common, turns[1:2], request, raw_output=raw, producer="fixture", base_state=base)
    q1 = blocks.cartographic_proposal(common, turns[:1], request, raw_output=raw, producer="fixture", base_state=base)
    state = blocks.accept(common, q1, checked(q1, cartographic_fidelity=True), arm="flexible")
    text = blocks.prepare_retrieval(state, lambda value: len(value.split()))["text"]
    assert "Plaza Mayor" in text and "seems to have columns" in text and "cannot see flags" in text
    assert state["events"][0] == common["events"][0]
    assert blocks.answer_request(common, turns, arm="batch")["turn_indices"] == [1, 2, 3]
    assert blocks.answer_request(state, turns[1:2], arm="flexible")["turn_indices"] == [2]


def test_supervised_block_input_binding_and_native_stop_telemetry(turns):
    from tfg_phase0 import qwen_cartographic_blocks as runtime

    state = blocks.begin_cartographic("case", "Veo una torre roja.")
    inp = runtime.operation_input(state, turns[:1], arm="flexible", recovery=True)
    runtime.validate_input(inp, stage="E1")
    with pytest.raises(blocks.BlockError):
        runtime.validate_input({**inp, "turns": turns[1:2]}, stage="E1")
    with pytest.raises(blocks.BlockError):
        runtime.validate_input(inp, stage="E0")
    config = runtime.generation_config({"max_new_tokens": 256, "enable_thinking": False}, inp)
    assert config == {"max_new_tokens": 384, "enable_thinking": False}
    capped = runtime.completion_telemetry([11, 22], eos_ids=[99], limit=2)
    assert capped["stop_reason"] == "token_limit" and capped["possible_truncation"]
    ended = runtime.completion_telemetry([11, 99], eos_ids=[99], limit=2)
    assert ended["stop_reason"] == "eos" and ended["token_limit_reached"] and not ended["possible_truncation"]
    assert ended["output_tokens"] == 2


@pytest.mark.parametrize("version", blocks.PREVIOUS_UNITS_PROMPT_VERSIONS)
def test_cartographic_flexible_units_are_bound_to_round_and_keep_semantics(turns, version):
    from tfg_phase0 import qwen_cartographic_blocks as runtime

    empty = blocks.begin_cartographic("case", "Veo una torre roja.")
    base = blocks.cartographic_request(empty, [], arm="common")
    initial = json.dumps([row(0, unit("A red tower is visible."))])
    proposal = blocks.cartographic_proposal(empty, [], base, raw_output=initial, producer="fixture")
    common = blocks.accept(empty, proposal, checked(proposal, cartographic_fidelity=True), arm="common")
    state = common
    outputs = [
        [unit("There seem to be columns at the tower entrance."), unit("I cannot see flags.")],
        [],
        [unit("A brown tower is visible.", "0.1")],
    ]
    for index, (turn, units) in enumerate(zip(turns, outputs), 1):
        if index == 2:
            turn = blocks.literal_turn("¿Hay columnas?", "Parece que hay columnas en la entrada.")
        inp = runtime.operation_input(state, [turn], arm="flexible", units_only=True, units_prompt_version=version)
        request = inp["request"]
        runtime.validate_input(inp, stage=f"E{index}")
        assert request["turn_indices"] == [index]
        assert request["prompt_version"] == version
        assert turn["answer"] in request["prompt"] and turn["question"] in request["prompt"]
        assert '"turn":0' not in request["prompt"] and "CONTEXTO ANTERIOR ACEPTADO" in request["prompt"]
        with pytest.raises(blocks.BlockError):
            blocks.cartographic_proposal(state, [turn], request, raw_output=initial, producer="fixture")
        with pytest.raises(blocks.BlockError, match="repitió"):
            blocks.cartographic_proposal(state, [turn], request, raw_output=json.dumps([unit("A red tower is visible.")]),
                                         producer="fixture")
        proposed = blocks.cartographic_proposal(state, [turn], request, raw_output=json.dumps(units), producer="fixture")
        assert proposed["turns"] == [turn] and proposed["output"] == [row(index, *units)]
        evidence = correction("3.1", "0.1", "A red tower is visible.", turn["answer"]) if index == 3 else None
        state = blocks.accept(
            state, proposed, checked(proposed, cartographic_fidelity=True, replacements=evidence), arm="flexible",
        )
    assert state["events"][0] == common["events"][0]
    query = blocks.prepare_retrieval(state, lambda text: len(text.split()))
    assert query["text"] == "There seem to be columns at the tower entrance. I cannot see flags. A brown tower is visible."
    assert query["round"] == 3 and query["status"] == "READY_FOR_CT2L"


@pytest.mark.parametrize("answer", [
    "Además veo balcones.", "El ladrillo es rojizo.", "Creo que quizá sea marrón.",
    "No veo banderas.", "Ese edificio es marrón.",
])
def test_replacements_require_explicit_review_even_with_generic_approval(base, answer):
    turn = blocks.literal_turn("¿Algún detalle?", answer)
    payload = admin(base, [turn], [row(1, unit("The building has a new detail.", "0.1"))])
    with pytest.raises(blocks.BlockError, match="sustitución pendiente"):
        blocks.accept(base, payload, checked(payload), arm="flexible")
    assert blocks.prepare_retrieval(base, lambda _: 1)["active_unit_ids"] == ["0.1", "0.2"]


def test_partial_correction_needs_review_of_remaining_facts():
    old = "A red tower with a clock is visible."
    base = blocks.begin("case", "Veo una torre roja con reloj.")
    original = admin(base, [], [row(0, unit(old))])
    state = blocks.accept(base, original, checked(original), arm="common")
    turn = blocks.literal_turn("¿Alguna corrección?", "La torre es marrón, no roja.")
    evidence = correction("1.1", "0.1", old, turn["answer"])
    rejected = admin(state, [turn], [row(1, unit("A brown tower is visible.", "0.1"))])
    with pytest.raises(blocks.BlockError, match="sustitución pendiente"):
        blocks.accept(state, rejected, checked(rejected, replacements={
            "1.1": {**evidence["1.1"], "uncontradicted_facts_preserved": False},
        }), arm="flexible")
    corrected = admin(state, [turn], [row(1, unit("A brown tower with a clock is visible.", "0.1"))])
    with pytest.raises(blocks.BlockError, match="sustitución pendiente"):
        blocks.accept(state, corrected, checked(corrected, replacements={
            "1.1": {**evidence["1.1"], "answer_excerpt": "La torre es azul."},
        }), arm="flexible")
    accepted = blocks.accept(state, corrected, checked(corrected, replacements=evidence), arm="flexible")
    assert blocks.prepare_retrieval(accepted, lambda _: 1)["text"] == "A brown tower with a clock is visible."
    # Los estados anteriores a la evidencia granular se siguen reproduciendo.
    historical = {**accepted, "events": [*state["events"], {**accepted["events"][-1], "review": checked(corrected)}]}
    assert blocks.prepare_retrieval(historical, lambda _: 1)["text"] == "A brown tower with a clock is visible."


@pytest.fixture
def cartographic_clock():
    initial = blocks.begin_cartographic("clock", "Veo una torre roja con un reloj.")
    request = blocks.cartographic_request(initial, [], arm="common")
    text = "A red tower with a clock is visible."
    proposed = blocks.cartographic_proposal(
        initial, [], request, raw_output=json.dumps([row(0, unit(text))]), producer="fixture",
    )
    return blocks.accept(initial, proposed, checked(proposed, cartographic_fidelity=True), arm="common")


def v4_proposal(state, answer, *observations):
    turn = blocks.literal_turn("¿Qué observas?", answer)
    request = blocks.cartographic_request(state, [turn], arm="flexible", units_only=True)
    raw = json.dumps([{"text": text} for text in observations])
    return blocks.cartographic_proposal(state, [turn], request, raw_output=raw, producer="fixture")


def test_v4_append_projection_keeps_context(cartographic_clock):
    state = cartographic_clock
    p = v4_proposal(state, "Parece que el reloj tiene números negros. No veo banderas.",
                    "The clock appears to have black numerals.", "I cannot see flags.")
    assert p["output"] == [row(1, unit("The clock appears to have black numerals."), unit("I cannot see flags."))]
    review = {**checked(p, cartographic_fidelity=True), "update_kind": "append"}
    result = blocks.accept(state, p, review, arm="flexible")
    assert list(blocks.active_units(result)) == ["0.1", "1.1", "1.2"]
    assert result["events"][0] == state["events"][0]


def test_segmented_prompt_preserves_the_literal_and_native_text_only_contract(cartographic_clock):
    from tfg_phase0 import qwen_cartographic_blocks, qwen_cartographic_normalization

    state = cartographic_clock
    turn = blocks.literal_turn("¿Qué ves?", "Veo edificios históricos de varias plantas.  Hay balcones y locales.")
    value = qwen_cartographic_blocks.operation_input(
        state, [turn], arm="flexible", units_only=True, units_prompt_version=blocks.SEGMENTED_UNITS_PROMPT_VERSION,
    )
    qwen_cartographic_blocks.validate_input(value, stage="E1")
    request = value["request"]
    fragment_line = next(line for line in request["prompt"].splitlines()
                         if line.startswith("RESPUESTA ACTUAL POR FRAGMENTOS: "))
    fragments = json.loads(fragment_line.split(": ", 1)[1])
    assert "".join(fragment["literal"] for fragment in fragments) == turn["answer"]
    assert qwen_cartographic_normalization.grammar(request) == qwen_cartographic_normalization.FLEXIBLE_GRAMMAR
    expected = ["There are historic multistorey buildings.", "There are balconies and shops."]
    assert blocks.decode_cartographic(request, json.dumps([{"text": text} for text in expected])) == [
        row(1, *(unit(text) for text in expected)),
    ]
    with pytest.raises(blocks.BlockError, match="único campo text"):
        blocks.decode_cartographic(request, json.dumps([unit(expected[0], "0.1")]))
    assert "FRAGMENTOS" not in blocks.cartographic_request(state, [turn], arm="flexible", units_only=True)["prompt"]


def test_v4_rejects_model_metadata_and_exact_duplicates(cartographic_clock):
    state = cartographic_clock
    turn = blocks.literal_turn("¿Qué observas?", "Veo una torre.")
    request = blocks.cartographic_request(state, [turn], arm="flexible", units_only=True)
    assert "replaces" not in request["prompt"] and "0.1" not in request["prompt"]
    with pytest.raises(blocks.BlockError, match="único campo text"):
        blocks.decode_cartographic(request, json.dumps([unit("A brown tower.", "0.1")]))
    with pytest.raises(blocks.BlockError, match="repitió"):
        v4_proposal(state, turn["answer"], "A RED tower with a clock is visible.")
    p = v4_proposal(state, turn["answer"])
    assert blocks.active_units(blocks.accept(
        state, p, {**checked(p, cartographic_fidelity=True), "update_kind": "append"}, arm="flexible",
    )) == blocks.active_units(state)


@pytest.mark.parametrize("answer,text", [
    ("No hay reloj en la torre.", "The tower has no clock."),
    ("Quizá sea la otra torre.", "It might be the other tower."),
    ("Esa torre es marrón.", "That tower is brown."),
])
def test_v4_ambiguous_or_conflicting_source_waits_for_review(cartographic_clock, answer, text):
    state = cartographic_clock
    p = v4_proposal(state, answer, text)
    with pytest.raises(blocks.BlockError):
        blocks.accept(state, p, checked(p, cartographic_fidelity=True), arm="flexible")
    with pytest.raises(blocks.BlockError):
        blocks.accept(state, p, {**checked(p, cartographic_fidelity=True, corrections_and_conflicts=False),
                                 "update_kind": "append"}, arm="flexible")
    assert list(blocks.active_units(state)) == ["0.1"]


def test_v4_partial_correction_uses_separate_review(cartographic_clock):
    state = cartographic_clock
    old = blocks.active_units(state)["0.1"]
    answer = "La torre es marrón, no roja."
    text = "A brown tower with a clock is visible."
    p = v4_proposal(state, answer, text)
    records = correction("1.1", "0.1", old, answer)
    review = {**checked(p, cartographic_fidelity=True, replacements=records), "update_kind": "explicit_correction"}
    for altered in ({**review, "update_kind": "append"},
                    {**review, "replacements": correction("1.2", "0.1", old, answer)},
                    {**review, "replacements": correction("1.1", "0.1", old, "prueba ajena")},
                    {**review, "replacements": correction("1.1", "0.1", "otro texto", answer)},
                    {**review, "replacements": {"1.1": {**records["1.1"], "uncontradicted_facts_preserved": False}}}):
        with pytest.raises(blocks.BlockError):
            blocks.accept(state, p, altered, arm="flexible")
    accepted = blocks.accept(state, p, review, arm="flexible")
    assert accepted["events"][-1]["proposal"]["output"] == [row(1, unit(text))]
    assert blocks.active_units(accepted) == {"1.1": text}
    assert accepted["events"][0] == state["events"][0]


def test_repeated_generic_abstention_preserves_each_turn_and_retrieval_text(cartographic_clock):
    from tfg_phase0 import qwen_cartographic_blocks, qwen_cartographic_normalization as normalization

    state = cartographic_clock
    active = blocks.active_units(state)
    for index, question in enumerate(("¿De qué material es la torre?", "¿Qué forma tiene el reloj?"), 1):
        turn = blocks.literal_turn(question, "No distingo ese detalle.")
        inp = qwen_cartographic_blocks.operation_input(state, [turn], arm="flexible", units_only=True)
        raw = '[{"text":"I cannot distinguish that detail."}]'
        receipt = normalization.assess(inp, raw)
        assert receipt["raw_output"] == raw and receipt["corrected_output"] == "[]"
        assert receipt["admitted_units"] == []
        assert receipt["final_verdict"]["decision"] == "keep_previous"
        proposal = blocks.cartographic_proposal(state, [turn], inp["request"], raw_output="[]", producer="fixture")
        proposal["origin"]["native_output_sha256"] = blocks.text_digest(raw)
        history, prior = blocks._replay(state)
        review = normalization.review(proposal, prior, state["original"]["literal"], history)
        successor = blocks.accept(state, proposal, review, arm="flexible")
        assert successor["events"][:index] == state["events"]
        assert successor["events"][index]["proposal"]["turns"] == [turn]
        assert blocks.active_units(successor) == active
        state = successor
    from tfg_phase0.factorial_observer import UNKNOWN

    assert normalization.UNINFORMATIVE_ANSWER.fullmatch(UNKNOWN)
    assert not normalization.UNINFORMATIVE_ANSWER.fullmatch(f"La torre es roja. {UNKNOWN}")
    assert not normalization.UNINFORMATIVE_ANSWER.fullmatch("No distingo la torre.")
    assert not normalization.UNINFORMATIVE_ANSWER.fullmatch("No distingo ese detalle, pero la torre es roja.")
