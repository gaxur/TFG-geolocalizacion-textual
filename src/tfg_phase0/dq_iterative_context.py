"""Contexto verificable para las rondas posteriores de DQ-Pilot Flexible."""

import re
import unicodedata

VERSION = "dq-flexible-iterative-history-v1"

CONCISE_OBSERVER_VERSION = "dq-flexible-physical-observer-v3"
ANCHORED_OBSERVER_VERSION = "dq-flexible-physical-observer-v4"
COMPACT_OBSERVER_VERSION = "dq-flexible-physical-observer-v5"
UNNUMBERED_OBSERVER_VERSION = "dq-flexible-physical-observer-v6"
SUPERVISED_OBSERVER_VERSIONS = (
    CONCISE_OBSERVER_VERSION, ANCHORED_OBSERVER_VERSION, COMPACT_OBSERVER_VERSION, UNNUMBERED_OBSERVER_VERSION,
)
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


def unnumbered_observer_prompt(native, request):
    """Adapt the validated anchored conversation for an observer who only sees the physical scene."""
    recovery = request.get("question_recovery")
    if recovery is not None:
        from .dq_recovery_policy import (
            CLAUSE_OBSERVATION_VERSION, DIRECTED_FIRST_OBSERVATION_VERSION, DIRECTED_OBSERVATION_VERSIONS,
            DIRECTED_RETRY_TASK, DIRECTED_UNANCHORED_TASK,
            FLEXIBLE_RETRY, FLEXIBLE_TASK, FLEXIBLE_VERSION, FLEXIBLE_VERSIONS, FOCUSED_FLEXIBLE_VERSION,
            FOCUSED_RETRY, FOCUSED_TASK, FOCUSED_OBSERVATION_VERSION, GROUNDED_FLEXIBLE_VERSION, GROUNDED_FLEXIBLE_VERSIONS,
            GROUNDED_RETRY, GROUNDED_TASK, NEUTRAL_FLEXIBLE_VERSION, NEUTRAL_RETRY, NEUTRAL_TASK,
            SIMPLE_RETRY_TASK, SIMPLE_RETRY_VERSION, VERSIONS, WITNESS_RETRY, WITNESS_TASK,
            WITNESS_VERSION, contrast_prompt, retry_hints, valid_rejected_question,
        )

        if (not isinstance(recovery, dict) or not {"version", "retry"} <= recovery.keys()
                or recovery.keys() - ({"version", "retry", "rejected_question", "review_issue"}
                                      | ({"admitted_spans", "previous_rejections"}
                                         if recovery.get("version") == CLAUSE_OBSERVATION_VERSION else set()))
                or recovery["version"] not in VERSIONS
                or recovery["retry"] not in (None, "computational", "semantic")):
            raise ValueError("Política de recuperación de preguntas divergente")
        version = recovery["version"]
        directed = version in (WITNESS_VERSION, *FLEXIBLE_VERSIONS)
        hints = retry_hints(version)
        if "rejected_question" in recovery and (
            not directed or recovery["retry"] != "semantic"
            or not valid_rejected_question(recovery["rejected_question"])
        ):
            raise ValueError("Pregunta rechazada fuera del reintento semántico")
        if "review_issue" in recovery and (
            not directed or recovery["retry"] != "semantic"
            or not isinstance(recovery["review_issue"], str) or recovery["review_issue"] not in hints
        ):
            raise ValueError("Motivo de revisión divergente")
        if directed:
            _unnumbered_observer_prompt(native, request)
            content = native["messages"][1]["content"]
            if version == CLAUSE_OBSERVATION_VERSION:
                return clause_observer_prompt(native, request, hints)
            context, _, _ = content[-1]["text"].rpartition("\n\n")
            task, retry = {
                WITNESS_VERSION: (WITNESS_TASK, WITNESS_RETRY),
                FLEXIBLE_VERSION: (FLEXIBLE_TASK, FLEXIBLE_RETRY),
                FOCUSED_FLEXIBLE_VERSION: (FOCUSED_TASK, FOCUSED_RETRY),
                GROUNDED_FLEXIBLE_VERSION: (GROUNDED_TASK, GROUNDED_RETRY),
                NEUTRAL_FLEXIBLE_VERSION: (NEUTRAL_TASK, NEUTRAL_RETRY),
                FOCUSED_OBSERVATION_VERSION: (NEUTRAL_TASK, NEUTRAL_RETRY),
                SIMPLE_RETRY_VERSION: (NEUTRAL_TASK, NEUTRAL_RETRY),
                **dict.fromkeys(DIRECTED_OBSERVATION_VERSIONS, (NEUTRAL_TASK, NEUTRAL_RETRY)),
            }[version]
            if version in GROUNDED_FLEXIBLE_VERSIONS:
                context = "\n" + render_grounded_observations(request, directed=version in DIRECTED_OBSERVATION_VERSIONS)
            if (version in DIRECTED_OBSERVATION_VERSIONS
                    and (recovery["retry"] or version == DIRECTED_FIRST_OBSERVATION_VERSION)):
                focus = directed_observation(request)
                if focus is not None:
                    referent, attribute = focus
                    content[0]["text"] = (
                        f"Objetivo de la pregunta · Referente observado «{referent}» · "
                        f"Único dato pendiente «{attribute}». Vistas de referencia para uso interno:"
                    )
                    task = DIRECTED_RETRY_TASK
                else:
                    task = DIRECTED_UNANCHORED_TASK
                if rejected := recovery.get("rejected_question"):
                    context += f"\nConsulta descartada en esta ronda · «{rejected}»."
                if issue := recovery.get("review_issue"):
                    context += "\nDefecto del intento anterior · " + hints[issue]
            elif recovery["retry"] == "semantic":
                if version == SIMPLE_RETRY_VERSION:
                    task = SIMPLE_RETRY_TASK
                    if rejected := recovery.get("rejected_question"):
                        context += f"\nIntento rechazado en esta ronda: «{rejected}»."
                else:
                    task += retry
                if version in (WITNESS_VERSION, FLEXIBLE_VERSION) and (rejected := recovery.get("rejected_question")):
                    task += f" Se rechazó «{rejected}». Solicita una propiedad física distinta."
                if issue := recovery.get("review_issue"):
                    task += " " + hints[issue]
            if version in (FOCUSED_OBSERVATION_VERSION, SIMPLE_RETRY_VERSION):
                focus = pending_observation(request)
                if focus is not None:
                    referent, attribute = focus
                    content[0]["text"] = (
                        f"Referente ya observado por el testigo: «{referent}». "
                        f"Dato físico pendiente para explorar: {attribute}. "
                        "Formula una sola pregunta sobre este dato si resulta observable. Puedes preguntar "
                        "por otro detalle nuevo y concreto si este no se puede apreciar. "
                        "Las vistas de referencia son internas:"
                    )
            content[-1]["text"] = f"{context}\n\n{task}"
            return task
        if recovery["retry"] == "semantic":
            return contrast_prompt(native, request, _unnumbered_observer_prompt, semantic_retry=True)
        if request["round_index"] == 2:
            # The compact Q3 profile keeps the anchored system and adaptive image layout.
            content = native["messages"][1]["content"]
            content[-1] = {"type": "text", "text": "\n" + render_observations(request)}
            return content[0]["text"]
    return _unnumbered_observer_prompt(native, request)


