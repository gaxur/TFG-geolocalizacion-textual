from dataclasses import replace

import pytest

from src.tfg_phase0.dq_observation_ledger import ObservationLedger, parse_question
from src.tfg_phase0.dq_semantic_targets import (
    eligible_targets, selected_target, target_issue, target_prompt,
)

PANEL = [{"image_ref": "I1", "sha256": "a" * 64}, {"image_ref": "I2", "sha256": "b" * 64}]


def request(original, turns=(), rejected=""):
    return {"iterative_context": {"original": original, "turns": turns},
            "question_recovery": {"rejected_question": rejected}, "images": PANEL}


@pytest.mark.parametrize("noun", ["plantas", "alturas", "pisos"])
def test_grouped_alternation_and_known_floors(noun):
    q = f"¿Cuánt{'os' if noun == 'pisos' else 'as'} {noun} tiene el edificio?"
    assert parse_question(q).property == "plantas"
    assert ObservationLedger("Veo un edificio de tres plantas.").generative_check(q)[1] == "nonredundant"


@pytest.mark.parametrize("source", ["No veo un edificio.", "Quizá veo un edificio.",
    "Veo un edificio. Veo otro edificio.", "Veo dos edificios.", "Veo un edificio de cinco pisos.",
    "Veo parte de un edificio.", "Veo un edificio. No distingo las plantas.",
    "Veo un edificio. Rectifico, es un muro."])
def test_uncertainty_or_nonunique(source):
    assert not any(t.attribute == "plantas" for t in eligible_targets(ObservationLedger(source), PANEL))


def test_select_before_prompt_and_preserve_turns():
    original = "Enfrente veo un edificio con balcones. A mi izquierda hay una calle estrecha."
    q = "¿Cuántas plantas tiene el edificio?"
    state = request(original)
    target = selected_target(state)
    assert target.attribute == "plantas" and target.instance == "edificio#1"
    assert target_issue(ObservationLedger(original), target, q) is None
    native = {"messages": [{}, {"content": [{"type":"image","image_ref":r["image_ref"]} for r in PANEL]}]}
    prompt = target_prompt(native, state)
    assert "¿" not in prompt and "?" not in prompt and original in prompt and "edificio" in prompt
    assert target.evidence[0][1] in original
    for answer in ["No puedo verlo.", "No sé.", "Tiene cuatro plantas."]:
        turn = {"question": q, "answer": answer}
        next_target = selected_target(request(original, [turn]))
        assert next_target.entity == "edificio" and next_target.attribute == "material"
        assert target_issue(ObservationLedger(original, [turn]), target, q) == "stale_target"
    assert selected_target(request(original, rejected=q)).attribute != "plantas"
    assert selected_target({**state, "images": []}) is None
    assert target_issue(ObservationLedger(original), replace(target, instance="edificio#2"), q)


@pytest.mark.parametrize("question", [
    "¿Cuántas plantas tiene el edificio a tu izquierda?", "¿Qué color tiene el edificio?",
    "¿Cuántas plantas tiene el segundo edificio?", "¿Cuántas plantas tiene la torre?",
    "¿Cuántas plantas tiene el edificio y qué color tiene?", "¿Cuántas plantas tiene el edificio amarillo?",
    "¿Cuántas plantas tiene el edificio junto al cartel?", "¿Hay otro edificio?",
    "¿Cuántas plantas tiene el edificio por dentro?", "¿Cómo describirías la plaza donde estás?",
])
def test_forbid_drift(question):
    source = "Enfrente veo un edificio. A mi izquierda hay un cartel."
    assert target_issue(ObservationLedger(source), selected_target(request(source)), question)


def test_absent_is_not_unknown():
    source = "Veo un edificio. No sé el número de pisos."
    assert all(t.attribute != "plantas" for t in eligible_targets(ObservationLedger(source), PANEL))
    assert all(t.attribute != "material" for t in eligible_targets(
        ObservationLedger("Veo un banco. No es de madera."), PANEL))


def test_reviewer_uses_evidence_without_inventing_lights():
    from src.tfg_phase0.dq_observation_ledger import literal_review_correction
    def support(source, q, code="P", turns=()):
        return literal_review_correction({"description": source, "turns": turns, "question": q},
             code, spatial=True, premise_control=True, exterior_evidence=True)
    literal = "¿Cómo está iluminado el camino?"
    for code in ("P", "F"):
        assert support("Estoy en un camino del parque.", literal, code)
        assert not support("Estoy en un camino iluminado.", literal, code)
        assert not support("No veo ningún camino.", literal, code)
        assert not support("Estoy en un camino.", literal, code, [{"question": literal, "answer": "No sé."}])
    assert not support("Estoy en un camino.", "¿Cómo está iluminado el camino junto a las farolas?")


