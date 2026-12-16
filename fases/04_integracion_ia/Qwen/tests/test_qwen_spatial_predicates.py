import unittest

from src.tfg_phase0.qwen_spatial_predicates import structure


class SpatialPredicates(unittest.TestCase):
    def test_from_arguments_and_orientation_are_independent(self):
        es = "Del agua sale una columna alta de agua, con árboles detrás."
        en = "A tall column of water comes out of the water, with trees behind."
        desired = structure(es, "es")
        self.assertIsNotNone(desired)
        self.assertEqual(structure(en, "en"), desired)
        for changed in (
            en.replace("tall ", ""), en.replace("column of water", "column"),
            en.replace("the water", "the pond"), en.replace("trees", "a tree"),
            en.replace("behind", "in front"), en.split(",")[0] + ".",
            en.replace("comes", "come"), en.replace("with trees", "possibly with trees"),
        ):
            with self.subTest(changed=changed):
                self.assertNotEqual(structure(changed, "en"), desired)

    def test_inversion_and_second_subject(self):
        es = "Dos torres emergen del agua, con una puerta delante."
        expected = structure(es, "es")
        self.assertIsNotNone(expected)
        self.assertEqual(expected, structure("Del agua emergen dos torres, con una puerta delante.", "es"))
        self.assertEqual(expected, structure("Two towers emerge from the water, with a door in front.", "en"))
        self.assertNotEqual(expected, structure("Water emerges from two towers, with a door in front.", "en"))

    def test_qualified_width_and_surroundings_remain_bound(self):
        for es, en, alterations in [
            ("Me encuentro en una calle urbana relativamente amplia, con edificios de varias plantas a ambos lados.",
             "I am on a relatively wide urban street with multi-story buildings on both sides.",
             (("relatively ", ""), ("urban ", ""), ("wide", "narrow"), ("both sides", "the left"), ("multi-story ", ""))),
            ("Me encuentro en una calle estrecha y recta, rodeada de edificios altos de varias plantas.",
             "I am on a narrow and straight street, surrounded by tall buildings with multiple floors.",
             (("straight", "wide"), ("tall ", ""), (" with multiple floors", ""), ("surrounded by", "with"))),
        ]:
            left = structure(es, "es")
            self.assertIsNotNone(left)
            self.assertEqual(left, structure(en, "en"))
            for old, new in alterations:
                with self.subTest(old=old):
                    self.assertNotEqual(left, structure(en.replace(old, new), "en"))
