"""Regresiones HTTP del perfil personal. No crean expedientes ni ejecutan modelos."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

import httpx
from starlette.applications import Starlette
from starlette.responses import Response
from starlette.routing import Route

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import serve_personal_8080 as broker
from serve_personal_review_gateway import gateway


class PersonalGatewayTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.parent, self.child = str(uuid4()), str(uuid4())
        self.lineage = {"id": self.child, "parent_id": self.parent, "manual": True, "official": False}
        self.start = {"id": self.parent, "mode": "normal", "description": "Veo una fuente",
                      "modules": broker.MODULES}
        (self.root / "start-request.json").write_text(json.dumps(self.start))
        self.branch = self.root / "branch"
        for directory in (self.root, self.branch):
            (directory / "expanded/sessions").mkdir(parents=True)
            (directory / "endpoints.json").write_text('{"uds": "/unused"}')
            self.checkpoint(directory, "awaiting_answer", None)
        app = gateway(self.root, self.branch, self.child, Path("/unused"), published_origin=broker.ORIGIN,
                      clarify_answer=broker.text_clarification)
        self.client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://127.0.0.1",
                                        headers={"origin": broker.ORIGIN, "x-forwarded-proto": "http",
                                                 "sec-fetch-site": "same-origin"})
        self.addAsyncCleanup(self.client.aclose)
        self.upstream = []
        self.view = {"id": self.child, "personal_branch": self.lineage}
        transport = httpx.MockTransport(self.controller)
        mock = patch.object(httpx, "AsyncHTTPTransport", return_value=transport)
        mock.start()
        self.addCleanup(mock.stop)

    def checkpoint(self, directory, status, answer):
        state = {"status": status, "turns": [{"round": 1, "answer": answer}]}
        if directory == self.branch:
            state["personal_branch"] = self.lineage
        (directory / "expanded/sessions" / f"{self.parent}.json").write_text(json.dumps(state))

    def controller(self, request):
        self.upstream.append((request.method, request.url.path))
        return httpx.Response(200, json=self.view)

    def test_ordinary_qwen_bounds_json_whitespace_but_preserves_strings(self):
        import re
        from personal_8080_case import ROOT, ordinary_qwen_format
        source = (ROOT / "src/tfg_phase0/qwen_fidelity_constrained.py").read_bytes()
        # Evaluar solo las definiciones de la gramática sin inicializar modelos.
        def grammar(raw):
            span = raw[raw.index(b"_SPACE = "):raw.index(b"def operation_input")]
            namespace = {}
            exec(span, namespace)
            return namespace["GRAMMAR"]
        original, compact = grammar(source), grammar(ordinary_qwen_format(source))
        value = [{"turn": 0, "units": [{"text": 'A  path named "A".', "replaces": []},
                                      {"text": "Balconies above.", "replaces": []}]}]
        for line in (json.dumps(value), json.dumps(value, separators=(",", ":"))):
            self.assertIsNotNone(re.fullmatch(compact, line))
            self.assertEqual(json.loads(line), value)
        runaway = line.replace("[]", "[\n\t]" + "\n" * 256, 1)
        self.assertIsNotNone(re.fullmatch(original, runaway))
        self.assertIsNone(re.fullmatch(compact, runaway))
        self.assertIsNone(re.fullmatch(compact, line[:-1]))
        self.assertIsNone(re.fullmatch(compact, line.replace("[]", "[1]")))
        with self.assertRaises(ValueError):
            ordinary_qwen_format(b"pass")

    def test_interrupted_translation_requires_bound_evidence(self):
        from src.tfg_phase0.dialogue_text_blocks import digest
        expected = {"component": "qwen", "cartographic_fidelity": {"format": {"grammar_sha256": "a" * 64}}}
        key = digest(expected)
        postflight = {"stop_reason": None}
        native = {"status": "FAILED", "operation_sha256": key, "operation_id": self.child,
                  "evidence": {"postflight_sha256": digest(postflight)}}
        terminal = {"released": True, "telemetry": {"supervisor_terminal": native}}
        state = {"status": "stopped", "stop_code": "FAILED", "workers": [
            {"operation": {"operation_id": self.child, "stage": "text"}, "terminal": terminal}]}
        base = self.root / "native-dispatch/var/session/id/qwen-e0"
        folder = base / "native-state" / key
        folder.mkdir(parents=True)
        (folder / "decision.json").write_text(json.dumps({"terminal": native, "postflight": postflight}))
        packet = base / "packets" / key
        (packet / "execution").mkdir(parents=True)
        (packet / "pending.json").write_text(json.dumps({"expected": expected}))
        receipt = packet / "execution/qwen-completion.json"
        self.assertIsNone(broker.stopped_note(self.root, state))
        evidence = {"operation_sha256": key, "grammar_sha256": "a" * 64, "stop_reason": "token_limit",
                    "token_limit_reached": True, "parser_can_end": False}
        receipt.write_text(json.dumps(evidence))
        self.assertIn("traducción", broker.stopped_note(self.root, state))
        for field in ("grammar_sha256", "stop_reason", "operation_sha256", "token_limit_reached", "parser_can_end"):
            receipt.write_text(json.dumps({**evidence, field: None}))
            self.assertIsNone(broker.stopped_note(self.root, state))

    def test_ordinary_exterior_reuses_only_verified_identical_photos(self):
        from hashlib import sha256
        from threading import Event
        import personal_8080_case as pc

        approved = sha256(b"exterior").hexdigest()
        index = {"schema": "exterior-jpeg-v1", "approved": {approved: ["b" * 64]}}
        catalog = self.root / "actas-exterior-1412.json"
        catalog.write_text(json.dumps(index))
        key = pc.binding(catalog)["sha256"]
        self.assertEqual(pc.verified_exteriors(catalog.read_bytes(), key), index["approved"])
        with self.assertRaises(ValueError):
            pc.verified_exteriors(b"{}", key)
        index["approved"][approved] = []
        invalid = json.dumps(index).encode()
        with self.assertRaises(ValueError):
            pc.verified_exteriors(invalid, sha256(invalid).hexdigest())
        src = pc.ROOT / "backend/atlas_api/dialogue_panel.py"
        scope = {"historical_sources": {"backend.atlas_api.dialogue_panel": pc.binding(src)}}
        with patch.object(pc, "WEB", self.root), patch.object(pc, "EXTERIOR_SHA256", key):
            pc.bind_ordinary_panel(scope, lambda name, data: pc.seal(self.root / name, data))
        context = {"__package__": "backend.atlas_api"}
        exec((self.root / src.name).read_text(), context)
        review = context["review_outdoor_panel"]
        media = self.root / "panel"
        media.mkdir()
        images = []
        for i, contents in enumerate((b"exterior", b"unreviewed"), start=1):
            path = media / f"I{i}.jpg"
            path.write_bytes(contents)
            images.append({"logical_path": path.name, "sha256": sha256(contents).hexdigest()})
        panel = {"media_directory": str(media), "ranking_sha256": "ranking", "images": images,
                 "profile": "B_adaptive", "minimum_images": 0, "image_count": 2,
                 "candidates": [{"rank": i, "image_ref": f"I{i}"} for i in (1, 2)]}
        result = review(panel, self.root / "review", Event(), pc.seal)
        self.assertEqual(result["images"], images[:1])
        self.assertIsNone(result["candidates"][1]["image_ref"])
        self.assertFalse((Path(result["media_directory"]) / "I2.jpg").exists())
        with self.assertRaises(context["InsufficientPanel"]):
            review({**panel, "minimum_images": 2}, self.root / "strict", Event(), pc.seal)
        (media / "I1.jpg").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "JPEG"):
            review(panel, self.root / "changed", Event(), pc.seal)
        self.assertFalse(list((self.root / "changed").glob("*.decision.json")))

    def test_inactive_cache_advice_never_purges_active_or_indirect_files(self):
        import os
        from types import SimpleNamespace
        import personal_8080_stability as stability
        lease = self.root / "lease"
        lease.mkdir()
        (lease / "lease.lock").touch()
        folder = self.root / "models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8"
        folder.mkdir(parents=True)
        chunk = folder / "model-00001-of-00004.safetensors"
        chunk.write_bytes(b"synthetic")
        (folder / "model-00002-of-00004.safetensors").symlink_to(chunk)
        inactive = SimpleNamespace(returncode=1, stderr=b"")
        with patch.object(Path, "home", return_value=self.root), \
                patch.object(Path, "read_text", return_value="MemFree: 1024 kB"), \
                patch("src.tfg_phase0.pgx_compute_occupancy.ComputeOccupancy") as gpu, \
                patch("subprocess.run", return_value=inactive) as occupied, \
                patch("os.posix_fadvise") as advise:
            (lease / "owner.json").touch()
            self.assertIsNone(stability.advise_inactive_pages(lease))
            (lease / "owner.json").unlink()
            gpu.return_value.__enter__.return_value.count.return_value = 1
            self.assertIsNone(stability.advise_inactive_pages(lease))
            gpu.return_value.__enter__.return_value.count.return_value = 0
            occupied.return_value = SimpleNamespace(returncode=0, stderr=b"")
            self.assertEqual(stability.advise_inactive_pages(lease)["advised"], [])
            occupied.return_value = inactive
            self.assertEqual(stability.advise_inactive_pages(lease, before_visual=True)["advised"], [])
            advise.assert_not_called()
            self.assertEqual(stability.advise_inactive_pages(lease)["advised"], [chunk.name])
            advise.assert_called_once()
            self.assertEqual(advise.call_args.args[1:], (0, 0, os.POSIX_FADV_DONTNEED))
        self.assertEqual(chunk.read_bytes(), b"synthetic")

    def test_interactive_targets_require_attested_subject_even_if_no_audited_view(self):
        from personal_8080_case import ordinary_question_source
        from scripts.personal_review_ledger import standalone_ledger
        from src.tfg_phase0.dq_semantic_targets import target_context_source
        context = target_context_source(standalone_ledger() + """
