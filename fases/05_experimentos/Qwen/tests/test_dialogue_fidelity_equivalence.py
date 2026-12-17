import json
from pathlib import Path

import pytest

from tfg_phase0 import dialogue_fidelity_equivalence as candidate


CONTROLS = json.loads((Path(__file__).resolve().parents[4] / "fases/04_integracion_ia/Qwen/tests/fixtures/qwen_fidelity_independent.json").read_bytes())
NEWLY_COVERED = {"park-uncovered-paraphrase", "urban-uncovered-attribute"}


@pytest.mark.parametrize("case", CONTROLS, ids=lambda case: case["id"])
def test_frozen_labels_under_candidate(case):
    result = candidate.assess(case["source"], case["target"], prior_sources=case.get("prior", ()),
                              active_units=case.get("active", {}))
    if case["id"] in NEWLY_COVERED:
        assert result["decision"] == "admit"
    elif case["label"] == "ambiguous":
        assert result["decision"] == "terminal"
        assert result["category"] == "ambiguity"
    else:
        assert result["decision"] == case["decision"]
        if "reason" in case:
            assert result["reason"] == case["reason"]


@pytest.mark.parametrize(("source", "target", "category"), [
    ("Me quedan tres farolas a mano derecha.", "There are three lamps on my right.", "valid_paraphrase"),
    ("Veo la puerta a mi izquierda.", "I can see the door to my left.", "valid_paraphrase"),
    ("No veo la torre a mi izquierda.", "I cannot see the tower to my left.", "valid_paraphrase"),
    ("Hay dos bancos a mano derecha.", "There are two benches on my left.", "semantic_error"),
    ("Veo un muro a mi derecha.", "There is a wall on my right.", "semantic_error"),
    ("Me quedan dos senderos a mano izquierda.", "There are three paths on my left.", "semantic_error"),
    ("Veo un puente a mi derecha.", "I see a bridge to the right of the wall.", "lack_of_coverage"),
    ("Veo dos bancos secos.", "I see two dry benches.", "faithful_translation"),
    ("No veo adoquines húmedos.", "I cannot see wet cobblestones.", "faithful_translation"),
    ("Quizás hay puertas secas.", "Maybe there are dry doors.", "faithful_translation"),
    ("No veo puertas húmedas.", "There are no wet doors.", "semantic_error"),
    ("Quizás hay adoquines secos.", "There are dry cobblestones.", "semantic_error"),
    ("Veo dos bancos secos.", "I see two wet benches.", "semantic_error"),
    ("Veo dos puertas secas.", "I see two doors.", "semantic_error"),
    ("Veo una puerta. Hay un banco húmedo.", "I see a wet door. There is a bench.", "semantic_error"),
    ("Veo adoquines húmedos.", "I see shiny cobblestones.", "lack_of_coverage"),
    ("Veo una fachada beige.", "I see a beige facade.", "faithful_translation"),
    ("Veo una fachada beige.", "I can see a white façade.", "semantic_error"),
    ("Veo una fachada beige.", "I see a beige stone façade.", "lack_of_coverage"),
    ("Distingo un edificio con la fachada de color beige.", "I distinguish a building with a beige facade.",
     "faithful_translation"),
    ("Distingo un edificio con la fachada de color beige.", "I distinguish a building with a white facade.",
     "semantic_error"),
])
def test_equivalence_keeps_direction_referents_polarity_and_scope(source, target, category):
    result = candidate.assess(source, [target])
    assert result["category"] == category
    assert result["decision"] == ("admit" if category in {"valid_paraphrase", "faithful_translation"} else "terminal")


