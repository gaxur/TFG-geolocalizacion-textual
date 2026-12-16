"""Revisión desatendida para expedientes personales con permiso sellado en 8080."""
from datetime import datetime, timezone
from pathlib import Path
import json
import logging
import runpy
from threading import Event
from time import monotonic

from backend.atlas_api.dialogue_sessions import flexible_review_verdict, public
from research.dq_pilot53_supervisor import native_bytes, publish
from scripts.personal_review_runtime import fingerprint, infer
from scripts.personal_review_worker import IDENTITY
from research.dq_pilot_stage_lease_v1 import StageLease
from src.tfg_phase0 import dialogue_text_blocks as blocks, dq_iterative_context

def project_dialogue(scope, session):
    context = dq_iterative_context.from_session(session["description"], session["turns"])
    question = scope["projection"]
    images = scope["images"]
    if (scope.get("reviewer") != IDENTITY or scope["ground_truth_used"] is not False
            or scope["round_sha256"] != blocks.digest(question) or question["clarifications"]
            or scope["description_initial"] != context["original"] or scope["previous_turns"] != context["turns"]
            or not 0 <= len(images) <= 10 or len({i["image_ref"] for i in images}) != len(images)):
        raise ValueError("La revisión no coincide con la pregunta, el historial o el panel")
    return {"description":context["original"], "turns":context["turns"], "question":question["main_question"],
            "image_refs":[i["image_ref"] for i in images]}

def make_receipt(scope, result, proof, seconds):
    code, basis = result["code"], result["basis"]
    if result["reviewer"] != IDENTITY or code not in {"A","B","R","P","G","H","F","L"}:
        raise ValueError("Dictamen local inválido")
    literal = scope["projection"]["main_question"]
    checks = {"nonredundant":code != "R", "grounded_options_or_neutral":code != "P",
              "same_visual_referent":code != "G", "human_answerable":code != "H", "discriminative":code == "A"}
    return {"reviewer": IDENTITY, "ground_truth_used":False, "review_request_sha256":blocks.digest(scope),
            "round_sha256":scope["round_sha256"], "checks":checks, "runtime":proof, "wall_seconds":seconds,
            "interrogatives":[{"question":literal, "nonredundant":checks["nonredundant"],
                "natural_spanish":code != "L", "physical_environment":code != "F", "related_to_main":True,
                "requested_detail":literal, "basis":basis}]}