def test_composite_places_and_real_surface():
    ledger = ObservationLedger("Estoy en una plaza pequeña. Veo un cartel. Veo el pavimento.")
    for q in ["¿De qué color es la plaza?", "¿Cómo describirías la plaza donde estás?",
              "¿Qué material predomina en la plaza?"]:
        assert ledger.premise_check(q)[0] == "G"
    assert ledger.premise_check("¿De qué color es el pavimento?")[0] is None
    assert "plaza|color" not in ledger.choices()
    assert parse_question("¿Qué material predomina en el cartel?").property == "material"
    assert ledger.premise_check("¿Hay otro cartel?")[0] is None


def test_parallel_model_inventory_bound_and_rechecked(tmp_path):
    import hashlib
    from scripts import personal_8080_case as pc
    from scripts import development_target_profile as profile
    from pathlib import Path
    from scripts import personal_review_runtime as runtime

    src = profile.review_runtime_source(Path(runtime.__file__).read_text(), pc.substitute_once)
    state = {"__name__": "development_verifier"}
    exec(compile(src, "<test>", "exec"), state)
    for name in ("b", "a"):
        (tmp_path / name).write_bytes(name.encode())
    inventory = "".join(f"{runtime.fingerprint(tmp_path / name)}  {name}\n" for name in ("b", "a"))
    (tmp_path / "assets.sha256").write_text(inventory)
    state["ASSETS_SHA"] = hashlib.sha256(inventory.encode()).hexdigest()
    assert list(state["parallel_review_assets"](tmp_path)) == ["b", "a"]
    (tmp_path / "a").write_bytes(b"x")
    with pytest.raises(ValueError):
        state["parallel_review_assets"](tmp_path)


def test_publication_rebuilds_worker_refs_from_panel_ranks():
    import textwrap
    from scripts.development_target_profile import controller_source
    from src.tfg_phase0 import dq_semantic_targets as context
    marker = "        observed, issue = ledger.generative_check(main, bounded_open=True, premise_control=True)"
    base = marker + '\n                if catalogue is not None:\n                    record["selection_candidates"]'
    patched = controller_source(base, str.replace).split('\n                if record.get(')[0]
    source = "Enfrente veo un edificio con balcones. Estoy en una esquina. A mi izquierda hay una calle estrecha."
    images = [{"rank": i, "sha256": str(i)*64} for i in [1, 4, 9]]
    data = {"question_input": {"original": source, "history": [], "panel": {"images": images}},
            "main": "¿Cuántas plantas tiene el edificio?", "recovery": {}, "clarifications": [],
            "session": {"workers": [{}]}, "ledger": ObservationLedger(source), "dq_iterative_context": context}
    exec(textwrap.dedent(patched), data)
    assert "semantic_target" not in data["session"]["workers"][-1]
    data["recovery"]["version"] = "dq-flexible-admission-v11-variable-panel"
    exec(textwrap.dedent(patched), data)
    result = data["session"]["workers"][-1]["semantic_target"]
    assert result["issue"] is None and data["issue"] is None
    assert tuple(ref for ref, sha in result["panel"]) == ("I1", "I4", "I9")


@pytest.mark.parametrize("part,whole,substance", [
    ("fachada", "edificio de enfrente", "revoco"),
    ("barandilla", "puente", "aleación"),
    ("puerta", "edificio", "fibra"),
])
def test_material_answer_identifies_component_without_vocabulary_growth(part, whole, substance):
    source = f"Veo un {whole}."
    question = f"¿Qué material predomina en el {whole.split()[0]}?"
    answer = f"La {part} del {whole} es de {substance}."
    ledger = ObservationLedger(source, [{"question": question, "answer": answer}])
    assert (part, "material") not in [(t.entity,t.attribute) for t in eligible_targets(ledger, PANEL)]
    observations = ledger.entities[part].property_observations
    assert any(r["property"] == "material" and r["literal"] in answer
               and r["value"] is None and r["status"] == "respondido" for r in observations)
    assert f"{part}|material" not in ledger.choices(reserve=True)
    assert ledger.generative_check(f"¿Qué material predomina en la {part}?", bounded_open=True, premise_control=True)[1]


def test_do_not_transfer_material_from_other_clause():
    ledger = ObservationLedger("Veo un puente.", [{"question":"¿Qué material predomina en el puente?",
            "answer":"La barandilla del puente es de color azul. Veo una puerta."}])
    assert "material" not in ledger.entities["puerta"].properties
    assert "material" not in ledger.entities["barandilla"].properties


def test_component_attribute_still_requires_exact_owner_and_target():
    row = {"question": "¿Qué material predomina en el edificio?",
           "answer": "La fachada del edificio de enfrente es de revoco."}
    ledger = ObservationLedger("Veo un edificio. Veo un cartel.", [row])
    candidates = eligible_targets(ledger, PANEL)
    part = next(t for t in candidates if t.entity == "fachada" and t.attribute == "color")
    whole = next(t for t in candidates if t.entity == "edificio" and t.attribute == "color")
    question = "¿De qué color es la fachada del edificio?"
    assert target_issue(ledger, part, question) is None
    assert target_issue(ledger, whole, question)
    assert target_issue(ledger, part, "¿De qué color es la fachada del cartel?")
    assert target_issue(ledger, part, "¿De qué color es la fachada del edificio azul?")


