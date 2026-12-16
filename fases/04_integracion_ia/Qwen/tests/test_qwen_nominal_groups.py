import unittest

from src.tfg_phase0.qwen_nominal_groups import structure


class CompoundGroupTests(unittest.TestCase):
    def assert_translation(self, es, en, alterations):
        proof = structure(es, "es")
        self.assertIsNotNone(proof)
        self.assertEqual(structure(en, "en"), proof)
        for old, new in alterations:
            with self.subTest(old=old, new=new):
                self.assertIn(old, en)
                self.assertNotEqual(proof, structure(en.replace(old, new), "en"))

    def test_collection_and_qualified_members(self):
        self.assert_translation(
            "A mi izquierda hay una hilera de edificios de fachadas claras con numerosos balcones y locales comerciales en las plantas bajas.",
            "To my left, there is a row of buildings with light facades, numerous balconies, and commercial premises on the ground floors.",
            [("left", "right"), ("a row of ", ""), ("light ", ""), ("numerous balconies", "balconies"),
             ("ground floors", "ground floor"), ("commercial premises on the ground floors", "commercial premises"),
             ("numerous balconies, and commercial premises on the ground floors", "numerous balconies on the ground floors, and commercial premises"),
             ("light facades, numerous balconies", "numerous facades, light balconies"), ("there is", "I see")])

    def test_relative_modifier_on_the_last_member(self):
        self.assert_translation(
            "Veo una casa de fachada roja con ventanas protegidas por rejas negras.",
            "I see a house with a red facade and windows protected by black grilles.",
            [("red", "grey"), ("black ", ""), ("windows protected by black grilles", "black windows protected by grilles"),
             ("a red facade and windows protected by black grilles", "a red facade protected by black grilles and windows")])

    def test_inclusion_and_inscription_bind_to_member(self):
        self.assert_translation(
            "A mi derecha se encuentran otros edificios con establecimientos comerciales, entre ellos una peluquería identificada por un cartel que pone «ArCe».",
            "To my right, there are other buildings with commercial establishments, including a hair salon identified by a sign that reads «ArCe».",
            [("ArCe", "Arce"), ("other ", ""), ("including", "behind"), ("sign", "window"),
             ("identified by a sign that reads «ArCe»", ""), ("hair salon", "shop")])

    def test_full_consumption_and_scope_of_uncertainty(self):
        positive = structure("Hay una hilera de edificios.", "es")
        self.assertIsNotNone(positive)
        for es, en in (("Quizá hay una hilera de edificios.", "There may be a row of buildings."),
                       ("No hay una hilera de edificios.", "There is not a row of buildings.")):
            marked = structure(es, "es")
            self.assertIsNotNone(marked)
            self.assertNotEqual(marked, positive)
            self.assertEqual(marked, structure(en, "en"))
        for text in ("Veo un edificio con balcones si no me equivoco.", "Hay una casa pero quizá no hay ventanas."):
            with self.subTest(text=text):
                self.assertIsNone(structure(text, "es"))

    def test_visibility_pattern_preserves_its_predicate_in_a_mixed_description(self):
        import re
        from src.tfg_phase0 import qwen_nominal_groups as groups, qwen_observation_frames as frames

        source = "A mi izquierda se ve una torre."
        target = "A tower is visible to my left."
        grammar = groups.frame_sentence_pattern(source)
        self.assertIsNotNone(grammar)
        self.assertRegex(target, "^" + grammar + "$")
        self.assertEqual(frames.structure(source, "es"), frames.structure(target, "en"))
        notes = groups.generation_notes(source + " Algo brilla al otro lado de la curva.")
        self.assertEqual([item["fragmento"] for item in notes], [1, 2])
        self.assertEqual(notes[0]["marco"]["predicate"], "visible")
        for changed in (target.replace("tower", "bridge"), target.replace("left", "right"),
                        "There is a tower to my left."):
            with self.subTest(changed=changed):
                self.assertIsNone(re.fullmatch(grammar, changed))
                self.assertNotEqual(frames.structure(source, "es"), frames.structure(changed, "en"))

    def test_commas_within_a_nominal_group_keep_their_owners(self):
        from src.tfg_phase0.qwen_nominal_groups import framed_group

        source = "una casa con dos balcones, tres ventanas y una puerta"
        target = "a house with two balconies, three windows and a door"
        expected = framed_group(source, "es")
        self.assertIsNotNone(expected)
        self.assertEqual(expected, framed_group(target, "en"))
        self.assertNotEqual(expected, framed_group(target.replace("two balconies, three windows", "three balconies, two windows"), "en"))
        facade = framed_group("una casa de fachada gris", "es")
        self.assertIsNotNone(facade)
        self.assertEqual(facade, framed_group("a house with a gray facade", "en"))
        self.assertNotEqual(facade, framed_group("a gray house with a facade", "en"))

    def test_role_contract_survives_packet_serialization(self):
        import json
        from src.tfg_phase0.qwen_nominal_groups import generation_notes

        notes = generation_notes("Veo un edificio de fachada gris con numerosas ventanas.")
        self.assertTrue(notes[0]["estructura"])
        self.assertEqual(notes, json.loads(json.dumps(notes)))
