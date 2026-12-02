"""Contexto verificable para las rondas posteriores de DQ-Pilot Flexible."""

import re
import unicodedata

VERSION = "dq-flexible-iterative-history-v1"

CONCISE_OBSERVER_VERSION = "dq-flexible-physical-observer-v3"
ANCHORED_OBSERVER_VERSION = "dq-flexible-physical-observer-v4"
COMPACT_OBSERVER_VERSION = "dq-flexible-physical-observer-v5"
SUPERVISED_OBSERVER_VERSIONS = (CONCISE_OBSERVER_VERSION, ANCHORED_OBSERVER_VERSION, COMPACT_OBSERVER_VERSION)
CONCISE_OBSERVER_PROMPT = (
    "Usa las vistas para elegir un rasgo físico fijo que permita distinguir los lugares. "
    "Pregunta al testigo por un dato concreto de su entorno que siga abierto tras leer el diálogo "
    "y la descripción acumulada. Si ya se preguntó por un dato, elige otro. "
    "Escribe <think>una frase sobre el contraste visual</think> y después "
    "<question>una pregunta completa en español</question>. Dentro de <question>, coloca solo "
    "interrogativas con ¿ y ?. Añade hasta dos aclaraciones si precisan el mismo rasgo y aportan "
    "un dato nuevo. Evita listas y menciones a fotos, candidatos o etiquetas. "
    "Una vista ausente no aporta información sobre el lugar."
)
ANCHOR_INSTRUCTION = (
    " Usa referentes que el testigo pueda identificar desde donde está. "
    "Si un punto de vista o una relación espacial son inciertos, pregunta primero si existen."
)

OBSERVER_CONTEXT_VERSION = "dq-flexible-physical-observer-v2"
OBSERVER_SYSTEM_INSTRUCTION = (
    " Usa las fotos como evidencia interna para detectar diferencias observables. Dirige cada "
    "interrogativa al testigo del lugar físico, sin mencionar fotos, candidatos ni datos internos. "
    "Desde la primera ronda, lee la descripción inicial y toda la acumulada, y revisa todas las "
    "preguntas, aclaraciones y respuestas anteriores. Comprueba qué dato concreto pide cada "
    "interrogativa, incluida cada aclaración. Si el testigo ya dio ese dato, omite la interrogativa "
    "aunque puedas reformularla. Puedes preguntar por un elemento conocido si pides una propiedad "
    "distinta que siga sin resolver y ayude a distinguir los lugares."
)
OBSERVER_TASK = (
    "Pregunta al testigo por un detalle observable y discriminativo que siga sin resolver "
    "después de leer toda la descripción y el diálogo."
)

INSTRUCTION = (
    " En rondas posteriores, comprueba la pregunta y cada aclaración frente a todas las "
    "interrogativas anteriores. Omite repeticiones literales o reformuladas y rasgos ya "
    "confirmados. Una respuesta de duda o falta de visibilidad deja el rasgo sin verificar; "
    "no vuelvas a pedir ese dato. Elige otro rasgo fijo, observable y aún desconocido que "
    "diferencie las vistas actuales. Omite las aclaraciones si no aportan información nueva."
)


def observer_version(round_index, *, compact=False, archived=None):
    if archived is not None:
        return archived
    return COMPACT_OBSERVER_VERSION if compact and round_index == 2 else CONCISE_OBSERVER_VERSION


def from_session(original, turns):
    return {
        "version": VERSION,
        "original": original,
        "turns": [{key: turn[key] for key in ("round", "question", "clarifications", "answer")}
                  for turn in turns],
    }