def test_no_catalogue_rescue_for_an_ambiguous_street():
    ledger = ObservationLedger("A mi izquierda hay una calle estrecha. Veo el pavimento.")
    for name in ("color", "material"):
        q = "¿De qué " + name + " es la calle?"
        assert ledger.premise_check(q)[0] == "G"
        assert q not in ledger.choices(reserve=True).values()
        assert ("calle", name) not in [(t.entity,t.attribute) for t in eligible_targets(ledger, PANEL)]
    assert ledger.premise_check("¿De qué color es el pavimento?")[0] is None


def test_semantic_retry_after_drift_drops_both_intentions():
    first = request("Veo un edificio.")
    assert selected_target(first).attribute == "plantas"
    first["question_recovery"] = {"retry": "semantic", "rejected_question": "¿De qué color es el edificio?"}
    assert selected_target(first).attribute not in {"color", "plantas"}


@pytest.mark.parametrize("source", ["Veo una calle.", "Veo un camino.", "Veo un paseo."])
def test_first_target_has_an_explicit_support(source):
    target = selected_target(request(source))
    assert target is None or target.attribute not in {"color", "material"}


def test_distinct_routes_in_prompt_selection_and_history():
    source = "Veo un sendero. Veo un camino. Veo un paseo ancho."
    ledger = ObservationLedger(source)
    routes = {t.entity: t for t in eligible_targets(ledger, PANEL) if t.attribute == "forma"}
    assert set(routes) == {"sendero", "camino", "paseo"}
    for noun, target in routes.items():
        assert target.subject == f"el {noun}"
        assert ledger.choices()[f"{noun}|forma"] == f"¿Qué forma tiene el {noun}?"
        for name in routes:
            issue = target_issue(ledger, target, f"¿Qué forma tiene el {name}?")
            assert (issue is None) == (noun == name)
    after = ObservationLedger(source, [{"question":"¿Qué forma tiene el sendero?", "answer":"Es curvo."}])
    assert {t.entity for t in eligible_targets(after, PANEL) if t.attribute == "forma"} == {"paseo", "camino"}
    assert target_issue(after, routes["sendero"], "¿Qué forma tiene el camino?") == "stale_target"


def test_rejection_from_earlier_round_is_used_on_retry_and_selection():
    original = "Hay un edificio."
    prior = "¿Cuántas plantas tiene el edificio?"
    state = request(original)
    state["question_recovery"]["previous_rejections"] = [prior]
    first = selected_target(state)
    assert first.attribute == "material"
    state["question_recovery"].update(retry="semantic", rejected_question="¿Hay un cartel?")
    second = selected_target(state)
    assert second.attribute not in {"plantas", "material"}
    assert "edificio|plantas" not in ObservationLedger(original, rejected=[prior]).choices(reserve=True)


def test_partial_placement_rules_out_generic_layout_only():
    ledger = ObservationLedger("Estoy en una plaza con bancos. En uno de sus lados hay edificios.")
    choices = ledger.choices(reserve=True)
    assert "edificio:plural|disposición" not in choices
    assert "edificio:plural|cantidad" in choices
    assert "banco:plural|disposición" in choices
    assert ledger.generative_check("¿Cómo están dispuestos los edificios?")[1] == "nonredundant"


@pytest.mark.parametrize("text,entity,prop,question,valid", [
    ("Estoy en una plaza con farolas y árboles.", "farola:plural", "cantidad",
     "¿Cuántas farolas hay en la plaza?", False),
    ("Estoy en una plaza con farolas y árboles.", "farola:plural", "cantidad",
     "¿Cuántas farolas se ven en la plaza?", True),
    ("Estoy en una plaza con farolas y árboles.", "farola:plural", "cantidad",
     "¿Cuántas farolas ves en el jardín?", False),
    ("Hay columnas junto al paseo y dos paseos más.", "columna:plural", "disposición",
     "¿Cómo están dispuestas las columnas en relación con el paseo?", False),
    ("Hay columnas junto al paseo.", "columna:plural", "disposición",
     "¿Cómo están dispuestas las columnas en relación con el paseo?", True),
    ("Hay columnas junto al paseo.", "columna:plural", "disposición",
     "¿Cómo están dispuestas las columnas en relación con la fuente?", False),
    ("Veo un muro junto a una puerta.", "muro", "material",
     "¿Qué material predominante se puede ver en el muro?", True),
    ("Veo un muro junto a una puerta.", "muro", "material",
     "¿Qué material predominante se puede ver en la puerta?", False),
    ("Veo una reja junto a una puerta.", "reja", "color",
     "¿Cómo es el color de la reja?", True),
    ("Veo una reja junto a una puerta.", "reja", "color",
     "¿Cómo es el color de la reja de hierro?", False),
])
def test_visible_scope_and_referent_identity(text, entity, prop, question, valid):
    ledger = ObservationLedger(text)
    target, = (t for t in eligible_targets(ledger, PANEL) if (t.entity, t.attribute) == (entity, prop))
    assert (target_issue(ledger, target, question) is None) is valid
