"""Candidatas privadas de una única generación DQ-Pilot."""

import re

from .dq_question_admission import classify_review


VERSION = "dq-private-alternatives-v1"
COUNTS = (2, 3, 4)
USEFUL = ("useful", "useful_minor_style")
QUESTION = re.compile(r"¿[^¿?<>\n]+\?")
ENVELOPE = re.compile(r"\s*<think>([^<>]+)</think>\s*<question>([^<>]+)</question>\s*")


def prompt(task, count):
    if type(count) is not int or count not in COUNTS:
        raise ValueError("Número de alternativas fuera del estudio")
    return (
        f"{task} Escribe {count} alternativas independientes para esta misma ronda. "
        "Cada una debe preguntar por una propiedad física distinta y aún desconocida. "
        "En <think> explica brevemente el contraste de vistas de cada alternativa en el mismo orden. "
        "Dentro del único bloque <question> escribe una pregunta ¿…? por línea, "
        "sin numerarlas ni enlazarlas como aclaraciones."
    )


def project_alternatives(raw, *, request, request_sha256, project, error_type, maximum):
    """Aplica Flexible a cada alternativa literal, incluida la detección de repeticiones."""
    match = ENVELOPE.fullmatch(raw)
    if match is None or not match[1].strip():
        raise error_type(["native_output:format_invalid"])
    block = match[2].strip()
    parts = list(QUESTION.finditer(block))
    count = request["question_alternatives"]
    if (type(count) is not int or count not in COUNTS
            or not 1 <= len(parts) <= count or len(block) > 500):
        raise error_type(["question:interrogative_limit"])
    cursor = 0
    for part in parts:
        if block[cursor:part.start()].strip():
            raise error_type(["question:incomplete"])
        cursor = part.end()
    if block[cursor:].strip():
        raise error_type(["question:incomplete"])
    admitted = []
    rejected = []
    seen = set()
    for index, part in enumerate(parts):
        literal = part[0]
        candidate = {"index": index, "literal": literal}
        try:
            projection = project(
                f"<think>{match[1]}</think><question>{literal}</question>",
                request=request, request_sha256=request_sha256, maximum=maximum,
            )
            key = " ".join(literal.casefold().split())
            if key in seen:
                raise error_type(["question:redundant"])
            seen.add(key)
        except error_type as error:
            rejected.append({**candidate, "reasons": list(error.reasons)})
        else:
            if projection["main_question"] != " ".join(literal.split()) or projection["clarifications"]:
                raise error_type(["question:incomplete"])
            admitted.append({**candidate, "projection": projection})
    return admitted, rejected


def select_alternative(candidates, reviews, *, panel_refs):
    """Elige el contraste mejor documentado entre revisiones admitidas."""
    if len(candidates) != len(reviews):
        raise ValueError("Falta revisar una alternativa")
    scored = []
    for candidate, review in zip(candidates, reviews, strict=True):
        if candidate["index"] != review["index"] or candidate["literal"] != review["literal"]:
            raise ValueError("La revisión corresponde a otra pregunta")
        flags = {key: review[key] for key in ("methodological", "answerable", "grounded", "novel", "minor_style")}
        if any(type(value) is not bool for value in flags.values()):
            raise ValueError("Veredicto semántico inválido")
        first, second = (set(review[key]) for key in ("first_visible_state", "second_visible_state"))
        if first & second or not (first | second) <= panel_refs:
            raise ValueError("Contraste ajeno al panel o con estados superpuestos")
        category = classify_review(terminal="SUCCEEDED", contrast=bool(first and second), **flags)
        # Cada par cruzado es una distinción respaldada entre dos vistas.
        score = len(first) * len(second)
        scored.append({"index": candidate["index"], "literal": candidate["literal"],
                       "category": category, "evidence_pairs": score})
    selected = max(
        (row for row in scored if row["category"] in USEFUL),
        key=lambda row: (row["evidence_pairs"], -row["index"]),
        default=None,
    )
    return selected, scored
