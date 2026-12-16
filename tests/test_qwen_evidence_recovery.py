"""Contrastes mínimos del perfil de desarrollo. Ningún texto se convierte en consulta."""
from copy import deepcopy
import json
from pathlib import Path
from types import ModuleType

import pytest

from scripts.development_target_profile import literal_source
from scripts.personal_8080_case import substitute_once
from src.tfg_phase0 import qwen_evidence_recovery as recovery, qwen_retrieval_continuity


@pytest.mark.parametrize("source,measured,expected", [
    ("Estoy junto a un cruce de calles.", "I am at a street intersection.", "I am next to a street intersection."),
    ("Estoy cerca de una plaza.", "I am in a square.", "I am near a square."),
    ("Hay dos plátanos de sombra.", "There are trees.", "There are 2 plane trees."),
    ("Veo cinco bancos.", "I see benches.", "I see 5 benches."),
    ("A mi derecha veo una calle estrecha con dos plátanos de sombra.",
     "I see a narrow street with plane trees on the right.", "I see a narrow street with 2 plane trees on my right."),
    ("Los bancos son marrones.", "The benches are blue.", "The benches are brown."),
    ("El puente es de hierro.", "The bridge is made of wood.", "The bridge is made of iron."),
    ("La fachada es de ladrillo.", "The facade is made of stone.", "The facade is made of brick."),
    ("La fuente es ovalada.", "The fountain is round.", "The fountain is oval."),
    ("El camino es curvo.", "The path is straight.", "The path is curved."),
    ("Estoy en un sendero que se divide en dos caminos.", "I am on a path that splits into two paths.",
     "I am on a trail that splits into two paths."),
])
def test_local_edits_are_traceable_and_idempotent(source, measured, expected):
    # La unidad anterior no puede cambiar aunque tenga un núcleo relacionado.
    inputs = ["The benches are green.", measured]
    original = "Los bancos son verdes. " + source
    proposal = recovery.recover_evidence(original, inputs)
    assert proposal["units"] == [inputs[0],expected]
    assert recovery.recover_evidence(original,proposal["units"]) is None
    rebuilt = inputs.copy()
    for change in proposal["changes"]:
        left,right = change["source"]["span"]
        assert original[left:right] == change["source"]["literal"]
        a,b = change["span"]
        assert change["unit"] == 1 and measured[a:b] == change["from"]
        rebuilt[1] = rebuilt[1][:a]+change["to"]+rebuilt[1][b:]
    assert rebuilt==proposal["units"] and inputs[1]==measured


@pytest.mark.parametrize("es,en", [
    ("No veo dos bancos.", "I see benches."), ("Quizá hay tres árboles.", "There are trees."),
    ("Hay tres árboles.", "There might be trees."), ("Hay dos bancos.", "There are no benches."),
    ("Veo dos bancos y dos árboles.", "I see trees and benches."),
    ("Veo dos bancos.", "I see three benches."), ("Veo dos bancos.", "I see windows."),
    ("El edificio es rojo.", "The building is tall."), ("El banco es azul.", "The bench is wide."),
    ("La puerta es de madera.", "The window is made of iron."),
    ("Estoy junto a un cruce.", "I am at a park."), ("Estoy junto a un parque.", "I am not in a park."),
    ("A mi izquierda veo una calle.", "I see a street on the right."),
    ("El paseo es recto.", "The path is straight."), ("Hay dos bancos.", "There are benches and benches."),
    ("El edificio es «rojo».", "The building is blue."),
    ("Hay dos árboles.", "There are trees. There is a park."),
    ("El camino es recto.", "The path is straight."),
])
def test_ambiguous_malformed_or_faithful_is_not_rewritten(es,en):
    assert recovery.recover_evidence(es,[en]) is None


def test_referent_requires_unique_e0_and_exact_predicate():
    original = "Estoy en un paseo ancho. Se ve un sendero más pequeño."
    active = {"0.1":"I am on a wide walkway.", "0.2":"A smaller path is visible.", "1.1":"The path is curved."}
    saved = deepcopy(active)
    source = "El paseo es recto."
    units = ["The path is straight."]
    result = recovery.recover_evidence(source,units,[original],active)
    assert result["units"] == ["The walkway is straight."]
    assert result["changes"][0]["antecedent"] == "0.1"
    assert active==saved and units==["The path is straight."]
    assert not recovery.recover_evidence(source,units,[original],{**active,"0.1":"I am on a wide path."})
    assert not recovery.recover_evidence(source,units,[original],{"0.2":active["0.2"]})
    assert not recovery.recover_evidence(source,["The path is curved."],[original],active)
    assert '["' not in recovery.evidence_prompt("x","No sé.")