def _unnumbered_observer_prompt(native, request):
    system, user = native["messages"]
    history = render_observations(request) if request["round_index"] else (
        "Observaciones del testigo:\n" + request["history"]["native_text"].removeprefix("Witness: ")
    )
    task = ("Escribe la próxima pregunta para el testigo. Trátalo de tú y pregunta por una propiedad "
            "física concreta que pueda observar en su entorno. Las vistas son referencias internas. "
            "Si ofreces opciones, que sean valores de esa misma propiedad.")
    if request["round_index"]:
        task = ("Pregunta por una propiedad física concreta del entorno que siga pendiente y que el "
                "testigo pueda observar desde donde está. Las vistas son referencias internas. "
                "Si la pregunta principal basta, termina ahí. Añade una aclaración únicamente si "
                "precisa esa misma propiedad con una opción o un ejemplo. Si la añades, empieza "
                "con «¿Es…?», «¿Tiene…?» o «¿De qué…?» y nombra el referente dentro de la pregunta. "
                "Una segunda propiedad no es una aclaración de la primera.")
    if request["round_index"] == 2 and "question_recovery" in request:
        task = ("Las dos consultas anteriores ya están hechas. Descarta una pregunta que pueda contestarse "
                "con el relato o una respuesta anterior, aunque quede incertidumbre. Compara dos vistas "
                "para elegir una sola diferencia física fija. Prioriza un referente por el que aún no se "
                "haya preguntado. Si su presencia es incierta, pregunta si se ve. Si ya fue descrito, pide "
                "un solo atributo nuevo y concreto. Escribe <think>una frase sobre el contraste</think> y "
                "después una única interrogativa completa en <question>…</question>.")
    system["content"] += " Pide una observación al testigo y evita clasificar el relato por escenas."
    user["content"] = [
        {"type": "text", "text": "Vistas de referencia para uso interno:"},
        *(item for item in user["content"] if item["type"] == "image"),
        {"type": "text", "text": f"\n{history}\n\n{task}"},
    ]
    return task


