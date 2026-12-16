"""Observaciones españolas y decisiones locales para el refinamiento."""
from dataclasses import dataclass, replace
from hashlib import sha256
import re

from .f53_closure_evidence import CLAUSE_BOUNDARY, POLARITY_BOUNDARY, polarity_scopes
from .f53_literal_plan import mentions
from .structured_osm_reranking import normalize_text
from .visual_claims_material_candidate import (
    BALCONY_RAILINGS, MATERIAL_LINK, STREET_SURFACE, VISUAL_OBJECTS,
)
from .visual_reranking import _claim, _entity_id, compile_atomic_claims_v2
from .witness_facts import NAME, ANAPHORIC_PICTURE, DEPICTION, INTERIOR, answer_fact, clause_facts, depicted_ranges


POLICY = "literal-spanish-refinement-v1"
INVENTORY_POLICY = "exterior-witness-facts-v1"
UNCERTAIN = re.compile(r"\b(?:creo|supongo|imagino|dudo|posible|si acaso)\b", re.I)
HYPOTHETICAL = re.compile(
    r"\b(?:por ejemplo|supongamos|imaginemos|hipótesis|si hubiera|si hubiese|como si|parecido a|similar a)\b", re.I,
)
ALTERNATIVE = re.compile(r"\s+[ou]\s+", re.I)
CORRECTION = re.compile(r"^\s*(?:rectifico|me corrijo|quise decir|en realidad)\b", re.I)
DENIAL = re.compile(
    r"^\s*(?:(?:yo\s+)?(?:no|tampoco)\s+(?:(?:puedo|consigo|logro)\s+)?"
    r"(?:hay|existen?|veo|ver|observo|observar|distingo|distinguir|se ve[n]?|"
    r"estoy|me encuentro|me sitúo)\b|(?:estoy|me encuentro|me sitúo)\s+fuera\b)", re.I,
)
LOCATION = re.compile(r"\b(?:estoy|me encuentro|me sitúo)\b", re.I)
PRESENCE = re.compile(r"\b(?:veo|observo|distingo|se ve[n]?|hay|existen?|tiene[n]?|queda[n]?|"
                      r"sobresale[n]?|destaca[n]?|est[áa]n?|estoy|me encuentro)\b", re.I)
READING = re.compile(r"\b(?:pone|dice|se lee|leo|rez[aá]|inscripci[oó]n|r[oó]tulo)\b", re.I)
LOCAL_OBJECTS = {
    **VISUAL_OBJECTS, "balcony": r"balc[oó]n(?:es)?", "window": r"ventanas?",
    "column": r"columnas?", "wall": r"muros?|paredes?", "sculpture": r"esculturas?",
}
SPECIAL = [(kind, re.compile(rf"\b(?:{pattern})\b", re.I)) for kind, pattern in LOCAL_OBJECTS.items()]
DIRECT_OBJECT = re.compile(
    r"(?:sí\s+)?(?:veo|observo|distingo|puedo ver|se ven?|hay)\s+"
    r"(?:(?:un|una|unos|unas|el|la|los|las|varios|varias)\s+)?(?:"
    + "|".join(f"(?P<{kind}>{pattern})" for kind, pattern in LOCAL_OBJECTS.items()) + r")", re.I,
)
QUOTES = re.compile(r"«([^»]+)»")
QUOTED_DATA = re.compile(r'«[^»]+»|“[^”]+”|"[^"]+"')
COORDINATED_ASSERTION = re.compile(r"\s+y\s+(?=(?:sí\s+)?(?:veo|observo|distingo|hay|"
                                   r"se ve[n]?|estoy|me encuentro)\b)", re.I)
UNASSERTED_OBJECT = re.compile(r"\b(?:busco|buscamos|quisiera ver|me pregunto si|"
                               r"se parece a|me recuerda a|es similar a|parecido a)\b", re.I)


@dataclass(frozen=True)
class Clause:
    turn: int
    start: int
    end: int
    offset: int
    text: str
    reason: str | None
    mentions: frozenset

    def contains(self, span):
        return self.start <= span["start"] < span["end"] <= self.end


