"""Admisión E0 candidata. V2 conserva el historial y los usos operativos."""

from dataclasses import asdict

from src.tfg_phase0 import dialogue_proposition_history as legacy
from . import dialogue_scene_propositions_v3 as scene
from src.tfg_phase0 import dialogue_text_blocks as blocks


POLICY = "dialogue-proposition-history-v3-candidate-e0"


def assess(state, proposal):
    """Contrasta las dos entradas del contrato E0 sin consultar etiquetas."""
    if state["events"]:
        raise blocks.BlockError("candidate_requires_e0")
    previous = legacy.assess(state, proposal)
    if previous["reason"] != "uncovered_literal":
        return {**previous, "policy": POLICY}

    source, _, units = legacy._proposal_turn(state, proposal, 0)
    parsed_es, gaps_es = scene.parse([source], "es", 0)
    parsed_en, gaps_en = scene.parse(units, "en", 0)
    intended, proposed = legacy._facts(parsed_es), legacy._facts(parsed_en)
    missing, unsupported = intended - proposed, proposed - intended
    if gaps_es or gaps_en or not intended:
        decision, reason = "unresolved", "uncovered_literal"
    elif any(legacy._incompatible(left, right) for left in intended for right in intended):
        decision, reason = "rejected", "contradiction"
    elif any(count > 1 for count in intended.values()):
        decision, reason = "rejected", "semantic_duplicate"
    elif missing or unsupported:
        decision, reason = "rejected", "semantic_delta_mismatch"
    else:
        decision, reason = "admitted", None

    checkpoint = ({f"0.{index}": blocks.text_digest(unit) for index, unit in enumerate(units, 1)}
                  if decision == "admitted" else {})
    return {**previous, "policy": POLICY, "decision": decision, "reason": reason,
            "source": legacy._diagnostic(parsed_es), "translation": legacy._diagnostic(parsed_en),
            "uncovered_source": gaps_es, "uncovered_translation": gaps_en,
            "missing": [asdict(fact) for fact in missing.elements()],
            "unsupported": [asdict(fact) for fact in unsupported.elements()], "expected_active_fact_count": sum(intended.values()),
            "active_fact_count": sum(proposed.values()) if checkpoint else 0,
            "after": checkpoint, "checkpoint": checkpoint}
