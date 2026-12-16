"""Preguntas de una sola propiedad vinculadas a referentes explícitos del testigo."""
import re
import unicodedata


_REFERENTS = {
    "el": "arco banco camino cartel edificio estanque farol muro panel paseo pedestal pilar puente quiosco remate seto",
    "la": "acera barandilla calzada columna cubierta escalera escultura fachada farola fuente puerta rampa reja señal verja",
    "los": "arcos bancos bolardos edificios escaparates muros pilares árboles",
    "las": "aberturas columnas figuras hojas lámparas palmeras puertas ramas ventanas",
}
_PROPERTIES = (
    ("color", "¿De qué color", r"color\w*|tonos?|clar[oa]s?|oscur[oa]s?|roj\w*|gris\w*|blanc\w*|negr\w*|azul\w*|verd\w*|amarill\w*|marron\w*|ocres?|rosad\w*|beige|dorad\w*|crema|anaranjad\w*"),
    ("material", "¿De qué material", r"material\w*|hech\w*|piedr\w*|mader\w*|ladrill\w*|cemento|hormigon|metal\w*|hierro|acero|bronce|cristal|vidrio|marmol|granito|adoquin\w*|tierra|ceramic\w*|asfalt\w*|azulej\w*"),
    ("forma", "¿Qué forma", r"formas?|redond\w*|oval\w*|circul\w*|triang\w*|rectang\w*|cuadrad\w*|curv\w*|rect[oa]s?|puntiagud\w*|arquead\w*"),
)
# La forma de grupos y elementos vivos puede depender de la perspectiva o pedir varios datos.
_MATERIAL = set("acera arco banco barandilla calzada camino cartel columna cubierta edificio escalera escultura estanque fachada farol farola fuente muro panel paseo pedestal pilar puente puerta quiosco rampa reja remate señal verja arcos bancos bolardos edificios escaparates muros pilares aberturas columnas figuras lámparas puertas ventanas".split())
_UNCERTAIN = r"no|ni|quizas?|parec\w*|creo|puede que|tal vez|supongo|si|otro[sa]?|otra[sa]?|antiguamente|es posible"
_ANCHOR = r"veo|hay|distingo|observo|se (?:ve|ven|distingue|distinguen)|camino por|estoy (?:junto a|ante|frente a|en)|tengo delante|alcanzo a ver"
_DETERMINER = r"el|la|los|las|un|una|unos|unas|varios|varias|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez"
_CORRECTION = r"corrijo|rectifico|me equivoque|me he girado|me gire"


def _property_text(value):
    plain = "".join(c for c in unicodedata.normalize("NFD", value.casefold()) if not unicodedata.combining(c))
    return " ".join(plain.split())


def property_choices(original, turns, rejected):
    """Filtra conservadoramente atributos tratados, negaciones y referentes ambiguos."""
    statements = [original, *(t["answer"] for t in turns if t.get("answer"))]
    text = _property_text(" ".join(statements))
    if re.search(rf"\b(?:{_CORRECTION})\b", text):
        return {}
    used = _property_text(" ".join([*rejected, *(q for t in turns for q in (t["question"], *t.get("clarifications", ())))]))
    clauses = [_property_text(c) for s in statements for c in re.split(r"[.;!?\n]", s) if c.strip()]
    anchors = []
    for article, entities in _REFERENTS.items():
        for entity in entities.split():
            head = re.escape(_property_text(entity))
            mentions = [c for c in clauses if re.search(rf"\b{head}\b", c)]
            direct = [c for c in mentions if re.search(
                rf"\b(?:{_ANCHOR}) (?:(?:{_DETERMINER}) )?{head}\b", c)]
            if len(direct) != 1 or any(re.search(rf"\b(?:{_UNCERTAIN})\b", c) for c in mentions):
                continue
            if len(re.findall(rf"\b(?:un|una|unos|unas) {head}\b", text)) > 1:
                continue
            if article in {"el", "la"} and re.search(rf"\b{head}(?:s|es)\b", text):
                continue
            anchors.append((text.index(direct[0]), article, entity, head, mentions))
    choices = {}
    for _, article, entity, head, mentions in sorted(anchors):
        plural = article in {"las", "los"}
        previous = " ".join(m.group() for m in re.finditer(r"¿[^?]*\?", used) if re.search(rf"\b{head}\b", m.group()))
        for prop, opener, markers in _PROPERTIES:
            if prop in {"material", "forma"} and entity not in _MATERIAL:
                continue
            if re.search(rf"\b(?:{markers})\b", " ".join([*mentions, previous])):
                continue
            if prop == "color" and re.search(r"\b(?:color\w*|tonos?|gris\w*|blanc\w*|negr\w*|azul\w*|roj\w*|amarill\w*|verd\w*|marron\w*|beige)\b", text):
                # Puede tratarse de una respuesta elíptica sin referente literal.
                if any(re.search(rf"\b(?:{markers})\b", _property_text(t.get("answer") or ""))
                       and not re.search(rf"\b{head}\b", _property_text(t.get("answer") or ""))
                       and re.search(rf"\b{head}\b", _property_text(t["question"])) for t in turns):
                    continue
            verb = ("tienen" if plural else "tiene") if prop == "forma" else ("son" if plural else "es")
            choices[f"{entity}:{prop}"] = f"{opener} {verb} {article} {entity}?"
    return dict(list(choices.items())[:12])


def native_property_choices(request):
    context = request.get("iterative_context")
    if context is None:
        original, turns = request["history"]["native_text"].removeprefix("Witness: "), ()
    else:
        original, turns = context["original"], context["turns"]
    recovery = request["question_recovery"]
    return property_choices(original, turns, [*recovery.get("previous_rejections", ()),
                                               recovery.get("rejected_question", "")])
