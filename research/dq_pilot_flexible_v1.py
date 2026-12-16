"""Contrato offline Flexible para una ronda nativa de DQ-Pilot."""
from __future__ import annotations

import re
from typing import Any, Mapping

from research.dq_pilot_zero_shot_v1 import (
    DQPilotHostError, INTERNAL, TEMPORARY, _fold, build_native_messages, canonical_sha256, sha256_text,
)

from research.dq_pilot_e1_multivisual import multi_profile

CONTRACT = "dq-pilot-flexible-round-v1"
ROUND_COUNT = 3
DEFAULT_MAX_INTERROGATIVES = 3

CONCISE_SYSTEM_PROMPT = (
    "Return <think>one short sentence about the visual contrast</think> followed by "
    "<question>one concise question in the witness's language</question>. "
    "Ask about one observable scene detail that distinguishes the places and has not "
    "been answered. Use at most two brief clarifications about that same detail "
    "only if they help give one answer. Phrase possible features as options. "
    "Refer to the scene directly. Do not mention candidate images or labels."
)

SPANISH_SYSTEM_PROMPT = (
    "Entre <think> y </think>, resume en una o dos frases el contraste visual que justifica la pregunta. "
    "Entre <question> y </question>, escribe en español una pregunta principal sobre un rasgo visible que "
    "distinga los lugares y que la descripción o el diálogo aún no aclaren. Añade hasta "
    "dos aclaraciones sobre ese mismo rasgo solo si ayudan a dar una respuesta conjunta. "
    "Ancla la pregunta en elementos reconocibles de la escena. Evita izquierda y derecha sin un punto de vista explícito, y cualquier "
    "mención de las imágenes internas, candidatos o etiquetas. Presenta como opciones "
    "los rasgos que el testigo aún no haya confirmado."
)