def prompt(native, request, hints):
        return open_observer_prompt(native, request, hints, semantic_context=True)
""")
        namespace = {"__name__": __name__}
        exec(ordinary_question_source("dq_iterative_context.py", context.encode()), namespace)
        Ledger = namespace["ObservationLedger"]
        text = "Estoy en una plaza con soportales y balcones."
        data = {"iterative_context": {"original": text, "turns": []}, "question_recovery": {}, "images": []}
        first = namespace["selected_target"](data)
        self.assertEqual((first.subject, first.attribute, first.panel), ("los soportales", "color", ()))
        self.assertIn("balcón:plural", Ledger("Veo tiendas a ambos lados y balcones.").entities)
        self.assertIsNone(namespace["selected_target"]({**data, "iterative_context": {
            "original": "No hay balcones.", "turns": []}}))
        q = "¿De qué color son los soportales?"
        self.assertIsNone(namespace["target_issue"](Ledger(text), first, q))
        self.assertIsNone(namespace["target_issue"](Ledger(text), first, "¿Qué color tienen los soportales en la plaza?"))
        cases = [
            ("Veo una plaza y soportales.", "¿Qué color tienen los soportales en la plaza?", "color", False),
            ("Veo una plaza. Hay otra plaza con soportales.", "¿Qué color tienen los soportales en la plaza?", "color", False),
            ("Veo una calle peatonal.", "¿Cómo es la forma de la calle que ves?", "forma", True),
            ("Estoy en una calle.", "¿Cómo es la forma de la calle que ves?", "forma", False),
            ("Hay un paso de peatones.", "¿Cuál es la anchura aparente del paso de peatones?", "anchura", True),
            ("Hay un paso.", "¿Cuál es la anchura aparente del paso de peatones?", "anchura", False),
            ("Veo una verja.", "¿Qué material se puede observar en la reja?", "material", True),
            ("Veo una verja.", "¿Qué material se puede observar en la reja del jardín?", "material", False),
            ("Veo balcones en los pisos superiores.", "¿Qué color tienen los balcones en los pisos superiores?", "color", True),
            ("Veo balcones.", "¿Qué color tienen los balcones en los pisos superiores?", "color", False),
        ]
        for description, literal, prop, accepted in cases:
            with self.subTest(description=description, question=literal):
                ledger = Ledger(description)
                target = next((t for t in namespace["eligible_targets"](ledger, []) if t.attribute == prop), None)
                self.assertEqual(namespace["target_issue"](ledger, target, literal) is None, accepted)
        self.assertTrue(namespace["target_issue"](Ledger(text), first, "¿Qué tipo de edificios hay?"))
        payload = {"messages": [{}, {"content": []}]}
        prompt = namespace["target_prompt"](payload, data)
        self.assertIn("los soportales", prompt)
        self.assertNotIn("¿", prompt)
        self.assertEqual(payload["messages"][1]["content"], [{"text": prompt, "type": "text"}])
        data["iterative_context"]["turns"] = [{"question": q, "answer": "No puedo confirmarlo."}]
        self.assertNotEqual(first, namespace["selected_target"](data))
        self.assertEqual(namespace["target_issue"](Ledger(text, data["iterative_context"]["turns"]), first, q),
                         "stale_target")

    def test_only_clean_pre_dispatch_cancellation_is_a_veto(self):
        from personal_8080_case import bind_ordinary_dispatch
        from backend.atlas_api.dialogue_passive_window import StabilityVeto
        from threading import Event
        from types import SimpleNamespace
        event = Event()
        wire = """def dispatch(expected, passive=True, expired=False):
        if (not passive or expected["operation_id"]!=operation["operation_id"] or event.is_set()
                or expired):
            raise ValueError("Pregunta fuera del protocolo")
        return "launch"
