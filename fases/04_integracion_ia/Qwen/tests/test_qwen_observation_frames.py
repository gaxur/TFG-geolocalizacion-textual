"""Conservación de los papeles y de los complementos nominales antes de CT2L."""
import json
import unittest

from src.tfg_phase0 import qwen_observation_frames as frames


def record(row, i, en):
    fields = ("subject", "predicate", "polarity", "certainty", "location")
    return {"id": i, **{k: row[k] for k in fields}, "argument": en}


class NativeObservationFrames(unittest.TestCase):
    def test_literal_spans_and_reversible_projection(self):
        pairs = [
            ("A mi derecha se ve una cafetería.", "a café", "A café is visible to my right."),
            ("Frente a mí se ve un edificio.", "a building", "A building is visible in front of me."),
            ("Al fondo se ven dos fachadas rojas.", "two red facades", "Two red facades are visible in the background."),
            ("Quizá a mi izquierda no se ven ventanas.", "windows", "Windows may not be visible to my left."),
            ("No distingo la entrada del edificio.", "the entrance of the building", "I cannot distinguish the entrance of the building."),
            ("No distingo la fachada de la torre.", "the facade of the tower", "I cannot distinguish the facade of the tower."),
            ("No veo una torre.", "a tower", "I do not see a tower."),
            ("No puedo ver una torre.", "a tower", "I cannot see a tower."),
            ("Hay locales comerciales.", "commercial premises", "There are commercial premises."),
            ("Hay varias farmacias.", "several pharmacies", "There are several pharmacies."),
        ]
        for es, en, expected in pairs:
            with self.subTest(es=es):
                rows = frames.plan(es)
                raw = json.dumps([record(rows[0], 1, en)], ensure_ascii=False)
                self.assertEqual(frames.project(rows, raw), [expected])
                self.assertEqual(frames.structure(es, "es"), frames.structure(expected, "en"))
                a, b = rows[0]["span"]
                self.assertEqual(es[a:b], es)
        es = pairs[0][0] + "  " + pairs[2][0]
        rows = frames.plan(es)
        native = [record(row, i, en) for i, (row, en) in enumerate(zip(rows, ["a café", "two red facades"]), 1)]
        self.assertEqual(frames.project(rows, json.dumps(native, ensure_ascii=False)), [pairs[0][2], pairs[2][2]])
        self.assertEqual([es[a:b] for a,b in (r["span"] for r in rows)], [pairs[0][0], pairs[2][0]])

    def test_reject_reproduced_failures_and_changed_fields(self):
        es = "A mi izquierda se ven dos puertas rojas."
        rows = frames.plan(es)
        good = record(rows[0], 1, "two red doors")
        for key, value in [("id",2), ("polarity","negative"), ("location","right"), ("certainty","possible"),
                           ("subject","observer"), ("predicate","exist"), ("argument","three red doors"),
                           ("argument","two white doors"), ("argument","two red windows"),
                           ("argument","two red doors with a clear view"), ("argument","the red doors")]:
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                frames.project(rows, json.dumps([{**good, key:value}]))
        for output in ("To my right, there is a café.", "There's a building in front of me with a clear view of it."):
            with self.assertRaises(ValueError):
                frames.project(rows, json.dumps([{"turn":0,"units":[{"text":output,"replaces":[]}]}]))

    def test_unsupported_source_is_preserved_for_the_general_contract(self):
        for text in ("Veo una fuente.", "Veo una plaza pero no sé si hay una torre.",
                     "Frente a la puerta se ve una ventana.", "Junto a la plaza a mi derecha hay una ventana.", "Al fondo se ve dos edificios.",
                     "El cartel dice «se ve una torre».", "Quizá, por el reflejo, se ve un edificio."):
            with self.subTest(text=text):
                self.assertIsNone(frames.plan(text))

    def test_complements_stay_with_their_owner_and_landmark(self):
        es = "Al otro lado de la calle hay un edificio con balcones."
        rows = frames.plan(es)
        native = record(rows[0], 1, "a building with balconies")
        native["reference"] = "the street"
        expected = "On the other side of the street, there is a building with balconies."
        self.assertEqual(frames.project(rows, json.dumps([native])), [expected])
        self.assertEqual(frames.structure(es, "es"), frames.structure(expected, "en"))
        for change in ({"reference":"the square"}, {"argument":"balconies with a building"},
                       {"argument":"a building"}, {"argument":"a large building with balconies"}):
            with self.subTest(change=change), self.assertRaises(frames.ArgumentMismatch):
                frames.project(rows, json.dumps([{**native, **change}]))
        es = "Estoy en una plaza con una fuente ornamental."
        rows = frames.plan(es)
        output, = frames.project(rows, json.dumps([record(rows[0], 1, "a square with an ornamental fountain")]))
        self.assertEqual(frames.structure(es, "es"), frames.structure(output, "en"))

    def test_contradictions_and_unresolved_position_preserve_state(self):
        for prior, latest, reason in [
            ([], "Se ve la torre. No se ve la torre.", "CONTRADICTION"),
            (["A mi derecha se ve la torre."], "No se ve la torre.", "CONTRADICTION"),
            (["A mi izquierda se ve la torre."], "A mi derecha se ve la torre.", "AMBIGUOUS_REFERENCE"),
        ]:
            with self.subTest(latest=latest):
                self.assertEqual(frames.conflict(latest, prior)["reason"], reason)
        self.assertIsNone(frames.conflict("A mi derecha se ve una torre.", ["A mi izquierda se ve una torre."]))
        self.assertIsNone(frames.conflict("No se ve la torre.", ["Quizá se ve la torre."]))


    def test_floor_count_qualifies_the_owner_and_keeps_other_features(self):
        es = "edificios de varias plantas con balcones"
        before = frames.argument(es, "es")
        self.assertIsNotNone(before)
        self.assertEqual(before, frames.argument("buildings with several floors and balconies", "en"))
        self.assertEqual(before, frames.argument("multi-story buildings with balconies", "en"))
        for bad in ("buildings with two floors and balconies", "buildings with several balconies",
                    "balconies with several floors and buildings", "buildings with several floors and doors"):
            self.assertNotEqual(before, frames.argument(bad, "en"))
