"""Selección previa de un único atributo exterior. Perfil optativo de desarrollo."""
from dataclasses import dataclass
import re

from .dq_observation_ledger import (
    ObservationLedger, Question, _AREA_SURFACES, _DESCRIBE_SCOPE, _MARKERS, _MENTION,
    _NOUN_INDEX, _OWNER, _SUPPORTED, _compatible, _relative_tail, normalize, parse_question,
)


# El empaquetador inserta este bloque tras el registro en los workers aislados.
@dataclass(frozen=True)
class SemanticTarget:
    instance: str
    entity: str
    subject: str
    attribute: str
    evidence: tuple
    relations: tuple
    panel: tuple
    knowledge: str = "por contrastar"
    information: str = "atributo físico exterior"


def _target_history(request):
    context = request.get("iterative_context")
    if context is None:
        context = {"original": request["history"]["native_text"].removeprefix("Witness: "), "turns": []}
    recovery = request["question_recovery"]
    rejected = [*recovery.get("previous_rejections", ()), recovery.get("rejected_question", "")]
    return ObservationLedger(context["original"], context["turns"], rejected)


_OCCLUSION = re.compile(
    r"\b(?P<negation>no )?(?P<object>los?|las?) "
    r"(?:(?:esta|estan) )?(?:ocult(?:a|an|ando)|tap(?:a|an|ando)|cubr(?:e|en|iendo))\b"
)


def _occluded(ledger, key):
    """Descarta antecedentes plausibles sin atribuirles la identidad del obstáculo."""
    noun = key.split(":")[0]
    article = ledger.entities[key].article
    pronoun = {"el": "lo", "la": "la", "los": "los", "las": "las"}.get(article)
    mentioned = False
    for literal in (ledger.original, *(row["answer"] for row in ledger.turns)):
        text = normalize(literal)
        for match in _OCCLUSION.finditer(text):
            if match["negation"] or match["object"] != pronoun:
                continue
            if mentioned or any(_NOUN_INDEX[m["noun"]][0].split(":")[0] == noun
                                for m in _MENTION.finditer(text, 0, match.start())):
                return True
        mentioned |= any(_NOUN_INDEX[m["noun"]][0].split(":")[0] == noun
                         for m in _MENTION.finditer(text))
        # Un complemento explícito no debe transferir la oclusión al sujeto.
        for match in re.finditer(
                r"\b(?P<negation>no )?(?:(?:tapan?|cubren?) (?:por completo |totalmente )?(?:el|la|los|las) "
                r"|(?:bloquean?|impiden?) (?:toda |la )?(?:vista|vision|visibilidad) (?:del|de (?:la|los|las)) )"
                r"(?P<object>\w+)\b", text):
            if not match["negation"] and _NOUN_INDEX.get(match["object"], (None,))[0] == key:
                return True
    return False


