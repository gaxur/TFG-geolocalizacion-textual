"""Sesiones persistentes y secuenciales de DialogueVPR."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import fcntl
from hashlib import sha256
import json
from math import isfinite
import os
from pathlib import Path
from threading import Event, RLock
from uuid import UUID, uuid4

from src.tfg_phase0 import dialogue_append_admission as admission
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0 import dq_iterative_context

from .dialogue_application_sessions import (
    DialogueConflict, DialogueSessionService, DialogueUnavailable, atomic_write, canonical, sha256_bytes, sha256_file,
)
from .dialogue_panel import ADAPTIVE_PROFILE, MISSING_REASON, validate_visual_policy
from .dialogue_workers import MAX_ROUNDS, PANEL_SIZE, PROFILE, StagePending, StageStopped, operation_for

ACTIVE = {"queued", "text", "retrieval", "panel", "question", "osm", "vlm", "cancelling"}
WAITING = {"awaiting_authorization", "awaiting_text_review", "awaiting_question_review"}
TERMINAL = {"completed", "cancelled", "stopped"}
HISTORICAL_QUESTION_POLICY = "historical-question-fallback-v1"
QUESTION_REVIEW = "dq-flexible-directed-question-review-v1"


def directed_review_enabled(session):
    """La revisión externa solo se activa en importaciones supervisadas de desarrollo."""
    return session.get("checkpoint_import", {}).get("question_review") == QUESTION_REVIEW


class Conflict(Exception):
    pass


def atomic(path: Path, document: dict) -> None:
    """Publicación atómica y durable del snapshot, adaptada de FreeText."""
    temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
    try:
        with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as handle:
            json.dump(document, handle, ensure_ascii=False, allow_nan=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        temporary.unlink(missing_ok=True)


def public(session: dict) -> dict:
    view = {key: session[key] for key in
            ("id", "mode", "source", "description", "status", "round", "stop_code")}
    view.update(max_rounds=MAX_ROUNDS, revision=len(session["events"]),
                completed_rounds=session["rankings"][-1]["round"] if session["rankings"] else 0)
    if modules := session.get("interactive_modules"):
        view["interactive_modules"] = modules
        records = {row["operation"]["stage"]: row for row in session["workers"]}
        states = {}
        for name in ("osm", "vlm"):
            record = records.get(name, {})
            status = record.get("status", "pending") if modules[name] else "disabled"
            if status == "SUCCEEDED":
                status = "fallback" if record["terminal"]["result"]["fallback"] else "completed"
            states[name] = status
        view["refinement_states"] = states
        if not modules["dialogue"]:
            view["max_rounds"] = 0
    witness = session["mode"] == "witness"
    if not witness:
        view["search_area"] = session["search_area"]
        view["rankings"] = [{
            "round": entry["round"], "gallery_id": entry["ranking"]["gallery_id"],
            "results": entry["ranking"]["results"][:PANEL_SIZE], "text": entry["query"]["text"],
        } for entry in session["rankings"]]
        if session["status"] == "completed" and (final := session.get("final_ranking")):
            view["final_ranking"] = final
    view["turns"] = []
    for turn in session["turns"]:
        item = {key: turn[key] for key in ("round", "question", "clarifications", "answer")}
        view["turns"].append(item)
    if session["events"]:
        view["stage_started_at"] = session["events"][-1]["at"]
    if session["source"] == "supervised":
        view["admission_policy"] = session.get("admission_policy", admission.BOUNDED)
    if session["status"] in WAITING and session.get("pending"):
        stage = session["pending"]["stage"]
        view["pending_stage"] = "question" if witness and stage == "panel" else stage
    if not witness and session["source"] == "supervised":
        view["evidence"] = {
            panel["round"]: [row["rank"] for row in panel["images"] if row["source"] == "mapillary"]
            for panel in session.get("panels", [])
        }
        credit_fields = ("author", "license", "original")
        credits = {}
        for panel in session.get("panels", []):
            rows = {}
            for row in panel["images"]:
                provenance = row.get("provenance", {})
                if row["source"] == "mapillary" and all(key in provenance for key in credit_fields):
                    rows[row["rank"]] = {key: provenance[key] for key in credit_fields}
            credits[panel["round"]] = rows
        if any(credits.values()):
            view["evidence_credits"] = credits
        view["operations"] = []
        for worker in session["workers"]:
            if worker["operation"]["stage"] == "panel":
                continue
            item = {key: worker[key] for key in ("operation", "status", "approval_scope") if key in worker}
            terminal = worker.get("terminal")
            if terminal:
                phases = terminal["telemetry"].get("phases") or []
                item.update(released=terminal["released"], phases=[
                    {key: phase[key] for key in ("phase", "monotonic_ns")}
                    for phase in phases if isinstance(phase, dict) and {"phase", "monotonic_ns"} <= phase.keys()
                ])
            view["operations"].append(item)
    return view


def refinement_result(session: dict) -> dict | None:
    """Resultado interno para etapas posteriores, con consulta y ranking de la misma ronda."""
    if session["status"] not in TERMINAL or not session["rankings"]:
        return None
    latest = session["rankings"][-1]
    return {
        **latest, "status": session["status"], "stop_code": session["stop_code"],
        "turns": [turn for turn in session["turns"]
                  if turn["round"] <= latest["round"] and turn["answer"] is not None],
    }


class DialogueSessions:
    def __init__(self, root: Path, workers, area: dict, reserve_size: int = 50, *,
                 visual_profile: str = "B", visual_minimum: int = PANEL_SIZE,
                 admission_policy: str = admission.BOUNDED):
        validate_visual_policy(visual_profile, visual_minimum)
        self.visual_profile, self.visual_minimum = visual_profile, visual_minimum
        if reserve_size < PANEL_SIZE:
            raise ValueError("La reserva de DialogueVPR debe admitir al menos diez candidatos")
        self.root, self.workers, self.area, self.reserve_size = root, workers, area, reserve_size
        if admission_policy not in admission.MODES:
            raise ValueError("Política de admisión de DialogueVPR desconocida")
        self.admission_policy = admission_policy
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.owner = (root / ".service.lock").open("a")
        self.lock = RLock()
        self.cancellations: dict[str, Event] = {}
        self.stage_window_open = None
        self.pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="dialogue")
        try:
            fcntl.flock(self.owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
            for path in root.glob("*.json"):
                session = self.load(path.stem)
                if session["status"] in ACTIVE:
                    for worker in session["workers"]:
                        if worker["status"] == "running":
                            worker["status"] = "interrupted"
                    self.transition(session, "stopped", "WORKER_INTERRUPTED")
        except BaseException:
            self.owner.close()
            self.pool.shutdown()
            raise

    def close(self):
        with self.lock:
            for event in self.cancellations.values():
                event.set()
        self.pool.shutdown()
        self.owner.close()

    def load(self, session_id: str) -> dict:
        if str(UUID(session_id)) != session_id:
            raise FileNotFoundError(session_id)
        return json.loads((self.root / f"{session_id}.json").read_text())

    def view(self, session_id: str) -> dict:
        return public(self.load(session_id))

    def save(self, session: dict):
        atomic(self.root / f"{session['id']}.json", session)

    def transition(self, session: dict, status: str, code: str | None = None):
        session.update(status=status, stop_code=code)
        session["events"].append({
            "id": len(session["events"]) + 1, "at": datetime.now(timezone.utc).isoformat(),
            "status": status, "round": session["round"], "code": code,
        })
        self.save(session)

    def text_audit_recovery(self, session: dict) -> dict | None:
        """Acepta una petición local ligada al snapshot detenido y a su único Qwen E0."""
        if (session["status"] != "stopped" or session["round"] != 0
                or session["queries"] or session["rankings"] or len(session["workers"]) != 1):
            return None
        code, detail = session.get("stop_code"), session.get("stop_detail", "")
        if code != "CLIP_AUDIT_FAILED" and not (
            code == "WORKER_INTERRUPTED" and "dialogue_text_blocks import audit_clip" in (detail or "")
        ):
            return None
        path = self.root / ".text-audit-recovery" / f"{session['id']}.json"
        try:
            receipt = json.loads(path.read_bytes())
        except (OSError, ValueError, UnicodeError):
            return None
        worker = session["workers"][0]
        operation = worker["operation"]
        terminal = worker.get("terminal", {})
        native = terminal.get("telemetry", {}).get("supervisor_terminal", {})
        review = self.root.parent / "operations" / operation["operation_id"] / "text-review.json"
        if (operation["stage"] != "text" or operation["round"] != 0
                or worker["status"] != "SUCCEEDED" or terminal.get("status") != "SUCCEEDED"
                or terminal.get("released") is not True or native.get("status") != "SUCCEEDED"
                or native.get("operation_id") != operation["operation_id"]
                or not native.get("operation_sha256")
                or native.get("release", {}).get("policy_compliant") is not True
                or session.get("pending") != {"stage": "text", "ready_file": str(review)}
                or not review.is_file()):
            return None
        try:
            review_sha256 = blocks.digest(json.loads(review.read_bytes()))
        except (OSError, ValueError, UnicodeError):
            return None
        expected = {
            "session_id": session["id"], "session_sha256": blocks.digest(session),
            "operation_id": operation["operation_id"], "operation_sha256": native.get("operation_sha256"),
            "review_sha256": review_sha256,
        }
        return receipt if receipt == expected else None

    def retrieval_preflight_recovery(self, session: dict) -> dict | None:
        """Habilita un nuevo preflight CT2L E0 tras un fallo anterior al lanzamiento."""
        if (session["status"] != "stopped" or session["stop_code"] != "PREFLIGHT_FAILED"
                or session["round"] != 0 or session["rankings"] or session.get("pending")
                or len(session["workers"]) < 2 or len(session["queries"]) != 1
                or session["queries"][0]["status"] != "READY_FOR_CT2L"):
            return None
        *texts, retrieval = session["workers"]
        operation = retrieval["operation"]
        if (not texts or any(row["operation"]["stage"] != "text" or row["operation"]["round"] != 0
                             or row["status"] not in {"STOPPED_MEMORY", "PREFLIGHT_FAILED"}
                             for row in texts[:-1])
                or texts[-1]["operation"]["stage"] != "text" or texts[-1]["operation"].get("round") != 0
                or texts[-1]["status"] != "SUCCEEDED"
                or texts[-1].get("terminal", {}).get("released") is not True
                or operation["stage"] != "retrieval" or operation.get("round") != 0
                or retrieval["status"] != "PREFLIGHT_FAILED"
                or retrieval.get("terminal", {}).get("released") is not True):
            return None
        path = self.root / ".retrieval-preflight-recovery" / f"{session['id']}.json"
        root = self.root.parent / "operations" / operation["operation_id"]
        try:
            receipt = json.loads(path.read_bytes())
            failure = json.loads((root / "preparation-error.json").read_bytes())
        except (OSError, ValueError):
            return None
        if (failure.get("code") != "PREFLIGHT_FAILED" or failure.get("detail") != session.get("stop_detail")
                or any(os.path.lexists(root / name) for name in (
                    "authorization.request.json", "authorization.operator.json", "preflight.json",
                    "execution", "state", "inbox",
                ))):
            return None
        expected = {
            "session_id": session["id"], "session_sha256": blocks.digest(session),
            "prior_retrieval_operation_id": operation["operation_id"],
        }
        return receipt if receipt == expected else None

    def retrieval_memory_recovery(self, session: dict) -> dict | None:
        """Reconoce la única reanudación de B-10 con el cargador validado."""
        from .dialogue_h26 import B10_OPERATION, CT2L_TEXT_VALIDATION, H26_SESSION

        if (session["id"] != H26_SESSION or session["status"] != "stopped"
                or session["stop_code"] != "STOPPED_MEMORY" or session["round"] != 0
                or session["rankings"] or session.get("pending") or session.get("retrieval_memory_recoveries")
                or len(session["workers"]) < 2 or len(session["queries"]) != 1
                or session["queries"][0]["status"] != "READY_FOR_CT2L"):
            return None
        *text_workers, retrieval = session["workers"]
        if (not text_workers or text_workers[-1]["status"] != "SUCCEEDED"
                or text_workers[-1]["operation"]["stage"] != "text"
                or retrieval["operation"]["operation_id"] != B10_OPERATION
                or retrieval["operation"]["stage"] != "retrieval"
                or retrieval["status"] != "STOPPED_MEMORY" or not retrieval["terminal"]["released"]):
            return None
        try:
            receipt = json.loads((self.root / ".retrieval-memory-recovery" / f"{H26_SESSION}.json").read_bytes())
            validation = json.loads((self.root.parent / CT2L_TEXT_VALIDATION).read_bytes())
        except (OSError, ValueError):
            return None
        expected = dict(session_id=H26_SESSION, session_sha256=blocks.digest(session),
                        prior_retrieval_operation_id=B10_OPERATION, validation_sha256=blocks.digest(validation))
        return receipt if receipt == expected else None

    def resume_retrieval_preflight(self, session: dict, receipt: dict, *, after_memory=False):
        verify = getattr(self.workers, "verify_retrieval_e0_recovery", None)
        if verify is None:
            return
        prior = session["workers"][-1]
        try:
            payload = self.retrieval_payload(session)
            if prior["operation"]["input_sha256"] != blocks.digest(payload):
                raise Conflict("La entrada CT2L E0 difiere de la preparación anterior.")
            verify(session, payload)
        except Conflict as error:
            key = "retrieval_memory_recovery_rejections" if after_memory else "retrieval_preflight_recovery_rejections"
            session.setdefault(key, []).append({
                **receipt, "detail": str(error),
            })
            self.save(session)
            return
        operation = operation_for(session["id"], "retrieval", 0, session["source"], payload)
        key = "retrieval_memory_recoveries" if after_memory else "retrieval_preflight_recoveries"
        session.setdefault(key, []).append({
            **receipt, "prior_retrieval": session["workers"].pop(),
            "operation_id": operation["operation_id"],
            "previous_stop_detail": session.pop("stop_detail"),
        })
        session["workers"].append({"operation": operation, "status": "queued"})
        self.enqueue(session)

    def resume_h26_question(self, session: dict):
        from .dialogue_h26 import (
            DQ_MLP_VALIDATION, DQ_PARALLEL_VALIDATION, DQ_THP_VALIDATION, H26_SESSION,
            Q1_PARALLEL_STOP_OPERATION, Q1_STOP_OPERATION, Q1_THP_STOP_OPERATION,
        )

        if (session["id"] != H26_SESSION or session["status"] != "stopped"
                or session["stop_code"] != "STOPPED_MEMORY" or session["round"] != 0
                or session["turns"]
                or len(session["rankings"]) != 1 or len(session["panels"]) != 1):
            return
        previous = session["workers"][-1]
        if (previous["operation"]["stage"] != "question" or previous["status"] != "STOPPED_MEMORY"
                or not previous["terminal"]["released"]):
            return
        prior_id = previous["operation"]["operation_id"]
        profiles = {
            Q1_STOP_OPERATION: (0, DQ_THP_VALIDATION, ".question-memory-recovery"),
            Q1_THP_STOP_OPERATION: (1, DQ_PARALLEL_VALIDATION, ".question-parallel-recovery"),
            Q1_PARALLEL_STOP_OPERATION: (2, DQ_MLP_VALIDATION, ".question-prefill-recovery"),
        }
        if prior_id not in profiles:
            return
        prior_count, validation_name, directory = profiles[prior_id]
        if len(session.get("question_memory_recoveries", [])) != prior_count:
            return
        try:
            receipt = json.loads((self.root / directory / f"{H26_SESSION}.json").read_bytes())
            validation = json.loads((self.root.parent / validation_name).read_bytes())
        except (OSError, ValueError):
            return
        if receipt != dict(session_id=H26_SESSION, session_sha256=blocks.digest(session),
                           prior_question_operation_id=prior_id,
                           validation_sha256=blocks.digest(validation)):
            return
        try:
            self.workers.verify_h26_question_stop(session, validation)
        except Conflict as error:
            session.setdefault("question_memory_recovery_rejections", []).append({**receipt, "detail": str(error)})
            self.save(session)
            return
        session.setdefault("question_memory_recoveries", []).append({
            **receipt, "prior_question": session["workers"].pop(), "previous_stop_detail": session.pop("stop_detail"),
        })
        self.enqueue(session)

    def panel_recovery(self, session: dict) -> dict | None:
        """Admite únicamente una transición explícita desde E0 real con panel B incompleto."""
        if (session["status"] != "stopped" or session["stop_code"] != "INCOMPLETE_PANEL"
                or session["round"] != 0 or len(session["rankings"]) != 1 or session["panels"]
                or session.get("visual_profile", "B") != "B" or len(session["workers"]) != 3):
            return None
        text, retrieval, panel = session["workers"]
        if ([(work["operation"]["stage"], work["status"]) for work in session["workers"]]
                != [("text", "SUCCEEDED"), ("retrieval", "SUCCEEDED"), ("panel", "INCOMPLETE_PANEL")]
                or any(work.get("terminal", {}).get("released") is not True for work in (text, retrieval, panel))):
            return None
        try:
            receipt = json.loads((self.root / ".panel-recovery" / f"{session['id']}.json").read_bytes())
        except (OSError, ValueError):
            return None
        expected = {
            "session_id": session["id"], "session_sha256": blocks.digest(session),
            "prior_panel_operation_id": panel["operation"]["operation_id"],
            "retrieval_operation_id": retrieval["operation"]["operation_id"],
            "ranking_sha256": blocks.digest(session["rankings"][0]["ranking"]),
            "from_profile": "B", "to_profile": ADAPTIVE_PROFILE, "minimum_images": 9,
        }
        return receipt if receipt == expected else None

    def invalid_text_recovery(self, session: dict) -> dict | None:
        """Adopta un prompt corregido previa petición local ligada al fallo ya cerrado."""
        index = session["round"]
        if (session["status"] != "stopped" or session["stop_code"] != "INVALID_TEXT"
                or session.get("stop_detail") != "bloques Qwen incompletos o desordenados"
                or not 1 <= index <= MAX_ROUNDS or len(session["turns"]) != index
                or len(session["rankings"]) != index or len(session["queries"]) != index
                or len(session["text_proposals"]) != index
                or session.get("flexible_units_only") or not getattr(self.workers, "flexible_units_only", False)):
            return None
        worker = session["workers"][-1]
        operation = worker["operation"]
        terminal = worker.get("terminal", {})
        native = terminal.get("telemetry", {}).get("supervisor_terminal", {})
        if (operation["stage"] != "text" or operation["round"] != index
                or terminal.get("status") != "SUCCEEDED" or terminal.get("released") is not True
                or native.get("status") != "SUCCEEDED" or not native.get("operation_sha256")
                or session["turns"][-1]["answer"] is None):
            return None
        try:
            receipt = json.loads((self.root / ".invalid-text-recovery" / f"{session['id']}.json").read_bytes())
        except (OSError, ValueError):
            return None
        expected = {
            "session_id": session["id"], "session_sha256": blocks.digest(session),
            "prior_operation_id": operation["operation_id"], "prior_operation_sha256": native["operation_sha256"],
            "round": index, "answer_sha256": blocks.text_digest(session["turns"][-1]["answer"]),
            "prompt_version": receipt.get("prompt_version") if isinstance(receipt, dict) else None,
        }
        return receipt if receipt == expected and expected["prompt_version"] in blocks.UNITS_PROMPT_VERSIONS else None

    def assisted_text_recovery(self, session: dict) -> tuple[dict, dict] | None:
        """Vincula el permiso local a una revisión rechazada y al Qwen ya consumido."""
        index = session["round"]
        if (session["status"] != "stopped" or session["stop_code"] != "INVALID_TEXT"
                or not 1 <= index <= MAX_ROUNDS or len(session["turns"]) != index
                or any(len(session[key]) != index for key in ("queries", "rankings", "text_proposals"))
                or not session["workers"]):
            return None
        receipts = self.root / ".assisted-text-recovery"
        operation_id = session["workers"][-1]["operation"]["operation_id"]
        path = receipts / session["id"] / f"{operation_id}.json"
        if not path.is_file():
            path = receipts / f"{session['id']}.json"
        if not path.is_file():
            return None
        try:
            permission = json.loads(path.read_bytes())
            worker = session["workers"][-1]
            operation = worker["operation"]
            operation_id = operation["operation_id"]
            root = self.root.parent / "operations" / operation_id
            terminal = worker["terminal"]["telemetry"]["supervisor_terminal"]
            sealed = json.loads((root / "pending.json").read_bytes())
            native = terminal["result"]
            operation_sha = blocks.digest(sealed["expected"])
            plan_sha = blocks.digest(sealed["plan"])
            archived = json.loads((root / "inbox" / "terminals" / f"{operation_id}.json").read_bytes())
            result = json.loads((root / "execution" / "result.json").read_bytes())
            review_path = root / "text-review.json"
            review = json.loads(review_path.read_bytes())
            review_request = json.loads((root / "text-review.request.json").read_bytes())
            state = session["text_state"]
            turn = session["turns"][-1]
            literals = [blocks.literal_turn(" ".join([turn["question"], *turn["clarifications"]]), turn["answer"])]
            inp = sealed["expected"]["input"]
            raw = native["raw_output"]
            if (operation["stage"] != "text" or operation["round"] != index
                    or worker["status"] != "SUCCEEDED" or worker["terminal"]["released"] is not True
                    or terminal["status"] != "SUCCEEDED" or terminal["release"]["policy_compliant"] is not True
                    or terminal["operation_id"] != operation_id or terminal["operation_sha256"] != operation_sha
                    or sealed["plan"]["operation_sha256"] != operation_sha
                    or worker["approval_scope"]["plan_sha256"] != plan_sha
                    or archived != terminal or result != {"operation_sha256": operation_sha, "result": native}
                    or inp["state"] != state or inp["turns"] != literals
                    or blocks.text_digest(raw) != native["raw_output_sha256"]
                    or inp["request"]["prompt_sha256"] != native["prompt_sha256"]
                    or session.get("pending") != {"stage": "text", "ready_file": str(review_path)}):
                return None
            proposal = blocks.cartographic_proposal(
                state, literals, inp["request"], raw_output=raw, producer=worker["terminal"]["result"]["producer"],
            )
            proposal_sha = blocks.digest(proposal)
            if (review_request["operation_id"] != operation_id or review_request["proposal"] != proposal or review_request["proposal_sha256"] != proposal_sha
                    or review["decision"] != "rejected" or review["proposal_sha256"] != proposal_sha):
                return None
            [row] = proposal["output"]
            [unit] = row["units"]
            [raw_unit] = json.loads(raw)
            if not unit["replaces"] or raw_unit != unit:
                return None
            expected = {
                "contract": "dialogue-assisted-text-recovery-v1", "session_id": session["id"],
                "session_sha256": blocks.digest(session), "round": index,
                "answer_sha256": literals[0]["answer_sha256"], "operation_id": operation_id,
                "operation_sha256": operation_sha, "plan_sha256": plan_sha,
                "native_output_sha256": native["raw_output_sha256"], "native_review_sha256": blocks.digest(review),
                "native_proposal_sha256": proposal_sha, "remove_replaces": unit["replaces"],
            }
            if (permission != {**expected, "approved": True, "text_verified": True, "no_conflict_verified": True,
                               "reviewer": permission.get("reviewer"), "provenance": permission.get("provenance")}
                    or not all(isinstance(permission[key], str) and permission[key].strip()
                               for key in ("reviewer", "provenance"))):
                return None
            recovery = {
                "assisted_recovery": True, "synthetic_functional_validation": True, "ground_truth_used": False,
                "autonomous_text_update": False, "additional_qwen_inferences": 0,
                "authorization": permission, "previous_stop_code": session["stop_code"],
                "previous_stop_detail": session.get("stop_detail"), "native_output": raw,
                "native_proposal": proposal, "native_review": review,
                "proposed_replacement": unit["replaces"], "effective_unit": {**unit, "replaces": []},
            }
            effective = {
                **proposal, "output": [{**row, "units": [recovery["effective_unit"]]}],
                "origin": {**proposal["origin"], "kind": blocks.ASSISTED_ORIGIN,
                           "recovery_sha256": blocks.digest(recovery)},
            }
            effective_review = {
                "decision": "accepted", "proposal_sha256": blocks.digest(effective),
                "reviewer": permission["reviewer"], "evidence": permission["provenance"],
                "checks": dict.fromkeys((*blocks.REVIEW_CHECKS, "cartographic_fidelity"), True),
            }
            accepted = blocks.accept(state, effective, effective_review, arm="flexible")
            return accepted, {**recovery, "effective_proposal": effective, "effective_review": effective_review}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return None

    def resume_execution_window(self, session):
        """Reanuda desde un límite persistido entre etapas. El llamador mantiene el lock."""
        if (session["status"] == "awaiting_execution_window" and self.stage_window_open is not None
                and self.stage_window_open() and session["source"] == self.workers.source
                and session["id"] not in self.cancellations):
            self.enqueue(session)
            return True
        return False

    def resume_waiting(self, session):
        """Reanuda pausas de operación y snapshots anteriores al cambio de política."""
        if (session["status"] in WAITING and session["source"] == self.workers.source
                and session["id"] not in self.cancellations):
            if session["status"] == "awaiting_authorization" or directed_review_enabled(session):
                if not Path(session["pending"]["ready_file"]).is_file():
                    return False
            else:
                # Las pausas de revisión ordinarias ya grabadas retoman el terminal local.
                session.pop("pending", None)
            self.enqueue(session)
            return True
        return False

    def resume_pending(self):
        with self.lock:
            for path in self.root.glob("*.json"):
                session = self.load(path.stem)
                if session["source"] != self.workers.source or session["id"] in self.cancellations:
                    continue
                if self.resume_waiting(session):
                    continue
                if self.workers.source == "supervised" and (receipt := self.text_audit_recovery(session)):
                    session.setdefault("text_audit_recoveries", []).append({
                        **receipt, "previous_stop_code": session["stop_code"],
                        "previous_stop_detail": session.pop("stop_detail", None),
                    })
                    self.enqueue(session)
                elif (self.workers.source == "supervised" and not self.cancellations
                      and (receipt := self.retrieval_preflight_recovery(session))):
                    self.resume_retrieval_preflight(session, receipt)
                elif (self.workers.source == "supervised" and not self.cancellations
                      and (receipt := self.retrieval_memory_recovery(session))):
                    self.resume_retrieval_preflight(session, receipt, after_memory=True)
                elif self.workers.source == "supervised" and (receipt := self.panel_recovery(session)):
                    session.setdefault("panel_recoveries", []).append({
                        **receipt, "prior_panel": session["workers"].pop(),
                        "previous_stop_detail": session.pop("stop_detail", None),
                    })
                    session.update(visual_profile=receipt["to_profile"], visual_minimum=receipt["minimum_images"])
                    self.enqueue(session)

                elif self.workers.source == "supervised" and (assisted := self.assisted_text_recovery(session)):
                    accepted, recovery = assisted
                    try:
                        query = self.workers.audit(accepted)
                    except StageStopped as error:
                        session["assisted_text_recovery_audit_error"] = str(error)
                        self.transition(session, "stopped", "CLIP_AUDIT_FAILED")
                        continue
                    session["text_state"] = accepted
                    session["text_proposals"].append({
                        "proposal": recovery["effective_proposal"], "review": recovery["effective_review"],
                        "assisted_recovery": True,
                        "recovery_sha256": recovery["effective_proposal"]["origin"]["recovery_sha256"],
                    })
                    session.setdefault("assisted_text_recoveries", []).append(recovery)
                    session["queries"].append(query)
                    session.pop("pending", None)
                    session.pop("stop_detail", None)
                    self.enqueue(session)

                elif self.workers.source == "supervised" and (receipt := self.invalid_text_recovery(session)):
                    session.setdefault("invalid_text_recoveries", []).append({
                        **receipt, "prior_worker": session["workers"].pop(),
                        "previous_stop_code": session["stop_code"],
                        "previous_stop_detail": session.pop("stop_detail", None),
                    })
                    session["flexible_units_only"] = True
                    self.enqueue(session)

                elif not self.cancellations and hasattr(self.workers, "verify_h26_question_stop"):
                    self.resume_h26_question(session)

    def enqueue(self, session: dict):
        session_id = session["id"]
        event = Event()
        self.cancellations[session_id] = event
        self.transition(session, "queued")
        self.pool.submit(self.run, session_id, event)

    def start(self, session_id: str, description: str, mode: str) -> dict:
        return self._start(session_id, description, mode, interactive_modules=None)

    def new_session(self, session_id, description, mode, interactive_modules):
        session = {
            "id": session_id, "mode": mode, "source": self.workers.source,
            "description": description, "round": 0, "events": [], "workers": [],
            "rankings": [], "turns": [], "panels": [], "queries": [], "text_proposals": [],
            "reserve_size": self.reserve_size, "search_area": self.area, "profile": PROFILE,
            "text_state": blocks.begin_cartographic(session_id, description),
            "admission_policy": self.admission_policy,
            "visual_profile": self.visual_profile, "visual_minimum": self.visual_minimum,
            "flexible_units_only": getattr(self.workers, "flexible_units_only", False),
        }
        if interactive_modules is not None:
            session["interactive_modules"] = dict(interactive_modules)
        return session

    def _start(self, session_id, description, mode, *, interactive_modules):
        with self.lock:
            try:
                session = self.load(session_id)
            except FileNotFoundError:
                session = self.new_session(session_id, description, mode, interactive_modules)
                self.enqueue(session)
            if (session["description"] != description or session["mode"] != mode
                    or session.get("interactive_modules") != interactive_modules):
                raise Conflict("Esta operación ya tiene otros datos.")
            return public(session)

    def reconcile_qwen_e0(self, session_id: str, operation_id: str) -> dict:
        with self.lock:
            session = self.load(session_id)
            read_terminal = getattr(self.workers, "reconciled_qwen_e0_terminal", None)
            if (read_terminal is None or self.workers.source != "supervised"
                    or session["source"] != self.workers.source
                    or session["status"] != "stopped" or session["stop_code"] != "WORKER_INTERRUPTED"
                    or session["round"] != 0 or self.cancellations or session.get("pending")
                    or not session["workers"]
                    or any(session[key] for key in ("queries", "text_proposals", "rankings", "turns", "panels"))):
                raise Conflict("La sesión no admite reconciliar un Qwen E0 completado.")
            record = session["workers"][-1]
            operation = record["operation"]
            if (operation["operation_id"] != operation_id or operation["stage"] != "text"
                    or operation["round"] != 0 or record["status"] != "interrupted" or "terminal" in record):
                raise Conflict("El intento interrumpido no corresponde a Qwen E0.")
            state = session["text_state"]
            payload = {"state": state, "turns": [],
                       "request": blocks.cartographic_request(state, [], arm="common")}
            terminal = read_terminal(record, payload)
            self.workers.validate(operation, terminal)
            session.setdefault("qwen_e0_terminal_reconciliations", []).append({
                "operation_id": operation_id, "previous_status": record["status"],
                "previous_reason": record.get("reason"), "previous_stop_code": session["stop_code"],
                "previous_stop_detail": session.pop("stop_detail", None),
                "terminal_sha256": blocks.digest(terminal["telemetry"]["supervisor_terminal"]),
            })
            record.update(status=terminal["status"], terminal=terminal)
            self.enqueue(session)
            return public(session)

    def prepare_qwen_e0(self, session_id: str, previous_operation_id: str) -> dict:
        """Accept one explicit preparation request for a released E0 memory stop."""
        with self.lock:
            session = self.load(session_id)
            verify_release = getattr(self.workers, "verify_qwen_e0_release", None)
            if (verify_release is None or self.workers.source != "supervised"
                    or session["source"] != self.workers.source
                    or session["status"] != "stopped" or session["stop_code"] != "STOPPED_MEMORY"
                    or session["round"] != 0 or self.cancellations or session.get("pending")
                    or any(session[key] for key in ("queries", "text_proposals", "rankings", "turns", "panels"))):
                raise Conflict("La sesión no admite preparar otro Qwen E0.")
            records = session["workers"]
            if not records or any(
                row["operation"]["stage"] != "text" or row["operation"]["round"] != 0
                or row["status"] not in {"STOPPED_MEMORY", "PREFLIGHT_FAILED"}
                or type(row.get("terminal", {}).get("released")) is not bool
                or (row["status"] == "PREFLIGHT_FAILED" and not row["terminal"]["released"])
                for row in records
            ):
                raise Conflict("Existen operaciones incompatibles o sin liberación acreditada.")
            previous = records[-1]
            operation = previous["operation"]
            terminal = previous["terminal"]
            if (operation["operation_id"] != previous_operation_id
                    or previous["status"] != "STOPPED_MEMORY" or terminal["status"] != "STOPPED_MEMORY"
                    or terminal["result"] or any(terminal.get(key) != value for key, value in operation.items())):
                raise Conflict("El intento previo no corresponde a una parada de memoria liberada.")

            state = session["text_state"]
            payload = {"state": state, "turns": [],
                       "request": blocks.cartographic_request(state, [], arm="common")}
            if blocks.digest(payload) != operation["input_sha256"]:
                raise Conflict("La entrada congelada difiere de la operación anterior.")
            for record in records[:-1]:
                if not record["terminal"]["released"]:
                    verify_release(record)
            verify_release(previous)
            new_operation = operation_for(session_id, "text", 0, session["source"], payload)
            session.setdefault("qwen_e0_manual_resumptions", []).append({
                "previous_operation_id": previous_operation_id, "operation_id": new_operation["operation_id"],
                "previous_stop_code": session["stop_code"], "previous_stop_detail": session.pop("stop_detail", None),
            })
            records.append({"operation": new_operation, "status": "queued"})
            self.enqueue(session)
            return public(session)

    def answer(self, session_id: str, index: int, answer: str) -> dict:
        with self.lock:
            session = self.load(session_id)
            turn = next((turn for turn in session["turns"] if turn["round"] == index), None)
            if turn and turn["answer"] == answer:
                return public(session)
            if not turn or turn["answer"] is not None or session["status"] != "awaiting_answer" or session["round"] + 1 != index:
                raise Conflict("La pregunta ya no admite esta respuesta.")
            if session["source"] != self.workers.source:
                raise Conflict("El perfil de ejecución de la sesión no está disponible.")
            turn["answer"] = answer
            session["round"] = index
            self.enqueue(session)
            return public(session)

    def stop(self, session_id: str, early: bool) -> dict:
        with self.lock:
            session = self.load(session_id)
            status = session["status"]
            if status in TERMINAL or status == "cancelling":
                return public(session)
            if early:
                if status != "awaiting_answer":
                    raise Conflict("Puedes finalizar al recibir la siguiente pregunta.")
                self.finish_early(session)
            elif status in {"awaiting_answer", "awaiting_execution_window"} or status in WAITING:
                self.transition(session, "cancelled", "USER_CANCELLED")
            else:
                event = self.cancellations.get(session_id)
                if event:
                    event.set()
                self.transition(session, "cancelling")
            return public(session)

    def finish_early(self, session):
        self.transition(session, "completed", "USER_FINISHED")

    def finish_ranking(self, session, event, code):
        with self.lock:
            if event.is_set():
                raise StageStopped("CANCELLED")
            self.transition(session, "completed", code)

    def sync_cancellation(self, session: dict):
        disk = self.load(session["id"])
        if disk["status"] == "cancelling":
            session.update(status="cancelling", events=disk["events"])

    def execute(self, session: dict, event: Event, name: str, payload: dict) -> dict:
        record = next((row for row in reversed(session["workers"]) if
                       (row["operation"]["round"], row["operation"]["stage"]) == (session["round"], name)), None)
        with self.lock:
            if event.is_set():
                raise StageStopped("CANCELLED")
            if record and "terminal" in record:
                return self.workers.validate(record["operation"], record["terminal"])
            if self.stage_window_open is not None and not self.stage_window_open():
                raise StagePending("awaiting_execution_window", None, stage=name)
            if record is None:
                operation = operation_for(session["id"], name, session["round"], session["source"], payload)
                record = {"operation": operation, "status": "running"}
                session["workers"].append(record)
            else:
                operation = record["operation"]
                if operation["input_sha256"] != blocks.digest(payload):
                    raise StageStopped("INVALID_TERMINAL", "Entrada distinta al reanudar la etapa")
                record["status"] = "running"
            session.pop("pending", None)
            self.transition(session, name)
        try:
            terminal = self.workers.execute(operation, payload, event)
        except StagePending as pause:
            record["status"] = pause.status
            if pause.status == "awaiting_authorization":
                scope = pause.ready_file.with_name("authorization.request.json")
                record["approval_scope"] = json.loads(scope.read_text())
            raise
        except Exception as error:
            with self.lock:
                self.sync_cancellation(session)
                record.update(status="interrupted", reason=str(error))
                self.save(session)
            raise StageStopped("WORKER_INTERRUPTED") from error
        with self.lock:
            self.sync_cancellation(session)
            record.update(status=terminal["status"], terminal=terminal)
            self.save(session)
        return self.workers.validate(operation, terminal)

    def run(self, session_id: str, event: Event):
        session = None
        try:
            with self.lock:
                session = self.load(session_id)
            self.advance(session, event)
        except StagePending as pause:
            with self.lock:
                self.sync_cancellation(session)
                if event.is_set():
                    self.transition(session, "cancelled", "USER_CANCELLED")
                else:
                    session["pending"] = {
                        "ready_file": str(pause.ready_file) if pause.ready_file is not None else None,
                        "stage": pause.stage or session["status"],
                    }
                    self.transition(session, pause.status)
        except Exception as error:
            if session is None:
                raise
            code = error.code if isinstance(error, StageStopped) else "INVALID_TEXT" if isinstance(error, blocks.BlockError) else "WORKER_INTERRUPTED"
            with self.lock:
                self.sync_cancellation(session)
                session["stop_detail"] = str(error)
                if code == "CANCELLED" or (event.is_set() and code not in {"STOPPED_MEMORY", "RELEASE_UNVERIFIED", "INVALID_TERMINAL", "WORKER_INTERRUPTED"}):
                    self.transition(session, "cancelled", "USER_CANCELLED")
                elif (code == "INVALID_QUESTION" and session["status"] == "question"
                      and session.get("question_policy") == HISTORICAL_QUESTION_POLICY
                      and session["rankings"] and session["rankings"][-1]["round"] == session["round"]
                      and session["workers"][-1].get("terminal", {}).get("released") is True):
                    self.transition(session, "completed", code)
                else:
                    self.transition(session, "stopped", code)
        finally:
            with self.lock:
                if self.cancellations.get(session_id) is event:
                    self.cancellations.pop(session_id)

    def retrieval_payload(self, session: dict) -> dict:
        index = session["round"]
        payload = {"query": session["queries"][index], "reserve_size": session["reserve_size"]}
        if self.workers.source == "supervised" and hasattr(self.workers, "review_text"):
            text = next(row["terminal"] for row in reversed(session["workers"]) if
                        row["operation"]["stage"] == "text" and row["operation"]["round"] == index)
            payload.update(qwen_terminal_sha256=blocks.digest(text["telemetry"]["supervisor_terminal"]),
                           interpretation_sha256=blocks.digest(session["text_proposals"][index]),
                           description_sha256=session["text_state"]["original"]["sha256"])
        return payload

    def question_panel(self, session, event, payload):
        return self.execute(session, event, "panel", payload)

    def question_retrieval_hash(self, session):
        retrieval = next(row["terminal"] for row in session["workers"]
                         if row["operation"]["stage"] == "retrieval"
                         and row["operation"]["round"] == session["round"])
        return blocks.digest(retrieval["telemetry"]["supervisor_terminal"])

    def review_question(self, session, payload, question):
        if not directed_review_enabled(session):
            return
        from research.dq_pilot_flexible_v1 import (
            DQPilotHostError, canonical_sha256, confirm_flexible_review, project_flexible_round,
        )

        session["status"] = "question"
        record = session["workers"][-1]
        operation = record["operation"]
        root = self.workers.root / operation["operation_id"]
        expected = json.loads((root / "pending.json").read_bytes())["expected"]
        terminal = record["terminal"]["telemetry"]["supervisor_terminal"]
        native = terminal["result"]
        raw_bytes = (root / "execution/private/native-output.json").read_bytes()
        raw = json.loads(raw_bytes)
        request_sha = expected["input"]["request_sha256"]
        if (operation["input_sha256"] != blocks.digest(payload)
                or terminal["operation_sha256"] != blocks.digest(expected)
                or sha256(raw_bytes).hexdigest() != native["private_output_sha256"]
                or raw["request_sha256"] != native["request_sha256"] or native["request_sha256"] != request_sha
                or blocks.text_digest(raw["raw_output"]) != native["raw_output_sha256"]):
            raise ValueError("La generación privada diverge de la pregunta supervisada")
        try:
            projection = project_flexible_round(raw["raw_output"], request=expected["input"]["request"],
                                                request_sha256=request_sha)
        except DQPilotHostError as error:
            raise ValueError("La pregunta archivada diverge de la validación Flexible") from error
        current_prompt = (expected["input"]["request"].get("observer_context_version")
                          in dq_iterative_context.SUPERVISED_OBSERVER_VERSIONS)
        interrogatives = [question["main_question"], *question["clarifications"]]
        if interrogatives != [projection["main_question"], *projection["clarifications"]]:
            raise ValueError("El literal de la revisión diverge de la pregunta validada")
        scope = {
            "contract_version": QUESTION_REVIEW, "operation_id": operation["operation_id"],
            "round_sha256": canonical_sha256(projection), "projection": projection,
            "description_initial": payload["original"], "description_accumulated": payload["accumulated_description"],
            "previous_turns": dq_iterative_context.from_session(payload["original"], payload["history"])["turns"],
            "ground_truth_used": False,
        }
        quality = ("natural_spanish", "physical_environment", "related_to_main")
        if current_prompt:
            scope["interrogative_checks"] = list(quality)
            scope["images"] = [{key: row[key] for key in ("image_ref", "logical_path", "sha256")}
                               for row in expected["input"]["request"]["images"]]
        request_path, receipt_path = root / "question-review.request.json", root / "question-review.json"
        if not request_path.is_file():
            atomic(request_path, scope)
        if json.loads(request_path.read_bytes()) != scope:
            raise ValueError("La solicitud de revisión de pregunta diverge del contexto persistido")
        if not receipt_path.is_file():
            raise StagePending("awaiting_question_review", receipt_path)
        session.pop("pending", None)
        receipt_bytes = receipt_path.read_bytes()
        receipt = json.loads(receipt_bytes)
        verdicts = receipt["interrogatives"]
        if (receipt["review_request_sha256"] != blocks.digest(scope)
                or not isinstance(verdicts, list) or len(verdicts) != len(interrogatives)
                or any(row["question"] != literal or type(row["nonredundant"]) is not bool
                       or not all(isinstance(row[key], str) and row[key].strip() for key in ("requested_detail", "basis"))
                       for row, literal in zip(verdicts, interrogatives, strict=True))
                or receipt["checks"]["nonredundant"] is not all(row["nonredundant"] for row in verdicts)):
            raise ValueError("El recibo debe revisar por separado cada interrogativa literal")
        if current_prompt and (receipt.get("reviewer") != "Codex"
                               or any(type(row.get(key)) is not bool for row in verdicts for key in quality)):
            raise ValueError("El recibo de Codex debe evaluar la calidad de cada interrogativa")
        review = {"receipt_sha256": sha256(receipt_bytes).hexdigest()}
        try:
            confirm_flexible_review(projection, receipt)
        except DQPilotHostError as error:
            record["question_review"] = {**review, "status": "REJECTED"}
            raise StageStopped("INVALID_QUESTION", "La pregunta no superó la revisión dirigida") from error
        if current_prompt and not all(row[key] for row in verdicts for key in quality):
            record["question_review"] = {**review, "status": "REJECTED"}
            raise StageStopped("INVALID_QUESTION", "Una interrogativa incumple los criterios de calidad")
        record["question_review"] = {**review, "status": "ACCEPTED"}

    def advance(self, session: dict, event: Event):
        index = session["round"]
        turns = session["turns"]
        if len(session["queries"]) <= index:
            state = session["text_state"]
            last = turns[-1] if index else None
            literals = [blocks.literal_turn(" ".join([last["question"], *last["clarifications"]]),
                                            last["answer"])] if last else []
            arm = "flexible" if index else "common"
            units_only = bool(index and session.get("flexible_units_only"))
            request = blocks.cartographic_request(state, literals, arm=arm, units_only=units_only)
            payload = {"state": state, "turns": literals, "request": request}
            if units_only:
                pending_worker = next((row for row in session["workers"]
                                       if row["operation"]["stage"] == "text" and row["operation"]["round"] == index), None)
                if pending_worker:
                    input_sha = pending_worker["operation"]["input_sha256"]
                    for version in blocks.PREVIOUS_UNITS_PROMPT_VERSIONS:
                        if blocks.digest(payload) == input_sha:
                            break
                        payload["request"] = blocks.cartographic_request(
                            state, literals, arm=arm, units_only=True, units_prompt_version=version,
                        )
                    if blocks.digest(payload) != input_sha:
                        raise StageStopped("INVALID_TERMINAL", "Entrada textual sellada divergente")
            request = payload["request"]
            output = self.execute(session, event, "text", payload)
            try:
                proposal = blocks.cartographic_proposal(
                    state, literals, request, raw_output=output["raw_output"], producer=output["producer"],
                )
                if hasattr(self.workers, "review_text"):
                    session["status"] = "text"
                    operation = next(row["operation"] for row in reversed(session["workers"]) if
                                     row["operation"]["stage"] == "text" and row["operation"]["round"] == index)
                    review = self.workers.review_text(
                        operation, proposal, mode=session.get("admission_policy", admission.BOUNDED),
                        directed=directed_review_enabled(session),
                    )
                else:
                    review = output["review"]
                accepted = blocks.accept(state, proposal, review, arm=arm)
                query = self.workers.audit(accepted)
                session["text_proposals"].append({"proposal": proposal, "review": review})
                session["text_state"] = accepted
                session["queries"].append(query)
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                raise StageStopped("INVALID_TEXT", str(error)) from error
        query = session["queries"][index]
        if query["status"] != "READY_FOR_CT2L":
            raise StageStopped("BLOCKED_TEXT_BUDGET")
        previous = session["rankings"]
        if len(previous) <= index:
            ranking = self.execute(session, event, "retrieval", self.retrieval_payload(session))
            self.validate_ranking(ranking, session)
            if previous:
                initial = previous[0]["ranking"]
                if (ranking["gallery_id"] != initial["gallery_id"]
                        or {row["candidate_id"]: (row["lat"], row["lon"]) for row in ranking["results"]}
                        != {row["candidate_id"]: (row["lat"], row["lon"]) for row in initial["results"]}):
                    raise StageStopped("INVALID_RANKING")
            previous.append(self.ranking_checkpoint(session, query, ranking))
        ranking = previous[index]["ranking"]
        candidates = ranking["results"]
        dialogue_enabled = session.get("interactive_modules", {}).get("dialogue", True)
        if session.get("finish_requested") or not dialogue_enabled or index == MAX_ROUNDS:
            code = session.get("finish_requested") or ("MAX_ROUNDS" if dialogue_enabled else "DIALOGUE_DISABLED")
            self.finish_ranking(session, event, code)
            return
        panel_input = {"gallery_id": ranking["gallery_id"], "session_id": session["id"], "round": index,
                       "ranking_sha256": blocks.digest(ranking), "candidates": candidates[:PANEL_SIZE]}
        profile = session.get("visual_profile", "B")
        minimum = session.get("visual_minimum", PANEL_SIZE)
        if profile == ADAPTIVE_PROFILE:
            panel_input.update(visual_profile=profile, minimum_images=minimum)
        panel = self.question_panel(session, event, panel_input)
        self.validate_panel(panel, candidates[:PANEL_SIZE], session["source"], profile=profile, minimum=minimum)
        if len(session["panels"]) <= index:
            session["panels"].append({"round": index, "ranking_sha256": blocks.digest(ranking), **panel})
        question_input = {"panel": panel, "original": session["description"], "history": turns}
        if self.workers.source == "supervised" and hasattr(self.workers, "review_text"):
            question_input.update(ranking=ranking, accumulated_description=query["text"],
                                  ct2l_terminal_sha256=self.question_retrieval_hash(session))
        if version := session.get(f"q{index + 1}_continuation", {}).get("question_prompt_version"):
            question_input["question_prompt_version"] = version
        question = self.execute(session, event, "question", question_input)
        try:
            if not isinstance(question, dict):
                raise ValueError("resultado Flexible fuera de contrato")
            if question.get("kind", "question") != "question" or "reason" in question:
                raise ValueError("resultado de pregunta ambiguo")
            clarifications = question["clarifications"]
            main = question["main_question"]
            if (
                question.get("validated") is not True or question["panel_sha256"] != blocks.digest(panel)
                or not isinstance(clarifications, list) or len(clarifications) > 2
                or any(not isinstance(value, str) or not value.endswith("?") or value.count("?") != 1
                       for value in [main, *clarifications])
            ):
                raise ValueError("pregunta fuera de contrato")
            self.review_question(session, question_input, question)
        except (ValueError, KeyError, TypeError) as error:
            raise StageStopped("INVALID_QUESTION", str(error)) from error
        with self.lock:
            if event.is_set():
                raise StageStopped("CANCELLED")
            turns.append({"round": index + 1, "question": main, "clarifications": clarifications, "answer": None})
            self.transition(session, "awaiting_answer")

    def ranking_checkpoint(self, session, query, ranking):
        return {"round": session["round"], "query": query, "ranking": ranking,
                "reserve": ranking["results"][:session["reserve_size"]]}

    @staticmethod
    def validate_ranking(ranking: dict, session: dict):
        try:
            rows = ranking["results"]
            search_area = session["search_area"]
            identity = search_area.get("catalog_identity", {})
            expected_gallery = identity.get("gallery_id", "madrid-50m")
            boxes = [entry["bbox"] for entry in search_area["subregions"]] if "subregions" in search_area else [search_area["bbox"]]
            if (ranking["exhaustive"] is not True or len(rows) != ranking["candidate_count"]
                    or len(rows) < PANEL_SIZE or len({row["candidate_id"] for row in rows}) != len(rows)
                    or ranking["gallery_id"] != expected_gallery
                    or ("candidate_count" in identity and len(rows) != identity["candidate_count"])):
                raise ValueError("ranking incompleto")
            previous = float("inf")
            for rank, row in enumerate(rows, 1):
                score = row["score"]
                if (not isinstance(row["candidate_id"], str) or not row["candidate_id"]
                        or row["rank"] != rank or not isfinite(score) or score > previous
                        or not any(bounds["south"] <= row["lat"] <= bounds["north"]
                                   and bounds["west"] <= row["lon"] <= bounds["east"] for bounds in boxes)):
                    raise ValueError("fila de ranking inválida")
                previous = score
        except (KeyError, ValueError, TypeError) as error:
            raise StageStopped("INVALID_RANKING", str(error)) from error

    @staticmethod
    def validate_panel(panel: dict, candidates: list, source: str, *, profile="B", minimum=PANEL_SIZE):
        try:
            validate_visual_policy(profile, minimum)
            images = panel["images"]
            if (panel["profile"] != profile or len(candidates) != PANEL_SIZE
                    or not minimum <= len(images) <= PANEL_SIZE
                    or len(Counter(row["image_id"] for row in images)) != len(images)
                    or any(not 0 < max(row["width"], row["height"]) <= 560
                           or min(row["width"], row["height"]) <= 0
                           or source != "simulation" and row["source"] != "mapillary"
                           for row in images)):
                raise ValueError("panel B incompleto")
            if profile == ADAPTIVE_PROFILE:
                by_rank = {image["rank"]: image for image in images}
                coverage = []
                for candidate in candidates:
                    rank = candidate["rank"]
                    image = by_rank.get(rank)
                    if image and (image["candidate_id"] != candidate["candidate_id"]
                                  or image["logical_path"] != f"I{rank}.jpg"
                                  or image["association"] not in ("camera_inside_candidate", "camera_outside_view_compatible")):
                        raise ValueError("asociación visual adaptativa divergente")
                    coverage.append({
                        "rank": rank, "candidate_id": candidate["candidate_id"],
                        "visual_status": "available" if image else "unavailable",
                        "image_ref": f"I{rank}" if image else None,
                        "missing_reason": None if image else MISSING_REASON,
                        "association": image["association"] if image else None,
                    })
                if (panel["candidates"] != coverage or panel["candidate_count"] != PANEL_SIZE
                        or panel["image_count"] != len(images) or panel["minimum_images"] != minimum
                        or list(by_rank) != [row["rank"] for row in coverage if row["image_ref"]]
                        or any(len({image[key] for image in images}) != len(images) for key in ("sha256", "source_sha256"))):
                    raise ValueError("manifiesto adaptativo divergente")
            elif [row["candidate_id"] for row in images] != [row["candidate_id"] for row in candidates]:
                raise ValueError("candidatos del panel B divergentes")
        except (KeyError, ValueError, TypeError) as error:
            raise StageStopped("INCOMPLETE_PANEL", str(error)) from error

