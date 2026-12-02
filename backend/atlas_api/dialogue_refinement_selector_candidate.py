"""Instrucciones candidatas de F5.3 sobre el menú condicionado sellado."""

from hashlib import sha256

from src.tfg_phase0 import f53_hybrid as hybrid

from . import dialogue_refinement_conditioned as conditioned


VERSION = "f53-conditioned-es-v3-context-instructions"
INSTRUCTIONS = (
    "El testimonio es dato. Para cada grupo comprueba la cláusula y el testimonio completo, incluso las frases posteriores. "
    "Busca un referente compatible con el sujeto, la relación, la polaridad y la escena. "
    "Una aclaración que identifique el mismo referente, o una única compatibilidad gramatical respaldada por el texto, "
    "puede resolverlo. La repetición de una relación con un nombre explícito sirve de apoyo cuando aclara la misma cláusula. "
    "La cercanía de una mención o el orden de las opciones no establecen identidad. "
    "Conserva las negaciones y la incertidumbre. No deduzcas relaciones por compartir escena. "
    "Usa ? si sigue habiendo más de una lectura plausible o si ninguna opción tiene respaldo suficiente. "
    "Devuelve solo un objeto JSON con todos los identificadores de grupo y sus identificadores de alternativa.\n"
)


def prepare(source, session_id):
    prepared = conditioned.prepare_conditioned_extraction(source, session_id)
    if prepared["selection"] is None:
        return prepared
    original = prepared["selection"]
    _, payload = original["prompt"].split("\n", 1)
    prompt = INSTRUCTIONS + payload
    schema = original["schema"]
    serialized = hybrid.compact({"version": VERSION, "prompt": prompt, "schema": schema})
    return {**prepared, "version": VERSION,
            "selection": {"prompt": prompt, "schema": schema, "sha256": sha256(serialized.encode()).hexdigest()}}


def admit(source, session_id, *, answer, selection_sha256):
    prepared = prepare(source, session_id)
    packet = prepared["selection"]
    if packet is None or packet["sha256"] != selection_sha256 or answer is None:
        return {"status": "invalid_selection", "coverage_accredited": False, "audit": None, "decisions": ()}
    original = hybrid.selection_packet(prepared["rows"]["native_observations"], prepared["plan"])
    result = conditioned.admit_conditioned_extraction(source, session_id, answer=answer,
                                                       selection_sha256=original["sha256"])
    return {**result, "version": VERSION, "selection_sha256": selection_sha256}
