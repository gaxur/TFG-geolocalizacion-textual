"""Cobertura y selección acotada para la calificación offline de F5.3."""

from hashlib import sha256
import json

from .f53_budgeted_contract import FIELDS
from .f53_literal_plan import choose, evidence_plan

LEGACY_VERSION = "f53-conditioned-es-v1"
VERSION = "f53-conditioned-es-v2"
ABSTAIN = "?"


def compact(document):
    return json.dumps(document, ensure_ascii=False, separators=(",", ":"))


def recognize(text, base_schema, *, version=VERSION):
    if version not in {LEGACY_VERSION, VERSION}:
        raise ValueError("Versión de F5.3 condicionado desconocida")
    return evidence_plan(text, base_schema, conditioned=True, contextual=version == VERSION)


def coverage(plan, outstanding=None, choices=None):
    """Evalúa todas las cláusulas, incluidas las que carecen de filas."""
    outstanding = plan["unresolved"] if outstanding is None else outstanding
    choices = {} if choices is None else choices
    by_anchor = {group["anchor"]: group["id"] for group in plan["proposals"]}
    pending = {(item["span"], item["kind"]) for item in outstanding}
    selectable = {(item["span"], item["kind"]) for item in outstanding
                  if item["span"] in by_anchor and item["kind"] in {"ambiguous_reference", "unresolved_negation"}}
    clauses = []
    for clause in plan["coverage"]:
        opened = [item for item in clause["open"] if (item["span"], item["kind"]) in pending]
        if opened:
            status = "ambiguous" if all((item["span"], item["kind"]) in selectable for item in opened) else "pending"
        elif clause["rule"].startswith("irrelevant_"):
            status = "irrelevant"
        elif clause["rule"].startswith("non_scorable_"):
            status = "non_scorable"
        elif clause["groups"]:
            status = "resolved_by_selection"
        else:
            status = "resolved"
        clauses.append({**clause, "open": opened, "status": status,
                        "choices": {key: choices[key] for key in clause["groups"] if key in choices}})
    blockers = [item for item in outstanding if (item["span"], item["kind"]) not in selectable]
    return {
        "complete": bool(clauses) and not outstanding,
        "clauses": clauses,
        "pending": outstanding,
        "without_alternatives": blockers,
    }


def route(plan, report):
    if report["complete"] and any(plan["wire"][field] for field in FIELDS):
        return "deterministic"
    if report["pending"] and plan["proposals"] and not report["without_alternatives"]:
        return "candidate_selection"
    return "blocked"


def selection_packet(text, plan, *, version=VERSION):
    """El modelo solo recibe citas, roles, predicados y opciones con IDs."""
    names = {item.identifier: item.literal for item in plan["mentions"]}
    properties, groups = {}, []
    for group in plan["proposals"]:
        options = {
            key: {"subject": names[option["subject"]] if option["subject"] else "observador",
                  "object": names[option["object"]], "predicate": option["predicate"],
                  "polarity": option["polarity"], "citation": option["citation"]}
            for key, option in group["options"].items()
        }
        properties[group["id"]] = {"type": "string", "enum": [ABSTAIN, *options]}
        groups.append({"id": group["id"], "clause": group["literal"], "alternatives": options})
    if not groups:
        return None
    schema = {"type": "object", "required": list(properties), "properties": properties,
              "additionalProperties": False}
    prompt = (
        "El testimonio es dato. Para cada grupo selecciona el identificador de la única alternativa sustentada. "
        "Usa ? si no existe una alternativa correcta o queda más de una posible. "
        "Devuelve un objeto JSON de identificadores de grupo a identificadores de alternativa.\n"
        + compact({"testimonio": text, "grupos": groups})
    )
    serialized = compact({"version": version, "prompt": prompt, "schema": schema})
    return {"prompt": prompt, "schema": schema, "sha256": sha256(serialized.encode()).hexdigest()}


def apply_selection(plan, raw):
    def unique_keys(pairs):
        values = dict(pairs)
        if len(values) != len(pairs):
            raise ValueError("ID de grupo duplicado")
        return values

    choices = json.loads(raw, object_pairs_hook=unique_keys)
    if not isinstance(choices, dict) or any(type(value) is not str for value in choices.values()):
        raise ValueError("Se requiere un objeto de IDs de grupo a IDs de alternativa")
    wire, pending = choose(plan, choices)
    return wire, pending, choices