def _referents(text):
    text = QUOTED_DATA.sub(lambda match: " " * len(match[0]), text)
    plan = compile_atomic_claims_v2(text)
    objects = {(row["object_type"], None) for row in plan["entities"]}
    objects |= {(kind, None) for kind, pattern in SPECIAL if pattern.search(text)}
    for row in mentions(text):
        kind = row.kind
        if kind == "park" and normalize_text(row.head).startswith("jardin"):
            kind = "garden"
        name = normalize_text(text[slice(*row.name)]) if row.name else None
        objects.discard((kind, None))
        objects.add((kind, name))
    for kind in ("hotel", "church"):
        entities = [row for row in plan["entities"] if row["object_type"] == kind]
        named = [NAME.match(text[row["evidence"]["span"]["end"]:]) for row in entities]
        if any(named):
            objects = {row for row in objects if row[0] != kind}
            objects.update((kind, normalize_text(match["name"]) if match else None) for match in named)
    return frozenset(objects)


def _reason(text, question):
    if question:
        return "question_without_assertion"
    if HYPOTHETICAL.search(text) or UNCERTAIN.search(text):
        return "uncertain_or_hypothetical"
    if CORRECTION.match(text) or ALTERNATIVE.search(text):
        return "unresolved_correction_or_alternative"
    polarities = tuple(polarity_scopes(text))
    if any(scope.kind != "negated" for scope in polarities):
        return "uncertain_or_hypothetical"
    if DENIAL.match(text):
        return "explicit_denial"
    if polarities:
        return "local_negation"
    return None


def _literal_clauses(source):
    """Separa turnos preservando sus coordenadas Unicode y el alcance local."""
    offset = 0
    indoor = False
    picture = False
    for turn, block in enumerate((source.original_description, *source.human_answers)):
        unquoted = QUOTED_DATA.sub(lambda match: " " * len(match[0]), block)
        start = 0
        for boundary in (*CLAUSE_BOUNDARY.finditer(unquoted), None):
            stop = boundary.start() if boundary else len(block)
            question = block[start:stop].strip().startswith("¿") or bool(boundary and "?" in boundary[0])
            sentence = unquoted[start:stop]
            depicted = [(start+a, start+b) for a,b in depicted_ranges(sentence)]
            unasserted = UNASSERTED_OBJECT.search(sentence)
            speculative = start + unasserted.start() if unasserted else stop
            if picture and ANAPHORIC_PICTURE.match(sentence):
                depicted = [(start, stop)]
            if sentence.strip() and not question:
                picture = bool(re.search(DEPICTION, sentence, re.I) or depicted)
                if INTERIOR.search(sentence) and not depicted and not _reason(sentence, False):
                    indoor = True
            joins = [] if question else sorted(
                (*POLARITY_BOUNDARY.finditer(unquoted, start, stop),
                 *COORDINATED_ASSERTION.finditer(unquoted, start, stop)), key=lambda match: match.start(),
            )
            for left, right in _split_assertions(block, unquoted, start, stop, joins):
                cuts = sorted({left, right, *(a for pair in depicted for a in pair if left < a < right),
                               *([speculative] if left < speculative < right else [])})
                for a, b in zip(cuts, cuts[1:]):
                    raw = block[a:b]
                    if not raw.strip():
                        continue
                    a += len(raw)-len(raw.lstrip())
                    b -= len(raw)-len(raw.rstrip())
                    literal = block[a:b]
                    reason = ("depicted_content" if any(x <= a and b <= y for x,y in depicted)
                              else "interior_observer" if indoor else "unasserted_object" if a >= speculative
                              else _reason(unquoted[a:b], question))
                    yield Clause(turn, a, b, offset, literal, reason, _referents(literal))
            if boundary:
                start = boundary.end()
        offset += len(block) + 1


def observation_clauses(source):
    """Una rectificación posterior retira el apoyo previo antes de consultar cualquiera de los canales."""
    parts = list(_literal_clauses(source))
    for i, current in enumerate(parts):
        if current.reason != "unresolved_correction_or_alternative" or not CORRECTION.match(current.text):
            continue
        candidates = [j for j in range(i) if parts[j].reason is None]
        if not candidates:
            continue
        if LOCATION.search(current.text):
            located = [j for j in candidates if LOCATION.search(parts[j].text)]
            if located:
                candidates = located
        related = [j for j in candidates if is_refuted(parts[j].mentions, current.mentions)]
        if not related:
            previous = parts[candidates[-1]]
            related = [j for j in candidates if parts[j].text == previous.text or
                       is_refuted(parts[j].mentions, previous.mentions)]
        for j in related:
            parts[j] = replace(parts[j], reason="superseded_by_correction")
    yield from parts