def _literal_conflict(ledger, key, attr):
    """Una marca fuera del registro, incluso en respuesta elíptica, exige abstención."""
    marker = _MARKERS[attr]
    for index, literal in enumerate((ledger.original, *(row["answer"] for row in ledger.turns))):
        # Una respuesta elíptica simple queda ligada a la única pregunta.
        # Una cláusula compuesta, dudosa o sin anclaje conserva el veto general.
        if index:
            turn = ledger.turns[index - 1]
            asked = parse_question(turn["question"])
            if (asked and asked.property == attr and not asked.additional and not asked.qualifier
                    and not turn.get("clarifications") and asked.entity.split(":")[0] != key.split(":")[0]
                    and len(ledger._confirmed_instances(asked.entity)) == 1
                    and re.fullmatch(r"(?:es|son) [a-z]+[.]?", normalize(literal))
                    and marker.fullmatch(normalize(literal).rstrip(".").split()[-1])):
                continue
        for clause in re.split(r"[.,;!?\n]", normalize(literal)):
            mentions = {_NOUN_INDEX[m["noun"]][0].split(":")[0] for m in _MENTION.finditer(clause)}
            if mentions and key.split(":")[0] not in mentions:
                # «Entre las ramas se ve que es verde» no asigna verde a las ramas.
                # Sin sujeto expreso, abstenerse ante un atributo ya mencionado.
                elliptic = re.search(r"\bse (?:ve|aprecia|distingue|observa) que (?:es|son) (.+)", clause)
                if elliptic and marker.search(elliptic[1]):
                    return True
                continue
            if marker.search(clause):
                return True
            if attr == "plantas" and re.search(r"\b(?:plantas?|pisos?|alturas?|niveles?)\b", clause):
                return True
            if re.search(r"\b(?:parte de|apenas|ocult\w*|no (?:se ve|distingo|alcanzo a ver))\b", clause) and mentions:
                return True
    for row in ledger.history:
        literal = normalize(row["literal"])
        if any(_NOUN_INDEX[m["noun"]][0] == key for m in _MENTION.finditer(literal)):
            if marker.search(literal) or (attr == "plantas" and re.search(r"\b(pisos|alturas|plantas)\b", literal)):
                return True
    return False


def _distributed_singular(key, ref):
    """El artículo singular no identifica una instancia en «una a cada lado»."""
    if ":" in key:
        return False
    other = {"el": "otro", "la": "otra"}.get(ref.article)
    for _, cite in ref.spans:
        text = normalize(cite)
        for mention in _MENTION.finditer(text):
            if _NOUN_INDEX[mention["noun"]][0] != key:
                continue
            tail = text[mention.end():]
            if re.match(r" (?:a|en|por) cada \w+\b", tail):
                return True
            if other and (pair := re.search(rf"\b(?:y|u) {other}\b", tail)):
                # Si se nombra otro objeto, no transferir la pluralidad.
                named = _MENTION.match(tail[pair.end():].lstrip())
                if not named or _NOUN_INDEX[named["noun"]][0] == key:
                    return True
    return False


def eligible_targets(ledger, images):
    """Los píxeles sirven al generador y revisor. Solo el testimonio acredita existencia."""
    panel = tuple((row["image_ref"], row["sha256"]) for row in images)
    if not panel or len(set(panel)) != len(panel) or ledger.corrected:
        return ()
    excluded = {key for key, ref in ledger.entities.items()
                if ref.confirmed and (_distributed_singular(key, ref) or _occluded(ledger, key))}
    result = []
    for attr in ("plantas", "cantidad", "disposición", "forma", "anchura", "material", "color"):
        for key, ref in ledger.entities.items():
            instances = ledger._confirmed_instances(key)
            if (key in excluded or not ref.confirmed or not ref.spans or len(instances) != 1
                    or len(ledger.instances.get(key, ())) != 1
                    or any(k != key and k.split(":")[0] == key.split(":")[0] for k in ledger.entities)
                    or not _compatible(key, attr)
                    or (key.split(":")[0] not in _SUPPORTED["material"]
                        and attr not in {"cantidad", "disposición"})
                    or (attr == "disposición" and (":" not in key or any(
                        re.search(r"\b(?:ambos lados|alrededor|rodeado|rodeada|a cada lado)\b", normalize(cite))
                        for _, cite in ref.spans)))
                    or attr in ref.properties or (key, attr) in ledger.asked
                    or _literal_conflict(ledger, key, attr)):
                continue
            instance = instances[0]["id"]
            edges = tuple((e.relation, e.target, e.frame, e.status, e.literal)
                          for e in ledger.relations if e.source == instance)
            result.append(SemanticTarget(instance, key, f"{ref.article} {ref.noun}", attr,
                                         tuple(ref.spans), edges, panel))
    # El respaldo recorre esta lista hasta hallar una plantilla B válida.
    # Ordenarla aquí evita que el orden del vocabulario decida la pregunta.
    return tuple(sorted(result, key=lambda target: target_utility(ledger, target), reverse=True))


