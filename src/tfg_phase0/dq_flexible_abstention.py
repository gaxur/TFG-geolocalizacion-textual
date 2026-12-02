"""Contrato experimental de una decisión por generación de DQ-Pilot Flexible."""
import re

CONTRACT = "dq-flexible-abstention-v1"
COMPACT_CONTRACT = "dq-flexible-abstention-v2"
ABSTENTION_CLOSED = "no_useful_question_block_closed"
QUESTION_CLOSED = "question_block_closed"
STOP_CODE = "NO_USEFUL_QUESTION"

REASONS = {
    "sin_contraste_adicional": "Las vistas no aportan un contraste adicional útil.",
    "informacion_ya_conocida": "La descripción o el historial ya aportan la información.",
    "rasgo_no_observable": "El rasgo diferenciador no es razonablemente observable por el testigo.",
    "evidencia_ambigua": "La evidencia disponible no permite fundamentar una pregunta adicional.",
}

SYSTEM_PROMPT = (
    "Considera la descripción original y acumulada, las preguntas y respuestas humanas previas "
    "y las vistas del panel actual. En <think> resume en una o dos frases el contraste o su limitación. "
    "Después devuelve exactamente un bloque. Si hay un rasgo visible que distinga los lugares y que "
    "la descripción o el diálogo aún no aclaren, escribe una pregunta principal en español entre "
    "<question> y </question>. Añade hasta dos aclaraciones relacionadas si ayudan a dar una respuesta "
    "conjunta. Ancla la pregunta en elementos reconocibles de la escena. Evita izquierda y derecha sin "
    "un punto de vista explícito y referencias a imágenes internas, candidatos o etiquetas. Presenta "
    "los rasgos no confirmados como opciones y usa solo diferencias respaldadas y razonablemente "
    "observables por el testigo. Si no hay una pregunta útil, escribe entre <no_useful_question> y "
    "</no_useful_question> un único motivo de esta lista: " + ", ".join(REASONS)
    + ". Cierra el bloque y termina."
)

# The question branch continues to use the historical Spanish Flexible instructions.
COMPACT_INSTRUCTION = (
    "Si las vistas y la descripción acumulada permiten una pregunta útil, usa el formato "
    "de pregunta anterior. Si no permiten una pregunta útil, escribe solo una línea "
    "con ABSTENER: seguido de un único motivo de esta lista: " + ", ".join(REASONS)
    + ". El siguiente ejemplo contiene la línea completa, sin puntuación al final:\n"
    "ABSTENER: evidencia_ambigua\n"
    "Termina tras el motivo."
)
# The Spanish witness instructions are versioned independently of the output contract.
OBSERVER_PROMPT_VERSION = "dq-flexible-observer-v1"
OBSERVER_QUESTION_INSTRUCTION = (
    "Dirígete al testigo y pregunta por el lugar físico que observa. Las fotografías son "
    "evidencia interna: en la pregunta no menciones imágenes, fotos, su orden, el panel, "
    "candidatos, el ranking ni otra información interna. Elige una diferencia concreta "
    "que las vistas respalden y que el testigo pueda observar. Considera, entre otros "
    "rasgos, tipos y alturas de edificios, materiales y colores, disposición de calles y "
    "espacios abiertos, vegetación, mobiliario, monumentos y detalles arquitectónicos. "
    "No pidas datos explícitos en la descripción original, la descripción acumulada o "
    "las respuestas previas. Puedes profundizar en un atributo conocido si pides una "
    "propiedad específica que aún falta. Formula una pregunta principal sobre esa "
    "diferencia. Cada aclaración debe aportar información nueva sobre el mismo rasgo. "
    "Evita preguntas abiertas como «¿Qué detalles se pueden observar?», «¿Qué más puedes "
    "describir?» o «¿Cómo es el lugar?». Si las vistas no sustentan una pregunta nueva, "
    "concreta y respondible que distinga lugares, usa la abstención compacta."
)

_COMPACT = re.compile(r"ABSTENER: ([a-z_]+)")


_BLOCK = re.compile(
    r"\s*<think>(?P<think>[^<>]+)</think>\s*"
    r"<(?P<kind>question|no_useful_question)>(?P<body>[^<>]+)</(?P=kind)>\s*"
)


