"""Candidato offline de admisión por proposiciones con historia activa."""

from collections import Counter
from dataclasses import asdict, dataclass
import re

from . import dialogue_scene_propositions as scene
from . import dialogue_text_blocks as blocks
from .dialogue_propositions import Proposition, VOCABULARY, _conflict


POLICY = "dialogue-proposition-history-v2"
_CORRECTION = re.compile(r"^corrijo:\s*dije que (?P<old>[^.?!;\n]+?), pero (?P<new>.+)$", re.I | re.S)
_ATTRIBUTES = {"area_size", "witness_area", "width", "facade_material", "facade_colour",
               "balcony_material", "paving", "vegetation_amount"}


@dataclass(frozen=True)
class ActiveUnit:
    identifier: str
    text: str
    propositions: tuple[Proposition, ...]


def _checkpoint(active):
    return {unit.identifier: blocks.text_digest(unit.text) for unit in active}


def _facts(parsed):
    return Counter(fact for fact, _ in parsed)


def _diagnostic(parsed):
    return [{"fact": asdict(fact), "span": span} for fact, span in parsed]


def _question_subject(question, active):
    match = re.fullmatch(r"¿dónde (?:está|se encuentra) (.+)\?", scene.normalize(question))
    if match:
        literal = match[1]
        entity = VOCABULARY["es"]["objeto"].get(literal)
        if entity is not None and any(entity in fact.arguments and fact.modality == "asserted" and not fact.negated
                                      for unit in active for fact in unit.propositions):
            return literal
    return None


def _incompatible(left, right):
    if _conflict(left, right):
        return True
    if left.modality != right.modality or left.negated or right.negated:
        return False
    spatial = {"behind", "in_front_of"}
    if left.predicate in spatial and right.predicate in spatial:
        return ((left.predicate != right.predicate and left.arguments == right.arguments)
                or (left.predicate == right.predicate and left.arguments == right.arguments[::-1]))
    if left.predicate == right.predicate and left.predicate in _ATTRIBUTES:
        if left.arguments[:-1] != right.arguments[:-1] or left.arguments[-1] == right.arguments[-1]:
            return False
        return (left.predicate != "vegetation_amount"
                or "abundant" in {left.arguments[-1], right.arguments[-1]})
    return False


def _same_correction_scope(old, replacement):
    if old.predicate == replacement.predicate:
        return (old.arguments[:-1] == replacement.arguments[:-1] if old.predicate in _ATTRIBUTES
                else old.arguments == replacement.arguments)
    return ({old.predicate, replacement.predicate} == {"behind", "in_front_of"}
            and old.arguments == replacement.arguments)


def _correction(source, turn, active):
    match = _CORRECTION.fullmatch(source)
    if not match:
        return source, 0, None, None
    before, before_unknown = scene.parse([match["old"].strip()], "es", turn)
    after, after_unknown = scene.parse([match["new"]], "es", turn)
    old = before[0][0] if len(before) == 1 and not before_unknown else None
    targets = [unit for unit in active if old in unit.propositions] if old is not None else []
    candidates = [fact for fact, _ in after if fact != old and old is not None and _same_correction_scope(old, fact)]
    if after_unknown or len(targets) != 1 or len(candidates) != 1:
        raise blocks.BlockError("unresolved_correction_scope")
    return match["new"], match.start("new"), old, targets[0]


def _rebase(parsed, offset):
    for _, span in parsed:
        span["start"] += offset
        span["end"] += offset