def contrasting_observer_prompt(native, request):
    """Instrucción candidata. El formato Flexible y sus comprobaciones se conservan."""
    unnumbered_observer_prompt(native, request)
    _, user = native["messages"]
    context, _, _ = user["content"][-1]["text"].rpartition("\n\n")
    accumulated = request.get("accumulated_description")
    if accumulated:
        context += "\n\nDescripción acumulada de referencia:\n" + accumulated
    task = (
        "Compara dos referencias con estados distintos y visibles de una misma propiedad física fija. "
        "Descarta diferencias de luz ambiental, sombras, clima y elementos móviles. "
        "Si una vista oculta el rasgo, su estado es desconocido. "
        "Antes de preguntar, coteja el referente y la propiedad con el relato y las respuestas. "
        "Salta cualquier dato ya dado o preguntado, aunque la respuesta fuera incierta. "
        "Usa un referente conocido para pedir otra propiedad pendiente. "
        "Si el testigo no confirmó el lugar o el elemento, pregunta si está presente sin darlo por hecho. "
        "En <think> indica solo el contraste concreto. En <question> pide un detalle observable, "
        "sin mencionar vistas ni candidatos. Incluye una aclaración solo si precisa esa misma propiedad."
    )
    user["content"][-1]["text"] = f"{context}\n\n{task}"
    return task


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


_UNCONFIRMED = re.compile(
    r"\b(?:no|ni|quizas?|tal vez|parece[nr]?|pued[eo] ser|podria[n]?|"
    r"posiblemente|probablemente|sin confirmar|no confirmado)\b"
)
_GENERIC_DETAIL = re.compile(
    r"^(?:que|cual es la) (?:otra )?(?:propiedad(?: fisica)?|caracteristica(?: fisica)?) "
    r"(?:hay|se (?:ve|observa|aprecia|puede (?:ver|observar|apreciar))|destaca)\b"
)
_SECOND_QUESTION = re.compile(
    r"\b[yo]\s+(?:(?:a|con|de|en|por)\s+)?(?:qué|cuál(?:es)?|cómo|dónde|cuándo|cuánt[oa]s?)\b",
    re.IGNORECASE,
)
_INDEPENDENT_QUESTION = re.compile(
    r"\by\s+(?:(?:también\s+)?(?:ves|distingues|observas|hay|puedes (?:ver|distinguir|observar)))\b",
    re.IGNORECASE,
)
_SEPARATED_ANCHORS = re.compile(
    r"\bsepar(?:a|an|ar) (?:el|la|los|las) (?P<left>[a-z]+)(?: [a-z]+){0,3}?"
    r" de (?:el|la|los|las) (?P<right>[a-z]+)\b"
)

_UNCONFIRMED_REPLY = re.compile(r"(?:no puedo confirmarlo|no puedo comprobarlo|no lo se)")
_KNOWN_PLACE = r"(?P<place>la plaza|la calle|el parque|el jardin)"
_OBSERVED_ENTITY_QUESTION = re.compile(
    rf"(?:hay (?:un|una) (?P<presence>.+?)|que (?P<identification>.+?) (?:puedes ver|ves))"
    rf" en {_KNOWN_PLACE}(?: que (?:has visto|ves))?"
)


def _repeats_unconfirmed_presence(words, grounded, turns):
    current = _OBSERVED_ENTITY_QUESTION.fullmatch(words)
    if current is None or grounded.count(current["place"].split()[1]) != 1:
        return False
    subject = current["presence"] or current["identification"]
    for turn in turns:
        if not _UNCONFIRMED_REPLY.fullmatch(_words(turn["answer"])):
            continue
        previous = _OBSERVED_ENTITY_QUESTION.fullmatch(_words(turn["question"]))
        if previous and previous["presence"] == subject and previous["place"] == current["place"]:
            return True
    return False


