"""Repertorio de presencias y selección por los logits del DQ-Pilot congelado."""
import re
import unicodedata


# Los temas se descartan ante cualquier mención, incluso negativa o incierta.
# Se admite solapamiento entre familias cuando el término puede designar ambas.
PRESENCE_FAMILIES = (
    ("asiento", "¿Ves algún banco?", r"bancos?|bancas?|asientos?|banquetas?|bancadas?|sentarse|sentarse en"),
    ("alumbrado", "¿Ves alguna farola?", r"farolas?|farol(?:es)?|luminarias?|lamparas?|alumbrado|iluminacion|postes? de (?:la )?luz"),
    ("papelera", "¿Ves alguna papelera?", r"papeleras?|basurer[oa]s?|basura|contenedor(?:es)?|residuos|desperdicios"),
    ("escalones", "¿Ves alguna escalera?", r"escaler\w*|escalon(?:es)?|peldan(?:o|os)|grad(?:as?|erias?)"),
    ("rampa", "¿Ves alguna rampa?", r"rampas?|planos? inclinados?|cuestas?|pendientes?|desnivel(?:es)?"),
    ("senal", "¿Ves alguna señal?", r"senal\w*|cartel(?:es)?|letreros?|panel(?:es)?|rotulos?|indicador(?:es)?|placas?|senaletica"),
    ("valla", "¿Ves alguna valla?", r"vallas?|vallados?|verjas?|rej(?:as?|illas?)|enrejados?|pasamanos|cercas?|cercados?|barand(?:as?|illas?|ales?)|balaustradas?|barreras?"),
    ("bolardo", "¿Ves algún bolardo?", r"bolardos?|pivotes?|pilones?|mojones?|postes?|hitos?|norays?"),
    ("fuente", "¿Ves alguna fuente?", r"fuentes?|surtidor(?:es)?|fontanas?|canos?|bebederos?|chorros?"),
    ("puente", "¿Ves algún puente?", r"puentes?|pasarelas?|viaductos?|pasos? elevados?"),
)


def presence_choices(original, turns, rejected):
    parts = [original, *rejected]
    for turn in turns:
        parts.extend((turn["question"], *turn.get("clarifications", ()), turn.get("answer") or ""))
    text = "\n".join(parts).casefold()
    text = "".join(ch for ch in unicodedata.normalize("NFD", text) if not unicodedata.combining(ch))
    return {family: question for family, question, terms in PRESENCE_FAMILIES
            if re.search(r"\b(?:" + terms + r")\b", text) is None}


def native_presence_choices(request):
    context = request.get("iterative_context")
    if context is None:
        original, turns = request["history"]["native_text"].removeprefix("Witness: "), ()
    else:
        original, turns = context["original"], context["turns"]
    recovery = request["question_recovery"]
    rejected = list(recovery.get("previous_rejections", ()))
    if recovery.get("rejected_question"):
        rejected.append(recovery["rejected_question"])
    return presence_choices(original, turns, rejected)


class CompleteQuestionChoices:
    """Restringe cada paso a continuaciones de interrogativas completas elegibles."""

    def __init__(self, tokenizer, choices, *, suffix="</question>"):
        if not choices:
            raise ValueError("Se agotaron los temas de presencia")
        self.paths = []
        for question in choices:
            literal = question + suffix
            ids = tokenizer.encode(literal, add_special_tokens=False)
            if (not ids or set(ids).intersection(tokenizer.all_special_ids) or
                    tokenizer.decode(ids, clean_up_tokenization_spaces=False) != literal):
                raise ValueError("El tokenizador no reproduce la alternativa íntegra")
            self.paths.append(tuple(ids))
        self.offset = 0

    def observe(self, token):
        self.paths = [path for path in self.paths if len(path) > self.offset and path[self.offset] == token]
        if not self.paths:
            raise ValueError("Salida fuera del repertorio sellado")
        self.offset += 1

    def allowed(self):
        return sorted({path[self.offset] for path in self.paths if self.offset < len(path)})
