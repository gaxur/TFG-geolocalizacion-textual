"""Contrato E0 candidato con restricciones de formato y texto libre."""

import re

from . import dialogue_fidelity_equivalence as comparator
from . import dialogue_text_blocks as blocks
from . import qwen_fidelity_candidate as prior


VERSION = "qwen-cartographic-constrained-e0-v1"
INSTRUCTIONS = (
    "Mantén el mismo referente, su determinación y el orden de las relaciones. "
    "Para una entidad definida conserva un referente definido en inglés. "
    "Para una entidad nueva conserva su introducción. Si se desconoce el referente, "
    "conserva esa incertidumbre sin elegir uno. "
    "Conserva el punto de vista de quien habla. Para 'veo' expresa que el observador "
    "ve la entidad. Para 'no veo' expresa que el observador no la ve. "
    "Para 'hay' y 'no hay' conserva su presencia y ausencia, respectivamente. "
    "Para 'no puedo confirmar' conserva quién no puede confirmar y qué proposición queda abierta."
)

_SPACE = r"[ \t\r\n]*"
_ESCAPE = r'\\(?:["\\/bfnrt]|u[0-9A-Fa-f]{4})'
_TEXT = rf'"(?:[^"\\\x00-\x1f]|{_ESCAPE})+"'
_SEPARATOR = rf"{_SPACE},{_SPACE}"
_COLON = rf"{_SPACE}:{_SPACE}"


def _object(first, second):
    return rf"\{{{_SPACE}(?:{first}{_SEPARATOR}{second}|{second}{_SEPARATOR}{first}){_SPACE}\}}"


_UNIT = _object(rf'"text"{_COLON}{_TEXT}', rf'"replaces"{_COLON}\[{_SPACE}\]')
_UNITS = rf"\[{_SPACE}{_UNIT}(?:{_SEPARATOR}{_UNIT})*{_SPACE}\]"
_ROW = _object(rf'"turn"{_COLON}0', rf'"units"{_COLON}{_UNITS}')
GRAMMAR = rf"{_SPACE}\[{_SPACE}{_ROW}{_SPACE}\]{_SPACE}"


def operation_input(state, turns, *, protected_toponyms=None):
    if turns:
        raise blocks.BlockError("El alcance de decodificación restringida solo admite E0")
    native = prior.operation_input(state, turns, protected_toponyms=protected_toponyms)
    prompt = INSTRUCTIONS + "\n" + native["prompt"]
    digest = blocks.text_digest(prompt)
    return {**native, "prompt": prompt, "prompt_sha256": digest,
            "request": {**native["request"], "prompt": prompt, "prompt_sha256": digest}}


def baseline_input(inp, *, stage):
    protected = {int(key): names for key, names in inp["protected_toponyms"].items()}
    state, turns = inp["state"], inp["turns"]
    if stage != "E0" or inp != operation_input(state, turns, protected_toponyms=protected):
        raise blocks.BlockError("La entrada E0 diverge del prompt restringido")
    return prior.baseline_input(prior.operation_input(state, turns, protected_toponyms=protected), stage=stage)


def tokenizer_data(tokenizer):
    from transformers import PreTrainedTokenizerBase, tokenization_utils

    if not hasattr(tokenization_utils, "PreTrainedTokenizerBase"):
        tokenization_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
    from lmformatenforcer.integrations.transformers import build_token_enforcer_tokenizer_data

    return build_token_enforcer_tokenizer_data(tokenizer)


def constraint(data, grammar=GRAMMAR):
    from lmformatenforcer import RegexParser
    from lmformatenforcer.integrations.transformers import build_transformers_prefix_allowed_tokens_fn

    class E0Parser(RegexParser):
        def __init__(self, pattern, config=None, state=RegexParser.UNINITIALIZED_STATE, allowed=None):
            super().__init__(pattern, config, state)
            self.allowed = {} if allowed is None else allowed

        def add_character(self, character):
            child = super().add_character(character)
            return E0Parser(child.context, child.config, child.current_state, self.allowed)

        def get_allowed_characters(self):
            if self.current_state not in self.allowed:
                self.allowed[self.current_state] = frozenset(super().get_allowed_characters())
            return self.allowed[self.current_state]

    # El enforcer cruza estos caracteres con los hijos de cada nodo del
    # vocabulario. El conjunto evita recorrer el alfabeto Unicode repetidamente.
    parser = E0Parser(grammar)
    parser.context.pattern = parser.context.pattern.reduce()
    parser.current_state = parser.context.pattern.initial
    return build_transformers_prefix_allowed_tokens_fn(data, parser)


def decode(request, raw):
    if request["turn_indices"] != [0] or re.fullmatch(GRAMMAR, raw) is None:
        raise blocks.BlockError("La salida nativa diverge del array restringido E0")
    return blocks.decode_cartographic(request, raw)


def assess(inp, raw):
    """Registra el veredicto semántico v4 después del contrato nativo."""
    rows = decode(inp["request"], raw)
    return comparator.assess(inp["state"]["original"]["literal"],
                             [unit["text"] for unit in rows[0]["units"]])
