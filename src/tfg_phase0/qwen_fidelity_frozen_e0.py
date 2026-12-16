"""Perfil para aplicar el contrato y el cotejo actuales a un E0 con prompt fijo."""

from . import qwen_cartographic_blocks as original
from . import qwen_fidelity_lexical as lexical


VERSION = "qwen-cartographic-frozen-e0-lexical-admission-v1"
GRAMMAR = lexical.GRAMMAR
blocks = lexical.blocks
constraint = lexical.constraint
constrained = lexical.constrained
comparator = lexical.comparator
tokenizer_data = lexical.tokenizer_data
decode = lexical.decode
assess = lexical.assess


def baseline_input(inp, *, stage):
    if stage != "E0" or inp["turns"]:
        raise blocks.BlockError("El perfil de prompt fijo solo admite E0")
    original.validate_input(inp, stage=stage)
    return inp