def target_utility(ledger, target):
    """Preferencias ordinales sobre el prefijo público. No predicen una respuesta.

    El selector recibe referencias y huellas, sin etiquetas semánticas por
    fotografía. Dos referencias al mismo contenido no aportan contraste.
    No se infiere que el objeto aparezca en un candidato por su posición.
    """
    noun = target.entity.split(":")[0]
    grouped = ":" in target.entity
    views = len({sha for _, sha in target.panel})
    route = noun in {"calle", "paseo", "camino", "sendero", "acera", "puente"}
    if route:
        # Para un recorrido la traza visible es más concreta que estimar una anchura.
        order = ("forma", "anchura", "disposición", "cantidad")
    elif noun in {"cartel", "placa", "puerta", "banco", "portal", "ventana", "reja"}:
        order = ("color", "disposición", "material", "cantidad", "forma")
    elif noun in {"fuente", "estanque", "escultura", "monumento", "arco"}:
        order = ("forma", "material", "color", "cantidad")
    else:
        order = ("plantas", "material", "color", "disposición", "forma", "cantidad")
    prop = target.attribute
    base = 6 - order.index(prop) if prop in order else 0
    # Un recuento en un conjunto abierto exige delimitar lo que se ve.
    # Una agrupación de elementos similares tampoco implica un rasgo común.
    if grouped and prop in {"material", "forma", "color", "anchura"}:
        base -= 1
    if prop == "cantidad" and noun in {"árbol", "arbusto", "edificio", "paso"}:
        base -= 2
    if prop == "plantas":
        base = 8
    if not grouped and noun in {"escultura", "monumento", "fuente", "estanque", "arco"} and prop == "forma":
        base += 1
    # La perspectiva solo se atribuye al sujeto si es un modificador inmediato.
    # A distancia se prefiere un rasgo grueso a material, detalle o recuento.
    name = re.escape(normalize(ledger.entities[target.entity].noun))
    distant = any(re.search(rf"\b{name} (?:lej(?:ano|ana)s?|a lo lejos|al fondo)\b", normalize(cite))
                  for _, cite in target.evidence)
    if distant and prop in {"material", "cantidad", "plantas", "anchura"}:
        base -= 5
    if views < 2 and prop in {"cantidad", "disposición", "anchura"}:
        base -= 1
    # La diversidad desempata rasgos de utilidad comparable. Un descarte
    # impide repetir el objetivo, pero no es una respuesta del observador.
    published = [r["target"] for r in ledger.history if r["status"] == "preguntada" and r["target"]]
    same = any(q.property == prop for q in published)
    recent = bool(published and published[-1].entity == target.entity)
    return base - int(same), not recent, not grouped


def _pick_target(ledger, images, *, omit=None):
    valid = tuple(t for t in eligible_targets(ledger, images)
                  if (t.entity, t.attribute) != omit
                  and not (t.attribute in {"material", "color"}
                           and t.entity.split(":")[0] in _AREA_SURFACES - {"acera", "calzada"}))
    if not valid:
        return None
    # La traza de una vía es observable sin confundirla con su firme.
    # Mantenerla entre las alternativas de los grupos de alcance incierto.
    concrete = tuple(t for t in valid if t.entity.split(":")[0] not in _AREA_SURFACES)
    traces = tuple(t for t in valid if t.entity in {"paseo", "calle", "camino", "sendero"}
                   and t.attribute == "forma")
    if concrete:
        valid = concrete if any(":" not in t.entity for t in concrete) else concrete + traces
    return max(valid, key=lambda target: target_utility(ledger, target))


