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
import re
from threading import Event, RLock
from time import monotonic
from uuid import UUID, uuid4

from src.tfg_phase0 import dialogue_append_admission as admission
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0 import dq_iterative_context, dq_recovery_policy
from src.tfg_phase0.dialogue_continuity import PARTIAL_POLICY, PARTIAL_STOP
from src.tfg_phase0.dq_question_admission import same_question_literal
from src.tfg_phase0 import qwen_cartographic_normalization as textual
from src.tfg_phase0.pgx_supervisor_client import verify_terminal
from src.tfg_phase0.pgx_supervisor_dispatch import Denied, bounded_file, valid_sha

# Public imports shared by the existing application and FreeText entry points.
from .dialogue_application_sessions import (
    DialogueSessionService as DialogueSessionService,
    DialogueUnavailable as DialogueUnavailable,
    atomic_write as atomic_write,
    canonical as canonical,
    sha256_file as sha256_file,
)
from .dialogue_panel import ADAPTIVE_PROFILE, MISSING_REASON, validate_visual_policy
from .dialogue_workers import MAX_ROUNDS, PANEL_SIZE, PROFILE, StagePending, StageStopped, operation_for

ACTIVE = {"queued", "text", "retrieval", "panel", "question", "osm", "vlm", "cancelling"}
WAITING = {"awaiting_authorization", "awaiting_text_review", "awaiting_question_review"}
TERMINAL = {"completed", "cancelled", "stopped"}
HISTORICAL_QUESTION_POLICY = "historical-question-fallback-v1"
QUESTION_REVIEW = "dq-flexible-directed-question-review-v1"
TEXT_ADMISSION_STOPS = frozenset({"TEXT_UNVERIFIED", "INVALID_TEXT"})
PANEL_REFERENCE = re.compile(
    r"\b(?:en|de|según) (?:la|esta|esa|las|estas|esas) (?:fotos?|fotografías?|imagen|imágenes|vistas?|panel)\b"
    r"|\b(?:foto|imagen|candidato|panel)\s+(?:[IC]?\d+|anterior|siguiente)\b",
    re.IGNORECASE,
)


def directed_review_enabled(session):
    """Reconoce importaciones y sesiones de desarrollo con revisión explícita."""
    return (session.get("checkpoint_import", {}).get("question_review") == QUESTION_REVIEW
            or session.get("question_review_policy") == QUESTION_REVIEW)


def flexible_review_verdict(scope, receipt):
    """Valida una decisión externa sobre el literal y el panel exactos de la ronda."""
    projection = scope["projection"]
    questions = [projection["main_question"], *projection["clarifications"]]
    verdicts, checks = receipt["interrogatives"], receipt["checks"]
    fields = ("natural_spanish", "physical_environment", "related_to_main", "nonredundant")
    if (scope["ground_truth_used"] is not False or receipt.get("ground_truth_used") is not False
            or receipt.get("reviewer") != "Codex" or receipt["review_request_sha256"] != blocks.digest(scope)
            or receipt.get("round_sha256") != scope["round_sha256"]
            or scope["round_sha256"] != blocks.digest(projection)
            or not isinstance(verdicts, list) or len(verdicts) != len(questions)
            or any(row["question"] != literal or any(type(row.get(key)) is not bool for key in fields)
                   or not all(isinstance(row[key], str) and row[key].strip() for key in ("requested_detail", "basis"))
                   for row, literal in zip(verdicts, questions, strict=True))
            or checks["nonredundant"] is not all(row["nonredundant"] for row in verdicts)):
        raise ValueError("La revisión flexible carece de una vinculación válida")
    level, reasons = dq_recovery_policy.admission_level(
        checks, physical_environment=verdicts[0]["physical_environment"], single_question=len(questions) == 1,
    )
    if (scope.get("admission_policy") in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS
            and not verdicts[0]["natural_spanish"]):
        return "C", [*reasons, "natural_spanish"]
    return level, reasons


def reject_repeated_question(record, question, previous_turns, **binding):
    for turn in previous_turns:
        for prior in (turn["question"], *turn["clarifications"]):
            if same_question_literal(question, prior):
                record["question_repetition"] = {
                    **binding, "prior_round": turn["round"], "prior_literal_sha256": blocks.text_digest(prior),
                    "comparison": "normalización y equivalencias de tipo, posesión y visibilidad",
                }
                if dq_recovery_policy.valid_rejected_question(question):
                    record["question_review"] = {"status": "REJECTED", "review_issue": "nonredundant",
                                                 "rejected_literal": question, "source": "question_repetition"}
                raise StageStopped("INVALID_QUESTION", "La pregunta principal repite una anterior")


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


def refinement_condition(name, stage, worker):
    """Compara el veredicto de evidencia con los terminales de los workers."""
    fallback = stage["fallback"]
    telemetry = worker["terminal"]["telemetry"]
    if name == "osm":
        failed = (fallback == "extraction_worker_failed" or telemetry.get("status", "SUCCEEDED") != "SUCCEEDED")
        return "technical_failure" if failed else "no_effect" if fallback else "applied"
    evidence = stage["evidence"]
    if (any(row["status"] != "SUCCEEDED" for row in telemetry["visual_workers"])
            or any(row["status"] not in {"SUCCEEDED", "SKIPPED_GEOMETRY", "SKIPPED_PRIVATE_EXCLUSION"}
                   for row in evidence["quality"].values())
            or any(evidence["physical_results"][task["task_id"]]["status"] != "valid"
                   for task in evidence["plan"]["physical"]["tasks"] if not task["policy_unverifiable"])
            or (fallback == "no_quality_admitted_view" and any(
                row.get("availability_reason") == "acquisition_error" and not row.get("available")
                for row in evidence["photography"].get("candidates", ())))):
        return "technical_failure"
    return {"no_quality_admitted_view": "coverage_missing"}.get(fallback, "no_effect" if fallback else "applied")


def atlas_release_verified(worker):
    terminal = worker.get("terminal")
    if not terminal or terminal["released"] is not True:
        return False
    telemetry = terminal["telemetry"]
    receipt = telemetry.get("supervisor_terminal")
    if (not valid_sha(telemetry.get("pgx_authority_sha256")) or not isinstance(receipt, dict)
            or receipt.get("status") != terminal["status"] or terminal["status"] != worker["status"]
            or any(terminal.get(key) != value for key, value in worker["operation"].items())):
        return False
    key = receipt.get("operation_sha256")
    if not valid_sha(key):
        return False
    try:
        verify_terminal(receipt, key)
    except Denied:
        return False
    return True