def parse_output(raw: str, termination_reason: str, *, contract=CONTRACT) -> tuple[str, str]:
    """Valida el resultado íntegro y su causa de parada antes de la revisión de contenido."""
    if contract not in (CONTRACT, COMPACT_CONTRACT):
        raise ValueError("versión de abstención desconocida")
    if contract == COMPACT_CONTRACT and isinstance(raw, str):
        compact = _COMPACT.fullmatch(raw.strip())
        if compact:
            reason = compact[1]
            if termination_reason != "eos_or_stop_token" or reason not in REASONS:
                raise ValueError("abstención compacta sin motivo o finalización válidos")
            return "no_useful_question", reason
    match = _BLOCK.fullmatch(raw) if isinstance(raw, str) else None
    if not match or not match["think"].strip() or not match["body"].strip():
        raise ValueError("salida Flexible incompleta, vacía o ambigua")
    kind, body = match["kind"], match["body"].strip()
    if contract == COMPACT_CONTRACT and kind != "question":
        raise ValueError("la versión compacta exige una línea de abstención")
    expected_stop = QUESTION_CLOSED if kind == "question" else ABSTENTION_CLOSED
    if termination_reason not in (expected_stop, "eos_or_stop_token"):
        raise ValueError("motivo de parada incompatible con el resultado Flexible")
    if kind == "no_useful_question" and body not in REASONS:
        raise ValueError("motivo de abstención fuera del contrato")
    return kind, body


def abstention_result(raw: str, termination_reason: str, panel_sha256: str, *, contract=CONTRACT) -> dict:
    kind, reason = parse_output(raw, termination_reason, contract=contract)
    if kind != "no_useful_question":
        raise ValueError("se esperaba una abstención explícita")
    return {
        "contract_version": contract, "kind": kind, "reason": reason,
        "raw_output": raw, "termination_reason": termination_reason,
        "panel_sha256": panel_sha256,
        "validation": {"structure": "accepted", "semantic": "not_evaluated"},
    }


def generation_stopper(tokenizer, prompt_tokens: int, eos_token_ids, *, contract=CONTRACT):
    """Construye el criterio solo en el worker, sin dependencias ML en la API."""
    import torch
    from transformers import StopStringCriteria, StoppingCriteria

    closes = {"</question>": QUESTION_CLOSED}
    if contract == CONTRACT:
        closes["</no_useful_question>"] = ABSTENTION_CLOSED
    suffixes = {reason: StopStringCriteria(tokenizer, label) for label, reason in closes.items()}
    eos = frozenset(eos_token_ids)

    class GeneratedDecisionStop(StoppingCriteria):
        matched_at = None
        termination_reason = None
        token_overhang = ""

        def __call__(self, input_ids, scores, **kwargs):
            if input_ids.shape[0] != 1:
                raise ValueError("Flexible admite una sola secuencia")
            generated = input_ids[:, prompt_tokens:]
            rejected = input_ids.new_zeros((1,), dtype=torch.bool)
            if not generated.shape[1] or generated[0, -1].item() in eos:
                return rejected
            for reason, suffix in suffixes.items():
                hit = suffix(generated, scores, **kwargs)
                if not hit.item():
                    continue
                raw = tokenizer.decode(
                    generated[0].tolist(), skip_special_tokens=True,
                    clean_up_tokenization_spaces=False,
                )
                try:
                    parse_output(raw, reason, contract=contract)
                except ValueError:
                    continue
                self.matched_at = generated.shape[1]
                self.termination_reason = reason
                return hit
            return rejected

    return GeneratedDecisionStop()

def termination_evidence(tokenizer, token_ids, *, eos_ids, pad_id, maximum, stopper, reason):
    """Conservar el sufijo bruto antes de proyectar o retirar tokens especiales."""
    def decode(ids, *, skip_special_tokens):
        return tokenizer.decode(ids, skip_special_tokens=skip_special_tokens,
                                clean_up_tokenization_spaces=False)

    last = token_ids[-1] if token_ids else None
    matched_at = stopper.matched_at if stopper is not None else None
    criteria_reason = getattr(stopper, "termination_reason", None)
    if (criteria_reason is None and last is not None and last not in eos_ids
            and matched_at == len(token_ids)
            and reason in {QUESTION_CLOSED, "batch_question_block_closed"}):
        criteria_reason = reason
    return {
        "generated_token_ids": token_ids,
        "token_decodings": [decode([token], skip_special_tokens=False) for token in token_ids],
        "decoded_with_special_tokens": decode(token_ids, skip_special_tokens=False),
        "decoded_without_special_tokens": decode(token_ids, skip_special_tokens=True),
        "final_token_id": last, "final_token_is_eos": last in eos_ids,
        "eos_token_ids": list(eos_ids), "pad_token_id": pad_id, "max_new_tokens": maximum,
        "stopping_criteria_reason": criteria_reason,
        "stopping_criteria_matched_at": matched_at,
        "termination_reason": reason,
    }