@pytest.mark.parametrize("target,expected", [
    (["I can see historic multi-storey buildings.", "There are balconies and shops."], "admit"),
    (["Historic buildings of several floors are visible.", "There are commercial premises and balconies."], "admit"),
    (["I can see multi-storey buildings.", "There are balconies and shops."], "terminal"),
    (["I see historic multi-story buildings with balconies and shops."], "terminal"),
    (["I see two historic multi-story buildings.", "There are balconies and shops."], "terminal"),
    (["I see historic three-story buildings.", "There are balconies and shops."], "terminal"),
    (["I see historic multi-story buildings.", "There are no balconies.", "There are shops."], "terminal"),
    (["I see historic multi-story buildings.", "There may be balconies.", "There are shops."], "terminal"),
])
def test_historic_building_attributes_are_distinct_from_unlinked_features(target, expected):
    source = "Veo edificios históricos de varias plantas. Hay balcones y locales."
    assert candidate.assess(source, target)["decision"] == expected


def test_extended_history_still_requires_equivalence_and_detects_redundancy():
    observation = "Veo los adoquines húmedos."
    prior = [observation]
    assert candidate.assess(observation, [], prior_sources=prior,
                            active_units={"0.1": "I see the wet cobblestones."})["category"] == "redundant_turn"
    assert candidate.assess(observation, [], prior_sources=prior,
                            active_units={"0.1": "I see the dry cobblestones."})["reason"] == "HISTORY_UNVERIFIED"


@pytest.mark.parametrize(("target", "decision"), [
    ("I see a street with multiple lanes. There is a gray stone building.", "admit"),
    ("I can see a street with several lanes. There is a grey stone building.", "admit"),
    ("I see a street. There is a gray stone building.", "terminal"),
    ("I see a street with two lanes. There is a gray stone building.", "terminal"),
    ("I see a street with multiple lanes. There is a gray building.", "terminal"),
    ("I see a street with multiple lanes. There is a white stone building.", "terminal"),
    ("There is a street with multiple lanes. I see a gray stone building.", "terminal"),
])
def test_street_lanes_and_stone_color_keep_scope_and_observation_type(target, decision):
    source = "Veo una calle con varios carriles. Hay un edificio de piedra gris."
    assert candidate.assess(source, [target])["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    (("I see a pedestrian crossing sign and bollards between the sidewalk and the roadway.",), "admit"),
    (("I can see a crosswalk sign.", "I see bollards between the sidewalk and the road."), "admit"),
    (("I see a pedestrian crossing and bollards between the sidewalk and the roadway.",), "terminal"),
    (("I see a pedestrian crossing sign and bollards along the sidewalk.",), "terminal"),
    (("I see two pedestrian crossing signs and bollards between the sidewalk and the roadway.",), "terminal"),
    (("I see a pedestrian crossing sign and a bollard between the sidewalk and the roadway.",), "terminal"),
])
def test_visible_crossing_sign_and_bollards_preserve_type_location_and_quantity(target, decision):
    source = "Veo una señal de paso de peatones y bolardos entre la acera y la calzada."
    assert candidate.assess(source, target)["decision"] == decision


@pytest.mark.parametrize(("street", "railings", "decision"), [
    ("I am on a narrow asphalted street.", "I see balconies with metal railings.", "admit"),
    ("I am in a narrow asphalt street.", "I can see balconies with metallic railings.", "admit"),
    ("I am on a narrow cobbled street.", "I see balconies with metal railings.", "terminal"),
    ("I am on a wide asphalt street.", "I see balconies with metal railings.", "terminal"),
    ("I see a narrow asphalt street.", "I see balconies with metal railings.", "terminal"),
    ("I am on a narrow asphalt street.", "I see balconies with wooden railings.", "terminal"),
])
def test_paved_street_preserves_observer_position_and_railings_preserve_material(street, railings, decision):
    source = "Estoy en una calle estrecha y asfaltada. Veo balcones con barandillas metálicas."
    assert candidate.assess(source, (street, railings))["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("I see a plaza. There is a tower with a clock.", "admit"),
    ("I see a plaza. There is a tower with two clocks.", "terminal"),
    ("I see a plaza. There is a tower. There is a clock.", "terminal"),
    ("I see a plaza with a clock. There is a tower.", "terminal"),
])
def test_tower_clock_remains_attached_to_the_observed_tower(target, decision):
    source = "Veo una plaza. Hay una torre con un reloj."
    assert candidate.assess(source, [target])["decision"] == decision


