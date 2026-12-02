"""Veto literal para las interrogativas públicas de DQ-Pilot."""

import re

from transformers.convert_slow_tokenizer import bytes_to_unicode


_OPEN_BLOCK = re.compile(rb"\A\s*<think>[^<>]*</think>\s*<question>([^<>]*)")
_QUESTION = re.compile(rb"[^?]*\?")


class ExactQuestionRepetition:
    """Enmascara un token solo si completa una interrogativa del historial."""

    def __init__(self, tokenizer, prompt_tokens, history):
        if type(tokenizer.backend_tokenizer.decoder).__name__ != "ByteLevel":
            raise ValueError("DQ-Pilot requiere el decodificador ByteLevel original")
        self.tokenizer = tokenizer
        self.prompt_tokens = prompt_tokens
        self.previous = {
            b" ".join(part.split())
            for block in history
            for part in _QUESTION.findall(block.encode("utf-8"))
        }
        self.alphabet = {symbol: byte for byte, symbol in bytes_to_unicode().items()}
        self.special = frozenset(tokenizer.all_special_ids)
        self.closers = [
            (token, self._bytes(piece))
            for piece, token in tokenizer.get_vocab().items()
            if "?" in piece and token not in self.special
        ]
        self.opening_closers = [(token, piece) for token, piece in self.closers
                                if b">" in piece.partition(b"?")[0]]
        self.output = bytearray()
        self.observed_tokens = 0
        self.masked_steps = 0

    def _bytes(self, piece):
        return bytes(self.alphabet[symbol] for symbol in piece)

    def observe(self, token):
        # Transformers ya entrega el token elegido en CPU al streamer.
        self.observed_tokens += 1
        if token not in self.special:
            self.output.extend(self._bytes(self.tokenizer.convert_ids_to_tokens(token)))

    def _blocked(self):
        block = _OPEN_BLOCK.match(self.output)
        if block:
            if block.end() != len(self.output):
                return []
            tail = block[1].rsplit(b"?", 1)[-1]
            return [token for token, piece in self.closers if self._repeats(tail + piece)]
        blocked = []
        # También cubre un token que complete la etiqueta de apertura.
        for token, piece in self.opening_closers:
            combined = _OPEN_BLOCK.match(self.output + piece)
            if combined and self._repeats(combined[1]):
                blocked.append(token)
        return blocked

    def _repeats(self, suffix):
        public = re.split(rb"[<>]", suffix, maxsplit=1)[0]
        return any(b" ".join(part.split()) in self.previous for part in _QUESTION.findall(public))

    def __call__(self, input_ids, scores):
        if input_ids.shape != (1, self.prompt_tokens + self.observed_tokens):
            raise ValueError("La secuencia greedy y el streamer de DQ-Pilot divergen")
        if blocked := self._blocked():
            scores[0, blocked] = float("-inf")
            self.masked_steps += 1
        return scores