CONCISE_EXPERIMENT = "FLEX-CPU-CONCISE-01"
SPANISH_EXPERIMENT = "FLEX-ES-CONCISE-01"
STOP_EXPERIMENT = "FLEX-ES-CONCISE-STOP-01"
SPANISH_SESSION = re.compile(r"dq-flex-es-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
STOP_SESSION = re.compile(r"dq-flex-es-stop-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
CONCISE_SESSION = re.compile(r"dq-flex-cpu-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")


def is_concise_request(request: Mapping[str, Any]) -> bool:
    session_id = str(request.get("session_id", ""))
    return CONCISE_SESSION.fullmatch(session_id) is not None or is_spanish_request(request)


def is_spanish_request(request: Mapping[str, Any]) -> bool:
    return (SPANISH_SESSION.fullmatch(str(request.get("session_id", ""))) is not None
            or uses_question_stop(request))


def uses_question_stop(request: Mapping[str, Any]) -> bool:
    session_id = request.get("session_id", "")
    return STOP_SESSION.fullmatch(str(session_id)) is not None or multi_profile(session_id) is not None


def build_concise_messages(*, image_refs, dialogue_history, spanish=False):
    native = build_native_messages(image_refs=image_refs, dialogue_history=dialogue_history)
    prompt = SPANISH_SYSTEM_PROMPT if spanish else CONCISE_SYSTEM_PROMPT
    native["messages"][0]["content"] = prompt
    native["system_prompt_sha256"] = sha256_text(prompt)
    return native


NATIVE_OUTPUT = re.compile(
    r"\A\s*<think>(?P<think>[^<>]+)</think>\s*"
    r"<question>(?P<question>[^<>]+)</question>\s*\Z"
)
UNRESOLVED = re.compile(
    r"\b(?:C[1-9]\d*|I[1-9]\d*|candidatas?|candidatos?|fotos?|fotografías?|"
    r"im[aá]gen(?:es)?|esa|ese|aquell[oa]|dicho lugar|allí|over there|that one)\b", re.I
)
CLARIFICATION_START = re.compile(
    r"^(?:es|son|está|están|tiene|tienen|se trata|de qué|de que|es decir|"
    r"is it|are they|does it|do they|what kind|what type)\b", re.I
)
DANGLING = re.compile(
    r"\b(?:a|al|con|de|del|el|en|la|las|los|o|por|un|una|y|"
    r"and|at|for|from|of|on|or|the|to|with)\s*\?\Z", re.I
)


LEADING_SPANISH_CLAUSE = re.compile(r"\A[^¿?<>.!¡,]+,\s*(?P<body>¿[^¿?]+\?)\Z")

FIXED_PEDESTRIAN_FEATURE = re.compile(r"\b(?:pasos?|señal(?:es)?)\s+(?:de|para)\s+peatones\b", re.I)
TRAFFIC_SIGN = re.compile(r"\bseñal(?:es)?\s+(?:de tráfico|vial(?:es)?)\b", re.I)
PEDESTRIAN_SIGN_TYPE = re.compile(r"\A¿(?:es|son)\s+de\s+peatones\b(?=\s*(?:[?,]|[oy]\b))", re.I)


def _depends_on_temporary_objects(question: str, main_question: str | None) -> bool:
    # Evaluate the existing veto outside terms naming fixed infrastructure.
    text = FIXED_PEDESTRIAN_FEATURE.sub(" ", question)
    if main_question and TRAFFIC_SIGN.search(main_question):
        text = PEDESTRIAN_SIGN_TYPE.sub(" ", text, count=1)
    return TEMPORARY.search(text) is not None


def _question_key(question: str) -> tuple[str, ...]:
    leading = LEADING_SPANISH_CLAUSE.fullmatch(question.strip())
    if leading:
        question = leading["body"]
    return tuple(re.findall(r"\w+", _fold(question)))


def split_interrogatives(block: str, *, maximum: int = DEFAULT_MAX_INTERROGATIVES) -> list[str]:
    if type(maximum) is not int or not 1 <= maximum <= DEFAULT_MAX_INTERROGATIVES:
        raise DQPilotHostError(["flexible:maximum_invalid"])
    parts = re.findall(r"[^?]*\?", block)
    if "".join(parts) != block or not parts:
        raise DQPilotHostError(["question:incomplete"])
    if len(parts) > maximum:
        raise DQPilotHostError(["question:interrogative_limit"])

    questions = []
    first = " ".join(parts[0].split())
    leading = LEADING_SPANISH_CLAUSE.fullmatch(first)
    spanish = first.startswith("¿") or leading is not None
    for index, part in enumerate(parts):
        question = " ".join(part.split())
        body = leading["body"] if leading and index == 0 else question
        if (body.startswith("¿") != spanish or "¿" in body[1:]
                or len(_question_key(body)) < 2 or DANGLING.search(body)
                or re.search(r"[.!¡]", question)):
            raise DQPilotHostError(["question:incomplete"])
        if INTERNAL.search(question) or UNRESOLVED.search(question):
            raise DQPilotHostError(["question:internal_or_ambiguous_reference"])
        if _depends_on_temporary_objects(question, questions[0] if questions else None):
            raise DQPilotHostError(["question:temporary"])
        questions.append(question)
    return questions


def project_flexible_round(
    raw: str,
    *,
    request: Mapping[str, Any],
    request_sha256: str,
    maximum: int = DEFAULT_MAX_INTERROGATIVES,
) -> dict[str, Any]:
    """Proyecta una pregunta conjunta y liga la revisión al contexto y raw privados."""
    index = request["round_index"]
    history = request["history"]["prior_questions"]
    if (type(index) is not int or not 0 <= index < ROUND_COUNT
            or request["history"]["turn_count"] != index or len(history) != index):
        raise DQPilotHostError(["flexible:round_history_invalid"])
    match = NATIVE_OUTPUT.fullmatch(raw)
    if not match or not match["think"].strip():
        raise DQPilotHostError(["native_output:format_invalid"])
    block = " ".join(match["question"].split())
    if len(block) > 500:
        raise DQPilotHostError(["question:too_long"])
    questions = split_interrogatives(block, maximum=maximum)
    if (request.get("observer_context_version") in {
            "dq-flexible-physical-observer-v3", "dq-flexible-physical-observer-v4",
            "dq-flexible-physical-observer-v6",
        }
            and any(not question.startswith("¿") for question in questions)):
        raise DQPilotHostError(["question:incomplete"])

    # Heurística de forma. La revisión de la escena resuelve correferencia y plausibilidad.
    previous = {_question_key(part) for row in history for part in re.findall(r"[^?]*\?", row)}
    contextual = request.get("observer_context_version") == "dq-flexible-physical-observer-v6" and index > 0
    if contextual:
        from src.tfg_phase0.dq_iterative_context import contextual_repeat

        prior = [part for row in history for part in re.findall(r"[^?]*\?", row)]
    for pos, question in enumerate(questions):
        key = _question_key(question)
        if key in previous:
            raise DQPilotHostError(["question:redundant"])
        if contextual and contextual_repeat(question, prior, request["iterative_context"]):
            raise DQPilotHostError(["question:contextual_repeat"])
        if pos and not CLARIFICATION_START.match(question.lstrip("¿")):
            raise DQPilotHostError(["question:clarification_unlinked"])
        previous.add(key)

    return {
        "contract_version": CONTRACT,
        "round": index + 1,
        "stage_before": f"E{index}",
        "stage_after": f"E{index + 1}",
        "main_question": questions[0],
        "clarifications": questions[1:],
        "public_question": " ".join(questions),
        "answer_count": 1,
        "maximum_interrogatives": maximum,
        "request_id": request["request_id"],
        "request_sha256": request_sha256,
        "panel_sha256": request["source_panel_sha256"],
        "ranking_sha256": request["source_ranking_sha256"],
        "native_output_sha256": sha256_text(raw),
        "semantic_review_required": True,
        "perceptual_review_required": True,
        "automatic_approval": False,
    }


def confirm_flexible_review(round_output: Mapping[str, Any], receipt: Mapping[str, Any]) -> None:
    """Comprueba una revisión dirigida de esa proyección, ligada al panel y al raw."""
    checks = {
        "same_visual_referent", "nonredundant", "grounded_options_or_neutral",
        "discriminative", "human_answerable",
    }
    if (receipt.get("round_sha256") != canonical_sha256(round_output)
            or receipt.get("ground_truth_used") is not False
            or not isinstance(receipt.get("reviewer"), str) or not receipt["reviewer"].strip()
            or not isinstance(receipt.get("checks"), Mapping) or set(receipt["checks"]) != checks
            or any(receipt["checks"][check] is not True for check in checks)):
        raise DQPilotHostError(["flexible:directed_review_required"])