@pytest.mark.parametrize(("target", "category"), [
    ("The surface is paved, but I cannot determine with certainty the type of pavement or the material it is made of.",
     "faithful_translation"),
    ("The surface is paved.", "semantic_error"),
    ("The surface is unpaved.", "semantic_error"),
    ("The surface is paved with cobblestones.", "lack_of_coverage"),
])
def test_paving_translation_preserves_both_uncertain_attributes(target, category):
    source = ("El suelo está pavimentado, pero no puedo distinguir con seguridad el tipo de pavimento "
              "ni el material del que está hecho.")
    verdict = candidate.assess(source, [target])
    assert verdict["category"] == category
    if category == "faithful_translation":
        assert verdict["facts"][1]["arguments"] == ("ground", "pavement_type", "material")
        assert verdict["facts"][1]["modality"] == "unconfirmed"


@pytest.mark.parametrize(("source", "target", "decision"), [
    ("Me encuentro debajo de un puente de piedra.", ("I am beneath a stone bridge.",), "admit"),
    ("No estoy bajo una torre.", ("I am not under a tower.",), "admit"),
    ("Estoy bajo un puente.", ("I am not under a bridge.",), "terminal"),
    ("Estoy bajo un arco de ladrillo.", ("I am under a stone arch.",), "terminal"),
    ("Estoy debajo de un puente.", ("I am next to a bridge.",), "terminal"),
    ("Veo una puerta y una torre con ventanas.",
     ("I see a door.", "I can see a tower with windows."), "admit"),
    ("Veo un muro y un edificio de ladrillo.",
     ("I can see a wall and a brick building.",), "admit"),
    ("Veo una plaza y un monumento.", ("I see a plaza and a monumental building.",), "terminal"),
    ("Veo una plaza y un edificio con balcones.", ("I see a plaza and a building with balconies.",), "admit"),
    ("Veo una plaza y un edificio con balcones.", ("I see a shopping plaza and a building with balconies.",), "terminal"),
    ("Veo una puerta y una torre con ventanas.",
     ("I see a door and a tower.",), "terminal"),
    ("Veo una puerta y una torre con ventanas.",
     ("I see a tower and a door with windows.",), "terminal"),
    ("Veo una puerta y una torre con ventanas.",
     ("I see a door. I see a tower. I see windows.",), "terminal"),
    ("No veo una puerta y una torre.", ("I cannot see a door.", "I cannot see a tower."), "terminal"),
    ("Veo una torre con ventanas y un arco.",
     ("I see a tower with windows. I see an arch.",), "terminal"),
    ("Veo una puerta y una torre con ventanas.",
     ("I see a door and a tower with windows and a bench.",), "terminal"),
])
def test_architectural_phrases_preserve_disposition_and_scope(source, target, decision):
    assert candidate.assess(source, target)["decision"] == decision


@pytest.mark.parametrize(("target", "category"), [
    ("The building seen in the plaza has a reddish facade, numerous white windows, and balconies.",
     "faithful_translation"),
    ("The building seen in the plaza has a reddish facade, numerous white windows, and columns.",
     "semantic_error"),
    ("The building seen in the street has a reddish facade, numerous white windows, and balconies.",
     "semantic_error"),
    ("The building seen in the plaza has a red facade, numerous white windows, and balconies.",
     "semantic_error"),
    ("The building seen in the plaza has a reddish facade, several white windows, and balconies.",
     "semantic_error"),
    ("The building in the plaza has a reddish facade, numerous white windows, and balconies.",
     "semantic_error"),
    ("The building seen in the plaza might have a reddish facade, numerous white windows, and balconies.",
     "lack_of_coverage"),
])
def test_visible_building_components_preserve_color_quantity_and_scope(target, category):
    source = "El edificio que se ve en la plaza tiene fachada rojiza, numerosas ventanas blancas y balcones."
    prior = ("Veo una plaza y un edificio con balcones.",)
    active = {"0.1": "I see a square and a building with balconies."}
    assert candidate.assess(source, [target], prior_sources=prior, active_units=active)["category"] == category