def render(request, *, compact=False):
    """Comprueba que la vista estructurada coincide con el historial del validador."""
    context = request["iterative_context"]
    history = request["history"]
    if (not isinstance(context, dict) or set(context) != {"version", "original", "turns"}
            or context["version"] != VERSION or not _literal(context["original"])
            or request.get("automatic_abstention", False) is not False
            or request.get("visual_profile") != "B_adaptive"
            or request["round_index"] not in (1, 2)
            or not isinstance(context["turns"], list)
            or len(context["turns"]) != request["round_index"]):
        raise ValueError("Contexto iterativo fuera de contrato")

    legacy = [f"Witness: {context['original']}"]
    lines = ["\nDescripción inicial del testigo:", context["original"], "\nDiálogo anterior:"]
    prior_questions = []
    for index, turn in enumerate(context["turns"], 1):
        if (not isinstance(turn, dict) or set(turn) != {"round", "question", "clarifications", "answer"}
                or type(turn["round"]) is not int or turn["round"] != index
                or not _literal(turn["question"]) or not _literal(turn["answer"])
                or not isinstance(turn["clarifications"], list) or len(turn["clarifications"]) > 2
                or not all(map(_literal, turn["clarifications"]))):
            raise ValueError("Turno anterior incompleto o divergente")
        interrogatives = " ".join([turn["question"], *turn["clarifications"]])
        prior_questions.append(interrogatives)
        legacy.extend([f"You: {interrogatives}", f"Witness: {turn['answer']}"])
        lines.append(f"Pregunta principal {index}: {turn['question']}")
        lines.extend(f"Aclaración: {question}" for question in turn["clarifications"])
        lines.append(f"Respuesta literal del testigo: {turn['answer']}")
    if history["prior_questions"] != prior_questions or history["native_text"] != "\n".join(legacy):
        raise ValueError("El contexto iterativo diverge del historial original")
    return "\n".join(legacy if compact else lines)


def _literal(value):
    return isinstance(value, str) and bool(value.strip()) and "\x00" not in value


_UNCERTAINTY = re.compile(
    r"\b(?:no (?:lo )?se|no puedo (?:ver|distinguir|confirmar|precisar)|"
    r"no se (?:ve|distingue|aprecia)|no estoy segur[oa]|no recuerdo)\b"
)
_DEICTIC_SCOPE = re.compile(r"\b(en (?:esta|este) (zona|lugar|espacio|entorno)) ([a-z]+)$")
_LOCATED_SCOPE = re.compile(
    r"\b(?:me encuentro|estoy|nos encontramos|estamos) en (?:un|una|el|la) "
    r"(zona|lugar|espacio|entorno) ([a-z]+)\b"
)


def _words(text):
    normalized = unicodedata.normalize("NFD", text.casefold())
    return " ".join(re.findall(r"\w+", "".join(c for c in normalized if not unicodedata.combining(c))))


def render_observations(request):
    """Proyecta los literales del testigo y marca qué consultas ya se hicieron."""
    render(request, compact=True)
    context = request["iterative_context"]
    lines = ["Observaciones del testigo:", context["original"]]
    for turn in context["turns"]:
        requested = " / ".join(
            item.strip().removeprefix("¿").removesuffix("?")
            for item in (turn["question"], *turn["clarifications"])
        )
        answer = turn["answer"]
        label = "Respuesta con incertidumbre" if _UNCERTAINTY.search(_words(answer)) else "Respuesta literal"
        lines.extend((f"Dato ya preguntado {turn['round']}: {requested}", f"{label}: {answer}"))
    lines.append("Dato pendiente: una propiedad observable que siga sin describirse y no se haya preguntado.")
    return "\n".join(lines)


def contextual_repeat(question, previous, context):
    """Reconoce equivalencias limitadas sin equiparar referentes o propiedades nuevos."""
    observation = _words(context["original"])
    anchored = _LOCATED_SCOPE.match(observation)

    def key(text):
        words = _words(text)
        words = re.sub(r"^que clase de ", "que tipo de ", words)
        scope = _DEICTIC_SCOPE.search(words)
        if (scope and anchored and (scope[2], scope[3]) == anchored.groups()
                and observation.split().count(scope[2]) == 1):
            words = words[:scope.end(1)]
        return words

    current = key(question)
    return any(current == key(item) for item in previous)