def osm_no_inference_fallback(session, worker):
    operation = worker["operation"]
    terminal = worker.get("terminal") or {}
    telemetry = terminal.get("telemetry", {})
    result = terminal.get("result") or {}
    reason = result.get("fallback")
    evidence = result.get("evidence") or {}
    expected_status = {"f53_coverage_blocked": "coverage_blocked", "no_effective_osm_signal": "admitted"}
    if (operation["stage"] != "osm" or worker["status"] != terminal.get("status")
            or terminal.get("status") != "SUCCEEDED" or terminal.get("released") is not True
            or any(terminal.get(key) != value for key, value in operation.items())
            or type(telemetry.get("f53_model_calls")) is not int or telemetry["f53_model_calls"] != 0
            or "supervisor_terminal" in telemetry or "pgx_authority_sha256" in telemetry
            or session["status"] != "completed" or not session["rankings"]
            or (session.get("refinement") or {}).get("osm") != result
            or reason not in expected_status or evidence.get("f53_status") != expected_status[reason]
            or "selection_sha256" not in evidence or evidence["selection_sha256"] is not None):
        return None
    reserve = [row["candidate_id"] for row in session["rankings"][-1]["reserve"]]
    scores = result["scores"]
    if (list(result["candidate_order"]) != reserve or scores.keys() != set(reserve)
            or any(row["osm_adjustment"] != 0 or row["rank_delta"] != 0 for row in scores.values())):
        return None
    if not session["interactive_modules"]["vlm"]:
        final = (session.get("final_ranking") or {}).get("results", [])
        if [row["candidate_id"] for row in final] != reserve[:PANEL_SIZE]:
            return None
    return reason


def vlm_no_inference_fallback(session, worker):
    terminal = worker.get("terminal", {})
    telemetry = terminal.get("telemetry", {})
    result = terminal.get("result") or {}
    reason = result.get("fallback")
    refinement = session.get("refinement") or {}
    if (worker["operation"]["stage"] != "vlm" or worker["status"] != "SUCCEEDED"
            or terminal.get("status") != "SUCCEEDED" or terminal.get("released") is not True
            or telemetry.get("visual_workers") != [] or "supervisor_terminal" in telemetry
            or "pgx_authority_sha256" in telemetry or session["status"] != "completed"
            or reason not in {"no_admitted_visual_claim", "no_quality_admitted_view"}
            or refinement.get("vlm") != result or not session["rankings"]):
        return None
    evidence = result["evidence"]
    claims = evidence["plan"]["claims"]
    if (reason == "no_admitted_visual_claim" and claims != []
            or reason == "no_quality_admitted_view" and (not claims or not evidence["photography"].get("candidates"))
            or evidence["plan"]["physical"]["tasks"] != [] or evidence["physical_results"] != {}
            or any(row["status"] not in {"SKIPPED_GEOMETRY", "SKIPPED_PRIVATE_EXCLUSION"}
                   for row in evidence["quality"].values())
            or refinement_condition("vlm", result, worker) == "technical_failure"):
        return None
    osm = refinement.get("osm")
    prior = list(osm["candidate_order"]) if osm is not None else [
        row["candidate_id"] for row in session["rankings"][-1]["reserve"]
    ]
    final = [row["candidate_id"] for row in (session.get("final_ranking") or {}).get("results", [])]
    return reason if list(result["candidate_order"]) == prior and final == prior[:PANEL_SIZE] else None


def public_question_recoveries(session):
    attempts = []
    for entries in session.get("question_recoveries", {}).values():
        for entry in entries:
            worker = entry["attempt"]
            operation = worker["operation"]
            attempts.append({
                "operation_id": operation["operation_id"], "session_id": operation["session_id"],
                "stage": operation["stage"], "round": operation["round"], "status": worker["status"],
                "category": entry["category"], "code": entry["code"],
                "released": worker.get("terminal", {}).get("released") is True,
                "atlas_release_verified": atlas_release_verified(worker),
            })
            if level := worker.get("question_admission", {}).get("level"):
                attempts[-1]["admission_level"] = level
    return attempts


def partial_dialogue_receipt(session):
    """Liga los dos rechazos liberados y el checkpoint que podrá refinarse."""
    index = session["round"]
    if (session.get("dialogue_continuation_policy") != PARTIAL_POLICY
            or session.get("question_policy") not in dq_recovery_policy.FLEXIBLE_VERSIONS
            or session.get("interactive_modules", {}).get("dialogue") is not True
            or not 0 <= index < MAX_ROUNDS or len(session["rankings"]) != index + 1
            or len(session["turns"]) != index
            or any(not row["answer"] or row["round"] != number
                   for number, row in enumerate(session["turns"], 1))):
        return None
    latest = session["rankings"][-1]
    if latest["round"] != index or latest["query"]["status"] != "READY_FOR_CT2L":
        return None
    attempts = session.get("question_recoveries", {}).get(str(index), [])
    if len(attempts) != dq_recovery_policy.MAX_GENERATIONS:
        return None
    receipt = {"policy": PARTIAL_POLICY, "cause": dq_recovery_policy.TECHNICAL_END,
               "completed_rounds": index, "exhausted_round": index + 1,
               "checkpoint_sha256": blocks.digest(latest), "attempts": []}
    owner = session.get("prefix_reuse", {}).get("base_session_id", session["id"])
    seen = set()
    for number, row in enumerate(attempts, 1):
        worker = row["attempt"]
        operation, terminal = worker["operation"], worker.get("terminal", {})
        category = dq_recovery_policy.recovery_category(row["code"], released=terminal.get("released"))
        operation_id = operation["operation_id"]
        if (category is None or category != row["category"] or operation_id in seen
                or (operation["session_id"], operation["round"], operation["stage"]) != (owner, index, "question")
                or terminal.get("status") != worker["status"]
                or terminal.get("status") not in {"SUCCEEDED", row["code"]}
                or (category == "computational" and terminal["status"] != row["code"])
                or any(terminal.get(key) != value for key, value in operation.items())):
            return None
        seen.add(operation_id)
        receipt["attempts"].append({
            "attempt": number, "category": category, "code": row["code"],
            "reasons": worker.get("question_admission", {}).get("reasons", []),
            "terminal_sha256": blocks.digest(terminal),
        })
    return receipt


