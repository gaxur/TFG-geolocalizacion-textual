"""Controles candidatos de utilidad y proyección literal de preguntas Flexible."""

from hashlib import sha256
import json
import re
from unicodedata import normalize


_BUILDING_TYPO = re.compile(r"(?<=de )edificos\b")
_NOMINAL_BUILDING_TYPO = re.compile(r"^(qué tipo de )edifico(?= |$)")
_BALCONY_LOANWORD = re.compile(r"(?<=tipo de )balconies\b")
_ASKED_TYPE = re.compile(r"^qué (?:tipo|clase) de ")
_TYPE_NOUN_NUMBER = re.compile(r"^(qué tipo de (?:ventana|paso))s\b")
_POSSESSED_ATTRIBUTE = re.compile(r"^(qué tipo de [\w -]+?) (?:presenta|muestra) (el|la) ")
_VISIBLE = re.compile(r"\bse (?:ve(?:n)?|observa(?:n)?|puede(?:n)? (?:ver|observar))\b")
_TRAILING_VIEW = re.compile(r" que (?:ves|se ve|has visto)$")
CLARIFICATION_REJECTION_CODES = frozenset({
    "question:clarification_unlinked", "question:incomplete", "question:internal_or_ambiguous_reference",
    "question:temporary", "question:redundant", "question:contextual_repeat",
})


def native_rejection(terminal_bytes, decision_bytes, request_sha256):
    """Comprueba el compromiso nativo y devuelve solo el motivo publicable."""
    from .dq_recovery_policy import NATIVE_QUESTION_ISSUES

    terminal, decision = json.loads(terminal_bytes), json.loads(decision_bytes)
    if not (terminal["contract_version"] == "dq-pilot-generation-terminal-commit-v1"
            and terminal["status"] == "HOST_REJECTED"
            and terminal["request_sha256"] == decision["request_sha256"] == request_sha256
            and terminal["refs"]["host_decision_sha256"] == sha256(decision_bytes).hexdigest()
            and terminal["refs"]["raw_commit_sha256"] == decision["raw_commit_sha256"]
            and decision["decision"] == "REJECT" and decision["publishable"] is False):
        return None
    reasons = decision.get("reason_codes", [])
    if not isinstance(reasons, list) or not all(isinstance(reason, str) for reason in reasons):
        return None
    return next((NATIVE_QUESTION_ISSUES[reason] for reason in reasons if reason in NATIVE_QUESTION_ISSUES),
                "invalid_output")


def same_question_literal(first, second):
    """Compara la pregunta completa con correcciones y equivalencias acotadas."""
    def key(question):
        text = " ".join(normalize("NFC", question).lower().split()).strip("¿? ")
        text = _ASKED_TYPE.sub("qué tipo de ", text)
        text = _BUILDING_TYPO.sub("edificios", text)
        text = _NOMINAL_BUILDING_TYPO.sub(r"\g<1>edificio", text)
        text = _BALCONY_LOANWORD.sub("balcones", text)
        text = _TYPE_NOUN_NUMBER.sub(r"\1", text)
        text = _POSSESSED_ATTRIBUTE.sub(r"\1 tiene \2 ", text)
        return _TRAILING_VIEW.sub("", _VISIBLE.sub("se ve", text))

    return key(first) == key(second)


def classify_review(*, terminal, methodological, answerable, grounded, novel, contrast, minor_style=False):
    """Clasifica el resultado de una revisión vinculada al panel y al historial."""
    if terminal != "SUCCEEDED":
        return "computational_failure"
    for acceptable, code in (
        (methodological, "methodological_violation"), (answerable, "unanswerable"),
        (grounded, "unsupported_premise"), (novel, "redundant"),
        (contrast, "limited_discrimination"),
    ):
        if not acceptable:
            return code
    return "useful_minor_style" if minor_style else "useful"


def confirm_literal_main_review(projection, receipt, confirm):
    """Requiere un veredicto explícito para la principal del mismo raw."""
    review = receipt.get("main_only_review")
    if not projection["clarifications"] or not isinstance(review, dict):
        return False
    if review.get("reviewer") != receipt.get("reviewer") or receipt.get("ground_truth_used") is not False:
        return False
    standalone = {**projection, "clarifications": [], "public_question": projection["main_question"]}
    confirm(standalone, review)
    return True


def literal_main_candidate(raw, *, request, request_sha256, terminal):
    """Aísla una principal completa para una revisión nueva, sin publicarla."""
    from research import dq_pilot_flexible_v1 as flexible

    if terminal != "SUCCEEDED":
        return None
    try:
        flexible.project_flexible_round(raw, request=request, request_sha256=request_sha256)
    except flexible.DQPilotHostError as exc:
        if len(exc.reasons) != 1 or exc.reasons[0] not in CLARIFICATION_REJECTION_CODES:
            return None
        validator = exc.reasons[0]
    else:
        return None
    block = flexible.NATIVE_OUTPUT.fullmatch(raw)
    if block is None:
        return None
    main = re.match(r"[^?]+\?", block["question"])
    if main is None:
        return None
    discarded = re.findall(r"[^?]*\?|[^?]+$", block["question"][main.end():].strip())
    if not 1 <= len(discarded) <= 2:
        return None
    start, end = block.start("question") + main.start(), block.start("question") + main.end()
    projected_native = raw[:end] + raw[block.end("question"):]
    try:
        projected = flexible.project_flexible_round(projected_native, request=request, request_sha256=request_sha256)
    except flexible.DQPilotHostError:
        return None
    return {"status": "review_required", "native_output_sha256": sha256(raw.encode()).hexdigest(),
            "request_sha256": request_sha256, "span": [start, end], "literal": raw[start:end],
            "discarded": discarded, "validator": validator,
            "projection": projected, "automatic_approval": False}
