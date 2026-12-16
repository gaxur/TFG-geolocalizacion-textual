"""Verifica una observación que vuelve a utilizar un referente singular ya introducido."""
from . import qwen_grounded_clauses as clauses
from . import qwen_event_clauses as events
from . import qwen_observation_frames as frames


OBSERVATIONS = {
    "exists": ("exist", "positive"), "observe": ("observe", "positive"),
    "can_observe": ("can_observe", "positive"), "impersonal_visible": ("visible", "positive"),
    "not_visible": ("observe", "negative"), "cannot_observe": ("can_observe", "negative"),
    "impersonal_not_visible": ("visible", "negative"),
    "discern": ("distinguish", "positive"), "cannot_discern": ("distinguish", "negative"),
}
LANDMARK_RELATIONS = {key for key, _, _ in events.RELATIONS}


def _entity(part):
    if len(part) != 5 or part[0] != "entity":
        return None
    _, head, plural, article, attributes = part
    return clauses.Symbol("entity", (head, plural, article, tuple(tuple(a) for a in attributes)))


def _simple_frame(row):
    """Usa los papeles que ya cotejó el alineador en ambos idiomas."""
    parts = row["structure"]
    possible = parts[:1] == [["operator", "possible"]]
    if possible:
        parts = parts[1:]
    certainty = "possible" if possible else "asserted"
    if len(parts) == 3 and parts[:2] == [["operator", "observer_location"], ["operator", "inside"]]:
        site = _entity(parts[2])
        frame = {"predicate": "located_in", "polarity": "positive", "certainty": certainty, "location": "none"}
        return (frame, site, None) if site else None
    if len(parts) not in (2, 3, 4) or len(parts[0]) != 2 or parts[0][0] != "operator":
        return None
    predicate = OBSERVATIONS.get(parts[0][1])
    subject = _entity(parts[1])
    if not predicate or subject is None:
        return None
    location, reference = "none", None
    if len(parts) > 2:
        if len(parts[2]) != 2 or parts[2][0] != "operator":
            return None
        location = parts[2][1]
        if len(parts) == 4:
            reference = _entity(parts[3])
            if location not in LANDMARK_RELATIONS or reference is None:
                return None
        elif location not in {"observer_left", "observer_right", "background", "ahead"}:
            return None
    verb, polarity = predicate
    frame = {"predicate": verb, "polarity": polarity, "certainty": certainty,
             "location": location}
    return frame, subject, reference


def _asserted_subject(row):
    """Recupera el sujeto confirmado aunque tenga complementos y partes anidadas."""
    parts = row["structure"]
    if parts[:2] == [["operator", "observer_location"], ["operator", "inside"]]:
        offset = 2
    elif (parts and len(parts[0]) == 2 and parts[0][0] == "operator"
          and OBSERVATIONS.get(parts[0][1], (None, None))[1] == "positive"):
        offset = 1
    else:
        return None
    if len(parts) <= offset:
        return None
    subject = _entity(parts[offset])
    if subject is None or subject.value[1]:
        return None
    if any(p[:2] == ["entity", subject.value[0]] for p in parts[offset+1:]):
        return None
    return subject


def confirmed_introduction(row):
    subject = _asserted_subject(row)
    return subject if subject is not None and subject.value[2] == "indef" else None


def _same_reference(noun, original):
    return (noun is not None and noun.value[0] == original.value[0] and noun.value[1:3] == (False, "def")
            and set(noun.value[3]).issubset(original.value[3]))


def may_extend(previous, current):
    """Una relación puede añadir posición al referente o usarlo como hito.

    Exige una introducción aseverada singular. Las menciones posteriores deben
    remitir a ella por determinación y atributos. Una segunda introducción del
    mismo tipo, una mención opaca o una posición incompatible impiden enlazarla.
    """
    parsed = _simple_frame(current)
    if not parsed:
        return False
    frame, subject, reference = parsed
    if frame["location"] == "none":
        return False
    overlapping = clauses._scope(current) & set().union(*(clauses._scope(row) for row in previous))
    if len(overlapping) != 1:
        return False
    head, = overlapping
    if subject.value[0] == head and (reference and reference.value[0] == head):
        return False
    current_anchor = subject if subject.value[0] == head else reference
    if current_anchor is None or current_anchor.value[1:3] != (False, "def"):
        return False
    original = None
    prior_positions = []
    for row in previous:
        if head not in clauses._scope(row):
            continue
        old = _simple_frame(row)
        if not old:
            return False
        old_frame, old_subject, old_reference = old
        if original is None:
            original = confirmed_introduction(row)
            if original is None or original.value[0] != head:
                return False
        elif old_subject.value[0] == head and not _same_reference(old_subject, original):
            return False
        if old_reference and old_reference.value[0] == head and not _same_reference(old_reference, original):
            return False
        if old_subject.value[0] == head:
            if old_frame["polarity"] != "positive" or old_frame["certainty"] != "asserted":
                return False
            if old_frame["location"] != "none":
                prior_positions.append((old_frame["location"], old_reference))
    if original is None or not _same_reference(current_anchor, original):
        return False
    if current_anchor is subject:
        # Una segunda posición del sujeto requiere reconciliar las dos observaciones.
        # Una negación tampoco puede sustituir una introducción afirmativa.
        return not prior_positions and frame["polarity"] == "positive"
    # Como hito, la entidad previa no adquiere las propiedades del nuevo sujeto.
    return subject.value[2] == "indef" and reference is not None


def question_names_part(question, feature, owner, previous):
    """Comprueba el tema sin convertir en evidencia ningún sustantivo de la pregunta."""
    from . import qwen_grounded_clauses as clauses
    from . import qwen_nominal_groups as groups
    from . import qwen_observation_frames as frames

    if not isinstance(question, str) or not question.strip().endswith("?"):
        return False
    words = clauses._words(question)
    vocabulary, longest = groups._vocabulary("es")
    mentions = set()
    for start in range(len(words)):
        for size in range(min(longest, len(words)-start), 0, -1):
            symbol = vocabulary.get(words[start:start+size])
            if symbol and symbol.kind == "noun":
                mentions.add(symbol.value[0])
                break
    if "entrada" in words:
        mentions.add("entrance")
    if mentions & frames.PHYSICAL_PARTS != {feature} or (mentions & frames.PHYSICAL_OWNERS) - {owner}:
        return False
    if "su" in words or "sus" in words:
        # Un posesivo aislado no identifica por sí mismo el último hito lateral.
        # El último sujeto debe ser un poseedor singular, afirmado y explícito.
        if not previous:
            return False
        recent = previous[-1]
        subject = _asserted_subject(recent)
        if subject is None or subject.value[0] != owner:
            return False
        if (clauses._scope(recent) & frames.PHYSICAL_OWNERS) - {owner}:
            return False
    return True
