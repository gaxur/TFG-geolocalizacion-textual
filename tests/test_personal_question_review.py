"""Cobertura del límite entre el perfil personal y el verificador histórico."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import tempfile
import unittest
from threading import Event, RLock
from unittest.mock import Mock, patch

from backend.atlas_api import dialogue_sessions as historical
from backend.atlas_api.dialogue_personal_question_review import PersonalQuestionReview, make_receipt, project_dialogue
from scripts.personal_8080_case import REVIEWER, bind_question_reviewer, binding
from scripts.personal_review_ledger import retry_cited_novelty
from scripts.personal_review_runtime import ReviewPort
from scripts.personal_review_worker import (
    contradicts_literal_side, explicit_attribute_findings, named_walkway_surface, neutral_visible_presence,
    parse_decision, refers_to_private_view, repeated_pavement_type, repeats_observed_presence,
)
from src.tfg_phase0 import dialogue_text_blocks as blocks, dq_recovery_policy

class PersonalQuestionReviewTests(unittest.TestCase):
    def setUp(self):
        self.literal = "¿De qué color es el puente?"
        self.projection = {"main_question":self.literal, "clarifications":[]}
        self.refs = [f"I{i}" for i in [1,2,4,5,6,7,8,9,10]]
        self.scope = {"admission_policy":dq_recovery_policy.CLAUSE_OBSERVATION_VERSION,"reviewer":REVIEWER,
            "projection":self.projection, "round_sha256":blocks.digest(self.projection),"ground_truth_used":False,
            "description_initial":"Veo un puente.", "previous_turns":[],
            "images":[{"image_ref":ref,"logical_path":"private","sha256":"a"*64} for ref in self.refs]}

    def test_blind_projection(self):
        state = {"description":"Veo un puente.","turns":[], "ground_truth":"secret","reserved_testimony":"secret"}
        payload = project_dialogue({**self.scope,"ranking":"secret"},state)
        self.assertEqual(payload,{"description":state["description"],"turns":[],"question":self.literal,
                                  "image_refs":self.refs})
        with self.assertRaises(ValueError):
            project_dialogue({**self.scope,"description_initial":"Otro relato"},state)

    def test_contrast_requires_two_observed_views(self):
        for basis in ("I3=rojo | I7=gris","I1=alto | I1=bajo","I1=gris | I4=gris","I1=azul | I7=no se ve"):
            self.assertEqual(parse_decision("A | "+basis,self.refs)[0],"B")
        self.assertEqual(parse_decision("A | I10=rojo | I7=gris",self.refs)[0],"A")
        with self.assertRaises(ValueError):
            parse_decision("respuesta indeterminada",self.refs)

    def test_novelty_retry_requires_a_literal_quote_for_a_veto(self):
        request = "contexto original"
        sources = ["Veo un puente de piedra."]
        repeat = {"repetido": True, "cita_anterior": "un puente de piedra"}
        classify = Mock(return_value=repeat)
        self.assertEqual(retry_cited_novelty(classify, "Verifica la novedad.", request, sources),
                         (repeat, "un puente de piedra", True))
        self.assertEqual(classify.call_args.args[1], request)
        self.assertEqual(classify.call_args.kwargs["timeout"], 35)
        classify.return_value = {"repetido": False, "cita_anterior": ""}
        self.assertEqual(retry_cited_novelty(classify, "Verifica la novedad.", request, sources),
                         (classify.return_value, "", False))
        classify.return_value = {"repetido": True, "cita_anterior": "un puente de madera"}
        with self.assertRaisesRegex(ValueError, "segundo veto de novedad no cita"):
            retry_cited_novelty(classify, "Verifica la novedad.", request, sources)

    def test_literal_presence_and_new_property(self):
        request = {"description":"Veo una farmacia. Hay edificios con balcones.", "turns":[],
                   "question":"¿Puedes ver una farmacia en la calle?"}
        self.assertTrue(repeats_observed_presence(request))
        for question in ("¿Puedes ver una farmacia en la escena?", "¿Hay alguna farmacia en este lugar?",
                         "¿Ves la farmacia a tu alrededor?"):
            self.assertTrue(repeats_observed_presence({**request,"question":question}))
        for question in ("¿Cómo es la entrada de la farmacia?", "¿Ves una farmacia a tu izquierda?",
                         "¿Ves una farmacia con escaleras?", "¿Cuántas farmacias hay?"):
            self.assertFalse(repeats_observed_presence({**request,"question":question}))
        for description in ("No veo una farmacia.", "Tal vez veo una farmacia.", "Veo una farmacia en el centro comercial."):
            self.assertFalse(repeats_observed_presence({**request,"description":description}))
        self.assertFalse(repeats_observed_presence({**request,"turns":[{"answer":"Rectifico. Veo una tienda."}]}))

    def test_neutral_presence_does_not_assume_the_observed_object(self):
        question = "¿Hay alguna señalización visible en la zona?"
        self.assertTrue(neutral_visible_presence(question))
        self.assertTrue(neutral_visible_presence("¿Ves algún banco?"))
        for unsafe in ("¿Hay algún cartel en el parque?", "¿Qué tipo de señal hay en la zona?",
                       "¿Hay alguna señal bajo el arco?", "¿Hay algún banco en la calle?", "¿Hay alguna historia visible?"):
            self.assertFalse(neutral_visible_presence(unsafe))
        self.assertTrue(repeats_observed_presence({"question": question, "description": "Veo una señalización.",
                                                  "turns": []}))

    def test_explicit_attribute_checks_the_requested_dimension(self):
        question = "¿De qué material es el muro que ves al fondo?"
        for text, expected in (
            ("Veo un muro azul.", None),
            ("Veo un muro de madera.", "R"),
            ("No sé si el muro es de ladrillo.", None),
            ("Veo árboles y una fuente.", "P"),
            ("El muro es de piedra. Hay otro muro.", None),
        ):
            with self.subTest(text=text):
                result = explicit_attribute_findings({"description": text, "turns": [], "question": question})
                self.assertEqual(result[0] if result else None, expected)

    def test_literal_position_rejects_an_opposite_premise(self):
        request = {"description":"A mi derecha hay una fachada gris de piedra con ventanas anchas arriba.",
                   "turns":[], "question":"¿Qué tipo de fachada gris de piedra con ventanas anchas arriba se puede ver a la izquierda?"}
        self.assertTrue(contradicts_literal_side(request))
        self.assertFalse(contradicts_literal_side({**request,"question":request["question"].replace("izquierda", "derecha")}))
        self.assertFalse(contradicts_literal_side({**request,"question":"¿Ves una fachada gris de piedra con ventanas anchas arriba a la izquierda?"}))
        self.assertFalse(contradicts_literal_side({**request,"turns":[{"answer":"Me giré para mirar hacia la calle."}]}))

    def test_explicit_attribute_leaves_anchored_parts_for_classifier(self):
        request = {"description":"A mi derecha hay una fachada gris de piedra con ventanas anchas arriba.",
                   "turns":[], "question":"¿Qué forma tiene la parte superior de las ventanas de la fachada gris a la derecha?"}
        self.assertIsNone(explicit_attribute_findings(request))
        missing = {**request,"description":"Veo un patio cerrado y vacío."}
        self.assertEqual(explicit_attribute_findings(missing)[0], "P")

    def test_confirmed_referent_supports_a_missing_attribute(self):
        question = "¿Qué tipo de material se utiliza en la fachada de la propiedad?"
        request = {"description": "Veo una fachada con balcones.", "turns": [], "question": question}
        self.assertEqual(explicit_attribute_findings(request, premise_rejected=True)[0], "B")
        for item, expected in (
            ({**request, "description": "No se ve una fachada."}, None),
            ({**request, "description": "Veo una fachada de ladrillo."}, "R"),
            ({**request, "description": "Veo una fachada. A la derecha hay una segunda fachada."}, None),
            ({**request, "question": "¿De qué material es la fachada que se ve entre los árboles?"}, None),
        ):
            with self.subTest(item=item):
                result = explicit_attribute_findings(item, premise_rejected=True)
                self.assertEqual(result[0] if result else None, expected)

    def test_floor_count_is_observable_for_a_confirmed_building(self):
        question = "¿Cuántas plantas tiene el edificio de esquina?"
        request = {"description": "Veo un edificio de esquina con balcones.", "turns": [], "question": question}
        self.assertEqual(explicit_attribute_findings(request, premise_rejected=True)[0], "B")
        for item, expected in (
            ({**request, "description": "Creo que veo un edificio de esquina."}, None),
            ({**request, "description": "Veo un edificio con balcones."}, None),
            ({**request, "question": "¿Cuántas plantas tiene el edificio?",
              "description": "Veo un edificio de cuatro plantas."}, "R"),
        ):
            with self.subTest(item=item):
                result = explicit_attribute_findings(item, premise_rejected=True)
                self.assertEqual(result[0] if result else None, expected)

    def test_pavement_type_respects_literal_attribution(self):
        question = "¿Qué tipo de pavimento se puede ver en la plaza?"
        request = {"description": "Veo una plaza. El suelo es de losas grandes.", "turns": [], "question": question}
        self.assertEqual(repeated_pavement_type(request), "El suelo es de losas grandes")
        for item, expected in (
            ({**request, "description": "Veo una plaza. El suelo parece de losas."}, None),
            ({**request, "description": "No se ve la plaza. El suelo es de losas."}, None),
            ({**request, "description": "Veo una plaza junto a una calle. El suelo es de losas."}, None),
            ({**request, "description": "Veo una plaza junto a una calle. El suelo de la plaza es de losas."},
             "El suelo de la plaza es de losas"),
            ({**request, "description": "Veo una plaza. El suelo es de losas. Rectifico, es de tierra."}, None),
            ({**request, "question": "¿De qué material son las losas de la plaza?"}, None),
        ):
            with self.subTest(item=item):
                self.assertEqual(repeated_pavement_type(item), expected)

    def test_surface_color_can_refer_to_an_identified_walkway(self):
        question = "¿Qué color es el pavimento del paseo?"
        request = {"description": "Veo una fuente de piedra. A la derecha se ve un paseo.",
                   "turns": [], "question": question}
        self.assertEqual(named_walkway_surface(request), "A la derecha se ve un paseo")
        for description in ("Veo una fuente de piedra.", "Creo que se ve un paseo.",
                            "Veo un paseo. No se distingue el suelo.", "Veo un paseo. Hay otro paseo al fondo."):
            with self.subTest(description=description):
                self.assertIsNone(named_walkway_surface({**request, "description": description}))
        added = "¿De qué color es el pavimento del paseo detrás de la fuente?"
        self.assertIsNone(named_walkway_surface({**request, "question": added}))

    def test_visual_source_including_truncated_noun(self):
        for question in ("¿Qué tan ancha es la calle que se ve en la fotografí?",
                         "¿De qué color es el muro en las imágenes de la izquierda?",
                         "¿Qué muestra esta imag?", "¿Qué figura aparece según la segunda foto?"):
            self.assertTrue(refers_to_private_view(question), question)
        for question in ("¿Se ve una tienda de fotografía?", "¿Ves una imagen en el cartel?",
                         "¿Qué se ve en la fachada?", "¿Qué ves en la fotocopiadora?",
                         "¿Qué letras aparecen en la imagen del cartel?"):
            self.assertFalse(refers_to_private_view(question), question)

    def test_asserted_subject_survives_later_mentions_of_other_properties(self):
        question = "¿Cuántas plantas tiene el edificio que hace esquina?"
        request = {"description":"Estoy junto a un edificio que hace esquina.",
                   "turns":[{"question":"¿Qué color tiene el edificio?", "answer":"La fachada del edificio es ocre."}],
                   "question":question}
        self.assertEqual(explicit_attribute_findings(request, premise_rejected=True)[0], "B")
        for extra in (" Hay otro edificio.", " Creo que el edificio queda enfrente.", " Tiene cuatro plantas."):
            item = {**request, "description":request["description"]+extra}
            self.assertIsNone(explicit_attribute_findings(item, premise_rejected=True))
        self.assertIsNone(explicit_attribute_findings({**request,"question":question.replace("esquina", "esquina detrás del árbol")}, premise_rejected=True))

    def test_attributes_of_a_part_stay_with_its_owner(self):
        for question, known, other, uncertain in (
            ("¿Qué color es el pavimento del paseo?", "El pavimento del paseo es gris claro.",
             "El pavimento del patio es gris.", "El pavimento del paseo parece gris."),
            ("¿De qué material es la puerta del patio?", "La puerta del patio es de madera.",
             "La puerta del portal es de madera.", "Creo que la puerta del patio es de madera."),
            ("¿Qué forma tiene la ventana de la torre?", "La ventana de la torre es ovalada.",
             "La ventana de la casa es ovalada.", "La ventana de la torre no es ovalada."),
        ):
            for text, expected in ((known, "R"), (other, None), (uncertain, None)):
                with self.subTest(question=question, text=text):
                    finding = explicit_attribute_findings({"description": text, "turns": [], "question": question})
                    self.assertEqual(finding[0] if finding else None, expected)

    def test_reworded_attribute_keeps_the_owner_and_dimension(self):
        request = {"description":"Veo un patio con una puerta.",
                   "turns":[{"question":"¿Qué color tiene la puerta del patio?", "answer":"No lo distingo."}],
                   "question":"¿De qué color es la puerta del patio?"}
        self.assertEqual(explicit_attribute_findings(request)[0], "R")
        for question in ("¿De qué color es la puerta del edificio?", "¿Qué forma tiene la puerta del patio?"):
            self.assertIsNone(explicit_attribute_findings({**request, "question":question}))

    def test_receipt_without_supervisor_evidence_stops(self):
        class Store(PersonalQuestionReview):
            cancellations = {}
            def transition(self, state, status, code):
                state.update(status=status, stop_code=code)
        with tempfile.TemporaryDirectory() as tmp:
            ready = Path(tmp) / "question-review.json"
            ready.write_text('{"reviewer":"local-qwen3-vl-2b-abc-v1"}')
            state = {"id":"test","source":"supervised","mode":"normal","status":"awaiting_question_review",
                     "pending":{"ready_file":str(ready)}}
            self.assertTrue(Store().resume_waiting(state))
            self.assertEqual((state["status"],state["stop_code"]),("stopped","INVALID_TERMINAL"))

    def test_match_missing_local_telemetry_to_verified_container_exit(self):
        port = ReviewPort.__new__(ReviewPort)
        port._live = lambda: None
        identity = {"cgroup_path":"/review-cgroup", "container_id":"review"}
        running = {"Status":"running", "Pid":2, "Running":True}
        exited = {"Status":"exited", "Pid":0, "Running":False, "ExitCode":0}

        def diagnostic(identity, state, sample, started):
            return {"container_status":state["Status"], "local_pressure":None}

        with tempfile.TemporaryDirectory() as root, patch("scripts.personal_review_runtime.host.CGROUPS", Path(root)), \
             patch("scripts.personal_review_runtime.DockerCT2LPort._diagnostic_sample", side_effect=diagnostic):
            for measured in (running, exited):
                state = running.copy()
                with patch.object(port, "_inspect", return_value={"State":measured}):
                    result = port._diagnostic_sample(identity, state, {}, 0)
                self.assertEqual(state, measured)
                self.assertEqual(result["container_status"], measured["Status"])

    def test_cancel_during_or_before_review(self):
        class Store(PersonalQuestionReview):
            lock = RLock()
            def load(self, sid):
                return self.state
            def transition(self, state, status, code=None):
                state.update(status=status, stop_code=code)
        store = Store()
        with patch("backend.atlas_api.dialogue_personal_question_review.public", side_effect=lambda state: state):
            for event, reviewing in ((None, False), (Event(), False), (Event(), True)):
                store.state = {"status":"awaiting_question_review", "pending":{"ready_file":"receipt.json"}}
                store.cancellations = {} if event is None else {"session":event}
                store.review_event = event if reviewing else None
                state = store.stop("session", early=False)
                self.assertNotIn("pending", state)
                self.assertEqual(state["status"], "cancelling" if reviewing else "cancelled")
                if reviewing:
                    self.assertTrue(event.is_set())

    def test_new_identity_only_in_sealed_personal_validator(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            def write(name,data):
                target = directory / name
                target.write_bytes(data)
                return binding(target)
            auth = {"historical_sources":{"backend.atlas_api.dialogue_sessions":binding(Path(historical.__file__))}}
            if (Path(historical.__file__).resolve().parents[2] / "config/dialogue-exterior-development.json").is_file():
                # El verificador v11 ya se selló con la identidad local.
                with self.assertRaisesRegex(ValueError, "controlador de origen"):
                    bind_question_reviewer(auth, write)
                self.assertEqual(list(directory.iterdir()), [])
                for code in ("A", "B", "P", "R", "G", "H", "F", "L"):
                    with self.subTest(code=code):
                        receipt = make_receipt(self.scope, {"code":code, "basis":"Prueba", "reviewer":REVIEWER}, {}, 1)
                        self.assertEqual(historical.flexible_review_verdict(self.scope, receipt)[0],
                                         code if code in ("A", "B") else "C")
                        for invalid in ({"reviewer":"Codex"}, {"round_sha256":"0"*64}, {"ground_truth_used":True}):
                            with self.assertRaises(ValueError):
                                historical.flexible_review_verdict(self.scope, {**receipt, **invalid})
                return
            bind_question_reviewer(auth,write)
            spec = spec_from_file_location("backend.atlas_api.personal_test_validator",directory/"dialogue_sessions_personal.py")
            local = module_from_spec(spec)
            spec.loader.exec_module(local)
            for code,level in (("A","A"),("B","B"),("P","C"),("R","C"),("G","C"),("H","C"),("F","C"),("L","C")):
                with self.subTest(code=code):
                    receipt = make_receipt(self.scope,{"code":code,"basis":"Prueba","reviewer":REVIEWER},{},1)
                    self.assertEqual(local.flexible_review_verdict(self.scope,receipt)[0],level)
                    with self.assertRaises(ValueError):
                        historical.flexible_review_verdict(self.scope,receipt)
                    with self.assertRaises(ValueError):
                        local.flexible_review_verdict(self.scope,{**receipt,"round_sha256":"0"*64})

if __name__ == "__main__":
    unittest.main()