def witness_inventory(source, clauses=None):
    """Conserva las observaciones atribuibles sin requerir el diálogo ni utilizar CT2L."""
    parts = tuple(observation_clauses(source)) if clauses is None else clauses
    facts = []
    questions = getattr(source, "human_questions", ())
    blocks = (source.original_description, *source.human_answers)
    for part in parts:
        direct = clause_facts(part)
        if not direct and 0 < part.turn <= len(questions):
            bound = answer_fact(questions[part.turn - 1], part, facts)
            if bound:
                direct.append(bound)
        facts.extend(direct)
    names = {row["source"]: normalize_text(row["value"]) for row in facts if row["property"] == "topónimo"}
    for rejected in (row for row in facts if row["status"] in {"negado", "no_observable"}):
        for earlier in facts:
            if earlier["status"] != "observado" or earlier["subject_type"] != rejected["subject_type"]:
                continue
            earlier_name, rejected_name = names.get(earlier["source"]), names.get(rejected["source"])
            if earlier_name and rejected_name and earlier_name != rejected_name:
                continue
            same = earlier["source"] == rejected["source"]
            if not same and re.search(r"\b(?:otr[oa]s?)\b", rejected["literal"], re.I):
                continue
            # Una negación sin localizador puede afectar a cualquier mención compatible.
            # Una entidad distinta explícita y una mera falta de visibilidad no prueban ausencia.
            if rejected["property"] == "presencia":
                affected = (same or rejected["literal"].strip().casefold().startswith(("no ", "tampoco ")))
            else:
                affected = (rejected["property"] == earlier["property"] and
                            normalize_text(rejected["value"]) == normalize_text(earlier["value"]))
            if affected and (earlier["turn"], earlier["span"][0]) < (rejected["turn"], rejected["span"][0]):
                earlier.update(verifiers=[], qualification="conflicting_observation",
                               conflict={"turn": rejected["turn"], "span": rejected["span"],
                                         "literal": blocks[rejected["turn"]][slice(*rejected["span"])]})
    return facts


def _split_assertions(block, unquoted, start, stop, joins):
    pieces = []
    for joint in joins:
        if joint.start() < start:
            continue
        prefix = unquoted[start:joint.start()]
        if UNCERTAIN.search(prefix) or any(scope.kind != "negated" for scope in polarity_scopes(prefix)):
            break
        pieces.append((start, joint.start()))
        start = joint.end()
    pieces.append((start, stop))
    for left, right in pieces:
        raw = block[left:right]
        if raw.strip():
            yield left + len(raw) - len(raw.lstrip()), left + len(raw.rstrip())


def _same_reference(left, right):
    kind, name = left
    other, other_name = right
    return kind == other and (name is None or other_name is None or name == other_name)


def denied_referents(clauses, *, location):
    return frozenset(ref for clause in clauses
                     if clause.reason == "explicit_denial" and bool(LOCATION.search(clause.text)) == location
                     for ref in clause.mentions)


def is_refuted(mentions, denials):
    return any(_same_reference(left, right) for left in mentions for right in denials)