@pytest.mark.parametrize("forbidden",[
    {"placeholders":{"0":{"a":"b"}}}, {"observation_frames":[]}, {"observation_action":"keep_previous"}
])
def test_protected_and_structured_modes_are_untouched(forbidden):
    raw=json.dumps([{"turn":0,"units":[{"text":"I see trees.","replaces":[]}]}])
    assert not recovery.corrected_observation(forbidden,raw,"Veo dos árboles.",["I see trees."],[],{},turn=0)


def test_same_recovery_code_inside_the_sealed_comparator():
    name=qwen_retrieval_continuity.__name__
    packed=literal_source(name,Path(qwen_retrieval_continuity.__file__).read_bytes(),substitute_once)
    module=ModuleType(name)
    module.__package__=qwen_retrieval_continuity.__package__
    exec(compile(packed,name,"exec"),module.__dict__)
    args=("Hay dos bancos.",["There are benches."])
    assert module.recover_evidence(*args)==recovery.recover_evidence(*args)
    assert module.RECOVERY_VERSION==recovery.RECOVERY_VERSION
    assert module.decide({"decision":"admit"},*args,[],{},None)["decision"]=="terminal"


def test_scope_of_ambiguity_and_hints():
    source="Estoy junto a un parque. Veo bancos."
    edits = {"changes":[{"unit":0}]}
    verdict={"reason":"AMBIGUOUS_LEXEME","terms":["bancos"]}
    assert recovery.independent_ambiguity(verdict,verdict,edits,source)
    changed={**verdict,"terms":["parque"]}
    assert not recovery.independent_ambiguity(changed,changed,edits,source)
    assert not recovery.independent_ambiguity(verdict,changed,edits,source)
    prompt=recovery.evidence_prompt("p","No veo el sendero. Quizá hay arbustos detrás del paseo.")
    for term in ("I do not see","trail","perhaps","behind","walkway"):
        assert term in prompt


@pytest.mark.parametrize("source,measured,expected,kind", [
    ("No veo árboles.", "There are no trees.", "I do not see trees.", "visibility_scope"),
    ("No distingo farolas.", "I see streetlights.", "I cannot distinguish streetlights.", "visibility_scope"),
    ("No veo arbustos.", "There are bushes.", "I do not see bushes.", "visibility_scope"),
    ("Quizá hay fuentes.", "There are fountains.", "Perhaps there are fountains.", "uncertainty"),
    ("Tal vez hay ventanas.", "There are windows.", "Perhaps there are windows.", "uncertainty"),
    ("Creo que hay árboles.", "There are trees.", "I think there are trees.", "uncertainty"),
])
def test_restore_observer_scope_without_assuming_absence(source, measured, expected, kind):
    result = recovery.recover_evidence(source, [measured])
    assert result["units"] == [expected] and result["changes"][0]["reason"] == kind
    assert recovery.recover_evidence(source, [expected]) is None
    assert not recovery.compare(source,[expected])
    assert result["changes"][0]["source"]["span"][0] == 0


@pytest.mark.parametrize("source,measured", [
    ("No veo bancos.", "There are no windows."),
    ("No se ven árboles.", "There are no trees."),
    ("No veo árboles ni bancos.", "There are no trees."),
    ("No veo bancos.", "There are no benches on the left."),
    ("No veo si hay bancos.", "There are no benches."),
    ("No hay bancos.", "I cannot see benches."),
    ("Creo que hay bancos.", "There are no benches."),
    ("Creo que hay dos bancos.", "There are benches."),
    ("No distingo árboles.", "Perhaps there are trees."),
    ("Tal vez hay árboles.", "I see trees."),
])
def test_decline_uncertain_referent_or_competing_predicate(source, measured):
    assert recovery.recover_evidence(source, [measured]) is None