def witness_fragments(original, turns):
    """Conserva el literal y aparta las cláusulas que no permiten afirmar presencia."""
    grounded, unresolved = [], []
    for literal in (original, *(turn["answer"] for turn in turns)):
        for clause in re.split(r"(?<=[.!?])\s+|\n+", literal.strip()):
            if not clause:
                continue
            destination = unresolved if _UNCONFIRMED.search(_words(clause)) else grounded
            destination.append(clause)
    return grounded, unresolved


def render_grounded_observations(request, *, directed=False):
    if request["round_index"]:
        render(request, compact=True)
        context = request["iterative_context"]
        original, turns = context["original"], context["turns"]
    else:
        original, turns = request["history"]["native_text"].removeprefix("Witness: "), []
    if directed:
        grounded, unresolved = directed_witness_fragments(original, turns)
    else:
        grounded, unresolved = witness_fragments(original, turns)
    lines = ["Hechos explícitos del testigo:", *(grounded or ["Sin observaciones afirmativas."])]
    if unresolved:
        lines += ["Incertidumbre o negación, sin acreditar presencia:", *unresolved]
    if turns:
        lines.append("Datos ya preguntados:")
        for turn in turns:
            lines.extend((turn["question"], *turn["clarifications"]))
    return "\n".join(lines)


_OBSERVATION_DIMENSIONS = {
    "calle": ("anchura", "trazado", "pavimento"),
    "plaza": ("pavimento", "forma", "anchura"),
    "edificio": ("color exterior", "material visible", "número de plantas"),
    "torre": ("forma", "material visible", "color exterior"),
    "fachada": ("color exterior", "material visible", "forma"),
    "cafetería": ("acceso exterior", "color exterior"),
    "parque": ("pavimento", "anchura", "trazado"),
    "camino": ("pavimento", "anchura", "trazado"),
}
_DIMENSION_MARKERS = {
    "anchura": r"anch[ao]|estrech[ao]|anchura|ancho",
    "trazado": r"trazado|rect[ao]|curv[ao]|gira|dobla|curva",
    "pavimento": r"paviment\w*|suelo|asfalt\w*|adoquin\w*|empedrad\w*|baldos\w*",
    "forma": r"forma|cuadrad\w*|redond\w*|rectangul\w*|circular\w*",
    "color exterior": r"color\w*|beige|grises?|blanc\w*|roj\w*|amarill\w*|oscur\w*|clar\w*",
    "material visible": r"material\w*|ladrill\w*|piedra|hormigon|cristal|madera|metal",
    "acceso exterior": r"acceso\w*|entrada\w*|puerta\w*|escalon\w*",
    "número de plantas": r"plantas?|pisos?|alturas?",
}
_REFERENT = re.compile(r"\b(el|la|un|una) (" + "|".join(_OBSERVATION_DIMENSIONS) + r")\b", re.IGNORECASE)


def pending_observation(request):
    """Orienta la generación hacia una propiedad aún abierta de un referente literal."""
    if request["round_index"]:
        context = request["iterative_context"]
        original, turns = context["original"], context["turns"]
    else:
        original, turns = request["history"]["native_text"].removeprefix("Witness: "), []
    grounded, _ = witness_fragments(original, turns)
    queries = [literal for turn in turns for literal in (turn["question"], *turn["clarifications"])]
    if rejected := request.get("question_recovery", {}).get("rejected_question"):
        queries.append(rejected)
    anchors = {}
    introduced = {}
    for clause in grounded:
        for mention in _REFERENT.finditer(clause):
            article, head = (item.casefold() for item in mention.groups())
            _, fragments = anchors.setdefault(head, (mention[0], []))
            fragments.append(clause)
            if article in {"un", "una"}:
                introduced[head] = introduced.get(head, 0) + 1
    for head, (literal, fragments) in anchors.items():
        if introduced.get(head, 0) > 1:
            continue
        relevant = [query for query in queries if _words(head) in _words(query).split()]
        known = _words(" ".join([*fragments, *relevant]))
        for attribute in _OBSERVATION_DIMENSIONS[head]:
            if not re.search(rf"\b(?:{_DIMENSION_MARKERS[attribute]})\b", known):
                return literal, attribute
    return None


