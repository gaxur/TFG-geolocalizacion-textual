"""Política de desarrollo común para las preguntas adaptativas de DQ-Pilot."""

VERSION = "dq-physical-contrast-bounded-v1"
WITNESS_VERSION = "dq-physical-contrast-bounded-v2"
FLEXIBLE_VERSION = "dq-flexible-admission-v1"
FOCUSED_FLEXIBLE_VERSION = "dq-flexible-admission-v2"
GROUNDED_FLEXIBLE_VERSION = "dq-flexible-admission-v3"
NEUTRAL_FLEXIBLE_VERSION = "dq-flexible-admission-v4"
FOCUSED_OBSERVATION_VERSION = "dq-flexible-admission-v6"
SIMPLE_RETRY_VERSION = "dq-flexible-admission-v7"
DIRECTED_OBSERVATION_VERSION = "dq-flexible-admission-v8"
DIRECTED_FIRST_OBSERVATION_VERSION = "dq-flexible-admission-v8-directed-first"
CLAUSE_OBSERVATION_VERSION = "dq-flexible-admission-v9-clause"
DIRECTED_OBSERVATION_VERSIONS = (
    DIRECTED_OBSERVATION_VERSION, DIRECTED_FIRST_OBSERVATION_VERSION, CLAUSE_OBSERVATION_VERSION,
)
GROUNDED_FLEXIBLE_VERSIONS = (
    GROUNDED_FLEXIBLE_VERSION, NEUTRAL_FLEXIBLE_VERSION, FOCUSED_OBSERVATION_VERSION, SIMPLE_RETRY_VERSION,
    *DIRECTED_OBSERVATION_VERSIONS,
)
FLEXIBLE_VERSIONS = (FLEXIBLE_VERSION, FOCUSED_FLEXIBLE_VERSION, *GROUNDED_FLEXIBLE_VERSIONS)
VERSIONS = (VERSION, WITNESS_VERSION, *FLEXIBLE_VERSIONS)
MAX_GENERATIONS = 2
TECHNICAL_END = "DIALOGUE_TECHNICAL_RECOVERY_EXHAUSTED"
INSUFFICIENT_PANEL = "DIALOGUE_NOT_STARTED_INSUFFICIENT_PANEL"

# A failed or unverified release, invalid identity and cancellation are hard stops.
RECOVERABLE = {
    "INVALID_QUESTION": "semantic",
    "STOPPED_MEMORY": "computational",
}

CONTRAST_TASK = (
    "Compara las fotos internamente y elige una diferencia física fija que se vea en al menos "
    "dos lugares. Un rasgo fuera de cuadro u oculto queda sin determinar. Excluye la luz, "
    "el clima, los vehículos y otros detalles pasajeros. Relee el relato completo y las "
    "respuestas: elige una sola propiedad aún desconocida que tampoco se haya preguntado. "
    "Si el testigo ya mencionó el referente, pide un atributo nuevo. Si su presencia o su "
    "relación con otro elemento es incierta, pregunta si existe antes de atribuirle propiedades. "
    "En <think> identifica los dos estados observados. En <question> escribe una pregunta breve "
    "dirigida al testigo sobre su entorno físico. Usa referentes del relato o una pregunta de "
    "presencia, sin aludir a fotos, números, candidatos ni a posiciones dentro de una imagen."
)
SEMANTIC_RETRY = (
    " La pregunta anterior no superó la revisión. Elige otro contraste físico y formula la "
    "pregunta sin dar por cierta una ubicación, una relación o un atributo que el testigo no confirmó."
)

WITNESS_TASK = (
    "Identifica una propiedad física fija con dos estados visibles en las fotos. Si un elemento queda "
    "fuera del encuadre, su estado es desconocido. Elige un detalle que el testigo aún no haya descrito "
    "y que no se le haya preguntado. Si el referente es conocido, nómbralo y pide un atributo nuevo. "
    "Si su presencia es incierta, pregunta si se ve. Escribe el contraste en <think>…</think>. "
    "En <question> escribe solo una interrogativa completa en español, desde ¿ hasta ?. "
    "Dirígete al testigo en segunda persona y menciona únicamente lo que puede observar a su alrededor."
)
WITNESS_RETRY = (
    " La pregunta anterior se rechazó. Elige otro rasgo fijo. Comprueba que la pregunta empiece por ¿, "
    "se entienda por sí sola y pueda responderse desde el lugar sin haber visto las fotos."
)