def test_singular_component_colors_conflict_in_the_same_scope():
    result = candidate.assess("El edificio en la plaza tiene fachada blanca.",
                              ["The building in the square has a white facade."],
                              prior_sources=("El edificio en la plaza tiene fachada roja.",),
                              active_units={"0.1": "The building in the square has a red facade."})
    assert result["category"] == "contradiction"


@pytest.mark.parametrize(("position", "color", "confirmation", "scope", "expected"), [
    ("above", "black", "I cannot confirm", "plaza", "admit"),
    ("below", "black", "I cannot confirm", "plaza", "terminal"),
    ("above", "white", "I cannot confirm", "plaza", "terminal"),
    ("above", "black", "I can confirm", "plaza", "terminal"),
    ("above", "black", "I cannot confirm", "street", "terminal"),
])
def test_balcony_position_color_and_uncertainty_remain_distinct(position, color, confirmation, scope, expected):
    source = ("El balcón que está encima del arco tiene una barandilla negra. "
              "No puedo confirmar el tipo de los balcones del edificio que se ve en la plaza.")
    target = (f"The balcony {position} the arch has a {color} railing. "
              f"{confirmation} the type of balconies on the building seen in the {scope}.")
    result = candidate.assess(source, [target])
    assert result["decision"] == expected
    if expected == "admit":
        assert {fact["modality"] for fact in result["facts"]} == {"asserted", "unconfirmed"}


def test_street_slope_requires_its_preceding_referent_and_same_direction():
    source = ("Veo una calle estrecha y asfaltada entre edificios de varias plantas con balcones. "
              "Delante, sube hacia una zona con árboles.")
    street = "A narrow, asphalted street is visible between multi-story buildings with balconies."
    slope = "Ahead, it ascends towards an area with trees."
    assert candidate.assess(source, [f"{street} {slope}"])["decision"] == "admit"
    assert candidate.assess(source, [f"{street} {slope.replace('ascends', 'descends')}"])["decision"] == "terminal"
    assert candidate.assess(source, [f"{street.replace('asphalted', 'cobbled')} {slope}"])["decision"] == "terminal"
    assert candidate.assess(source, [street, slope])["decision"] == "terminal"