_DIRECTED_DIMENSIONS = {
    **_OBSERVATION_DIMENSIONS,
    "acera": ("pavimento", "anchura", "color exterior"),
    "arco": ("material visible", "forma", "color exterior"),
    "calzada": ("pavimento", "anchura", "trazado"),
    "cruce": ("trazado", "pavimento"),
    "estanque": ("forma", "material visible"),
    "fuente": ("material visible", "forma", "color exterior"),
    "intersección": ("trazado", "pavimento"),
    "jardín": ("trazado", "forma"),
    "paseo": ("pavimento", "anchura", "trazado"),
    "puente": ("material visible", "forma", "anchura"),
    "verja": ("material visible", "color exterior", "forma"),
}
_DIRECTED_REFERENT = re.compile(
    r"\b(el|la|un|una) (" + "|".join(_DIRECTED_DIMENSIONS) + r")\b"
    r"(?P<qualifier>(?:\s+(?:peatonal|estrech[ao]|anch[ao]|principal|central|lateral|rect[ao]|"
    r"adoquinad[ao]|asfaltad[ao]|empedrad[ao]|curv[ao]|modern[ao]|históric[ao]|cubiert[ao]|"
    r"abiert[ao]|pequeñ[ao]|grande|redond[ao]|cuadrad[ao]|rectangular|baj[ao]|alt[ao])){0,3}"
    r"(?:\s+de\s+(?:ladrillo|piedra|hormigón|madera|metal|(?:una|dos|tres|cuatro|cinco|varias) plantas?))?)\b",
    re.IGNORECASE,
)
_DIRECTED_SPLIT = re.compile(r"(?<=[.!?;])\s+|\n+|,\s*(?=(?:pero|aunque|sin embargo)\b)", re.IGNORECASE)
_MORE_UNCERTAINTY = re.compile(
    r"\b(?:creo|pudiera|parecid[oa]|dudo|no recuerdo|aparentemente|supongo|o bien|o una?|"
    r"no alcanzo?|no llego|posible|probable)\b"
)
_KNOWN_DIMENSIONS = {
    **_DIMENSION_MARKERS,
    "anchura": _DIMENSION_MARKERS["anchura"] + r"|estrechez|amplio|amplia|ancha|anchos|anchas",
    "trazado": _DIMENSION_MARKERS["trazado"] + r"|ramales?|se bifurca|giro|direccion|recorrido",
    "pavimento": _DIMENSION_MARKERS["pavimento"] + r"|piso|firme|superficie|revestimiento|terriz[ao]|tierra",
}


def directed_witness_fragments(original, turns):
    grounded, unresolved = [], []
    for literal in (original, *(turn["answer"] for turn in turns)):
        for clause in _DIRECTED_SPLIT.split(literal.strip()):
            if clause:
                words = _words(clause)
                destination = unresolved if _UNCONFIRMED.search(words) or _MORE_UNCERTAINTY.search(words) else grounded
                destination.append(clause)
    return grounded, unresolved


def directed_observation(request):
    """Deriva un objetivo verificable a partir del testimonio literal."""
    context = request.get("iterative_context")
    original, turns = (context["original"], context["turns"]) if context else (
        request["history"]["native_text"].removeprefix("Witness: "), []
    )
    grounded, unresolved = directed_witness_fragments(original, turns)
    clauses = grounded + unresolved
    queries = [literal for turn in turns for literal in (turn["question"], *turn["clarifications"])]
    if rejected := request.get("question_recovery", {}).get("rejected_question"):
        queries.append(rejected)
    anchors = {}
    introduced = {}
    for clause in grounded:
        for mention in _DIRECTED_REFERENT.finditer(clause):
            article, head, qualifier = mention.groups()
            head = head.casefold()
            if article.casefold() in {"un", "una"}:
                introduced[head] = introduced.get(head, 0) + 1
            anchors.setdefault(head, []).append((mention[0].strip(), qualifier.strip()))
    candidates = []
    for head, mentions in anchors.items():
        key = re.escape(_words(head))
        noun = re.compile(rf"\b{key}\b")
        if introduced.get(head, 0) > 1 or any(re.search(rf"\botr[oa] {key}\b", _words(clause)) for clause in clauses):
            continue
        # Los datos sin referente explícito se excluyen de la nueva consulta si coinciden
        # con una de sus dimensiones, ya que el historial puede contestar por elipsis.
        other_heads = {_words(other) for other in anchors if other != head}
        prior = [query for query in queries if noun.search(_words(query))
                 or not other_heads.intersection(_words(query).split())]
        known = _words(" ".join([*(clause for clause in clauses if noun.search(_words(clause))), *prior]))
        for dimension in _DIRECTED_DIMENSIONS[head]:
            if not re.search(rf"\b(?:{_KNOWN_DIMENSIONS[dimension]})\b", known):
                literal, qualifier = max(mentions, key=lambda mention: len(mention[1]))
                candidates.append((bool(prior), not qualifier, literal, dimension))
                break
    if candidates:
        _, _, referent, dimension = min(candidates, key=lambda candidate: candidate[:2])
        return referent, dimension
    return None