def selected_target(request):
    """Descarta también el objetivo previo si el modelo se desvió al redactar."""
    ledger = _target_history(request)
    recovery = request["question_recovery"]
    omit = None
    if recovery.get("retry") == "semantic" and not recovery.get("contingency"):
        # Reconstruir el mismo primer objetivo, incluidos los descartes ya
        # conocidos al abrir la ronda, sin incluir el desvío de este intento.
        initial = ObservationLedger(ledger.original, ledger.turns, recovery.get("previous_rejections", ()))
        first = _pick_target(initial, request["images"])
        if first:
            omit = (first.entity, first.attribute)
    return _pick_target(ledger, request["images"], omit=omit)


def target_prompt(native, request):
    """La selección está cerrada antes de generate. Ninguna realización verbal como ejemplo."""
    target = selected_target(request)
    if target is None:
        return None
    ledger = _target_history(request)
    native["messages"][0]["content"] = (
        "Redacta una única pregunta natural y breve en español para el testigo que está al aire libre. "
        "Escribe solo la pregunta entre <question> y </question>."
    )
    lines = ["Testigo: " + ledger.original]
    for turn in ledger.turns:
        lines.extend(["Pregunta anterior: " + turn["question"], *turn.get("clarifications", ()),
                      "Testigo: " + turn["answer"]])
    detail = {"plantas": "número de plantas visibles", "material": "material visible predominante",
              "cantidad": "número de elementos visibles", "disposición": "disposición espacial visible",
              "anchura": "anchura aparente"}.get(target.attribute, target.attribute)
    lines += ["Objetivo único de la nueva pregunta", "Referente: " + target.subject,
              "Dato visual solicitado: " + detail,
              "Redacta la pregunta con un solo sujeto. Copia literalmente el referente indicado "
              "sin extenderlo con adjetivos ni ubicaciones del relato. "
              "Limítate a la propiedad solicitada. No añadas comparaciones, objetos ni opciones. "
              "Pregunta por lo que ve el testigo en el lugar, sin mencionar las imágenes."]
    prompt = "\n".join(lines)
    views = [item for item in native["messages"][1]["content"] if item.get("type") == "image"]
    native["messages"][1]["content"] = [
        {"type": "text", "text": "Vistas de posibles lugares. No confirman hechos del relato.\n"},
        *views, {"type": "text", "text": "\n" + prompt}]
    return prompt


def _witness_modifier(ledger, target, qualifier):
    """Solo una dimensión ya observada y el deíctico literal del testigo.

    El atributo solicitado debe seguir pendiente. No se resuelven aquí
    relaciones entre dos referentes, colores, ordinales ni preposiciones.
    """
    match = re.fullmatch(r"((?:alt|baj|anch|estrech)[oa]s?)( enfrente)?", qualifier)
    if not match:
        return False
    dimension = "altura" if match[1].startswith(("alt", "baj")) else "anchura"
    ref = ledger.entities[target.entity]
    if (dimension == target.attribute or ref.status != {"observado"}
            or len(ledger.instances.get(target.entity, ())) != 1):
        return False
    noun = normalize(target.subject).split(" ", 1)[-1]
    # Exigir un grupo nominal completo y final. «Enfrente de la torre»
    # no equivale a «enfrente» del observador.
    ending = "" if match[2] else r"(?: enfrente)?"
    phrase = re.compile(rf"\b{re.escape(noun + ' ' + qualifier)}{ending}$")
    for turn, cite in target.evidence:
        if (turn == 0 and phrase.search(normalize(cite))
                and ("observado", cite) in ref.properties.get(dimension, ())
                and not re.search(r"\b(?:no|quiza|parece|tal vez|posiblemente|segun|otro|otra)\b", normalize(cite))):
            return True
    return False


def _unique_landmark(ledger, key):
    """También el segundo referente debe identificar un único objeto observado."""
    ref = ledger.entities.get(key)
    return (ref is not None and ref.status == {"observado"}
            and len(ledger.instances.get(key, ())) == 1
            and len(ledger._confirmed_instances(key)) == 1
            and not any(k != key and k.split(":")[0] == key.split(":")[0]
                        for k in ledger.entities))