@pytest.mark.parametrize(("target", "decision"), [
    ("I am at an intersection of narrow streets. Ahead, a corner building has a curved facade.", "admit"),
    ("I am at an intersection of wide streets. Ahead, a corner building has a curved facade.", "terminal"),
    ("I am at an intersection of narrow streets. Behind me, a corner building has a curved facade.", "terminal"),
    ("I am at an intersection of narrow streets. Ahead, a corner building has a straight facade.", "terminal"),
    ("I am at an intersection of narrow streets. Ahead, a building has a curved facade.", "terminal"),
    ("I see an intersection of narrow streets. Ahead, a corner building has a curved facade.", "terminal"),
])
def test_intersection_and_corner_facade_preserve_observer_and_shape(target, decision):
    source = "Estoy en una intersección de calles estrechas. Delante, un edificio de esquina tiene la fachada curva."
    assert candidate.assess(source, [target])["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("I see a curved facade in a corner.", "admit"),
    ("I can see a curved façade on a corner.", "admit"),
    ("I see a straight facade at a corner.", "terminal"),
    ("I see a curved facade.", "terminal"),
    ("I see a curved facade across the street.", "terminal"),
])
def test_visible_facade_preserves_corner_and_shape(target, decision):
    source = "Veo una fachada curva en una esquina."
    assert candidate.assess(source, [target])["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("I see a building with a reddish facade, white windows, and balconies.", "admit"),
    ("I see a building with a red facade, white windows, and balconies.", "terminal"),
    ("I see a building with a reddish facade, white windows.", "terminal"),
    ("The building has a reddish facade, white windows, and balconies.", "terminal"),
])
def test_introduced_building_keeps_attributes_bound_to_the_same_visible_entity(target, decision):
    source = "Veo un edificio con fachada rojiza, ventanas blancas y balcones."
    assert candidate.assess(source, [target])["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("The intersection has several streets branching out. I cannot confirm the exact type of crossing or the angles between the streets.", "admit"),
    ("The intersection has two streets branching out. I cannot confirm the exact type of crossing or the angles between the streets.", "terminal"),
    ("The intersection has several streets branching out. I cannot confirm the exact type of crossing.", "terminal"),
    ("The intersection has several streets branching out. I can confirm the exact type of crossing and the angles between the streets.", "terminal"),
])
def test_intersection_preserves_qualitative_count_and_uncertainty(target, decision):
    source = "De la intersección salen varias calles. No puedo confirmar el tipo exacto de cruce ni los ángulos entre las calles."
    assert candidate.assess(source, [target])["decision"] == decision


@pytest.mark.parametrize(("source", "target", "decision"), [
    ("El puente se encuentra en un ensanchamiento con pavimento de piedra.",
     "The bridge is on a stone-paved expansion.", "admit"),
    ("La fuente está en un espacio con pavimento de ladrillo.",
     "The fountain is in a brick-paved area.", "admit"),
    ("La fuente no está en un área con pavimento de hormigón.",
     "The fountain is not in a concrete-paved area.", "admit"),
    ("La fuente está en un ensanchamiento con pavimento de piedra.",
     "The fountain is in a stone-paved area.", "terminal"),
    ("La fuente está en un espacio con pavimento de piedra.",
     "The fountain is in a brick-paved area.", "terminal"),
    ("La fuente está en un espacio con pavimento de piedra.",
     "A stone fountain is in a paved area.", "terminal"),
    ("La fuente está en un espacio con pavimento de piedra.",
     "The fountain is not in a stone-paved area.", "terminal"),
    ("La fuente está en un espacio con pavimento de piedra.",
     "The fountain is in a marble-paved area.", "terminal"),
])
def test_paved_placement_keeps_site_material_referent_and_negation(source, target, decision):
    assert candidate.assess(source, [target])["decision"] == decision


@pytest.mark.parametrize(("target", "decision"), [
    ("The area in the plaza in front of me is wide and paved with light stone slabs.", "admit"),
    ("The area in the square ahead of me is spacious and paved with light stone slabs.", "admit"),
    ("The area in the plaza in front of me is narrow and paved with light stone slabs.", "terminal"),
    ("The area in the plaza in front of me is wide and paved with dark stone slabs.", "terminal"),
    ("The area in the plaza in front of me is wide and paved with light concrete slabs.", "terminal"),
    ("The area in the plaza in front of me is wide and paved with light cobblestones.", "terminal"),
    ("The area in the plaza behind me is wide and paved with light stone slabs.", "terminal"),
    ("The entire plaza is wide and paved with light stone slabs.", "terminal"),
    ("The area in the plaza in front of me is wide and not paved with light stone slabs.", "terminal"),
])
def test_paved_square_area_keeps_width_material_tone_and_observer_scope(target, decision):
    source = "La zona de la plaza que tengo delante es amplia y está pavimentada con losas de piedra clara."
    result = candidate.assess(source, [target])
    assert result["decision"] == decision
    if decision == "admit":
        assert {fact["arguments"] for fact in result["facts"]} == {
            ("square_area", "observer_front", "wide"),
            ("square_area", "observer_front", "stone", "slabs", "light"),
        }