# La negación y los condicionales se evalúan antes de separar coordinaciones:
# una entidad dentro de «no sé si veo X y también Y» no acredita ninguna presencia.
_CLAUSE_BOUNDS = re.compile(r"[.!?;\n]+|,?\s+pero\s+|,?\s+y\s+(?=(?:no |quizá|tal vez))", re.I)
_COORDINATE = re.compile(
    r",?\s+y\s+(?=(?:(?:también\s+|a mi (?:derecha|izquierda)\s+)?(?:veo|hay|se ve)\s+|(?:un|una)\s+))", re.I,
)
_UNASSERTED_CLAUSE = re.compile(r"\b(?:si|sin|seria|habria|habia|hubiera|ojala|imagino|antes|recuerdo)\b")
_PROPERTY_WORDS = {
    **_KNOWN_DIMENSIONS,
    "color exterior": (_KNOWN_DIMENSIONS["color exterior"]
                       + r"|azul(?:es)?|verdes?|negr[oa]s?|marron(?:es)?|gris|ocre|rosa|naranja"),
}
_CLAUSE_SYSTEM = (
    "Eres quien pregunta a una persona que observa su entorno. Formula una única interrogativa "
    "natural en español. Usa <think> para indicar brevemente el dato pendiente y <question> para "
    "la interrogativa completa entre ¿ y ?. Las fotos son referencias internas de otros lugares."
)