"""
        op = {"operation_id": self.parent}
        context = dict(event=event, operation=op, packet=self.root, key="op",
                       lease=SimpleNamespace(root=self.root), StabilityVeto=StabilityVeto)
        exec(bind_ordinary_dispatch(wire), context)
        dispatch = context["dispatch"]
        self.assertEqual(dispatch(op), "launch")
        event.set()
        with self.assertRaises(StabilityVeto):
            dispatch(op)
        with self.assertRaisesRegex(ValueError, "fuera del protocolo"):
            dispatch({"operation_id": self.child})
        with self.assertRaisesRegex(ValueError, "fuera del protocolo"):
            dispatch(op, expired=True)
        for marker in ("dispatch-intent.json", "op.claim.json", "op.execution.json", "op.release.json"):
            (self.root / marker).touch()
            with self.assertRaisesRegex(ValueError, "ya tiene un despacho"):
                dispatch(op)
            (self.root / marker).unlink()

    def test_idle_proves_failed_question_preparation_without_a_worker(self):
        op = str(uuid4())
        worker = {"status": "interrupted", "reason": "Historial de rechazos fuera del presupuesto",
                  "operation": {"operation_id": op, "session_id": self.parent, "round": 2, "stage": "question"}}
        lease = self.root / "stagelease"
        lease.mkdir()
        slot = self.root / "question-work" / self.parent / "dq-q3-slot1"
        (slot / "packets").mkdir(parents=True)
        (slot / "preparation.json").write_text(json.dumps({"status": "FAILED"}))
        with patch.object(broker, "no_dq56_unit", return_value=True):
            self.assertTrue(broker.interrupted_question_closed(self.root, worker, lease))
            claim = lease / "occupied.claim.json"
            claim.write_text(json.dumps({"operation_id": op}))
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))
            claim.unlink()
            (slot / "packets" / "unexpected").mkdir()
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))
            (slot / "packets" / "unexpected").rmdir()
        with patch.object(broker, "no_dq56_unit", return_value=False):
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))

    def test_wall_budget_interrupt_precedes_first_slot_and_requires_no_dispatch(self):
        operation = str(uuid4())
        worker = {"status": "interrupted", "reason": "Presupuesto de pared agotado",
                  "operation": {"operation_id": operation, "session_id": self.parent,
                                "round": 2, "stage": "question"}}
        workspace = self.root / "question-work" / self.parent
        prepared = workspace / "sessions" / (self.parent + ".json")
        prepared.parent.mkdir(parents=True)
        prepared.write_text(json.dumps({"id": self.parent, "round": 2, "status": "question",
                                        "events": [{"status": "question", "round": 2,
                                                    "at": "2026-12-11T22:48:19+00:00"}]}))
        scope, lease = self.root / "scope.json", self.root / "stagelease"
        lease.mkdir()
        with patch.object(broker, "no_dq56_unit", return_value=True):
            scope.write_text('{"deadline":"2026-12-11T23:00:00+00:00"}')
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))
            scope.write_text('{"deadline":"2026-12-11T22:55:00+00:00"}')
            self.assertTrue(broker.interrupted_question_closed(self.root, worker, lease))
            claim = lease / "test.claim.json"
            claim.write_text(json.dumps({"operation_id": operation}))
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))
            claim.unlink()
            (workspace / "dq-q3-slot1").mkdir()
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))

    def test_context_retains_all_rejections_from_a_completed_fallback_round(self):
        from prepare_personal_dialogue_template import adapt_context
        from src.tfg_phase0 import dq_iterative_context

        location = Path(dq_iterative_context.__file__)
        code = adapt_context(location.read_text(), contingency=True, fallback_between_rounds=True)
        namespace = {"__name__": "src.tfg_phase0.test_context", "__package__": "src.tfg_phase0"}
        exec(compile(code, str(location), "exec"), namespace)
        turns = [{"question": "¿Qué forma tiene la fuente?", "answer": "Es circular.", "clarifications": []},
                 {"question": "¿De qué material es la fuente?", "answer": "Parece de piedra.", "clarifications": []}]
        rejections = ["¿Qué hay en el centro del espacio abierto?", "¿Hay árboles más lejos?",
                      "¿Cómo se distribuyen los árboles alrededor de la fuente?",
                      "¿Qué hay en el centro de la fuente?", "¿De qué color es la fuente?"]
        clauses = namespace["clause_observation"]
        clauses("Veo una fuente.", turns, {"previous_rejections": rejections})
        with self.assertRaisesRegex(ValueError, "Historial de rechazos fuera del presupuesto"):
            clauses("Veo una fuente.", turns, {"previous_rejections": rejections + ["¿Ves un banco?", "¿Ves una farola?"]})

    def test_idle_accepts_only_qwen_preparation_without_a_dispatch(self):
        oid = str(uuid4())
        worker = {"status": "interrupted", "operation": {
            "stage": "text", "round": 0, "operation_id": oid, "session_id": self.parent,
        }}
        lease = self.root / "stagelease"
        lease.mkdir()
        directory = self.root / "native-dispatch" / "PERSONAL-V07" / self.parent[:8] / oid / "qwen-e0"
        directory.mkdir(parents=True)
        receipt = directory / "preparation.json"
        receipt.write_text(json.dumps({"status": "FAILED"}))
        with patch.object(broker, "no_dq56_unit", return_value=True):
            self.assertTrue(broker.interrupted_text_preparation_closed(self.root, worker, lease))
            for path in (directory / "dispatch-intent.json", lease / "owner.json"):
                with self.subTest(path=path):
                    path.touch()
                    self.assertFalse(broker.interrupted_text_preparation_closed(self.root, worker, lease))
                    path.unlink()
        with patch.object(broker, "no_dq56_unit", return_value=False):
            self.assertFalse(broker.interrupted_text_preparation_closed(self.root, worker, lease))

    def test_interrupted_prepared_text_must_have_cancellation_and_no_attempt(self):
        from personal_8080_case import binding
        from src.tfg_phase0.dialogue_text_blocks import digest

        oid = str(uuid4())
        op = dict(session_id=self.parent, stage="text", operation_id=oid, round=0)
        worker = dict(operation=op, reason="Operación fuera de la variante declarada", status="interrupted")
        lease = self.root / "stagelease"
        lease.mkdir()
        state = self.root / "expanded/sessions" / f"{self.parent}.json"
        state.parent.mkdir(parents=True, exist_ok=True)
        session = dict(id=self.parent, status="stopped", stop_code="WORKER_INTERRUPTED", workers=[worker],
                       events=[dict(status=name) for name in ("text", "cancelling", "stopped")])
        state.write_text(json.dumps(session))
        directory = self.root / "native-dispatch" / "PERSONAL-V01" / self.parent[:8] / oid / "qwen-e0"
        expected = dict(operation_id=oid, session_id="dq-iterative-" + self.parent, stage="E0",
                        component="qwen", ground_truth_used=False)
        key = digest(expected)
        packet = directory / "packets" / key
        packet.mkdir(parents=True)
        pending = packet / "pending.json"
        plan = dict(operation_sha256=key)
        pending.write_text(json.dumps(dict(expected=expected, plan=plan)))
        (packet / "mount.json").write_text(json.dumps(plan))
        (packet / "authorization.operator.json").touch()
        (directory / "preparation.json").write_text(json.dumps(dict(status="SUCCEEDED")))
        (directory / "scope.json").write_text(json.dumps(dict(operation=op, maximum_launches=1,
            plan=binding(pending), mount=binding(packet / "mount.json"))))
        (directory / "offline-plan.json").touch()
        (directory / "mounts.json").touch()

        alias = self.root / "alias"
        alias.symlink_to(self.root.parent, target_is_directory=True)

        def closed():
            return broker.interrupted_text_preparation_closed(alias / self.root.name, worker, lease)

        with patch.object(broker, "no_dq56_unit", return_value=False):
            self.assertFalse(closed())
        with patch.object(broker, "no_dq56_unit", return_value=True):
            self.assertTrue(closed())
            for path in (directory / "dispatch.json", packet / "dispatch-intent.json", packet / "inbox",
                         packet / "execution", lease / "owner.json", lease / f"{key}.claim.json",
                         lease / f"{key}.release.json", lease / f"{key}.execution.json"):
                with self.subTest(path=path):
                    path.touch()
                    self.assertFalse(closed())
                    path.unlink()
            state.write_text(json.dumps(dict(session, events=[])))
            self.assertFalse(closed())
            state.write_text(json.dumps(session))
            pending.write_text(pending.read_text() + " ")
            self.assertFalse(closed())

    def test_idle_proves_ct2l_preclaim_veto_without_a_native_launch(self):
        from src.tfg_phase0.dialogue_text_blocks import digest

        oid = str(uuid4())
        operation = {"operation_id": oid, "session_id": self.parent, "round": 0, "stage": "retrieval"}
        worker = {"status": "interrupted", "reason": "preflight no superado", "operation": operation}
        expected = {"operation_id": oid, "session_id": self.parent, "stage": "E0",
                    "component": "crosstext2loc", "ground_truth_used": False}
        key = digest(expected)
        plan = {"operation_sha256": key}
        lease = self.root / "stagelease"
        lease.mkdir()
        directory = self.root / "native-dispatch" / "PERSONAL-V05" / self.parent[:8] / oid / "ct2l-e0"
        packet = directory / "packets" / key
        packet.mkdir(parents=True)
        state = directory / "state" / key
        state.mkdir(parents=True)
        (state / "supervisor.lock").touch()
        (packet / "pending.json").write_text(json.dumps({"expected": expected, "plan": plan}))
        (packet / "dispatch-intent.json").write_text(json.dumps({"operation": operation, "plan_sha256": digest(plan)}))
        (directory / "dispatch.json").write_text(json.dumps({"status": "FAILED"}))
        with patch.object(broker, "no_dq56_unit", return_value=True):
            self.assertTrue(broker.interrupted_retrieval_closed(self.root, worker, lease))
            for path in (state / "intent.json", lease / f"{key}.claim.json", packet / "execution"):
                path.touch()
                self.assertFalse(broker.interrupted_retrieval_closed(self.root, worker, lease))
                path.unlink()
        with patch.object(broker, "no_dq56_unit", return_value=False):
            self.assertFalse(broker.interrupted_retrieval_closed(self.root, worker, lease))

    def test_idle_checks_native_stagelease_identity_before_cutover(self):
        lease = self.root / ".runtime/stagelease"
        lease.mkdir(parents=True)
        (lease / "lease.lock").touch()
        (self.root / "permiso-personal.json").write_text(json.dumps({"start": self.start, "branch": self.child}))
        claim = lease / "incorrect.claim.json"
        with patch("personal_8080_case.ROOT", self.root), patch.object(broker, "packets", return_value=[self.root]):
            for sid in (self.parent, self.child):
                claim.write_text(json.dumps({"session_id": "dq-iterative-" + sid, "operation_sha256": "a" * 64}))
                with self.assertRaisesRegex(SystemExit, "Identidad de reserva divergente"):
                    broker.verify_idle()

    def test_retirement_requires_the_released_empty_invocation(self):
        unit = f"atlas-dq56-{self.parent}.service"
        group = self.root / unit
        group.mkdir()
        claim = {"operation_id": self.parent, "operation_sha256": "a" * 64}
        execution = {"execution_id": "b" * 32, "cgroup_path": "/user.slice/" + unit}
        fields = {"Description": "Atlas DQ56 " + "a" * 64, "Transient": "yes", "RemainAfterExit": "yes",
                  "ActiveState": "active", "SubState": "exited", "MainPID": "0", "ControlPID": "0",
                  "ControlGroup": execution["cgroup_path"], "InvocationID": execution["execution_id"]}
        for delta, populated, allowed in (({}, 0, True), ({"InvocationID": "c" * 32}, 0, False),
                                          ({"SubState": "running"}, 0, False), ({}, 1, False)):
            with self.subTest(delta=delta, populated=populated), patch.object(broker.subprocess, "run") as run:
                (group / "cgroup.events").write_text(f"populated {populated}\nfrozen 0\n")
                run.return_value.stdout = "\n".join(f"{k}={v}" for k, v in {**fields, **delta}.items())
                broker.retire_exited_unit(group, claim, execution)
                self.assertEqual(run.call_count, 2 if allowed else 1)
                if allowed:
                    self.assertEqual(run.call_args.args[0], ["systemctl", "--user", "stop", unit])

    def test_interrupted_question_preparation_must_precede_native_dispatch(self):
        from src.tfg_phase0.dialogue_text_blocks import digest

        oid = str(uuid4())
        expected = {"operation_id": oid, "component": "dq_pilot", "stage": "E0",
                    "input": {"pgx_session_id": self.parent}}
        key = digest(expected)
        packet = self.root / "question-work" / self.parent / "dq-q1-slot1" / "packets" / key
        packet.mkdir(parents=True)
        (packet / "pending.json").write_text(json.dumps({"expected": expected, "plan": {"operation_sha256": key}}))
        lease = self.root / "lease"
        lease.mkdir()
        worker = {"status": "interrupted", "operation": {"operation_id": oid, "session_id": self.parent,
                                                         "stage": "question", "round": 0}}
        with patch.object(broker.subprocess, "run") as systemctl:
            systemctl.return_value.stdout = "LoadState=not-found\nActiveState=inactive\n"
            self.assertTrue(broker.interrupted_question_closed(self.root, worker, lease))
            for path in (packet / "dispatch-intent.json", packet / "execution", lease / f"{key}.claim.json"):
                with self.subTest(path=path):
                    path.touch()
                    self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))
                    path.unlink()
            systemctl.return_value.stdout = "LoadState=loaded\nActiveState=active\n"
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))
        decision = packet.parents[1] / "native-state" / key
        decision.mkdir(parents=True)
        terminal = {"status": "STOPPED_MEMORY"}
        (decision / "decision.json").write_text(json.dumps({
            "terminal": terminal, "postflight": {"resource_release_verified": False}}))
        observed = {"resource_release_verified": True}
        (decision / "recovery-release.json").write_text(json.dumps(observed))
        claim = {"operation_id": oid, "operation_sha256": key, "lease_id": "lease"}
        (lease / f"{key}.claim.json").write_text(json.dumps(claim))
        (lease / f"{key}.execution.json").write_text(json.dumps({"lease_id": "lease", "execution_id": "worker"}))
        proof = {"lease": claim, "execution_id": "worker", "cgroup_state": "removed",
                 "terminal_sha256": digest(terminal), "postflight_sha256": digest(observed)}
        release = lease / f"{key}.release.json"
        release.write_text(json.dumps(proof))
        self.assertTrue(broker.interrupted_question_closed(self.root, worker, lease))
        release.write_text(json.dumps({**proof, "postflight_sha256": "0"*64}))
        self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))

    def test_interrupted_question_rejects_a_changed_sealed_source_or_prior_dispatch(self):
        from personal_8080_case import binding

        oid = str(uuid4())
        operation = {"operation_id": oid, "session_id": self.parent, "stage": "question", "round": 1}
        source = self.root / "dialogue_native.py"
        source.write_text("# fuente vinculada\n")
        (self.root / "scope.json").write_text(json.dumps({"language_admission_sources": [binding(source)]}))
        work = self.root / "question-work" / self.parent
        (work / "sessions").mkdir(parents=True)
        (work / "sessions" / f"{self.parent}.json").write_text(json.dumps({
            "id": self.parent, "status": "question", "round": 1,
            "events": [{"status": "question", "round": 1, "at": "2026-12-12T10:00:00+01:00"}],
            "workers": [{"operation": operation}],
        }))
        lease = self.root / "lease"
        lease.mkdir()
        worker = {"status": "interrupted", "operation": operation,
                  "reason": "Activo sellado divergente: dialogue_native.py"}
        with patch.object(broker, "no_dq56_unit", return_value=True):
            self.assertTrue(broker.interrupted_question_closed(self.root, worker, lease))
            source.write_text("# otros bytes\n")
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))
            source.write_text("# fuente vinculada\n")
            (work / "dq-q2-slot1").mkdir()
            self.assertFalse(broker.interrupted_question_closed(self.root, worker, lease))

    async def test_initial_clarification_before_registration_on_legacy_profile(self):
        app = Starlette(routes=[Route(broker.START, broker.dispatch, methods=["POST"])])
        with patch.object(broker, "BASE", self.root), patch.object(broker, "WEB", self.root), \
                patch.object(broker, "ACTIVE_TEMPLATE", broker.TEMPLATE):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                         base_url="http://127.0.0.1", headers=self.client.headers) as client:
                result = await client.post(broker.START, json=self.start)
            self.assertEqual(result.status_code, 422)
            self.assertIn("«fuente»", result.json()["error"]["message"])
            self.assertFalse(broker.packet_for(self.parent).exists())

    async def test_answer_clarification_preserves_round_and_replay(self):
        for sid, directory in ((self.parent, self.root), (self.child, self.branch)):
            path = f"{broker.SESSIONS}{sid}/answers"
            body = {"round": 1, "answer": "Veo una fuente"}
            self.upstream.clear()
            rejected = await self.client.post(path, json=body)
            self.assertEqual(rejected.status_code, 422)
            self.assertEqual(rejected.json()["error"]["code"], "TEXT_CLARIFICATION_NEEDED")
            self.assertEqual(self.upstream, [])
            ok = await self.client.post(path, json={**body, "answer": "Veo una fuente ornamental"})
            self.assertEqual(ok.status_code, 200)
            self.checkpoint(directory, "stopped", body["answer"])
            replay = await self.client.post(path, json=body)
            self.assertEqual(replay.status_code, 200)
            self.assertEqual(self.upstream, [("POST", path)] * 2)

    def test_cancelled_window_is_terminal_only_with_released_workers(self):
        state = {"status": "cancelled", "stop_code": "USER_CANCELLED",
                 "pending": {"stage": "retrieval", "ready_file": None},
                 "events": [{"status": "awaiting_execution_window"},
                            {"status": "cancelled", "code": "USER_CANCELLED"}],
                 "workers": [{"terminal": {"released": True}}]}
        self.assertFalse(broker.unresolved(state))
        self.assertTrue(broker.unresolved({**state, "status": "awaiting_execution_window"}))
        self.assertTrue(broker.unresolved({**state, "pending": {"ready_file": "request"}}))
        state["workers"][0]["terminal"]["released"] = False
        self.assertTrue(broker.unresolved(state))

    async def test_only_stability_conflict_waits_and_progress_expires(self):
        from unittest.mock import AsyncMock

        waiting = broker.fail(409, "STABILITY_WAIT", "34 de 60 s estables.")
        other = broker.fail(409, "SESSION_CONFLICT", "Fuera del alcance.")
        request = AsyncMock()
        request.is_disconnected.return_value = False

        async def sample(delay):
            self.assertEqual(delay, 2)
            self.assertEqual(broker.start_progress, {self.parent: "34 de 60 s estables."})

        with patch.object(broker, "session_route", side_effect=[waiting, other]) as route, \
                patch.object(broker.asyncio, "sleep", side_effect=sample) as slept:
            self.assertIs(await broker.wait_for_stability(self.root, request, self.parent), other)
            self.assertEqual(route.await_count, 2)
            self.assertEqual(route.await_args_list[0], route.await_args_list[1])
            slept.assert_awaited_once()
        self.assertEqual(broker.start_progress, {})

        stalled = broker.fail(409, "STABILITY_WAIT", "34 de 60 s estables. Faltan unos 26 s si se mantiene la estabilidad.")
        with patch.object(broker, "STABILITY_TIMEOUT", 0), patch.object(broker, "session_route", return_value=stalled):
            response = await broker.wait_for_stability(self.root, request, self.parent)
            failure = json.loads(response.body)["error"]
            self.assertEqual(failure["code"], "STABILITY_TIMEOUT")
            self.assertIn("34 de 60", failure["message"])
            self.assertNotIn("Faltan", failure["message"])
        self.assertEqual(broker.start_progress, {})

        request.is_disconnected.return_value = True
        with patch.object(broker, "session_route", return_value=waiting) as route, \
                patch.object(broker.asyncio, "sleep", side_effect=sample):
            response = await broker.wait_for_stability(self.root, request, self.parent)
            self.assertEqual(response.status_code, 499)
            route.assert_awaited_once()
        self.assertEqual(broker.start_progress, {})

    def test_stability_message_uses_samples_not_wall_clock(self):
        from collections import Counter
        from types import SimpleNamespace
        import personal_8080_stability as stability

        owner = self.root / "owner.json"
        rows = [{"monotonic_ns": age * 10**9, "available_bytes": 100} for age in range(0, 35, 2)]
        window = SimpleNamespace(samples=rows, breaks=Counter())
        monitor = SimpleNamespace(lease=SimpleNamespace(owner=owner), window=window,
                                  host=SimpleNamespace(POLICY=SimpleNamespace(maximum_available_spread_bytes=10)))
        with patch.object(stability, "monotonic_ns", return_value=35 * 10**9):
            self.assertIn("34 de 60", stability.wait_message(monitor))
            self.assertIn("26 s", stability.wait_message(monitor))
            window.breaks["psi_some"] += 1
            rows[:] = rows[-1:]
            self.assertIn("reinició", stability.wait_message(monitor))
            self.assertIn("0 de 60", stability.wait_message(monitor))
            owner.touch()
            self.assertNotIn("Faltan", stability.wait_message(monitor))
            owner.unlink()
        with patch.object(stability, "monotonic_ns", return_value=38 * 10**9):
            self.assertNotIn("Faltan", stability.wait_message(monitor))

    def test_memory_veto_rechecks_postflight_without_relaunch_or_rewriting_failure(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        import personal_8080_stability as stability
        from backend.atlas_api.dialogue_workers import StageStopped
        from src.tfg_phase0.dialogue_text_blocks import digest

        lease = SimpleNamespace(root=self.root, owner=self.root / "owner.json")
        adapter = SimpleNamespace(workers=SimpleNamespace(lease=lease, protected_dispatch=False))
        expected = {"operation_id": self.child, "component": "qwen3_vl_final", "session_id": self.parent}
        key = digest(expected)
        plan = {"operation_sha256": key}
        claim = {**expected, "operation_sha256": key, "lease_id": "id"}
        post = {"resource_release_verified": False, "stop_reason": "host_resource_guard"}
        terminal = {"operation_id": self.child, "status": "STOPPED_MEMORY", "result": None,
                    "postflight_sha256": digest(post)}
        proof = {"lease_operation_sha256": key, "process": {"terminated": True, "execution_id": "exec",
                 "pid": 0, "running": False, "restarting": False},
                 "resource_release_verified": True, "worker_close_verified": True,
                 "policy_compliant": False, "stop_reason": "release_reconciliation", "cuda_pids": [],
                 "dq_post_exit": {"cgroup_path": "/group", "cgroup_state": "removed"}}
        state = self.root / "state" / key
        state.mkdir(parents=True)
        (self.root / "inbox/terminals").mkdir(parents=True)
        def write(path, doc):
            path.write_text(json.dumps(doc))
        write(state / "decision.json", {"postflight": post, "terminal": terminal})
        write(state / "intent.json", {"plan": plan, "lease": claim})
        write(self.root / "inbox/terminals" / (self.child + ".json"), terminal)
        write(self.root / (key + ".claim.json"), claim)
        lease.owner.hardlink_to(self.root / (key + ".claim.json"))
        write(self.root / (key + ".execution.json"), {"lease_id": "id", "execution_id": "exec", "cgroup_path": "/group"})
        release = {"lease": claim, "execution_id": "exec", "cgroup_state": "removed",
                   "postflight_sha256": digest(proof), "terminal_sha256": digest(terminal)}
        run = Mock(side_effect=StageStopped("RELEASE_UNVERIFIED"))
        supervisor = Mock()
        supervisor.return_value.reconcile.return_value = terminal
        def invoke():
            stability.supervised_refinement(run, adapter, {}, expected, plan, Mock(), supervisor, self.root,
                                            Mock(), build=Mock())
        with patch.object(stability, "sleep"), patch.object(stability.logging, "exception"):
            with self.assertRaises(StageStopped) as stopped:
                invoke()
            self.assertEqual(stopped.exception.code, "RELEASE_UNVERIFIED")
            run.assert_called_once()
            self.assertEqual(supervisor.return_value.reconcile.call_count, 6)
            supervisor.return_value.run.assert_not_called()
            self.assertTrue(lease.owner.exists())
            write(state / "intent.json", {"plan": plan, "lease": {**claim, "lease_id": "foreign"}})
            with self.assertRaises(StageStopped):
                invoke()
            self.assertEqual(supervisor.return_value.reconcile.call_count, 6)
            write(state / "intent.json", {"plan": plan, "lease": claim})

            def reconcile(*args, **kwargs):
                write(state / "recovery-release.json", proof)
                write(self.root / (key + ".release.json"), release)
                lease.owner.unlink()
                return terminal
            supervisor.return_value.reconcile.side_effect = reconcile
            with self.assertRaises(StageStopped) as stopped:
                invoke()
            self.assertEqual(stopped.exception.code, "STOPPED_MEMORY")
            self.assertEqual(stability.read(state / "decision.json")["terminal"], terminal)
            self.assertTrue(stability.verified_recovery(self.root, self.root, expected, terminal))
            write(self.root / (key + ".release.json"), {**release, "terminal_sha256": "0"*64})
            self.assertFalse(stability.verified_recovery(self.root, self.root, expected, terminal))

    def test_closed_cache_detects_changed_checkpoints_and_pending_work(self):
        import os
        from datetime import datetime, timedelta, timezone

        packet = self.root / "sample"
        packet.mkdir()
        (packet / "permiso-personal.json").write_text(json.dumps({
            "start": self.start, "deadline": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()}))
        file = packet / broker.CONTROLLERS[0] / "expanded/sessions" / f"{self.parent}.json"
        file.parent.mkdir(parents=True)
        file.write_text('{"status":"completed"}')
        self.assertFalse(broker.active(packet))
        old = file.stat()
        changed = file.with_suffix(".tmp")
        changed.write_text('{"status":"retrieval"}')
        os.utime(changed, ns=(old.st_atime_ns, old.st_mtime_ns))
        changed.replace(file)
        self.assertTrue(broker.active(packet))
        file.write_text('{"status":"stopped","pending":{"stage":"question"}}')
        self.assertTrue(broker.active(packet))

    def test_unstarted_ordinary_requires_both_controllers_without_activity(self):
        permit = {"ordinary_profile": "test"}
        self.assertFalse(broker.unstarted_ordinary(self.root, permit))
        for name in broker.CONTROLLERS:
            for area in ("expanded/sessions", "history/sessions", "expanded/operations",
                         "history/operations", "native-dispatch", "question-work"):
                (self.root / name / area).mkdir(parents=True)
        self.assertFalse(broker.unstarted_ordinary(self.root, {}))
        self.assertTrue(broker.unstarted_ordinary(self.root, permit))
        for name in broker.CONTROLLERS:
            for group in ("expanded", "history"):
                lock = self.root / name / group / "sessions/.service.lock"
                lock.touch(mode=0o600)
        self.assertTrue(broker.unstarted_ordinary(self.root, permit))
        case = self.root / broker.CONTROLLERS[1]
        for extra in ("expanded/sessions/id.json", "history/sessions/tmp", "expanded/operations/intent",
                      "history/operations/.service.lock", "question-work/.service.lock"):
            with self.subTest(extra=extra):
                (case / extra).touch(mode=0o600)
                self.assertFalse(broker.unstarted_ordinary(self.root, permit))
                (case / extra).unlink()
        lock.chmod(0o644)
        self.assertFalse(broker.unstarted_ordinary(self.root, permit))
        lock.chmod(0o600)
        lock.write_text("pending")
        self.assertFalse(broker.unstarted_ordinary(self.root, permit))
        lock.unlink()
        other = self.root / "other"
        other.touch(mode=0o600)
        lock.symlink_to(other)
        self.assertFalse(broker.unstarted_ordinary(self.root, permit))
        lock.unlink()
        lock.hardlink_to(other)
        self.assertFalse(broker.unstarted_ordinary(self.root, permit))
        lock.unlink()
        self.assertTrue(broker.unstarted_ordinary(self.root, permit))
        (self.root / broker.CONTROLLERS[1] / "native-dispatch/intent").touch()
        self.assertFalse(broker.unstarted_ordinary(self.root, permit))

    def test_reviewable_and_unresolved_sessions_do_not_retire(self):
        from datetime import datetime, timedelta, timezone
        from types import SimpleNamespace
        packet = self.root / ("consulta-personal-8080-" + self.parent)
        packet.mkdir()
        index = self.root / self.parent
        index.symlink_to(packet)
        (packet / "permiso-personal.json").write_text(json.dumps({
            "start": self.start, "campaign_authorized": False, "ground_truth_used": False,
            "last_new_stage": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()}))
        file = packet / broker.CONTROLLERS[0] / "expanded/sessions" / f"{self.parent}.json"
        file.parent.mkdir(parents=True)
        active = SimpleNamespace(stdout=f"atlas-tfg-v08-personal-{self.parent[:8]}.service active running")
        with patch.object(broker, "BASE", self.root), patch.object(broker, "packets", return_value=[index]), \
                patch.object(broker.subprocess, "run", return_value=active) as ctl, patch.object(broker, "verify_idle") as verify:
            broker.retire_closed_controllers()
            for status, code in (("awaiting_answer", None), ("stopped", "TEXT_UNVERIFIED"), ("question", None)):
                file.write_text(json.dumps({"id":self.parent,"status":status,"stop_code":code}))
                broker.retire_closed_controllers()
            verify.assert_not_called()
            self.assertTrue(all(call.args[0][2] == "list-units" for call in ctl.call_args_list))
            file.write_text(json.dumps({"id":self.parent,"status":"completed"}))
            verify.side_effect = SystemExit("Falta el recibo")
            with self.assertRaisesRegex(SystemExit, "Falta el recibo"):
                broker.retire_closed_controllers()
            verify.assert_called_once_with(retire_exited=True, selected=[packet])
            self.assertTrue(all(call.args[0][2] == "list-units" for call in ctl.call_args_list))

    def test_text_reconciles_only_the_bound_failure(self):
        from unittest.mock import Mock
        import personal_8080_stability as stability
        from src.tfg_phase0.dialogue_text_blocks import digest
        expected = {"mode":"real","ground_truth_used":False,"component":"qwen","operation_id":self.child}
        key = digest(expected)
        plan = {"operation_sha256":key}
        post = {"resource_release_verified":False}
        terminal = {"operation_id":self.child,"status":"FAILED","result":None,
                    "evidence":{"postflight_sha256":digest(post)}}
        supervisor = Mock(state=self.root/"state", inbox=self.root/"inbox")
        supervisor.lease.root = self.root
        supervisor.lease.owner = self.root/"owner.json"
        state = supervisor.state/key
        state.mkdir(parents=True)
        (supervisor.inbox/"terminals").mkdir(parents=True)
        claim = {"operation_sha256":key}
        (self.root/(key+".claim.json")).write_text(json.dumps(claim))
        supervisor.lease.owner.hardlink_to(self.root/(key+".claim.json"))
        (state/"intent.json").write_text(json.dumps({"lease":claim,"plan":plan}))
        (state/"decision.json").write_text(json.dumps({"terminal":terminal,"postflight":post}))
        (supervisor.inbox/"terminals"/(self.child+".json")).write_text(json.dumps(terminal))
        def reconcile(*args, **kwargs):
            proof = {"resource_release_verified":True,"worker_close_verified":True,"cuda_pids":[],
                     "lease_operation_sha256":key,"process":{"execution_id":"same"}}
            (state/"recovery-release.json").write_text(json.dumps(proof))
            (self.root/(key+".release.json")).write_text(json.dumps({
                "lease":claim,"postflight_sha256":digest(proof),"terminal_sha256":digest(terminal),
                "cgroup_state":"removed","execution_id":"same"}))
            supervisor.lease.owner.unlink()
            return terminal
        supervisor.reconcile.side_effect = reconcile
        with patch.object(stability, "sleep"):
            with self.assertRaises(ValueError):
                stability.reconcile_text(supervisor, expected, plan, {**terminal,"status":"SUCCEEDED"}, "out")
            supervisor.reconcile.assert_not_called()
            self.assertEqual(stability.reconcile_text(supervisor, expected, plan, terminal, "out"), terminal)
            supervisor.reconcile.assert_called_once()
            supervisor.run.assert_not_called()

    async def test_gpu_wait_expires_before_creating_a_permit_or_advising_cache(self):
        app = Starlette(routes=[Route(broker.START, broker.dispatch, methods=["POST"])])
        headers = {**self.client.headers, "x-atlas-public-origin": broker.ORIGIN}
        with patch.object(broker, "BASE", self.root), patch.object(broker, "WEB", self.root), \
                patch.object(broker, "gpu_probe", return_value=(None, "GPU ocupada.")), \
                patch.object(broker, "STABILITY_TIMEOUT", 63), patch.object(broker, "prepare") as prepare, \
                patch.object(broker, "prepare_headroom") as advise, patch.object(broker, "packets", return_value=[]):
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                         base_url="http://127.0.0.1", headers=headers) as client:
                response = await client.post(broker.START, json={**self.start, "id": str(uuid4())})
                self.assertEqual(response.status_code, 409)
                self.assertEqual(response.json()["error"]["code"], "STABILITY_TIMEOUT")
                self.assertIn("GPU ocupada", response.json()["error"]["message"])
                self.assertEqual(broker.start_progress, {})
                prepare.assert_not_called()
                advise.assert_not_called()

    async def test_personal_variants_accept_only_three_booleans(self):
        app = Starlette(routes=[Route(broker.START, broker.dispatch, methods=["POST"])])
        headers = {**self.client.headers, "x-atlas-public-origin": broker.ORIGIN}
        (self.root / "sessions").mkdir()
        with patch.object(broker, "BASE", self.root), patch.object(broker, "WEB", self.root), \
                patch.object(broker, "gpu_probe", return_value=({}, None)), \
                patch.object(broker, "prepare_headroom", return_value=None), patch.object(broker, "retire_closed_controllers"), \
                patch.object(broker, "prepare"), patch.object(broker, "controller_ready", return_value=True), \
                patch.object(broker, "packets", return_value=[]), \
                patch.object(broker, "session_route", return_value=Response(status_code=202)) as submit:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                         base_url="http://127.0.0.1", headers=headers) as client:
                for mask in range(8):
                    modules = {key: bool(mask & bit) for key, bit in (("dialogue", 4), ("vlm", 2), ("osm", 1))}
                    response = await client.post(broker.START, json={**self.start, "id": str(uuid4()), "modules": modules})
                    self.assertEqual(response.status_code, 202)
                for modules in ({}, {**broker.MODULES, "vlm": 0}, {**broker.MODULES, "other": False}, []):
                    response = await client.post(broker.START, json={**self.start, "modules": modules})
                    self.assertEqual(response.json()["error"]["code"], "INVALID_START")
                self.assertEqual(submit.await_count, 8)

    async def test_sealed_offers_in_all_rounds_and_on_post(self):
        unit = {"text": "A circular water fountain."}
        path = f"{broker.SESSIONS}{self.child}"
        for index in range(4):
            wrapped = [{"turn": index, "units": [{**unit, "replaces": []}]}]
            for raw in ([wrapped] if index == 0 else [wrapped, [unit], [{**unit, "replaces": []}]]):
                offer = {"round": index, "raw_output": json.dumps(raw), "units": [unit["text"]],
                         "source": "Una fuente de agua circular.", "offer_sha256": "a"*64,
                         "source_sha256": "b"*64, "output_sha256": "c"*64}
                self.view["personal_review"] = {**offer, "original": "campo privado"}
                for result in (await self.client.get(path), await self.client.post(path + "/answers",
                               json={"round": 1, "answer": "No lo distingo."})):
                    self.assertEqual(result.json()["personal_review"], offer)
        for raw in ([], [{"unknown": "dato"}], [{"text": "<etiqueta>"}]):
            self.view["personal_review"]["raw_output"] = json.dumps(raw)
            self.assertNotIn("personal_review", (await self.client.get(path)).json())

    async def test_other_origin_cannot_submit(self):
        result = await self.client.post(f"{broker.SESSIONS}{self.child}/answers", json={"round": 1, "answer": "X"},
                                        headers={"origin": "http://otro.invalid"})
        self.assertEqual(result.status_code, 403)
        self.assertEqual(self.upstream, [])


if __name__ == "__main__":
    unittest.main()

