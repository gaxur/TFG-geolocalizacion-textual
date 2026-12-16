"""Cierre y presentación de sesiones con observaciones textuales sin verificar."""
from .dialogue_coverage_view import personal_view as coverage_view
from .dialogue_interactive_routes import InteractiveSessions
from src.tfg_phase0.qwen_retrieval_continuity import UNITS_VERSION


def uses_text_continuity(session):
    return session.get("qwen_units_prompt_version") == UNITS_VERSION


def has_text_warning(session):
    return any(receipt["final_verdict"]["decision"] == "continue_with_warning"
               for receipt in session.get("text_admissions", {}).values())


def withheld_refinements(session):
    if not uses_text_continuity(session) or not has_text_warning(session):
        return []
    return [name for name in ("osm", "vlm") if session["interactive_modules"][name]]


def finish_with_text_guard(store, session, event, code):
    if not withheld_refinements(session):
        return False
    InteractiveSessions.finish_ranking(store, session, event, code)
    return True


def personal_view(session, *, authorized_session):
    view = coverage_view(session, authorized_session=authorized_session)
    if not view or not uses_text_continuity(session):
        return view
    for row in view["interpretations"]:
        verdict = session["text_admissions"][str(row["round"])]["final_verdict"]
        if verdict["decision"] == "continue_with_warning":
            row.update(verified=False, text_warning=True, reason=verdict["reason"],
                       warning_category=verdict["category"])
    status = session["status"]
    if status in {"completed", "stopped", "cancelled"}:
        if not session["rankings"]:
            outcome = "failed"
        elif status != "completed" or has_text_warning(session) or session.get("dialogue_continuation"):
            outcome = "partial"
        else:
            outcome = "complete"
        view["outcome"] = outcome
    if status == "completed":
        view["withheld_refinements"] = withheld_refinements(session)
    return view