def _transition(active, turn, source, question, units):
    base = {"policy": POLICY, "turn": turn, "source_sha256": blocks.text_digest(source),
            "question_sha256": blocks.text_digest(question) if question else None,
            "before": _checkpoint(active)}
    try:
        literal, offset, old, target = _correction(source, turn, active)
    except blocks.BlockError as error:
        return active, {**base, "after": base["before"], "decision": "unresolved", "reason": str(error)}
    source_parsed, gaps_es = scene.parse([literal], "es", turn, subject=_question_subject(question, active) if question else None)
    target_parsed, gaps_en = scene.parse(units, "en", turn)
    _rebase(source_parsed, offset)
    _rebase([(None, span) for span in gaps_es], offset)
    proposed = _facts(target_parsed)
    intended = _facts(source_parsed)
    remaining = tuple(unit for unit in active if unit != target)
    prior = Counter(fact for unit in remaining for fact in unit.propositions)
    # Las unidades del contrato vigente son indivisibles. La traducción que
    # reemplaza una unidad debe conservar también sus otros hechos.
    collateral = Counter(target.propositions) - Counter([old]) if target else Counter()
    expected = intended + collateral
    missing, unsupported = expected - proposed, proposed - expected
    source_conflicts = any(_incompatible(new, previous) for new in intended
                           for previous in (*prior, *expected))
    duplicate = bool(expected & prior) or any(count > 1 for count in expected.values())
    if gaps_es or gaps_en or not intended:
        decision, reason = "unresolved", "uncovered_literal"
    elif source_conflicts:
        decision, reason = "rejected", "contradiction"
    elif duplicate:
        decision, reason = "rejected", "semantic_duplicate"
    elif missing or unsupported:
        decision, reason = "rejected", "semantic_delta_mismatch"
    else:
        decision, reason = "admitted", None
    output = active
    if decision == "admitted":
        output = remaining + tuple(ActiveUnit(f"{turn}.{index}", unit, tuple(
            fact for fact, span in target_parsed if span["unit"] == index
        )) for index, unit in enumerate(units, 1))
    return output, {**base, "after": _checkpoint(output), "decision": decision, "reason": reason,
                    "retire": _checkpoint((target,)) if target else {},
                    "corrected_proposition": asdict(old) if target else None,
                    "source": _diagnostic(source_parsed), "translation": _diagnostic(target_parsed),
                    "uncovered_source": gaps_es, "uncovered_translation": gaps_en,
                    "missing": [asdict(fact) for fact in missing.elements()],
                    "unsupported": [asdict(fact) for fact in unsupported.elements()],
                    "unaffected_units": _checkpoint(remaining),
                    "expected_active_fact_count": sum(prior.values()) + sum(expected.values()),
                    "active_fact_count": sum(len(unit.propositions) for unit in output)}


def _proposal_turn(prefix, proposal, index):
    if proposal["context_sha256"] != blocks.digest(prefix):
        raise blocks.BlockError("stale_text_context")
    origin = proposal["origin"]
    blocks._check_origin(origin)
    versions = blocks.TEXT_ONLY_UNITS_PROMPT_VERSIONS if index else {blocks.CARTOGRAPHIC_PROMPT_VERSION}
    if ((origin["kind"], origin.get("variant")) != ("qwen_native", blocks.CARTOGRAPHIC)
            or origin.get("prompt_version") not in versions):
        raise blocks.BlockError("unsupported_text_origin")
    turns, rows = proposal["turns"], proposal["output"]
    if len(turns) != (1 if index else 0) or len(rows) != 1:
        raise blocks.BlockError("incomplete_text_turn")
    row, = rows
    if set(row) != {"turn", "units"} or type(row["turn"]) is not int or row["turn"] != index or not isinstance(row["units"], list):
        raise blocks.BlockError("invalid_text_turn")
    for unit in row["units"]:
        blocks._check_unit(unit)
        if unit["replaces"]:
            raise blocks.BlockError("unguarded_unit_replacement")
    if turns:
        turn, = turns
        if blocks.literal_turn(turn["question"], turn["answer"]) != turn:
            raise blocks.BlockError("invalid_turn_literal")
        source, question = turn["answer"], turn["question"]
    else:
        source, question = prefix["original"]["literal"], None
    return source, question, [item["text"] for item in row["units"]]


def assess(state, proposal):
    """Evalúa un candidato a partir del mismo estado y propuesta de ambos montajes."""
    state_sha256 = blocks.digest(state)
    if proposal["context_sha256"] != state_sha256:
        raise blocks.BlockError("stale_text_context")
    origin = state["original"]
    prefix = blocks.begin_cartographic(state["query_id"], origin["literal"])
    if state["contract"] != blocks.CONTRACT or state.get("variant") != blocks.CARTOGRAPHIC or prefix["original"] != origin:
        raise blocks.BlockError("invalid_initial_literal")
    active, history = (), []
    for index, event in enumerate(state["events"]):
        if event["arm"] != ("flexible" if index else "common"):
            raise blocks.BlockError("unsupported_text_arm")
        previous = event["proposal"]
        active, receipt = _transition(active, index, *_proposal_turn(prefix, previous, index))
        history.append({"proposal_sha256": blocks.digest(previous), **receipt})
        if receipt["decision"] != "admitted":
            return {"policy": POLICY, "decision": "unresolved", "reason": "unverified_history",
                    "proposal_sha256": blocks.digest(proposal), "state_sha256": state_sha256,
                    "history": history, "checkpoint": _checkpoint(active)}
        # El evento solo se usa como parte de la identidad del contrato archivado.
        prefix["events"].append(event)
    index = len(history)
    if prefix != state:
        raise blocks.BlockError("invalid_text_state")
    active, receipt = _transition(active, index, *_proposal_turn(prefix, proposal, index))
    return {**receipt, "proposal_sha256": blocks.digest(proposal), "state_sha256": state_sha256,
            "history": history, "checkpoint": _checkpoint(active)}