def visual_review(source, clauses, *, observations=None):
    denials = denied_referents(clauses, location=False)
    location_denials = denied_referents(clauses, location=True)
    selected, decisions, details = {}, [], []
    for turn, text in enumerate((source.original_description, *source.human_answers)):
        spans = [clause for clause in clauses if clause.turn == turn]
        plan = compile_atomic_claims_v2(text, proper_toponyms=QUOTES.findall(text))
        supplements = _direct_visual_claims(text, plan["source_text_sha256"], spans)
        for claim in (*plan["claims"], *supplements):
            kind, value = claim["kind"], claim["value"]
            if kind not in {"object_presence", "visible_text"}:
                continue
            clause = next((part for part in spans if part.contains(claim["evidence"]["span"])), None)
            if clause is None:
                continue
            reason = clause.reason
            references = ()
            if not reason and kind == "object_presence":
                object_type = value["object_type"]
                references = tuple(sorted((ref for ref in clause.mentions if ref[0] == object_type),
                                          key=lambda ref: ref[1] or "")) or ((object_type, None),)
                if not PRESENCE.search(clause.text):
                    reason = "presence_not_asserted"
                elif is_refuted(references, denials) or (LOCATION.search(clause.text)
                                                       and is_refuted(references, location_denials)):
                    reason = "contradictory_reference"
                elif any(quote.start() <= claim["evidence"]["span"]["start"] < quote.end()
                         for quote in QUOTED_DATA.finditer(text)):
                    reason = "mentioned_in_quote"
            if not reason and kind == "visible_text" and not READING.search(clause.text):
                reason = "visible_text_not_asserted"
            key = (kind, references) if references else (kind, normalize_text(claim["evidence"]["text"]))
            if not reason and key in selected:
                reason = "duplicate_observation"
            if reason:
                decisions.append({"source_turn": turn, "claim_id": claim["claim_id"],
                                  "evidence": claim["evidence"], "reason": reason})
            else:
                selected[key] = {"claim": claim, "source_turn": turn, "review_ref": POLICY}
        details.extend(_visual_details(text, turn, plan, spans, selected.values(), denials))
    observations = witness_inventory(source, clauses) if observations is None else observations
    names = {row["source"]: normalize_text(row["value"]) for row in observations if row["property"] == "topónimo"}
    attribute_names = {"material": "material", "color": "color", "forma": "shape", "altura": "height",
                       "anchura": "width", "disposición": "arrangement", "cantidad": "count",
                       "tipo": "type", "relación": "relation"}
    for disputed in (f for f in observations if f.get("qualification") == "conflicting_observation"):
        left, right = disputed["span"]
        details = [row for row in details if not (
            row["source_turn"] == disputed["turn"] and
            row["claim"]["value"].get("attribute") == attribute_names.get(disputed["property"]) and
            left <= row["claim"]["evidence"]["span"]["start"] < row["claim"]["evidence"]["span"]["end"] <= right)]
    existing = {(row["source_turn"], row["claim"]["evidence"]["span"]["start"], row["claim"]["evidence"]["span"]["end"],
                 row["claim"]["value"]["attribute"]) for row in details}
    for fact in observations:
        prop = fact["property"]
        if prop == "presencia" or "VLM" not in fact["verifiers"] or fact["status"] != "observado":
            continue
        attr = attribute_names.get(prop)
        if not attr:
            continue
        turn = fact["turn"]
        block = (source.original_description, *source.human_answers)[turn]
        start, end = fact["span"]
        if (turn, start, end, attr) in existing:
            continue
        match = re.fullmatch(r"E(\d+):(\d+)-(\d+)", fact["source"])
        subject_turn, *subject = map(int, match.groups())
        subject_block = (source.original_description, *source.human_answers)[subject_turn]
        if subject_block[slice(*subject)] != fact["subject_literal"] or block[start:end] != fact["literal"]:
            raise ValueError("La observación diverge de su bloque literal")
        # Conservar una propiedad refutada o no distinguible en el inventario no la hace puntuable.
        subject_name = names.get(fact["source"])
        subject_refs = {(kind, subject_name or name) for kind, name in _referents(fact["subject_literal"])}
        if is_refuted(subject_refs, denials):
            continue
        digest = sha256(block.encode()).hexdigest()
        value = {"subject_entity_id": _entity_id(sha256(subject_block.encode()).hexdigest(), fact["subject_type"], *subject),
                 "subject_type": fact["subject_type"]}
        if attr == "relation":
            value.update(relation=fact["value"], reference_frame=fact["frame"],
                         target_ref=fact["target"], target_literal=fact["target_literal"])
            kind = "egocentric_relation" if fact["target"] == "@observer" else "object_relation"
        else:
            kind = "attribute"
            value.update(attribute=attr, attribute_value=fact["value"])
        claim = _claim(digest, kind, value, block, start, end, specificity="distinctive",
                       requires_orientation=fact["frame"] == "viewpoint")
        detail = {"claim": claim, "source_turn": turn, "review_ref": POLICY, "status": "requires_image_grounding"}
        if "context_question" in fact:
            detail.update(context_question=fact["context_question"], antecedent_literal=fact["antecedent_literal"],
                          antecedent_turn=subject_turn)
        details.append(detail)
    return list(selected.values()), decisions, details