def public(session: dict) -> dict:
    view = {key: session[key] for key in
            ("id", "mode", "source", "description", "status", "round", "stop_code")}
    view.update(max_rounds=MAX_ROUNDS, revision=len(session["events"]),
                completed_rounds=session["rankings"][-1]["round"] if session["rankings"] else 0)
    if continuation := session.get("dialogue_continuation"):
        view["dialogue_continuation"] = continuation
    if modules := session.get("interactive_modules"):
        view["interactive_modules"] = modules
        records = {row["operation"]["stage"]: row for row in session["workers"]}
        states = {}
        for name in ("osm", "vlm"):
            record = records.get(name, {})
            status = record.get("status", "pending") if modules[name] else "disabled"
            if status == "SUCCEEDED":
                terminal = record["terminal"]
                result = terminal["result"]
                status = "fallback" if result["fallback"] else "completed"
                if name == "osm" or "visual_workers" in terminal.get("telemetry", {}):
                    condition = refinement_condition(name, result, record)
                    if condition in {"technical_failure", "coverage_missing"}:
                        status = condition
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
        if session["stop_code"] == dq_recovery_policy.TECHNICAL_END:
            view["technical_ranking"] = session["technical_ranking"]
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
        if session["stop_code"] in {"INCOMPLETE_PANEL", dq_recovery_policy.INSUFFICIENT_PANEL} and session["workers"]:
            panel = session["workers"][-1]
            coverage = (panel.get("terminal") or {}).get("telemetry", {}).get("panel_coverage")
            fields = ("available", "minimum", "technical_acquisition")
            if panel["operation"]["stage"] == "panel" and coverage and set(fields) <= coverage.keys():
                view["panel_coverage"] = {key: coverage[key] for key in fields}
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
        view["question_recovery_attempts"] = public_question_recoveries(session)
        if session.get("question_policy") in dq_recovery_policy.FLEXIBLE_VERSIONS:
            view["question_policy"] = session["question_policy"]
            view["question_admissions"] = [
                {"round": worker["operation"]["round"] + 1, **worker["question_admission"]}
                for worker in session["workers"] if "question_admission" in worker
            ]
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
                if atlas_release_verified(worker):
                    item["atlas_release_verified"] = True
                elif fallback := (osm_no_inference_fallback(session, worker)
                                  or vlm_no_inference_fallback(session, worker)):
                    item["no_inference_fallback"] = fallback
                if worker["operation"]["stage"] == "retrieval" and terminal["released"]:
                    native = terminal["telemetry"].get("supervisor_terminal") or {}
                    profile = (terminal.get("result") or {}).get("runtime_profile")
                    if profile is None and native.get("status") == "SUCCEEDED" and native.get("release_verified") is True:
                        profile = native.get("runtime_profile")
                    if worker["status"] == "SUCCEEDED" and isinstance(profile, dict):
                        item["retrieval_profile"] = {key: profile[key] for key in ("device", "dtype", "threads")
                                                     if key in profile}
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
                 admission_policy: str = admission.BOUNDED, read_only: bool = False):
        validate_visual_policy(visual_profile, visual_minimum)
        self.visual_profile, self.visual_minimum = visual_profile, visual_minimum
        if reserve_size < PANEL_SIZE:
            raise ValueError("La reserva de DialogueVPR debe admitir al menos diez candidatos")
        self.root, self.workers, self.area, self.reserve_size = root, workers, area, reserve_size
        if admission_policy not in admission.MODES:
            raise ValueError("Política de admisión de DialogueVPR desconocida")
        self.admission_policy = admission_policy
        self.read_only = read_only
        self.lock = RLock()
        self.cancellations: dict[str, Event] = {}
        self._idle_snapshots: dict[Path, tuple[int, int, int]] = {}
        self.stage_window_open = None
        if self.read_only:
            return
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.owner = (root / ".service.lock").open("a")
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
        if self.read_only:
            return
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
        if self.read_only:
            raise Conflict("El expediente histórico está disponible en modo de lectura.")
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
            if (session["status"] == "awaiting_authorization" or directed_review_enabled(session)
                    or (session["status"] == "awaiting_question_review"
                        and session.get("question_policy") in dq_recovery_policy.FLEXIBLE_VERSIONS)):
                if not Path(session["pending"]["ready_file"]).is_file():
                    return False
            else:
                # Las pausas de revisión ordinarias ya grabadas retoman el terminal local.
                session.pop("pending", None)
            self.enqueue(session)
            return True
        return False

    def protected_dispatch_to_resume(self, session):
        """Identifica la operación protegida que admite reanudación. Requiere el lock."""
        if (session["status"] != "stopped" or session.get("stop_code") != "WORKER_INTERRUPTED"
                or session["source"] != self.workers.source or session["id"] in self.cancellations
                or not session["workers"] or any(event.get("status") == "cancelling" for event in session["events"])):
            return None
        from .dialogue_pgx import PGXWorkerPort

        record = session["workers"][-1]
        operation = record["operation"]
        terminal = record.get("terminal")
        interrupted = (record["status"] == "interrupted"
                       and ("reason" not in record or record.get("transport_interrupted") is True))
        released = record["status"] == "SUCCEEDED" and terminal and terminal["released"] is True
        port = getattr(self.workers, "ports", {}).get(operation["stage"])
        if operation["stage"] in PGXWorkerPort.refinement_stages:
            dispatch = getattr(self.workers, "protected_refinement_dispatch", None)
            candidate = getattr(dispatch, "__self__", None)
            if (isinstance(candidate, PGXWorkerPort)
                    and PGXWorkerPort.refinement_stages[operation["stage"]] in candidate.refinement_profiles):
                port = candidate
        if not isinstance(port, PGXWorkerPort) or record.get("protected_resume") or not (interrupted or released):
            return None
        return record

    def resume_protected_dispatch(self, session):
        """Coteja una etapa interrumpida por su operación persistida. Requiere el lock."""
        if (self.stage_window_open is not None and not self.stage_window_open()
                or (record := self.protected_dispatch_to_resume(session)) is None):
            return False
        record["protected_resume"] = {"previous_status": record["status"],
                                      "previous_stop_detail": session.pop("stop_detail", None)}
        self.enqueue(session)
        return True

    def resume_dialogue_continuation(self, session):
        """Completa un cierre interrumpido entre el agotamiento y el refinamiento."""
        records = session["workers"]
        if (session["status"] != "stopped" or session.get("stop_code") != "WORKER_INTERRUPTED"
                or session["source"] != self.workers.source or session["id"] in self.cancellations
                or session.get("dialogue_continuation_resume") or not records
                or records[-1]["operation"]["stage"] != "panel"
                or records[-1].get("terminal", {}).get("released") is not True
                or any(event["status"] == "cancelling" for event in session["events"])
                or (receipt := partial_dialogue_receipt(session)) is None
                or session.get("dialogue_continuation", receipt) != receipt):
            return False
        session["dialogue_continuation"] = receipt
        session["dialogue_continuation_resume"] = {"previous_stop_code": session["stop_code"]}
        self.enqueue(session)
        return True

    def resume_pending(self):
        if self.read_only:
            return
        with self.lock:
            paths = list(self.root.glob("*.json"))
            current_paths = set(paths)
            self._idle_snapshots = {path: identity for path, identity in self._idle_snapshots.items()
                                    if path in current_paths}
            for path in paths:
                if path.stem in self.cancellations:
                    continue
                try:
                    info = path.stat()
                    identity = (info.st_ino, info.st_mtime_ns, info.st_size)
                    if self._idle_snapshots.get(path) == identity:
                        continue
                    session = self.load(path.stem)
                except FileNotFoundError:
                    continue
                if session["status"] in {"completed", "cancelled", "awaiting_answer"}:
                    self._idle_snapshots[path] = identity
                    continue
                self._idle_snapshots.pop(path, None)
                if session["source"] != self.workers.source:
                    continue
                if (self.resume_waiting(session) or self.resume_protected_dispatch(session)
                        or self.resume_dialogue_continuation(session)):
                    continue
                if session.get("cartographic_fidelity"):
                    records = session["workers"]
                    last = records[-1] if records else {}
                    terminal = last.get("terminal", {})
                    if session["status"] != "stopped":
                        continue
                    stop_code = session.get("stop_code")
                    if stop_code in TEXT_ADMISSION_STOPS:
                        if last and session["round"] > 0 and not getattr(self.workers, "protected_dispatch", False):
                            if self.stage_window_open is not None and not self.stage_window_open():
                                continue
                            try:
                                self.readmit_contextual_text(session)
                            except Conflict:
                                pass
                            else:
                                continue
                        self._idle_snapshots[path] = identity
                    elif (stop_code == "WORKER_INTERRUPTED"
                          and ("protected_resume" in last or "released_resume" in last)):
                        self._idle_snapshots[path] = identity
                    elif (stop_code == "WORKER_INTERRUPTED"
                            and terminal.get("released") is True and terminal.get("status") == "SUCCEEDED"
                            and getattr(self.workers, "cartographic_fidelity", False)
                            and (self.stage_window_open is None or self.stage_window_open())):
                        last["released_resume"] = {"previous_stop_detail": session.pop("stop_detail", None)}
                        self.enqueue(session)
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
        if self.read_only:
            raise Conflict("El expediente histórico está disponible en modo de lectura.")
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
        if getattr(self.workers, "cartographic_fidelity", False):
            session["cartographic_fidelity"] = textual.ADMISSION
            prompt_version = getattr(self.workers, "qwen_units_prompt_version", None)
            if prompt_version in {blocks.SEGMENTED_UNITS_PROMPT_VERSION, blocks.GROUNDED_UNITS_PROMPT_VERSION}:
                session["qwen_units_prompt_version"] = prompt_version
        policy = getattr(self.workers, "question_recovery_policy", None)
        if self.visual_profile == ADAPTIVE_PROFILE and policy in dq_recovery_policy.VERSIONS:
            session["question_policy"] = policy
            if interactive_modules and interactive_modules["dialogue"] and policy in dq_recovery_policy.FLEXIBLE_VERSIONS:
                session["dialogue_continuation_policy"] = PARTIAL_POLICY
        return session

    def _start(self, session_id, description, mode, *, interactive_modules):
        if self.read_only:
            raise Conflict("El expediente histórico está disponible en modo de lectura.")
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

    def new_operation(self, session, name, payload):
        return operation_for(session["id"], name, session["round"], session["source"], payload)

    def execute(self, session: dict, event: Event, name: str, payload: dict) -> dict:
        record = next((row for row in reversed(session["workers"]) if
                       (row["operation"]["round"], row["operation"]["stage"]) == (session["round"], name)), None)
        with self.lock:
            if event.is_set():
                raise StageStopped("CANCELLED")
            if record and "terminal" in record:
                if session.get("cartographic_fidelity") and record["operation"]["input_sha256"] != blocks.digest(payload):
                    raise StageStopped("INVALID_TERMINAL", "Entrada distinta a la del terminal liberado")
                return self.workers.validate(record["operation"], record["terminal"])
            if self.stage_window_open is not None and not self.stage_window_open():
                raise StagePending("awaiting_execution_window", None, stage=name)
            if record is None:
                operation = self.new_operation(session, name, payload)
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
            started = monotonic()
            terminal = self.workers.execute(operation, payload, event)
        except StagePending as pause:
            record["status"] = pause.status
            if pause.status == "awaiting_authorization":
                if pause.approval_scope is not None:
                    record["approval_scope"] = pause.approval_scope
                else:
                    scope = pause.ready_file.with_name("authorization.request.json")
                    record["approval_scope"] = json.loads(scope.read_text())
            raise
        except Exception as error:
            with self.lock:
                self.sync_cancellation(session)
                record.update(status="interrupted", reason=str(error))
                if name == "question":
                    record["launch_wall_seconds"] = monotonic() - started
                if isinstance(error, (TimeoutError, ConnectionError)):
                    record["transport_interrupted"] = True
                self.save(session)
            raise StageStopped("WORKER_INTERRUPTED") from error
        with self.lock:
            self.sync_cancellation(session)
            record.update(status=terminal["status"], terminal=terminal)
            if name == "question":
                record["launch_wall_seconds"] = monotonic() - started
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
                    if (code == "INCOMPLETE_PANEL" and session["round"] == 0
                            and session.get("question_policy") in dq_recovery_policy.VERSIONS):
                        terminal = session["workers"][-1].get("terminal", {})
                        coverage = terminal.get("telemetry", {}).get("panel_coverage", {})
                        if (terminal.get("stage") == "panel" and terminal.get("released") is True
                                and coverage.get("technical_acquisition") is False
                                and type(coverage.get("available")) is int
                                and 0 <= coverage["available"] < self.visual_minimum):
                            code = dq_recovery_policy.INSUFFICIENT_PANEL
                    self.transition(session, "stopped", code)
        finally:
            with self.lock:
                if self.cancellations.get(session_id) is event:
                    self.cancellations.pop(session_id)

    def retrieval_payload(self, session: dict) -> dict:
        index = session["round"]
        query = session["queries"][index]
        payload = {"query": query, "reserve_size": session["reserve_size"]}
        if self.workers.source == "supervised" and (
            hasattr(self.workers, "review_text") or session.get("cartographic_fidelity")
        ):
            text = next(row["terminal"] for row in reversed(session["workers"]) if
                        row["operation"]["stage"] == "text" and row["operation"]["round"] == index)
            payload.update(qwen_terminal_sha256=blocks.digest(text["telemetry"]["supervisor_terminal"]),
                           interpretation_sha256=blocks.digest(session["text_proposals"][index]),
                           description_sha256=session["text_state"]["original"]["sha256"])
        if session.get("cartographic_fidelity"):
            record = next(row for row in session["workers"] if
                          row["operation"]["stage"] == "text" and row["operation"]["round"] == index)
            output = self.workers.validate(record["operation"], record["terminal"])
            interpretation = session["text_proposals"][index]
            receipt = session["text_admissions"][str(index)]
            current = session["text_state"]["events"][index]
            if (interpretation["review"]["admission"] != textual.ADMISSION
                    or current["review"] != interpretation["review"]
                    or current["proposal"] != interpretation["proposal"]
                    or query["state_sha256"] != blocks.digest(session["text_state"])
                    or query["text"] != " ".join(blocks.active_units(session["text_state"]).values())
                    or output["raw_output"] != receipt["raw_output"]
                    or interpretation["proposal"]["origin"]["native_output_sha256"] != blocks.text_digest(receipt["raw_output"])
                    or receipt["admitted_units"] != [
                        unit["text"] for unit in current["proposal"]["output"][0]["units"]
                    ]):
                raise StageStopped("INVALID_TEXT", "El cotejo textual del checkpoint no corresponde a la consulta")
            payload["text_admission_sha256"] = blocks.digest(receipt)
        return payload

    @staticmethod
    def contextual_assessment(payload, output):
        raw = output["raw_output"]
        try:
            return textual.assess_verified(payload, raw, output.get("format_proof", {}))
        except (ValueError, KeyError, TypeError) as error:
            return {"raw_output": raw, "admitted_units": None, "final_verdict": textual.UNAVAILABLE,
                    "structural": {"decision": "reject", "detail": str(error)}}

    @staticmethod
    def contextual_proposal(payload, output, result):
        state, turns, request = (payload[key] for key in ("state", "turns", "request"))
        raw = output["raw_output"]
        verdict = result["final_verdict"]
        if result["admitted_units"] is None:
            errors = {"lack_of_coverage": "TEXT_UNVERIFIED", "ambiguity": "TEXT_CLARIFICATION_NEEDED",
                      "contradiction": "TEXT_CONFLICT"}
            raise StageStopped(errors.get(verdict["category"], "INVALID_TEXT"), verdict.get("reason", "INVALID_TEXT"))
        if verdict["decision"] == "keep_previous" and result["admitted_units"]:
            raise StageStopped("INVALID_TEXT", "Un turno redundante requiere el array vacío")
        proposal = blocks.cartographic_proposal(state, turns, request,
                                               raw_output=result["corrected_output"] or raw,
                                               producer=output["producer"])
        proposal["origin"]["native_output_sha256"] = blocks.text_digest(raw)
        history, active = blocks._replay(state)
        review = textual.review(proposal, active, state["original"]["literal"], history)
        if (review["verdict"] != verdict or review["decision"] != "admitted"
                or [unit["text"] for unit in proposal["output"][0]["units"]] != result["admitted_units"]):
            raise StageStopped("INVALID_TEXT", "La proyección diverge del recibo semántico")
        return proposal, review

    def contextual_text(self, session, payload, output):
        result = self.contextual_assessment(payload, output)
        index = str(session["round"])
        receipts = session.setdefault("text_admissions", {})
        if index not in receipts:
            receipts[index] = result
            self.save(session)
        elif receipts[index] != result:
            raise StageStopped("INVALID_TEXT", "Recibo semántico persistido divergente")
        return self.contextual_proposal(payload, output, result)

    def readmit_contextual_text(self, session):
        """Coteja y readmite el único terminal Qwen ya liberado para este turno."""
        from .dialogue_pgx import PGXWorkerPort

        sid, index = session["id"], session["round"]
        key = str(index)
        prior = session.get("text_admissions", {}).get(key, {})
        record = session["workers"][-1]
        operation = record["operation"]
        if (self.read_only or session["source"] != "supervised" or not session.get("cartographic_fidelity")
                or not getattr(self.workers, "cartographic_fidelity", False) or index not in (1, 2, 3)
                or len(session["queries"]) != index or len(session["rankings"]) != index
                or len(session["text_proposals"]) != index or len(session["turns"]) != index
                or (operation["session_id"], operation["stage"], operation["round"]) != (sid, "text", index)
                or sum(other["operation"]["stage"] == "text" and other["operation"]["round"] == index
                       for other in session["workers"]) != 1
                or key in session.get("text_readmissions", {})
                or "admitted_units" not in prior or prior["admitted_units"] is not None
                or prior.get("structural", {}).get("decision") != "accept"
                or prior.get("final_verdict", {}).get("reason") not in {
                    "UNVERIFIED", "SEMANTIC_MISMATCH", "DUPLICATE_OR_MIXED_TURN",
                }
                or (self.stage_window_open is not None and not self.stage_window_open())):
            raise Conflict("La sesión no acredita un rechazo semántico recuperable de Qwen.")
        try:
            payload = self.text_payload(session)
            terminal = record["terminal"]
            output = self.workers.validate(operation, terminal)
            if (blocks.digest(payload) != operation["input_sha256"] or record["status"] != "SUCCEEDED"
                    or terminal["released"] is not True or output["raw_output"] != prior["raw_output"]):
                raise ValueError("El texto, la entrada o la liberación difieren del checkpoint")
            native = terminal["telemetry"]["supervisor_terminal"]
            native_key = native["operation_sha256"]
            if not valid_sha(native_key):
                raise ValueError("La huella nativa de Qwen es inválida")
            port = self.workers.ports.get("text")
            if isinstance(port, PGXWorkerPort):
                ticket = port._ticket(operation)
                if (not atlas_release_verified(record) or native_key != ticket["operation_sha256"]
                        or ticket["authority_sha256"] != terminal["telemetry"]["pgx_authority_sha256"]):
                    raise ValueError("El ticket protegido difiere del terminal")
                projection = port.client.read_released(native, session_id=sid, operation_sha256=native_key)
                if port.project(operation, payload, projection) != output:
                    raise ValueError("La proyección protegida difiere del texto archivado")
                release_sha = native["release_sha256"]
            else:
                release_bytes = bounded_file(self.workers.lease.root / f"{native_key}.release.json", os.geteuid())
                release = json.loads(release_bytes)
                if (native["operation_id"] != operation["operation_id"] or native["stage"] != f"E{index}"
                        or native["component"] != "qwen" or native["status"] != "SUCCEEDED"
                        or native["ground_truth_used"] is not False
                        or any(native["release"].get(name) is not True for name in
                               ("verified", "policy_compliant", "cuda_released", "worker_released"))
                        or release["cgroup_state"] != "removed" or release["terminal_sha256"] != blocks.digest(native)
                        or release["lease"]["operation_sha256"] != native_key
                        or release["execution_id"] != native["process"]["execution_id"]
                        or output["raw_output"] != native["result"]["raw_output"]
                        or output["format_proof"] != native["result"]["format_proof"]
                        or output["producer"] != native["result"]["model"]["model_id"]):
                    raise ValueError("La liberación nativa difiere del terminal de Qwen")
                release_sha = sha256(release_bytes).hexdigest()
            result = self.contextual_assessment(payload, output)
            proposal, review = self.contextual_proposal(payload, output, result)
            self.append_text_query(session, proposal, review, payload["request"]["arm"])
        except (StagePending, StageStopped, ValueError, KeyError, TypeError, OSError, AttributeError) as error:
            raise Conflict("Qwen sigue sin una readmisión semántica y una liberación verificables.") from error
        session.setdefault("text_readmissions", {})[key] = {
            "previous_admission": prior,
            "previous_stop_code": session["stop_code"],
            "operation_id": operation["operation_id"],
            "terminal_sha256": blocks.digest(native),
            "release_sha256": release_sha,
        }
        session["text_admissions"][key] = result
        session.pop("stop_detail", None)
        self.enqueue(session)

    def append_text_query(self, session, proposal, review, arm):
        accepted = blocks.accept(session["text_state"], proposal, review, arm=arm)
        query = self.workers.audit(accepted)
        session["text_proposals"].append({"proposal": proposal, "review": review})
        session["text_state"] = accepted
        session["queries"].append(query)

    def question_panel(self, session, event, payload):
        return self.execute(session, event, "panel", payload)

    def question_retrieval_hash(self, session):
        retrieval = next(row["terminal"] for row in session["workers"]
                         if row["operation"]["stage"] == "retrieval"
                         and row["operation"]["round"] == session["round"])
        return blocks.digest(retrieval["telemetry"]["supervisor_terminal"])

    @staticmethod
    def local_question_review_projection(root, record, payload):
        from research.dq_pilot_flexible_v1 import DQPilotHostError, project_flexible_round

        operation = record["operation"]
        expected = json.loads((root / "pending.json").read_bytes())["expected"]
        telemetry = record["terminal"]["telemetry"]
        terminal = telemetry["supervisor_terminal"]
        native = terminal["result"]
        raw_bytes = (root / "execution/private/native-output.json").read_bytes()
        raw = json.loads(raw_bytes)
        request_sha = expected["input"]["request_sha256"]
        if (operation["input_sha256"] != blocks.digest(payload)
                or terminal["operation_sha256"] != blocks.digest(expected) or raw["request_sha256"] != request_sha):
            raise ValueError("La generación privada diverge de la pregunta supervisada")
        if payload.get("question_recovery") and (recovery := telemetry.get("literal_main_recovery")):
            if (blocks.text_digest(raw["raw_output"]) != recovery["native_output_sha256"]
                    or recovery["request_sha256"] != request_sha):
                raise ValueError("La recuperación literal corresponde a otra generación")
            projection = recovery["projection"]
        else:
            if (sha256(raw_bytes).hexdigest() != native["private_output_sha256"]
                    or native["request_sha256"] != request_sha
                    or blocks.text_digest(raw["raw_output"]) != native["raw_output_sha256"]):
                raise ValueError("La generación privada diverge de la pregunta supervisada")
            try:
                projection = project_flexible_round(raw["raw_output"], request=expected["input"]["request"],
                                                    request_sha256=request_sha)
            except DQPilotHostError as error:
                raise ValueError("La pregunta archivada diverge de la validación Flexible") from error
        request = expected["input"]["request"]
        version = request.get("observer_context_version")
        images = request["images"] if version in dq_iterative_context.SUPERVISED_OBSERVER_VERSIONS else ()
        return projection, version, images

    def review_question(self, session, payload, question):
        flexible = session.get("question_policy") in dq_recovery_policy.FLEXIBLE_VERSIONS
        if not flexible and not directed_review_enabled(session):
            return

        session["status"] = "question"
        record = session["workers"][-1]
        operation = record["operation"]
        root = self.workers.root / operation["operation_id"]
        if flexible and getattr(self.workers, "protected_dispatch", False):
            if not atlas_release_verified(record) or operation["input_sha256"] != blocks.digest(payload):
                raise StageStopped("INVALID_TERMINAL", "La proyección protegida no acredita la liberación y la entrada")
            terminal = record["terminal"]["telemetry"]["supervisor_terminal"]
            projection = {
                "main_question": question["main_question"], "clarifications": question["clarifications"],
                "native_terminal_sha256": terminal["terminal_sha256"],
                "panel_sha256": question["panel_sha256"],
            }
            version = payload["question_prompt_version"]
            images = [
                {"image_ref": f"I{row['rank']}", "logical_path": row["logical_path"], "sha256": row["sha256"]}
                for row in payload["panel"]["images"]
            ]
            root.mkdir(mode=0o700, exist_ok=True)
        else:
            projection, version, images = DialogueSessions.local_question_review_projection(root, record, payload)

        current_prompt = version in dq_iterative_context.SUPERVISED_OBSERVER_VERSIONS
        interrogatives = [question["main_question"], *question["clarifications"]]
        if interrogatives != [projection["main_question"], *projection["clarifications"]]:
            raise ValueError("El literal de la revisión diverge de la pregunta validada")
        scope = {
            "contract_version": QUESTION_REVIEW, "operation_id": operation["operation_id"],
            "round_sha256": blocks.digest(projection), "projection": projection,
            "description_initial": payload["original"],
            "description_accumulated": payload.get("accumulated_description") or session["queries"][session["round"]]["text"],
            "previous_turns": dq_iterative_context.from_session(payload["original"], payload["history"])["turns"],
            "ground_truth_used": False,
        }
        quality = ("natural_spanish", "physical_environment", "related_to_main")
        if flexible:
            scope["admission_policy"] = session["question_policy"]
        if current_prompt:
            scope["interrogative_checks"] = list(quality)
            scope["images"] = [{key: row[key] for key in ("image_ref", "logical_path", "sha256")}
                               for row in images]
        request_path, receipt_path = root / "question-review.request.json", root / "question-review.json"
        if scope.get("admission_policy") == dq_recovery_policy.CLAUSE_OBSERVATION_VERSION:
            rejections = payload["question_recovery"].get("previous_rejections", [])
            if rejections:
                scope["previously_rejected_questions"] = rejections
                reject_repeated_question(
                    record, interrogatives[0], [{"round": None, "question": literal, "clarifications": []}
                                                for literal in rejections],
                    round_sha256=scope["round_sha256"], source="rejected_in_previous_round",
                )
        if not request_path.is_file():
            if recovery := payload.get("question_recovery"):
                reject_repeated_question(record, interrogatives[0], scope["previous_turns"],
                                         round_sha256=scope["round_sha256"])
                if prior := recovery.get("rejected_question"):
                    reject_repeated_question(
                        record, interrogatives[0], [{"round": session["round"] + 1, "question": prior,
                                                    "clarifications": []}],
                        round_sha256=scope["round_sha256"], source="rejected_in_same_round",
                    )
        if session.get("question_policy") in dq_recovery_policy.GROUNDED_FLEXIBLE_VERSIONS:
            issue, anchors = dq_iterative_context.grounded_question_findings(
                interrogatives[0], scope["description_initial"], scope["previous_turns"],
                directed=session.get("question_policy") in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS,
            )
            if issue:
                record["question_admission"] = {"level": "C", "reasons": [issue]}
                record["question_review"] = {
                    "status": "REJECTED", "review_issue": issue, "rejected_literal": interrogatives[0],
                    "round_sha256": scope["round_sha256"], "source": "question_structure",
                }
                raise StageStopped("INVALID_QUESTION", "La pregunta no supera los criterios de validez")
            if anchors:
                scope["referents_without_literal_support"] = anchors
        if not request_path.is_file():
            atomic(request_path, scope)
        if json.loads(request_path.read_bytes()) != scope:
            raise ValueError("La solicitud de revisión de pregunta diverge del contexto persistido")
        if not receipt_path.is_file():
            raise StagePending("awaiting_question_review", receipt_path)
        session.pop("pending", None)
        receipt_bytes = receipt_path.read_bytes()
        receipt = json.loads(receipt_bytes)
        review = {"receipt_sha256": sha256(receipt_bytes).hexdigest()}
        recovery_policy = payload.get("question_recovery")
        if flexible:
            if not current_prompt:
                raise StageStopped("INVALID_TERMINAL", "La revisión flexible carece de una vinculación válida")
            try:
                level, failures = flexible_review_verdict(scope, receipt)
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                raise StageStopped("INVALID_TERMINAL", str(error)) from error
            record["question_admission"] = {"level": level, "reasons": failures}
            status = "REJECTED" if failures else "ACCEPTED"
            record["question_review"] = {**review, "status": status}
            if failures:
                record["question_review"]["review_issue"] = failures[0]
                if dq_recovery_policy.valid_rejected_question(interrogatives[0]):
                    record["question_review"]["rejected_literal"] = interrogatives[0]
                raise StageStopped("INVALID_QUESTION", "La pregunta no superó la revisión de validez")
            return []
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
        from research.dq_pilot_flexible_v1 import DQPilotHostError, confirm_flexible_review

        try:
            confirm_flexible_review(projection, receipt)
        except DQPilotHostError as error:
            if (recovery_policy and current_prompt and receipt.get("round_sha256") == scope["round_sha256"]
                    and verdicts[0]["physical_environment"] and verdicts[0]["nonredundant"]):
                from src.tfg_phase0.dq_question_admission import confirm_literal_main_review

                try:
                    retain_main = confirm_literal_main_review(projection, receipt, confirm_flexible_review)
                except DQPilotHostError:
                    retain_main = False
                if retain_main:
                    record["question_review"] = {**review, "status": "ACCEPTED",
                                                 "discarded_clarifications": interrogatives[1:]}
                    return []
            record["question_review"] = {**review, "status": "REJECTED"}
            if (recovery_policy and recovery_policy["version"] == dq_recovery_policy.WITNESS_VERSION
                    and current_prompt and receipt.get("round_sha256") == scope["round_sha256"]
                    and receipt.get("ground_truth_used") is False):
                issue = next((key for key in dq_recovery_policy.REVIEW_RETRY_HINTS
                              if receipt["checks"].get(key) is False), None)
                if issue:
                    record["question_review"]["review_issue"] = issue
                    if len(interrogatives) == 1 and dq_recovery_policy.valid_rejected_question(interrogatives[0]):
                        record["question_review"]["rejected_literal"] = interrogatives[0]
            raise StageStopped("INVALID_QUESTION", "La pregunta no superó la revisión dirigida") from error
        mandatory = quality if not recovery_policy else ("physical_environment", "related_to_main")
        if current_prompt and not all(row[key] for row in verdicts for key in mandatory):
            if (recovery_policy and len(verdicts) > 1
                    and all(verdicts[0][key] for key in mandatory)):
                retained = [row["question"] for row in verdicts[1:]
                            if all(row[key] for key in mandatory) and not PANEL_REFERENCE.search(row["question"])]
                record["question_review"] = {**review, "status": "ACCEPTED",
                                             "discarded_clarifications": [q for q in interrogatives[1:] if q not in retained]}
                return retained
            record["question_review"] = {**review, "status": "REJECTED"}
            raise StageStopped("INVALID_QUESTION", "Una interrogativa incumple los criterios de calidad")
        record["question_review"] = {**review, "status": "ACCEPTED"}

    def generate_question(self, session, event, payload):
        policy = session.get("question_policy")
        if policy not in dq_recovery_policy.VERSIONS:
            return self.validated_question(session, event, payload)

        retries = session.setdefault("question_recoveries", {})
        index = str(session["round"])
        previous = retries.get(index, [])
        while len(previous) < dq_recovery_policy.MAX_GENERATIONS:
            recovery = {"version": policy, "retry": previous[-1]["category"] if previous else None}
            if policy == dq_recovery_policy.CLAUSE_OBSERVATION_VERSION:
                rejections = [review["rejected_literal"]
                              for key, failed in retries.items() if int(key) < session["round"]
                              for item in failed if item["category"] == "semantic"
                              if (review := item["attempt"].get("question_review", {})).get("status") == "REJECTED"
                              and dq_recovery_policy.valid_rejected_question(review.get("rejected_literal"))]
                if rejections:
                    recovery["previous_rejections"] = rejections
                spans = []
                for key, receipt in session.get("text_admissions", {}).items():
                    turn = int(key)
                    if turn > session["round"] or receipt.get("admitted_units") is None:
                        continue
                    for clause in receipt["final_verdict"].get("grounded_clauses", ()):
                        a, b = clause["source_span"]
                        literal = payload["history"][turn - 1]["answer"] if turn else payload["original"]
                        if not 0 <= a < b <= len(literal) or clause["source"] != literal[a:b]:
                            raise StageStopped("INVALID_TEXT", "La cláusula de Qwen diverge del testimonio")
                        if [turn, a, b] not in spans:
                            spans.append([turn, a, b])
                if spans:
                    recovery["admitted_spans"] = spans
            if recovery["retry"] == "semantic" and policy in (
                    dq_recovery_policy.WITNESS_VERSION, *dq_recovery_policy.FLEXIBLE_VERSIONS):
                review = previous[-1]["attempt"].get("question_review", {})
                if review.get("status") == "REJECTED":
                    literal = review.get("rejected_literal")
                    if dq_recovery_policy.valid_rejected_question(literal):
                        recovery["rejected_question"] = literal
                    issue = review.get("review_issue")
                    if isinstance(issue, str) and issue in dq_recovery_policy.retry_hints(policy):
                        recovery["review_issue"] = issue
                if policy in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS:
                    recovery.setdefault("review_issue", "invalid_output")
            request = {
                **payload,
                "question_prompt_version": dq_iterative_context.UNNUMBERED_OBSERVER_VERSION,
                "question_recovery": recovery,
            }
            try:
                return self.validated_question(session, event, request)
            except StageStopped as error:
                record = session["workers"][-1]
                operation = record["operation"]
                terminal = record.get("terminal", {})
                if (operation["stage"] != "question" or operation["round"] != session["round"]
                        or any(terminal.get(key) != value for key, value in operation.items())):
                    raise
                category = dq_recovery_policy.recovery_category(error.code, released=terminal.get("released"))
                if category is None:
                    raise
                with self.lock:
                    self.sync_cancellation(session)
                    if event.is_set():
                        raise StageStopped("CANCELLED") from error
                    if policy in dq_recovery_policy.FLEXIBLE_VERSIONS and error.code == "INVALID_QUESTION":
                        native_issue = terminal.get("telemetry", {}).get("question_issue")
                        if policy in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS and native_issue:
                            self.record_question_rejection(session, native_issue, None)
                        reasons = ["nonredundant"] if record.get("question_repetition") else ["invalid_output"]
                        record.setdefault("question_admission", {"level": "C", "reasons": reasons})
                    attempt = {"category": category, "code": error.code, "attempt": record}
                    if policy in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS:
                        attempt["reason"] = str(error)
                    previous.append(attempt)
                    retries[index] = previous
                    session["workers"].pop()
                    self.save(session)

        latest = session["rankings"][-1]
        session["technical_ranking"] = {
            "round": latest["round"], "gallery_id": latest["ranking"]["gallery_id"],
            "results": latest["ranking"]["results"][:PANEL_SIZE],
        }
        raise StageStopped(dq_recovery_policy.TECHNICAL_END, "Agotadas las generaciones de esta pregunta")

    @staticmethod
    def text_payload(session):
        index = session["round"]
        state = session["text_state"]
        last = session["turns"][-1] if index else None
        literals = [blocks.literal_turn(" ".join([last["question"], *last["clarifications"]]),
                                        last["answer"])] if last else []
        arm = "flexible" if index else "common"
        units_only = bool(index and session.get("flexible_units_only"))
        prompt_version = session.get("qwen_units_prompt_version", blocks.CARTOGRAPHIC_UNITS_PROMPT_VERSION)
        request = blocks.cartographic_request(
            state, literals, arm=arm, units_only=units_only, units_prompt_version=prompt_version,
        )
        payload = {"state": state, "turns": literals, "request": request}
        if units_only:
            pending_worker = next((row for row in session["workers"]
                                   if row["operation"]["stage"] == "text" and row["operation"]["round"] == index), None)
            if pending_worker:
                input_sha = pending_worker["operation"]["input_sha256"]
                historical = () if "qwen_units_prompt_version" in session else blocks.PREVIOUS_UNITS_PROMPT_VERSIONS
                for version in historical:
                    if blocks.digest(payload) == input_sha:
                        break
                    payload["request"] = blocks.cartographic_request(
                        state, literals, arm=arm, units_only=True, units_prompt_version=version,
                    )
                if blocks.digest(payload) != input_sha:
                    raise StageStopped("INVALID_TERMINAL", "Entrada textual sellada divergente")
        return payload

    def advance(self, session: dict, event: Event):
        if session.get("cartographic_fidelity") and not getattr(self.workers, "cartographic_fidelity", False):
            raise StageStopped("DIALOGUE_RESOURCES_UNQUALIFIED", "Perfil contextual de Qwen no disponible")
        index = session["round"]
        if len(session["queries"]) <= index:
            payload = self.text_payload(session)
            state, literals, request = (payload[key] for key in ("state", "turns", "request"))
            try:
                output = self.execute(session, event, "text", payload)
            except StageStopped as error:
                if session.get("cartographic_fidelity"):
                    terminal = next((row["terminal"] for row in reversed(session["workers"])
                                     if row["operation"]["stage"] == "text"
                                     and row["operation"]["round"] == index and "terminal" in row), None)
                    if terminal is not None:
                        reason = {"decision": "not_evaluated", "category": "computational_failure", "reason": error.code}
                        session.setdefault("text_admissions", {}).setdefault(str(index), {
                            "terminal_sha256": blocks.digest(terminal), "admitted_units": None, "final_verdict": reason,
                        })
                        self.save(session)
                raise
            try:
                if session.get("cartographic_fidelity") or "format_proof" in output:
                    session["cartographic_fidelity"] = textual.ADMISSION
                    proposal, review = self.contextual_text(session, payload, output)
                else:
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
                self.append_text_query(session, proposal, review, request["arm"])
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
        turns = session["turns"]
        dialogue_enabled = session.get("interactive_modules", {}).get("dialogue", True)
        if continuation := session.get("dialogue_continuation"):
            if continuation != partial_dialogue_receipt(session):
                raise StageStopped("INVALID_TERMINAL", "El agotamiento de DialogueVPR diverge del checkpoint")
            self.finish_ranking(session, event, PARTIAL_STOP)
            return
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
        if self.workers.source == "supervised" and (
            hasattr(self.workers, "review_text") or session.get("cartographic_fidelity")
        ):
            question_input.update(ranking=ranking, accumulated_description=query["text"],
                                  ct2l_terminal_sha256=self.question_retrieval_hash(session))
        if version := session.get(f"q{index + 1}_continuation", {}).get("question_prompt_version"):
            question_input["question_prompt_version"] = version
        try:
            main, clarifications = self.generate_question(session, event, question_input)
        except StageStopped as error:
            if error.code != dq_recovery_policy.TECHNICAL_END or (receipt := partial_dialogue_receipt(session)) is None:
                raise
            with self.lock:
                if event.is_set():
                    raise StageStopped("CANCELLED") from error
                session["dialogue_continuation"] = receipt
                self.save(session)
            self.finish_ranking(session, event, PARTIAL_STOP)
            return
        with self.lock:
            if event.is_set():
                raise StageStopped("CANCELLED")
            turns.append({"round": index + 1, "question": main, "clarifications": clarifications, "answer": None})
            self.transition(session, "awaiting_answer")

    def validated_question(self, session, event, question_input):
        question = self.execute(session, event, "question", question_input)
        flexible = session.get("question_policy") in dq_recovery_policy.FLEXIBLE_VERSIONS
        try:
            if not isinstance(question, dict):
                raise ValueError("resultado Flexible fuera de contrato")
            if question.get("kind", "question") != "question" or "reason" in question:
                raise ValueError("resultado de pregunta ambiguo")
            clarifications = question["clarifications"]
            main = question["main_question"]
            if (
                question.get("validated") is not True or question["panel_sha256"] != blocks.digest(question_input["panel"])
                or not isinstance(clarifications, list) or len(clarifications) > 2
                or any(not isinstance(value, str) or not value.endswith("?") or value.count("?") != 1
                       for value in [main, *clarifications])
            ):
                raise ValueError("pregunta fuera de contrato")
            if question_input.get("question_recovery") and PANEL_REFERENCE.search(main):
                self.record_question_rejection(session, "internal_reference", main)
                raise ValueError("La pregunta remite al panel interno")
            if flexible and not dq_recovery_policy.valid_rejected_question(main):
                self.record_question_rejection(session, "incomplete_question", main)
                raise ValueError("La pregunta principal debe ser una interrogativa completa")
            if session.get("question_policy") in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS and clarifications:
                self.record_question_rejection(session, "single_question", main)
                raise ValueError("La salida incluye más de una pregunta")
            if question_input.get("question_recovery") and not directed_review_enabled(session):
                reject_repeated_question(session["workers"][-1], main, question_input["history"])
        except (ValueError, KeyError, TypeError) as error:
            raise StageStopped("INVALID_QUESTION", str(error)) from error
        try:
            reviewed_clarifications = self.review_question(session, question_input, question)
        except (ValueError, KeyError, TypeError) as error:
            code = "INVALID_TERMINAL" if flexible else "INVALID_QUESTION"
            raise StageStopped(code, str(error)) from error
        if reviewed_clarifications is not None:
            clarifications = reviewed_clarifications
        if question_input.get("question_recovery"):
            clarifications = [item for item in clarifications if not PANEL_REFERENCE.search(item)]
        return main, clarifications

    @staticmethod
    def record_question_rejection(session, issue, question):
        if session.get("question_policy") not in (
                dq_recovery_policy.SIMPLE_RETRY_VERSION, *dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS):
            return
        record = session["workers"][-1]
        record["question_admission"] = {"level": "C", "reasons": [issue]}
        review = {"status": "REJECTED", "review_issue": issue, "source": "question_structure"}
        if dq_recovery_policy.valid_rejected_question(question):
            review["rejected_literal"] = question
        record["question_review"] = review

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