class PersonalQuestionReview:
    review_event = None

    def stop(self, session_id, early):
        with self.lock:
            session = self.load(session_id)
            if early or session["status"] != "awaiting_question_review":
                return super().stop(session_id, early)
            session.pop("pending", None)
            event = self.cancellations.get(session_id)
            if event is None or event is not self.review_event:
                self.transition(session, "cancelled", "USER_CANCELLED")
            else:
                event.set()
                self.transition(session, "cancelling")
            return public(session)

    def resume_waiting(self, session):
        sid = session["id"]
        if session["status"] != "awaiting_question_review":
            return super().resume_waiting(session)
        if sid in self.cancellations or session["source"] != "supervised" or session["mode"] != "normal":
            return False
        ready = Path(session["pending"]["ready_file"])
        if ready.exists():
            try:
                # El nombre del emisor por sí solo no acredita una decisión automática.
                receipt = json.loads(ready.read_bytes())
                scope = json.loads(ready.with_name("question-review.request.json").read_bytes())
                key = receipt["runtime"]["operation_sha256"]
                import re
                if not re.fullmatch(r"[a-f0-9]{64}",key) or scope["operation_id"] != session["workers"][-1]["operation"]["operation_id"]:
                    raise ValueError("Identidad de operación inválida")
                state_root = ready.parent/"revision-local/state"/key
                intent = json.loads((state_root/"intent.json").read_bytes())
                decision = json.loads((state_root/"decision.json").read_bytes())["terminal"]
                release = StageLease.for_host().root/(key+".release.json")
                native = json.loads(release.read_bytes())
                if (intent["plan"]["session_id"] != sid or intent["plan"]["review_request_sha256"] != blocks.digest(scope)
                        or intent["plan"]["operation_sha256"] != key or decision["operation_sha256"] != key
                        or native["terminal_sha256"] != blocks.digest(decision) or native["cgroup_state"] != "removed"
                        or native["lease"] != intent["lease"] or decision["status"] != "SUCCEEDED"
                        or receipt != make_receipt(scope, decision["result"], {"operation_sha256":key,
                            "release_sha256":fingerprint(release)},receipt["wall_seconds"])):
                    raise ValueError("El recibo no corresponde al clasificador liberado")
                flexible_review_verdict(scope,receipt)
            except (OSError,ValueError,TypeError,KeyError) as error:
                session.pop("pending",None)
                session["stop_detail"] = str(error)
                self.transition(session,"stopped","INVALID_TERMINAL")
                return True
            return super().resume_waiting(session)
        event = self.review_event = self.cancellations[sid] = Event()
        self.pool.submit(self._review_pending, sid, event)
        return True

    def _review_pending(self, sid, event):
        case = self.root.parent.parent
        operation = None
        try:
            started = monotonic()
            auth = json.loads((case/"scope.json").read_bytes())
            slot, = auth["slots"]
            if (auth["personal_question_reviewer"]["identity"] != IDENTITY or auth["ground_truth_used"] is not False
                    or auth["campaign_authorized"] is not False or slot["id"] != sid or slot["modules"]["dialogue"] is not True):
                raise ValueError("Falta permiso de revisión personal")
            helper = runpy.run_path(str(case/"review-question.py"))
            state, scope, ready = helper["released_request"](sid)
            operation = scope["operation_id"]
            work = ready.parent / "revision-local"
            inputs = work/"input"
            inputs.mkdir(mode=0o700,parents=True,exist_ok=True)
            data = project_dialogue(scope, state)
            publish(inputs/"dialogue.json", native_bytes(data))
            # El helper sellado verifica los píxeles usados por DQ y su exclusión global.
            directory, = (p for p in (case/"question-work"/sid).glob(f"dq-q{state['round']+1}-slot*")
                          if (p/"operations"/operation).is_dir())
            if blocks.digest(json.loads((directory/"photo-exclusion.json").read_bytes())) != auth["exclusion"]["canonical_sha256"]:
                raise ValueError("Exclusión fotográfica ajena al permiso")
            from tempfile import TemporaryDirectory
            with TemporaryDirectory(dir=work) as temporary:
                sheet = Path(temporary)/"panel.jpg"
                helper["build_sheet"](state,scope,sheet)
                publish(inputs/"panel.jpg",sheet.read_bytes())

            def live():
                current = self.load(sid)
                if (event.is_set() or datetime.now(timezone.utc) >= datetime.fromisoformat(auth["last_new_stage"])
                        or current["status"] != "awaiting_question_review"
                        or current["workers"][-1]["operation"]["operation_id"] != operation):
                    raise ValueError("La revisión ya no está vigente")
            live()
            worker = case/"personal_review_worker.py"
            if fingerprint(worker) != auth["personal_question_reviewer"]["worker_sha256"]:
                raise ValueError("El clasificador difiere del permiso")
            result, proof = infer(work, session=sid, scope_hash=blocks.digest(scope), worker=worker,
                                  deadline=auth["last_new_stage"], live=live)
            with self.lock:
                live()
                _, final_scope, final_ready = helper["released_request"](sid)
                if final_ready != ready or final_scope != scope:
                    raise ValueError("La solicitud cambió durante la revisión")
                receipt = make_receipt(scope,result,proof,monotonic()-started)
                flexible_review_verdict(scope,receipt)
                publish(ready,native_bytes(receipt))
        except Exception as error:
            logging.exception("Fallo en la revisión personal")
            with self.lock:
                state = self.load(sid)
                if (state["status"] == "awaiting_question_review" and
                        (operation is None or state["workers"][-1]["operation"]["operation_id"] == operation)):
                    state.pop("pending",None)
                    state["stop_detail"] = str(error)
                    self.transition(state,"stopped","QUESTION_REVIEW_UNAVAILABLE")
        finally:
            with self.lock:
                if self.cancellations.get(sid) is event:
                    state = self.load(sid)
                    if state["status"] == "cancelling":
                        self.transition(state, "cancelled", "USER_CANCELLED")
                    self.review_event = None
                    self.cancellations.pop(sid)

