"""Evidencias visuales afirmativas y propiedades ligadas a su referente literal."""

import re

from . import dialogue_text_blocks as blocks
from . import qwen_cartographic_lexicon as lexicon
from .visual_reranking import _claim, _entity_id, compile_atomic_claims_v2


CLAUSE = re.compile(r"[^.;!?\n]+")
MATERIAL_LINK = re.compile(r"\s+de\s+", re.IGNORECASE)
VISUAL_OBJECTS = {
    "ornamental_fountain": r"fuentes? ornamental(?:es)?",
    "drinking_fountain": r"surtidor(?:es)? de agua potable",
    "bench": r"bancos? para sentarse",
    "gazebo": r"cenador(?:es)?",
    "hedge": r"setos?",
    "monument": r"monumentos?",
}
OBSERVED_OBJECT = re.compile(
    r"\s*(?:veo|observo|puedo ver|se ven?|hay) (?:(?:un[ao]s?|los|las|varios|varias) )?"
    + "(?:" + "|".join(f"(?P<{kind}>{pattern})" for kind, pattern in VISUAL_OBJECTS.items()) + r")\s*",
    re.IGNORECASE,
)
BALCONY_RAILINGS = re.compile(r"\s*(?:veo|puedo ver) (?P<object>balcones) con (?P<detail>barandillas metálicas|barandillas de metal)\s*", re.I)
STREET_SURFACE = re.compile(r"\s*(?:(?:estoy|me encuentro) en una |la )(?P<object>calle) (?:es |estrecha y |ancha y )?(?P<detail>asfaltada)\s*", re.I)


def explicit_visual_objects(text):
    """Exige una observación positiva completa para los nombres nuevos."""
    source_sha = blocks.text_digest(text)
    for clause in CLAUSE.finditer(text):
        if not (match := OBSERVED_OBJECT.fullmatch(clause[0])):
            continue
        kind = match.lastgroup
        left, right = (clause.start() + position for position in match.span(kind))
        # Una pregunta con la misma forma verbal no acredita presencia.
        if text[clause.end():clause.end() + 1] == "?":
            continue
        entity = _entity_id(source_sha, kind, left, right)
        specificity = "generic" if kind in {"bench", "hedge"} else "distinctive"
        yield _claim(source_sha, "object_presence", {"entity_id": entity, "object_type": kind},
                     text, left, right, specificity=specificity)


def prefer_grounded_material(source, reviewed):
    """Sustituye presencia por material solo cuando comparten referente verificado."""
    state = source.reviewed_text_blocks
    if not state:
        return reviewed
    history, active = blocks._replay(state)
    observations = (source.original_description, *source.human_answers)
    if (state["original"]["literal"] != observations[0]
            or tuple(row["answer"] for row in history) != source.human_answers
            or any(event["review"]["update_kind"] != "append" for event in state["events"])):
        return reviewed
    known, unknown = lexicon._parse(active.values(), "en")
    if unknown:
        return reviewed
    candidates = {}
    for turn, text in enumerate(observations):
        plan = compile_atomic_claims_v2(text)
        entities = {entity["entity_id"]: entity for entity in plan["entities"]}
        for item in plan["claims"]:
            args = item["value"]
            if item["kind"] != "attribute" or args["attribute"] != "material":
                continue
            entity = entities.get(args["subject_entity_id"])
            if entity is None:
                continue
            start = entity["evidence"]["span"]["start"]
            noun_end = entity["evidence"]["span"]["end"]
            attr = item["evidence"]["span"]
            if noun_end > attr["start"] or not MATERIAL_LINK.fullmatch(text[noun_end:attr["start"]]):
                continue
            clause = next((match for match in CLAUSE.finditer(text)
                           if match.start() <= start < attr["end"] <= match.end()), None)
            if clause is None:
                continue
            facts, unresolved = lexicon._parse((clause[0],), "es")
            if unresolved or (facts - known) or facts.total() != 1:
                continue
            fact, = facts
            if (fact.predicate not in {"existence", "visibility"} or fact.modality != "asserted" or fact.negated
                    or (fact.arguments[0], fact.arguments[2]) != (args["subject_type"], args["attribute_value"])):
                continue
            claim = _claim(item["source_text_sha256"], "attribute", args, text, start, attr["end"],
                           specificity="distinctive")
            candidates[(turn, args["subject_entity_id"])] = claim
    return [{**row, "claim": material, "review_ref": "admitted-bilingual-local-material-v1"}
            if (material := candidates.get((row["source_turn"], row["claim"]["value"].get("entity_id")))) else row
            for row in reviewed]


def grounded_visual_details(source, reviewed):
    """Conserva propiedades con respaldo literal y bilingüe para verificar la misma entidad."""
    state = source.reviewed_text_blocks
    if not state:
        return []
    try:
        history, active = blocks._replay(state)
        if (state["original"]["literal"] != source.original_description
                or tuple(turn["answer"] for turn in history) != source.human_answers
                or any(event["review"]["update_kind"] != "append" for event in state["events"])):
            return []
        known, _ = lexicon._parse(active.values(), "en")
        material = prefer_grounded_material(source, reviewed)
    except (ValueError, KeyError, TypeError, IndexError):
        return []

    records = [row for row in material if row["claim"]["kind"] == "attribute"]
    for turn, text in enumerate((source.original_description, *source.human_answers)):
        digest = blocks.text_digest(text)
        for clause in CLAUSE.finditer(text):
            extra = None
            if match := BALCONY_RAILINGS.fullmatch(clause[0]):
                extra = ("balcony", "railing_material", "metal", {"visible_balcony_railings"})
            elif match := STREET_SURFACE.fullmatch(clause[0]):
                extra = ("street", "surface", "asphalt", {"observer_on_paved_street", "street_surface"})
            if extra is None or text[clause.end():clause.end() + 1] == "?":
                continue
            kind, attribute, value, predicates = extra
            facts, unresolved = lexicon._parse((clause[0],), "es")
            if unresolved or not any(fact in known and fact.predicate in predicates and value in fact.arguments
                                     and fact.modality == "asserted" and not fact.negated for fact in facts):
                continue
            left, right = (clause.start() + position for position in match.span("object"))
            end = clause.start() + match.end("detail")
            args = {"subject_entity_id": _entity_id(digest, kind, left, right), "subject_type": kind,
                    "attribute": attribute, "attribute_value": value}
            claim = _claim(digest, "attribute", args, text, left, end, specificity="distinctive")
            records.append({"claim": claim, "source_turn": turn, "review_ref": "admitted-bilingual-bound-property-v1"})
    return [{**row, "status": "requires_image_grounding"} for row in records]
