"""Política de generación para el diálogo personal de desarrollo."""

import re

POLICY = "dq-flexible-admission-v11-variable-panel"
QUESTION_PREFIX = "<think>—</think>\n<question>"
_SIDE = re.compile(r"\ba (?:mi|tu|la) (izquierda|derecha)\b(?!\s+de(?:l)?\b)", re.IGNORECASE)
_SIDE_ATTESTATION = re.compile(
    r"\ba (?:mi|la) (izquierda|derecha)(?:\s*,\s*|\s+)(?:hay|veo|se ve)\s+(?:un|una|el|la)\s+([^,.;!?]+)",
    re.IGNORECASE,
)

def rejected_question_key(question):
    """Ignora cierres deícticos sin quitar ubicaciones observables."""
    normalized = b" ".join(question.split()).lower()
    return re.sub(rb"(?:,)? (?:en (?:la|esta) escena|en este lugar|en (?:el|este) entorno|a tu alrededor|aqu\xc3\xad)\s*\?$",
                  b"?", normalized)


def rejected_type_openers(recovery):
    """Tras una premisa rechazada, exige cambiar el modo de preguntar por ese tipo."""
    if recovery.get("retry") != "semantic" or recovery.get("review_issue") != "grounded_options_or_neutral":
        return ()
    rejected = (recovery.get("rejected_question") or "", *recovery.get("previous_rejections", ()))
    target = re.compile(r"^¿qué (?:tipo|clase) de (?:(?:el|la|los|las) )?([^\W\d_]+)\b")
    nouns = {match[1] for question in rejected if (match := target.match(question.casefold()))}
    return tuple(f"¿qué {kind} de {article}{noun}" for noun in sorted(nouns)
                 for kind in ("tipo", "clase") for article in ("", "el ", "la ", "los ", "las "))


def rejected_scene_qualifiers(recovery):
    """Evita volver a añadir el lugar que se dio por hecho en el intento rechazado."""
    if recovery.get("retry") != "semantic" or recovery.get("review_issue") != "grounded_options_or_neutral":
        return ()
    rejected = (recovery.get("rejected_question") or "", *recovery.get("previous_rejections", ()))
    closing = re.compile(r" (?:en (?:el|la|este|esta)|del|de la) (parque|jardín|plaza|recinto)\?$")
    places = {match[1] for question in rejected if (match := closing.search(question.casefold()))}
    return tuple(f" {prefix} {place}" for place in sorted(places)
                 for prefix in ("en el", "en la", "en este", "en esta", "del", "de la"))


def neutral_last_attempt(recovery):
    """Da a DQ-Pilot una salida observable después de dos intentos consumidos."""
    return (recovery.get("contingency") is True and recovery.get("retry") == "semantic"
            and recovery.get("review_issue") == "grounded_options_or_neutral")


def neutral_retry_lexicon(request, openings):
    """Aparta referentes ya mencionados cuando se pide la presencia de otro elemento."""
    context = request.get("iterative_context")
    if context is None:
        literals = [request["history"]["native_text"].removeprefix("Witness: ")]
    else:
        literals = [context["original"], *(turn["answer"] for turn in context["turns"])]
    subject = re.compile(r"\b(?:un|una|el|la) ([^\W\d_]{3,})\b")
    mentioned = {match[1] for text in literals for match in subject.finditer(text.casefold())}
    return tuple(f"{opening.decode('utf-8').lower()} {word}"
                 for opening in sorted(openings) for word in sorted(mentioned))


def observer_side_conflict(question, fragments):
    """Identifica la inversión de lado de un referente descrito literalmente."""
    sides = {match[1].casefold() for match in _SIDE.finditer(question)}
    if len(sides) != 1:
        return False
    side, = sides
    literal = " ".join(question.casefold().split())
    anchored = set()
    for fragment in fragments:
        for observed in _SIDE_ATTESTATION.finditer(fragment):
            words = observed[2].casefold().split()
            if len(words) < 2:
                continue
            referent = r"\s+".join(map(re.escape, words))
            mention = re.search(rf"\b{referent}\b", literal)
            if mention and not re.search(r"\b(?:otro|otra|segundo|segunda)\s*$", literal[:mention.start()]):
                anchored.add(observed[1].casefold())
    return bool(anchored) and side not in anchored


