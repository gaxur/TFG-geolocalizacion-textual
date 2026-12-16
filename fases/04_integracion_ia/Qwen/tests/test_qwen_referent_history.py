import unittest

from src.tfg_phase0 import qwen_observation_frames as frames
from src.tfg_phase0.qwen_referent_history import may_extend


def row(text):
    symbols = frames.structure(text, "es")
    return {"source": text, "structure": [[s.kind, *s.value] for s in symbols]}


class ReferentHistoryTests(unittest.TestCase):
    def test_definite_landmark_and_unique_observer_position(self):
        previous = [row("Veo una torre alta.")]
        self.assertTrue(may_extend(previous, row("Detrás de la torre se ve una puerta.")))
        self.assertTrue(may_extend(previous, row("A mi izquierda se ve la torre.")))
        for text in ("Detrás de una torre se ve una puerta.", "Detrás de la torre roja se ve una puerta.",
                     "A mi izquierda se ve una torre.", "A mi izquierda no se ve la torre."):
            with self.subTest(text=text):
                self.assertFalse(may_extend(previous, row(text)))

    def test_competing_or_unconfirmed_referents(self):
        target = row("Detrás de la torre se ve una puerta.")
        for history in (["Veo dos torres."], ["No veo una torre."], ["Quizá veo una torre."],
                        ["Veo una torre alta.", "Hay una torre baja."]):
            with self.subTest(history=history):
                self.assertFalse(may_extend([row(s) for s in history], target))

    def test_owned_detail_uses_the_same_nouns_as_the_introduction(self):
        from src.tfg_phase0 import qwen_nominal_groups as groups

        def arguments(text, lang):
            return groups.owned_arguments(text, lang, frames.PHYSICAL_PARTS, frames.PHYSICAL_OWNERS)
        self.assertEqual(arguments("la entrada de la casa", "es"), arguments("the house’s entrance", "en"))
        self.assertIsNone(arguments("la entrada de la acera", "es"))
        self.assertNotEqual(arguments("la puerta de la casa", "es"), arguments("the door of the tower", "en"))

    def test_question_about_an_explicitly_named_part(self):
        from src.tfg_phase0.qwen_referent_history import question_names_part

        prior = [row("Veo una torre.")]
        for question in ("¿Cómo es la entrada?", "¿Distingues su entrada?", "¿Ves la entrada de la torre?"):
            with self.subTest(question=question):
                self.assertTrue(question_names_part(question, "entrance", "tower", prior))
        for question in ("¿Cómo es la ventana?", "¿Ves la entrada del edificio?"):
            with self.subTest(question=question):
                self.assertFalse(question_names_part(question, "entrance", "tower", prior))
        self.assertFalse(question_names_part("¿Distingues su entrada?", "entrance", "tower", [row("Veo un edificio.")]))

    def test_qualified_figure_can_reuse_a_confirmed_landmark_in_either_word_order(self):
        from src.tfg_phase0 import qwen_event_clauses as events

        def verified(text):
            symbols = events.structure(text, "es")
            return {"source": text, "structure": [[s.kind, *s.value] for s in symbols]}

        previous = [row("A mi derecha se ve una farmacia.")]
        current = verified("Quizá hay una torre detrás de la farmacia.")
        self.assertTrue(may_extend(previous, current))
        self.assertFalse(may_extend([row("Quizá veo una farmacia.")], current))
        self.assertFalse(may_extend([row("Veo dos farmacias.")], current))
        self.assertFalse(may_extend(previous, verified("Quizá hay una torre detrás de una farmacia.")))
        self.assertFalse(may_extend(previous, verified("Quizá hay una farmacia detrás de la farmacia.")))

    def test_prior_perception_or_observer_position_still_identifies_the_landmark(self):
        target = row("Detrás de la torre se ve una puerta.")
        for reaffirmation in ("Distingo la torre.", "Estoy en la torre."):
            with self.subTest(reaffirmation=reaffirmation):
                self.assertTrue(may_extend([row("Veo una torre."), row(reaffirmation)], target))
        self.assertFalse(may_extend([row("Veo una torre."), row("No distingo la torre.")], target))

    def test_introductions_by_perception_or_location_can_anchor_a_later_observation(self):
        from src.tfg_phase0.qwen_referent_history import confirmed_introduction, question_names_part

        target = row("Detrás de la torre se ve una puerta.")
        for text in ("Distingo una torre.", "Estoy en una torre.", "Puedo ver una torre."):
            previous = [row(text)]
            with self.subTest(text=text):
                self.assertEqual(confirmed_introduction(previous[0]).value[0], "tower")
                self.assertTrue(may_extend(previous, target))
                self.assertTrue(question_names_part("¿Ves su puerta?", "door", "tower", previous))
        for text in ("No distingo una torre.", "Quizá distingo una torre.", "Distingo dos torres."):
            previous = [row(text)]
            with self.subTest(text=text):
                self.assertIsNone(confirmed_introduction(previous[0]))
                self.assertFalse(may_extend(previous, target))
                self.assertFalse(question_names_part("¿Ves su puerta?", "door", "tower", previous))

    def test_possessive_has_two_possible_owners_in_the_same_observation(self):
        from src.tfg_phase0.qwen_referent_history import question_names_part

        previous = [row("Detrás de un edificio se ve una torre.")]
        self.assertFalse(question_names_part("¿Distingues su entrada?", "entrance", "tower", previous))
        self.assertTrue(question_names_part("¿Distingues la entrada de la torre?", "entrance", "tower", previous))

    def test_nested_physical_features_keep_their_confirmed_owner(self):
        from src.tfg_phase0 import qwen_nominal_groups as groups
        from src.tfg_phase0.qwen_referent_history import confirmed_introduction

        source = "Veo una casa de fachada blanca con dos balcones."
        parts = groups.structure(source, "es")
        self.assertIsNotNone(parts)
        verified = {"source": source, "structure": [[item.kind, *item.value] for item in parts]}
        self.assertEqual(confirmed_introduction(verified).value[:3], ("house", False, "indef"))

    def test_preexisting_position_is_preserved(self):
        previous = [row("A mi derecha se ve una torre alta.")]
        self.assertFalse(may_extend(previous, row("A mi izquierda se ve la torre.")))
        self.assertTrue(may_extend(previous, row("Junto a la torre hay una ventana.")))