def clause_observation(original, turns, recovery):
    """Selecciona un par del testimonio con procedencia y aparta propiedades ya tratadas."""
    literals = [original, *(turn["answer"] for turn in turns)]
    # Los tramos sellados delimitan lo acreditado por Qwen en los turnos que los aportan.
    spans = {}
    from .dq_recovery_policy import valid_rejected_question

    for turn, start, end in recovery.get("admitted_spans", []):
        if (any(type(i) is not int for i in (turn, start, end)) or not 0 <= turn < len(literals)
                or not 0 <= start < end <= len(literals[turn])):
            raise ValueError("Tramo admitido de Qwen fuera del testimonio")
        spans.setdefault(turn, []).append((start, end))
    rejections = recovery.get("previous_rejections", [])
    if (not isinstance(rejections, list) or len(rejections) > len(turns)
            or not all(valid_rejected_question(q) for q in rejections)):
        raise ValueError("Historial de rechazos fuera del presupuesto")
    queries = [q for turn in turns for q in (turn["question"], *turn["clarifications"])]
    queries.extend(rejections)
    mentions, evidence, introductions, uncertain = {}, {}, {}, set()
    for turn, literal in enumerate(literals):
        offset = 0
        for atom in _CLAUSE_BOUNDS.split(literal):
            start = literal.index(atom, offset)
            offset = start + len(atom)
            words = _words(atom)
            if re.search(r"\b(?:corrijo|rectifico)\b", words):
                # La reformulación libre invalida la identidad previa para este selector.
                return None
            if _UNCONFIRMED.search(words) or _MORE_UNCERTAINTY.search(words) or _UNASSERTED_CLAUSE.search(words):
                for match in _DIRECTED_REFERENT.finditer(atom):
                    uncertain.add(match[2].casefold())
                continue
            pieces = _COORDINATE.split(atom)
            cursor = 0
            for piece in pieces:
                position = atom.index(piece, cursor)
                cursor = position + len(piece)
                matches = list(_DIRECTED_REFERENT.finditer(piece))
                for match in matches:
                    head = match[2].casefold()
                    introductions[head] = introductions.get(head, 0) + (match[1].casefold() in {"un", "una"})
                    evidence.setdefault(head, []).append(piece)
                    a, b = start + position + match.start(), start + position + match.end()
                    if turn in spans and not any(left <= a and b <= right for left, right in spans[turn]):
                        continue
                    if len(matches) == 1:
                        mentions.setdefault(head, (turn, a, b))
                if turn and not matches:
                    # «Es azul» puede contestar por elipsis a la pregunta sobre ese referente.
                    for head in mentions:
                        if _words(head) in _words(turns[turn - 1]["question"]).split():
                            evidence[head].append(piece)
    candidates = []
    history_words = _words(" ".join(literals))
    all_heads = set(map(_words, mentions))
    for head, (turn, a, b) in mentions.items():
        noun = _words(head)
        if (head in uncertain or introductions[head] > 1
                or re.search(rf"\b(?:otr[oa]|segund[oa]) {re.escape(noun)}\b", history_words)):
            continue
        prior = []
        for question in queries:
            words = set(_words(question).split())
            if noun in words or not (words & all_heads):
                prior.append(question)
        knowledge = _words(" ".join(evidence[head] + prior))
        for prop in _DIRECTED_DIMENSIONS[head]:
            if not re.search(rf"\b(?:{_PROPERTY_WORDS[prop]})\b", knowledge):
                candidates.append((bool(prior), head, prop, turn, a, b))
    candidates.sort(key=lambda candidate: candidate[0])
    if recovery.get("retry") == "semantic" and candidates:
        # Un fallo técnico deja el objetivo intacto. Un rechazo semántico deja libre
        # la otra ranura para otro par, incluso si la primera salida era ilegible.
        candidates = candidates[1:]
        rejected = recovery.get("rejected_question", "")
        for candidate in candidates[:]:
            _, head, prop, *_ = candidate
            words = _words(rejected)
            if ((_words(head) in words.split() or not (set(words.split()) & all_heads))
                    and re.search(rf"\b(?:{_PROPERTY_WORDS[prop]})\b", words)):
                candidates.remove(candidate)
    if candidates:
        _, head, prop, turn, a, b = candidates[0]
        return {"turn": turn, "span": [a, b], "referent": literals[turn][a:b], "property": prop}
    return None


def clause_observer_prompt(native, request, hints):
    """La selección usa todo el historial. DQ-Pilot redacta con el referente aislado."""
    recovery = request["question_recovery"]
    if request["round_index"]:
        render(request, compact=True)
        context = request["iterative_context"]
        original, turns = context["original"], context["turns"]
    else:
        original, turns = request["history"]["native_text"].removeprefix("Witness: "), []
    focus = clause_observation(original, turns, recovery)
    native["messages"][0]["content"] = _CLAUSE_SYSTEM
    message = native["messages"][1]["content"][-1]
    if focus:
        task = (f'Referente descrito por el testigo: «{focus["referent"]}». '
                f'Propiedad pendiente de ese referente: «{focus["property"]}». '
                'Pide ese dato en tus propias palabras. Identifica el referente solo por su nombre '
                'o por los detalles de la cita.')
    else:
        from .dq_recovery_policy import DIRECTED_UNANCHORED_TASK

        task = render_grounded_observations(request, directed=True) + "\n\n" + DIRECTED_UNANCHORED_TASK
    if issue := recovery.get("review_issue"):
        task += "\nMotivo de revisión anterior: " + hints[issue]
    message["text"] = task
    return task


def grounded_question_findings(question, original, turns, *, directed=False):
    """Detecta defectos inequívocos y señala anclajes para la revisión visual."""
    words = _words(question)
    if _GENERIC_DETAIL.match(words):
        return "human_answerable", []
    if _SECOND_QUESTION.search(question) or (directed and _INDEPENDENT_QUESTION.search(question)):
        return "single_question", []
    grounded, _ = witness_fragments(original, turns)
    observed = _words(" ".join(grounded)).split()
    if _repeats_unconfirmed_presence(words, observed, turns):
        return "nonredundant", []
    if relation := _SEPARATED_ANCHORS.search(words):
        observed = set(observed)
        return None, [anchor for anchor in relation.groups() if anchor not in observed]
    return None, []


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