def personal_observer_prompt(native, request, hints, *, context_text, focus):
    """Orienta al generador con el testimonio completo y un objetivo opcional."""
    recovery = request["question_recovery"]
    native["messages"][0]["content"] = (
        "Pide una observación a la persona que está en el lugar. Escribe una única pregunta breve "
        "y natural en español dentro de <question> y </question>. Pregunta por un rasgo concreto "
        "o por la presencia de algo. Evita «qué tipo» o «qué clase»."
    )
    content = native["messages"][1]["content"]
    # El orden y la correspondencia de las fotos quedan en el manifiesto.
    # Quitar las etiquetas de la entrada evita ofrecerlas al modelo como referentes.
    views = [item for item in content[:-1] if item.get("type") == "image"]
    if views and content[0].get("type") == "text":
        views.insert(0, {"type": "text", "text": "Referencias visuales privadas de lugares posibles:\n"})
    content = [*views, content[-1]]
    native["messages"][1]["content"] = content
    instructions = [
        "Pide un dato fijo que se pueda ver desde donde está la persona: forma, color, material, cantidad o disposición. "
        "Para dimensiones, pide una apreciación visible como ancho o estrecho. Evita pedir una medida.",
        "Elige un objeto del relato o pregunta si se ve un elemento fijo nuevo. Las fotos solo sugieren ideas. "
        "Si el objeto es único, nómbralo sin añadir dónde está. Si necesitas distinguirlo, usa únicamente "
        "la posición que el testigo dio para ese mismo objeto.",
        "Pide un atributo concreto que siga pendiente. Si el objeto ya está descrito, evita preguntar por su tipo en general. "
        "Respeta las correcciones y las dudas del testigo. "
        "Evita repetir lo dicho, lo preguntado y todo detalle que dependa de leer una foto.",
    ]
    if focus:
        instructions.append(f'Dato pendiente que puedes pedir: «{focus["property"]}» de «{focus["referent"]}».')
    if recovery.get("contingency"):
        instructions.append("Si el referente anterior ya está descrito, elige otro objeto o pregunta por su presencia.")
    if recovery.get("retry") == "semantic":
        instructions.append(
            "Cambia de dato en este intento. Puedes preguntar si se ve un elemento fijo nuevo "
            "del entorno, sin dar por hecho que exista."
        )
        if rejected := recovery.get("rejected_question"):
            instructions.append(f"Pregunta descartada en esta ronda: {rejected}")
        if issue := recovery.get("review_issue"):
            instructions.append(hints[issue])
    previous = [question for question in recovery.get("previous_rejections", ())
                if question != recovery.get("rejected_question")]
    if previous:
        instructions.append("Otras preguntas descartadas: " + " / ".join(previous))
    if neutral_last_attempt(recovery):
        instructions.append(
            "En este último intento pregunta si se distingue algún elemento fijo que el testigo todavía "
            "no haya mencionado. Usa el nombre del elemento, sin añadir detalles sobre su ubicación."
        )
    task = "\n".join(instructions)
    native["messages"][1]["content"][-1]["text"] = f"{context_text}\n\n{task}"
    return task


def pending_question_label(output):
    """Identifica los bytes pendientes de la etiqueta pública tras el razonamiento."""
    import re

    match = re.match(rb"\A\s*<think>[^<>]*</think>\s*", output)
    if match is None:
        return None
    prefix = bytes(output[match.end():])
    label = b"<question>"
    return label[len(prefix):] if label.startswith(prefix) and prefix != label else None


def question_label_fragments(vocabulary):
    """Admite solo piezas de la etiqueta mientras se construye."""
    label = b"<question>"
    suffixes = [label[position:] for position in range(len(label))]
    result = {suffix: [] for suffix in suffixes}
    for token, raw in vocabulary:
        if raw:
            for suffix in suffixes:
                if suffix.startswith(raw):
                    result[suffix].append(token)
    if not all(result.values()):
        raise ValueError("El tokenizer no puede completar la etiqueta de pregunta")
    return result


def extract_public_interrogative(raw):
    """Devuelve el único literal público íntegro y su intervalo en la salida."""
    import re

    match = re.fullmatch(
        r"\s*(?:<think>[^<>]*</think>\s*)?"
        r"(?:<question>\s*(?P<tagged>¿[^¿?<>\r\n]+\?)\s*(?:</question>)?"
        r"|(?P<bare>¿[^¿?<>\r\n]+\?))\s*",
        raw,
    )
    if match is None:
        return None
    group = "tagged" if match["tagged"] is not None else "bare"
    return match[group], match.span(group)


def recover_question_envelope(output, native, request, request_sha256, postflight):
    """Revalida una interrogativa literal si solo ha fallado su envoltura."""
    from hashlib import sha256
    import json

    from backend.atlas_api.dialogue_supervised import rejected_question_issue
    from research.dq_pilot_flexible_v1 import DQPilotHostError, project_flexible_round
    from src.tfg_phase0 import dialogue_text_blocks as blocks

    try:
        if (native["evidence"]["postflight_sha256"] != blocks.digest(postflight)
                or postflight["stop_reason"] is not None or postflight["timed_out"]
                or postflight["process"]["oom_killed"] or postflight["cuda_pids"] != []
                or postflight["worker_close_verified"] is not True
                or postflight["resource_release_verified"] is not True
                or rejected_question_issue(output, request_sha256) != "invalid_output"):
            return None
        decision = json.loads((output / "host-decision.json").read_bytes())
        if decision["reason_codes"] != ["native_output:format_invalid"]:
            return None
        raw_bytes = (output / "private/native-output.json").read_bytes()
        commit_bytes = (output / "private/raw-commit.json").read_bytes()
        raw, commit = json.loads(raw_bytes), json.loads(commit_bytes)
        literal_hash = blocks.text_digest(raw["raw_output"])
        if (decision["raw_commit_sha256"] != sha256(commit_bytes).hexdigest()
                or raw["request_sha256"] != request_sha256 or commit["request_sha256"] != request_sha256
                or commit["native_output_file_sha256"] != sha256(raw_bytes).hexdigest()
                or commit["raw_output_sha256"] != literal_hash):
            return None
        extracted = extract_public_interrogative(raw["raw_output"])
        if extracted is None:
            return None
        literal, span = extracted
        checked = project_flexible_round(
            f"<think>—</think><question>{literal}</question>", request=request,
            request_sha256=request_sha256, maximum=1,
        )
        if checked["main_question"] != literal:
            return None
        return {"status": "review_required", "native_output_sha256": literal_hash,
                "request_sha256": request_sha256, "span": list(span), "literal": literal,
                "validator": "native_output:format_invalid", "automatic_approval": False,
                "projection": {**checked, "native_output_sha256": literal_hash}}
    except (OSError, ValueError, KeyError, TypeError, DQPilotHostError):
        return None
