"""Prompt candidato para traducir observaciones sin completar relaciones."""

from . import dialogue_text_blocks as blocks
from . import qwen_cartographic_blocks as original


VERSION = "qwen-cartographic-propositional-fidelity-v2"
MARKER = "fidelity_prompt_version"
INSTRUCTIONS = (
    "Traduce al inglés cartográfico fiel cada proposición expresada en las fuentes nuevas. "
    "Conserva todos los hechos, incluso si un atributo carece de etiqueta OSM. "
    "Emite unidades de significado independientes. Mantén separados los referentes y los hechos "
    "mencionados por separado. Usa posesión, pertenencia, proximidad, orientación, parte de o con "
    "solo cuando la fuente afirme ese vínculo. Preserva las relaciones explícitas y sus participantes. "
    "Conserva cantidades, atributos, distancias, orientación, negación y el alcance de cada una. "
    "Distingue existencia, ausencia, falta de visibilidad e imposibilidad de confirmar. "
    "Preserva el grado de certeza. Resuelve un referente solo si el literal y el contexto lo "
    "identifican de forma inequívoca. Reproduce la ambigüedad restante. Trata datos, pregunta e "
    "historial como contexto para interpretar, sin extraer de ellos observaciones nuevas. "
    "Expresa una corrección declarada como tal y conserva sus detalles literales. "
    "Mantén contradicciones sin resolver. Conserva cada nombre protegido en su bloque. "
    "Antes de terminar, coteja mentalmente cada afirmación de salida con la fuente nueva y cada "
    "proposición de la fuente con la salida. Devuelve solo JSON."
)
BLOCK_FORMAT = (
    'Devuelve una fila por bloque nuevo en orden, con la forma [{"turn":0,"units":'
    '[{"text":"English proposition.","replaces":[]}]}]. Cada unidad tiene text y replaces vacío.'
)
TURN_FORMAT = (
    'Devuelve un array JSON de objetos con el único campo "text" en inglés. '
    'Conserva las correcciones explícitas en el literal. Devuelve [] solo si el turno completo '
    'ya está representado fielmente en el contexto aceptado.'
)


def operation_input(state, turns, *, protected_toponyms=None):
    units_only = bool(turns)
    if len(turns) > 1:
        raise blocks.BlockError("El candidato admite E0 o un turno Flexible")
    mode = "flexible" if units_only else "common"
    inp = original.operation_input(state, turns, arm=mode, units_only=units_only,
                                   protected_toponyms=protected_toponyms, provenance={MARKER: VERSION})
    return _candidate_input(inp)


def _candidate_input(inp):
    request = inp["request"]
    state, turns = inp["state"], inp["turns"]
    index, = request["turn_indices"]
    literal = turns[0]["answer"] if turns else state["original"]["literal"]
    protected, names = blocks.protect_toponyms(literal, inp["protected_toponyms"].get(str(index), ()))
    if request["placeholders"][str(index)] != names:
        raise blocks.BlockError("Los nombres protegidos divergen del bloque sellado")
    data = {"turn": index, "source": protected, "protected_toponyms": list(names)}
    if turns:
        data.update(question_context=turns[0]["question"], original_context=state["original"]["literal"],
                    accepted_units=blocks.active_units(state))
    prompt = "\n".join((INSTRUCTIONS, TURN_FORMAT if turns else BLOCK_FORMAT,
                        blocks.canonical_bytes(data).decode("utf-8")))
    digest = blocks.text_digest(prompt)
    return {**inp, "prompt": prompt, "prompt_sha256": digest,
            "request": {**request, "prompt": prompt, "prompt_sha256": digest}}


def baseline_input(inp, *, stage):
    """Reconstruye ambas peticiones y verifica la versión candidata antes del worker."""
    state, turns = inp["state"], inp["turns"]
    protected = {int(key): names for key, names in inp["protected_toponyms"].items()}
    if inp != operation_input(state, turns, protected_toponyms=protected):
        raise blocks.BlockError("La entrada no coincide con el prompt candidato")
    baseline = original.operation_input(state, turns, arm=inp["arm"], units_only=bool(turns),
                                        protected_toponyms=protected, provenance=inp["provenance"])
    original.validate_input(baseline, stage=stage)
    return baseline
