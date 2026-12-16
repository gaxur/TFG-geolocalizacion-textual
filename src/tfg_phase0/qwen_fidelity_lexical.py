"""Candidato contextual para E0 restringido y el prompt de turno Flexible."""

from . import qwen_cartographic_lexicon as comparator
from . import qwen_fidelity_constrained as constrained


VERSION = "qwen-cartographic-constrained-e0-lexical-v1"
GRAMMAR = constrained.GRAMMAR
blocks = constrained.blocks
constraint = constrained.constraint
tokenizer_data = constrained.tokenizer_data
decode = constrained.decode


def operation_input(state, turns, *, protected_toponyms=None):
    profile = constrained.prior if turns else constrained
    native = profile.operation_input(state, turns, protected_toponyms=protected_toponyms)
    prompt = comparator.INSTRUCTIONS + "\n" + native["prompt"]
    digest = blocks.text_digest(prompt)
    return {**native, "prompt": prompt, "prompt_sha256": digest,
            "request": {**native["request"], "prompt": prompt, "prompt_sha256": digest}}


def baseline_input(inp, *, stage):
    protected = {int(key): names for key, names in inp["protected_toponyms"].items()}
    state, turns = inp["state"], inp["turns"]
    if inp != operation_input(state, turns, protected_toponyms=protected):
        raise blocks.BlockError("La entrada diverge del prompt léxico sellado")
    profile = constrained.prior if turns else constrained
    return profile.baseline_input(profile.operation_input(state, turns, protected_toponyms=protected), stage=stage)


def assess(inp, raw):
    rows = decode(inp["request"], raw)
    return comparator.assess(inp["state"]["original"]["literal"], [unit["text"] for unit in rows[0]["units"]])
