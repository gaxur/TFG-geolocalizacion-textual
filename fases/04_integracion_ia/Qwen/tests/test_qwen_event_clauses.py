import re
import unittest

from src.tfg_phase0 import qwen_event_clauses as events


class ObservedEvents(unittest.TestCase):
    def assert_bound(self, es, english, corrupted):
        expected = events.structure(es, "es")
        self.assertIsNotNone(expected)
        self.assertEqual(expected, events.structure(english, "en"))
        self.assertIsNotNone(re.fullmatch(events.english_pattern(es), english))
        for changed in corrupted:
            with self.subTest(changed=changed):
                self.assertNotEqual(events.structure(changed, "en"), expected)
                self.assertIsNone(re.fullmatch(events.english_pattern(es), changed))

    def test_motion_preserves_first_person(self):
        self.assert_bound("Camino por una acera ancha.", "I walk along a wide sidewalk.",
                          ["Walking on a wide sidewalk.", "I see a wide sidewalk.", "I walk along a narrow sidewalk."])

    def test_relation_keeps_its_anchor_and_qualification(self):
        self.assert_bound("Quizá veo dos puertas verdes a la izquierda de la torre.",
                          "Perhaps I see two green doors to the left of the tower.",
                          ["Perhaps I see two green doors to my left.", "I see two green doors to the left of the tower.",
                           "Perhaps I see the tower to the left of two green doors."])

    def test_only_the_second_clause_is_uncertain(self):
        es = "A la derecha de la calzada hay un carril bici, pero no distingo de qué color es el pavimento."
        en = "There is a bike lane to the right of the roadway, but I cannot tell what color the paved surface is."
        self.assert_bound(es, en, [en.replace("roadway", "sidewalk"), en.replace("what color", "what material"),
                                   en.replace("is a bike", "may be a bike"), en.split(",")[0] + "."])

    def test_relation_with_three_arguments(self):
        es = "Una valla separa la acera del jardín."
        en = "A fence separates the sidewalk from the garden."
        self.assert_bound(es, en, [en.replace("separates", "is next to"),
                                   "The garden separates the sidewalk from a fence.", en.replace("the garden", "two gardens")])

    def test_embedded_yes_no_question(self):
        es = "No distingo si la ventana está abierta."
        en = "I cannot tell whether the window is open."
        self.assert_bound(es, en, ["The window is not open.", "I cannot tell whether the window is closed.",
                                   "I cannot tell whether the door is open."])

    def test_predicated_position_preserves_subject_and_landmark(self):
        self.assert_bound("Las torres se encuentran delante del museo.", "The towers are located in front of the museum.",
                          ["The museum is in front of the towers.", "The towers are behind the museum."])

    def test_nested_attitude_and_viewpoint(self):
        self.assert_bound("No sé si la puerta está detrás del hotel.", "I do not know whether the door is behind the hotel.",
                          ["The door is behind the hotel.", "I do not know whether the hotel is behind the door."])
        self.assert_bound("Creo que hay un hotel detrás de la valla.", "I think there is a hotel behind the fence.",
                          ["There is a hotel behind the fence.", "I think there is a fence behind the hotel."])
        self.assert_bound("No veo ninguna ventana desde aquí.", "I do not see any windows from here.",
                          ["There are no windows here.", "I do not see any windows.", "I see two windows from here."])

    def test_mixed_fragments_bind_the_observer_and_origin_separately(self):
        from src.tfg_phase0 import qwen_nominal_groups as groups

        self.assert_bound("Estoy junto a un puente.", "I am next to a bridge.",
                          ["I see a bridge.", "I am behind a bridge."])
        source = "Al mirar arriba reconozco el lugar. Del agua salen dos columnas."
        notes = groups.generation_notes(source)
        self.assertEqual([r["fragmento"] for r in notes], [1, 2])
        self.assertEqual(notes[0]["literal"], "Al mirar arriba reconozco el lugar.")
        self.assertEqual(notes[1]["sujeto_que_emerge"], "dos columnas")

    def test_path_endpoints_are_distinct_from_subject_attributes(self):
        self.assert_bound(
            "Una rampa baja desde la puerta del mercado hasta la acera.",
            "A ramp descends from the door of the market to the sidewalk.",
            ["A low ramp descends from the door of the market to the sidewalk.",
             "A ramp ascends from the door of the market to the sidewalk.",
             "A ramp descends from the sidewalk to the door of the market.",
             "A ramp descends from the market to the sidewalk."])
        self.assert_bound(
            "Una escalera de piedra llega hasta una puerta de madera.",
            "A stone staircase reaches a wooden door.",
            ["A wooden staircase reaches a stone door.", "A stone staircase reaches two wooden doors."])

    def test_modality_polarity_and_number_apply_to_the_entire_path(self):
        self.assert_bound(
            "Quizá las calles no suben desde el río hasta el puente.",
            "Perhaps the streets do not ascend from the river to the bridge.",
            ["The streets do not ascend from the river to the bridge.",
             "Perhaps the streets ascend from the river to the bridge.",
             "Perhaps the streets do not ascend from the bridge to the river."])
        for text in ("Las rampas baja desde la plaza hasta el jardín.", "La rampa baja hasta el puente."):
            with self.subTest(text=text):
                self.assertIsNone(events.english_pattern(text))

    def test_predicated_property_preserves_deixis_modality_and_degree(self):
        self.assert_bound("Quizá esas torres no son muy altas.", "Perhaps those towers are not very tall.",
                          ["Those towers are not very tall.", "Perhaps these towers are not very tall.",
                           "Perhaps those towers are tall.", "Perhaps those towers are not tall."])
        self.assert_bound("Mi puente es de piedra.", "My bridge is made of stone.",
                          ["The bridge is made of stone.", "My bridge is made of metal."])
        self.assert_bound("Estas puertas no están abiertas.", "These doors are not open.",
                          ["These doors are open.", "Those doors are not open."])

    def test_possession_keeps_the_owner_and_its_observed_object(self):
        self.assert_bound("Este edificio tiene dos balcones.", "This building has two balconies.",
                          ["Two balconies have this building.", "That building has two balconies.",
                           "This building does not have two balconies."])
        self.assert_bound("Mis casas no tienen una puerta roja.", "My houses do not have a red door.",
                          ["My houses have a red door.", "My houses do not have a black door."])

    def test_building_and_landmark_keep_their_roles_across_inversion(self):
        self.assert_bound("Tras la valla se alzan dos torres.", "Two towers stand behind the fence.",
                          ["Two towers stand in front of the fence.", "Two fences stand behind the towers.",
                           "Two towers are behind the fence."])
        self.assert_bound("Quizá el museo se levanta delante de la casa.", "Perhaps the museum rises in front of the house.",
                          ["The museum rises in front of the house.", "Perhaps the house rises in front of the museum."])
        expected = events.structure("Dos torres se alzan tras la valla.", "es")
        self.assertEqual(expected, events.structure("Behind the fence stand two towers.", "en"))
        self.assertIsNone(events.structure("Tras el jardín se levanta el observador.", "es"))

    def test_distance_is_distinct_from_immediate_adjacency(self):
        self.assert_bound("La torre está cerca del museo.", "The tower is near the museum.",
                          ["The tower is next to the museum.", "The museum is near the tower."])

    def test_motion_out_of_an_origin_keeps_composition_separate(self):
        for literal, english, false_english in [
            ("Del agua sale un chorro, con una torre detrás.", "A jet emerges from the water, with a tower behind.",
             "A jet of water emerges from the water, with a tower behind."),
            ("De un edificio con balcones emerge una columna, con un árbol delante.",
             "A column emerges from a building with balconies, with a tree in front.",
             "A column emerges from a building, with a tree in front."),
            ("Del estanque salen dos columnas de agua.", "Two columns of water emerge from the pond.",
             "Two columns emerge from the pond."),
        ]:
            with self.subTest(literal=literal):
                pattern = events.movement_pattern(literal)
                self.assertIsNotNone(pattern)
                self.assertIsNotNone(re.fullmatch(pattern, english))
                self.assertIsNone(re.fullmatch(pattern, false_english))