FLEXIBLE_TASK = (
    "Pregunta por una propiedad física fija y observable que siga sin conocerse ni se haya "
    "preguntado. Si las vistas muestran una diferencia clara, prioriza esa propiedad. Si no, "
    "pregunta por otro detalle que aporte información. Nombra un referente reconocible. "
    "Si es visible, pregunta cómo es; si su presencia es incierta, pregunta si se ve. "
    "Admite que el testigo no lo vea o no pueda distinguirlo. No menciones las vistas. "
    "En <think> indica brevemente qué dato falta. En <question> escribe una sola pregunta "
    "completa en español, desde ¿ hasta ?."
)
FLEXIBLE_RETRY = (
    " La pregunta anterior tiene un defecto de validez. Elige otro detalle físico pendiente "
    "y formula una pregunta que pueda entenderse y responderse desde el lugar."
)

FOCUSED_TASK = (
    "Elige un elemento reconocible de la escena y pide un dato que no aparezca en el relato "
    "ni se haya preguntado. Puedes explorar material, forma, número de plantas, pavimento, "
    "mobiliario, vegetación o configuración de la vía. Si las vistas muestran variantes claras "
    "del mismo detalle, dales prioridad. También sirve un detalle que amplíe el relato. "
    "Si el elemento está confirmado, pregunta cómo es. Si su presencia es incierta, pregunta si se ve. "
    "En <think> elige el elemento y el detalle pendiente. En <question> nombra el elemento "
    "o su posición en el entorno y pide ese dato concreto en una sola frase de ¿ a ?. "
    "Escribe en español para alguien que está allí. Admite que no lo vea o no pueda distinguirlo."
)
FOCUSED_RETRY = (
    " Elige un nuevo detalle concreto, sitúalo en el entorno de la persona y pregunta "
    "solo por ese dato."
)

GROUNDED_TASK = (
    "Pide un solo dato físico nuevo. Primero elige el referente: usa un objeto o lugar que el testigo "
    "ya confirmó, o explora qué hay en una zona confirmada. Un detalle de una vista solo propone "
    "qué explorar: si falta confirmar que el elemento existe, pregunta por su presencia. "
    "Para dar por hecha una relación, ambos elementos deben estar identificados en el relato. "
    "Si hay una corrección, usa la observación más reciente. "
    "Con el referente elegido, pide una propiedad concreta (forma, material, número de plantas o tipo). "
    "En <think> anota brevemente el referente y el dato. En <question> escribe una pregunta con ¿ y ? "
    "que la persona pueda responder mirando su entorno."
)
GROUNDED_RETRY = (
    " En este segundo intento basta un único rasgo fijo nuevo de un referente claro. "
    "Si falta un referente confirmado, explora un solo elemento por su presencia en una zona conocida."
)

NEUTRAL_TASK = (
    "Pide al testigo un solo dato físico concreto que pueda observar desde donde está. "
    "Revisa los hechos y las preguntas anteriores. Elige un dato que siga abierto. "
    "Para preguntar por un atributo, nombra un elemento que el testigo ya identificó. "
    "Si falta confirmar el elemento, su atributo o su posición, pregunta de forma neutral "
    "por ese único dato. Da por hecha una relación solo si el testigo la confirmó. "
    "Una diferencia visible entre vistas ayuda a elegir. También sirve explorar un rasgo "
    "fijo nuevo en una zona conocida. En <think> indica brevemente el dato pendiente. "
    "En <question> escribe una pregunta completa en español, de ¿ a ?, sobre el entorno del testigo."
)
NEUTRAL_RETRY = (
    " En este segundo intento cambia de dato. Elige una propiedad sencilla de un referente claro "
    "o pregunta por la presencia de un solo elemento fijo en una zona conocida."
)

SIMPLE_RETRY_TASK = (
    "Segundo intento. Pide una sola propiedad física sencilla, observable y todavía desconocida. "
    "Usa un referente que el testigo pueda identificar. Si su presencia es incierta, pregunta si se ve "
    "un solo elemento fijo en una zona conocida. Elige un dato distinto de los ya preguntados y del "
    "intento rechazado. Basta una observación que aclare el relato. Formula la pregunta de modo que "
    "el testigo pueda responder que no lo ve o no puede confirmarlo. Escribe <think>el dato pendiente</think> "
    "y <question>una única pregunta completa en español, de ¿ a ?</question>."
)

DIRECTED_RETRY_TASK = (
    "Pregunta por el único dato indicado en el objetivo. Nombra el referente dentro de la pregunta. "
    "Usa palabras naturales para alguien que está allí. Escribe <think>el dato que falta</think> y "
    "<question>una pregunta completa en español, de ¿ a ?</question>. Basta una observación sencilla."
)
DIRECTED_UNANCHORED_TASK = (
    "Elige en las vistas un solo elemento fijo que tenga sentido explorar desde el entorno descrito. "
    "Pregunta únicamente si la persona puede verlo. La foto propone el elemento y el testigo confirma "
    "su presencia. Escribe <think>el elemento que falta confirmar</think> y "
    "<question>una pregunta completa en español, de ¿ a ?</question>."
)