def _direct_visual_claims(text, digest, clauses):
    for part in clauses:
        if not (match := DIRECT_OBJECT.fullmatch(part.text)):
            continue
        kind = match.lastgroup
        left, right = (part.start + index for index in match.span(kind))
        value = {"entity_id": _entity_id(digest, kind, left, right), "object_type": kind}
        specificity = "generic" if kind in {"balcony", "window", "column", "wall", "bench", "hedge"} else "distinctive"
        yield _claim(digest, "object_presence", value, text, left, right, specificity=specificity)


def additional_visible_objects(source, observations, reviewed):
    """Conserva la presencia literal de objetos que el vocabulario visual anterior omite."""
    blocks = (source.original_description, *source.human_answers)
    prior = list(reviewed)
    spellings = set()
    for row in observations:
        if (row["property"] != "presencia" or "VLM" not in row["verifiers"] or row["subject_type"] == "fila"
                or row.get("visible_as") in {"parte", "copa", "tramo"}):
            continue
        turn = row["turn"]
        _, start, end = map(int, re.fullmatch(r"E(\d+):(\d+)-(\d+)", row["source"]).groups())
        text = blocks[turn]
        if text[start:end] != row["subject_literal"]:
            raise ValueError("Referente visual sin cita en el turno")
        kind = row["subject_type"]
        already_bound = any(item["source_turn"] == turn and item["claim"]["kind"] == "object_presence"
                            and item["claim"]["evidence"]["span"]["start"] <= start < end <= item["claim"]["evidence"]["span"]["end"]
                            for item in prior)
        additional = re.search(r"\botr[oa]s?\s+$", text[:start], re.I)
        if not already_bound and (kind not in spellings or additional):
            digest = sha256(text.encode()).hexdigest()
            value = {"entity_id": _entity_id(digest, kind, start, end), "object_type": kind}
            claim = _claim(digest, "object_presence", value, text, start, end, specificity="generic")
            yield {"claim": claim, "source_turn": turn, "review_ref": INVENTORY_POLICY}
        spellings.add(kind)


def _visual_details(text, turn, plan, clauses, reviewed, denials):
    subjects = {row["claim"]["value"]["entity_id"]: row["claim"]
                for row in reviewed if row["source_turn"] == turn and row["claim"]["kind"] == "object_presence"}
    for item in plan["claims"]:
        value = item["value"]
        if item["kind"] != "attribute" or value["attribute"] != "material":
            continue
        subject = subjects.get(value["subject_entity_id"])
        if subject is None:
            continue
        anchor, detail = subject["evidence"]["span"], item["evidence"]["span"]
        combined = {"start": anchor["start"], "end": detail["end"]}
        if (anchor["end"] <= detail["start"] and MATERIAL_LINK.fullmatch(text[anchor["end"]:detail["start"]])
                and any(part.reason is None and part.contains(combined) for part in clauses)):
            claim = _claim(item["source_text_sha256"], "attribute", value, text,
                           combined["start"], combined["end"], specificity="distinctive")
            yield {"claim": claim, "source_turn": turn, "review_ref": POLICY,
                   "status": "requires_image_grounding"}
    for part in clauses:
        if part.reason:
            continue
        if match := BALCONY_RAILINGS.fullmatch(part.text):
            kind, attribute, value = "balcony", "railing_material", "metal"
        elif match := STREET_SURFACE.fullmatch(part.text):
            kind, attribute, value = "street", "surface", "asphalt"
        else:
            continue
        if is_refuted(((kind, None),), denials):
            continue
        start, end = (part.start + i for i in match.span("object"))
        digest = plan["source_text_sha256"]
        values = {"subject_entity_id": _entity_id(digest, kind, start, end), "subject_type": kind,
                  "attribute": attribute, "attribute_value": value}
        claim = _claim(digest, "attribute", values, text, start, part.start + match.end("detail"),
                       specificity="distinctive")
        yield {"claim": claim, "source_turn": turn, "review_ref": POLICY,
               "status": "requires_image_grounding"}
