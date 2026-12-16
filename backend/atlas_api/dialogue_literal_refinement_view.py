"""Vista del cierre con observaciones literales y refinamientos independientes."""
from src.tfg_phase0.literal_refinement_evidence import POLICY

from .dialogue_continuity_view import personal_view as previous_view


def personal_view(session, *, authorized_session):
    view = previous_view(session, authorized_session=authorized_session)
    if not view or session.get("refinement_text_policy") != POLICY:
        return view
    view.pop("withheld_refinements", None)
    refinement = session.get("refinement") or {}
    visual = refinement.get("vlm")
    if visual:
        for row in view["refinements"]:
            if row["stage"] == "vlm":
                row["positive_adjustments"] = sum(score["visual_adjustment"] > 0
                                                  for score in visual["scores"].values())
                row["adjustment_field"] = "visual_adjustment"
    failures = refinement.get("released_failures", {})
    states = refinement.get("execution_states", {})
    if failures or "technical_failure" in states.values():
        view["outcome"] = "partial"
        view["refinement_failures"] = {name: failures.get(name, "REFINEMENT_TECHNICAL_FAILURE")
                                       for name, state in states.items() if state == "technical_failure"}
    return view