SIMPLE_RETRY_HINTS = {
    "internal_reference": "Describe el entorno visible para el testigo sin mencionar fotos o etiquetas internas.",
    "incomplete_question": "Escribe la interrogativa entera y nombra el referente dentro de la pregunta.",
}
DIRECTED_RETRY_HINTS = {
    **SIMPLE_RETRY_HINTS,
    "invalid_output": "Entrega una sola interrogativa completa en el bloque de pregunta.",
    "natural_spanish": "Escribe la pregunta completa en español claro y usa palabras habituales.",
}
NATIVE_QUESTION_ISSUES = {
    "native_output:format_invalid": "invalid_output",
    "question:clarification_unlinked": "single_question",
    "question:contextual_repeat": "nonredundant",
    "question:incomplete": "incomplete_question",
    "question:internal_or_ambiguous_reference": "internal_or_ambiguous_reference",
    "question:interrogative_limit": "single_question",
    "question:redundant": "nonredundant",
    "question:temporary": "physical_environment",
    "question:too_long": "invalid_output",
}
DIRECTED_RETRY_HINTS["internal_or_ambiguous_reference"] = (
    "Nombra un referente físico que el testigo pueda reconocer en su entorno."
)

REVIEW_RETRY_HINTS = {
    "nonredundant": "Descarta la propiedad ya descrita o preguntada.",
    "grounded_options_or_neutral": "Pregunta si el rasgo se ve antes de darlo por presente o situado.",
    "same_visual_referent": "Elige un único referente físico que se pueda identificar desde el lugar.",
    "discriminative": "Comprueba que se vean dos estados distintos de la propiedad antes de preguntar.",
    "human_answerable": "Pregunta por un detalle que el testigo pueda distinguir desde su posición.",
    "physical_environment": "Limita la pregunta a una característica física y observable del entorno.",
    "single_question": "Formula solo una interrogativa completa sobre una propiedad.",
}

REVIEW_CHECKS = (
    "nonredundant", "grounded_options_or_neutral", "same_visual_referent", "human_answerable", "discriminative",
)


def retry_hints(version):
    if version in DIRECTED_OBSERVATION_VERSIONS:
        return {key: value for key, value in (REVIEW_RETRY_HINTS | DIRECTED_RETRY_HINTS).items()
                if key != "discriminative"}
    if version == SIMPLE_RETRY_VERSION:
        return {key: value for key, value in (REVIEW_RETRY_HINTS | SIMPLE_RETRY_HINTS).items()
                if key != "discriminative"}
    if version in FLEXIBLE_VERSIONS:
        return {key: value for key, value in REVIEW_RETRY_HINTS.items() if key != "discriminative"}
    return {key: REVIEW_RETRY_HINTS[key] for key in (*REVIEW_CHECKS[:3], "discriminative", "human_answerable")}


def admission_level(checks, *, physical_environment, single_question):
    """Clasifica una revisión completa. False en discriminación expresa utilidad limitada."""
    if (not isinstance(checks, dict) or set(checks) != set(REVIEW_CHECKS)
            or any(type(value) is not bool for value in checks.values())
            or type(physical_environment) is not bool or type(single_question) is not bool):
        raise ValueError("La revisión flexible debe evaluar todos los criterios con booleanos")
    failures = [key for key in REVIEW_CHECKS if key != "discriminative" and not checks[key]]
    if not physical_environment:
        failures.append("physical_environment")
    if not single_question:
        failures.append("single_question")
    if failures:
        return "C", failures
    return ("A" if checks["discriminative"] else "B"), failures


def valid_rejected_question(question):
    """Admite solo una interrogativa literal para citarla en el reintento."""
    return (isinstance(question, str) and 5 <= len(question) <= 280 and question.startswith("¿")
            and question.endswith("?") and question.count("¿") == question.count("?") == 1
            and question.isprintable() and not any(c in question for c in "<>«»"))


def contrast_prompt(native, request, base_prompt, *, semantic_retry=False):
    """Preserva las imágenes y el historial íntegro del contrato Flexible."""
    base_task = base_prompt(native, request)
    user = native["messages"][1]
    context, _, _ = user["content"][-1]["text"].rpartition("\n\n")
    if accumulated := request.get("accumulated_description"):
        context += "\n\nDescripción acumulada de referencia:\n" + accumulated
    task = base_task if request["round_index"] == 2 else CONTRAST_TASK
    if semantic_retry:
        task += SEMANTIC_RETRY
    user["content"][-1]["text"] = f"{context}\n\n{task}"
    return task


def recovery_category(code, *, released):
    """Un terminal con custodia incompleta impide cualquier recuperación automática."""
    return RECOVERABLE.get(code) if released is True else None
