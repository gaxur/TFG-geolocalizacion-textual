"""Parada CPU al cierre del bloque de pregunta generado."""
import re
import torch

from transformers import StopStringCriteria, StoppingCriteria
from research.dq_pilot_development_batch import BATCH_BLOCK, BATCH_CLOSE

QUESTION_CLOSED = 'question_block_closed'
CLOSE_TAG = '</question>'
# Delimitación únicamente. El host decide si el contenido es admisible.
BLOCK = re.compile(r'\A\s*<think>[^<>]*</think>\s*<question>[^<>]*</question>\s*')


class GeneratedQuestionStop(StoppingCriteria):
    """Busca la etiqueta en el sufijo generado y confirma el bloque intacto."""

    def __init__(self, tokenizer, prompt_tokens, eos_token_ids, *, batch=False):
        self.tokenizer = tokenizer
        self.prompt_tokens = prompt_tokens
        self.eos_token_ids = frozenset(eos_token_ids)
        self.block = BATCH_BLOCK if batch else BLOCK
        self.match_suffix = StopStringCriteria(tokenizer, BATCH_CLOSE if batch else CLOSE_TAG)
        self.matched_at = None
        self.token_overhang = ""

    def __call__(self, input_ids, scores, **kwargs):
        if input_ids.shape[0] != 1:
            raise ValueError('FLEX-ES-CONCISE-STOP-01 admite un único ejemplo greedy')
        generated = input_ids[:, self.prompt_tokens:]
        if generated.shape[1] == 0:
            return input_ids.new_zeros((1,), dtype=torch.bool)
        candidate = self.match_suffix(generated, scores, **kwargs)
        if candidate.item():
            ids = generated[0].tolist()
            text = self.tokenizer.decode(ids, skip_special_tokens=True, clean_up_tokenization_spaces=False)
            block = self.block.match(text)
            if ids[-1] not in self.eos_token_ids and block:
                self.matched_at = generated.shape[1]
                # StopStringCriteria acredita que el cierre toca el último token.
                # El posible sobrante pertenece a ese mismo token y queda auditado.
                self.token_overhang = text[block.end():]
            else:
                candidate.zero_()
        return candidate