def target_issue(ledger, target, literal):
    """Un atributo permitido no autoriza a completar un referente por conjetura."""
    if target is None:
        return "missing_target"
    images = [{"image_ref": ref, "sha256": sha} for ref, sha in target.panel]
    if target not in eligible_targets(ledger, images):
        return "stale_target"
    parsed, issue = ledger.generative_check(literal, bounded_open=True, premise_control=True)
    if issue:
        return issue
    if not parsed:
        return "unverified_attribute"
    if parsed.entity != target.entity or parsed.additional:
        return "wrong_referent"
    if parsed.property != target.attribute:
        return "wrong_attribute"
    if parsed.qualifier:
        if _witness_modifier(ledger, target, parsed.qualifier):
            return None
        if parsed.property == "disposición" and parsed.qualifier.startswith("en relacion con "):
            # Pregunta neutral sobre dos referentes ya observados y sin
            # presuponer adyacencia, orientación o pertenencia.
            match = re.fullmatch(r"en relacion con (?:el|la) ([a-z]+)", parsed.qualifier)
            key = _NOUN_INDEX.get(match[1], (None,))[0] if match else None
            landmark = ledger.entities.get(key)
            if (not _unique_landmark(ledger, key) or key.split(":")[0] == target.entity.split(":")[0]
                    or not set(landmark.spans).intersection(target.evidence)):
                return "unsupported_modifier"
            return None
        if parsed.property == "cantidad" and parsed.qualifier.startswith("en "):
            # Conservar el complemento. Sólo una localización atestiguada
            # como contenedora del grupo, sin cambiar de lugar ni de grupo.
            place = parsed.qualifier.split(" ", 2)[-1]
            area = _NOUN_INDEX.get(place, (None,))[0]
            ref = ledger.entities.get(target.entity)
            if (not ref or not area or area == target.entity or ref.containers != {area}
                    or not _unique_landmark(ledger, area)
                    # Identificar el lugar no acredita que se observe su totalidad.
                    or not re.search(r" (?:ves|se ven|se distinguen) en ", normalize(literal))):
                return "unsupported_modifier"
            noun = normalize(target.subject).split(" ", 1)[-1]
            expression = rf"\ben (?:un|una|el|la) {re.escape(place)} con (?:unos |unas )?{re.escape(noun)}(?: y |$)"
            if not any(re.search(expression, normalize(cite)) for _, cite in target.evidence):
                return "unsupported_modifier"
            return None
        if parsed.property == "cantidad" and parsed.qualifier == "alrededor":
            # El adverbio por sí solo no fija centro ni límite de recuento.
            return "unsupported_modifier"
        if owner := _OWNER.fullmatch(parsed.qualifier):
            # La propiedad sigue ligada a la parte. La mera copresencia no acredita posesión.
            key = _NOUN_INDEX[owner["noun"]][0]
            edge = rf"\b{re.escape(normalize(target.subject))} {re.escape(parsed.qualifier)}\b"
            if (key == target.entity or len(ledger.instances.get(key, ())) != 1
                    or len(ledger._confirmed_instances(key)) != 1
                    or not ledger.entities.get(key) or not ledger.entities[key].confirmed
                    or not any(re.search(edge, normalize(cite)) for _, cite in target.evidence)):
                return "unsupported_modifier"
            return None
        if not _relative_tail(parsed.qualifier) or not ledger.spatial_evidence(literal):
            return "unsupported_modifier"
    return None


def target_context_source(embedded):
    """Marcador del límite del bloque autocontenido."""
    from inspect import getsource
    import sys
    body = getsource(sys.modules[__name__])
    body = body[body.index("# El empaquetador"):body.index("def target_context_source(")]
    marker = "        return open_observer_prompt(native, request, hints,"
    if embedded.count(marker) != 1:
        raise ValueError("Contrato del contexto de desarrollo divergente")
    return embedded.replace(marker, "        if (prompt := target_prompt(native, request)) is not None:\n"
                            "            return prompt\n" + marker) + "\n" + body
