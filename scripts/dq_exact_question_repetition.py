"""Controles de decodificación de las interrogativas públicas de DQ-Pilot."""

import re

from transformers.convert_slow_tokenizer import bytes_to_unicode


_OPEN_BLOCK = re.compile(rb"\A\s*<think>[^<>]*</think>\s*<question>([^<>]*)")
_QUESTION = re.compile(rb"[^?]*\?")
_CLOSE = b"</question>"
_MAX_CLOSE_WHITESPACE = 12
_PHYSICAL_REFERENCES = tuple(
    f" {preposition} {referent}"
    for preposition in ("en", "de", "según")
    for referent in (
        "la vista", "esta vista", "esa vista", "las vistas", "estas vistas",
        "la imagen", "esta imagen", "esa imagen", "las imágenes", "estas imágenes",
        "la foto", "esta foto", "esa foto", "las fotos", "estas fotos",
        "la fotografía", "esta fotografía", "esa fotografía",
    )
)
_PHYSICAL_REFERENCES += (
    " de la primera vista", " en la primera vista", " de la segunda vista", " en la segunda vista",
    " de la primera y segunda vista", " en la primera y segunda vista",
    " de la primera y la segunda vista", " en la primera y la segunda vista",
    " de las dos vistas", " en las dos vistas", " en ambas vistas", " de ambas vistas",
    " y qué tipo", " y qué forma", " y de qué color", " y de qué material",
)

# La regla solo se verifica sobre el texto público entre etiquetas.
_PHYSICAL_REFERENCES += tuple(
    f" {conjunction} {interrogative}"
    for conjunction in ("y", "o")
    for interrogative in ("qué", "cómo", "dónde", "cuándo", "cuál", "cuáles", "cuánto", "cuánta",
                          "cuántos", "cuántas", "de qué", "en qué", "a qué")
)

_TYPE_REFERENTS = {
    "edificio": ("edificio", "edificios"),
    "balcón": ("balcón", "balcones"),
    "adoquín": ("adoquín", "adoquines"),
}
_TYPE_QUESTION = re.compile(r"^¿qué tipo de (?:los |las )?(?P<noun>\w+)\b", re.I)


_CUADRO_PUBLICO = re.compile(rb"\A\s*<think>[^<>]*</think>\s*<question>")
_RAZONAMIENTO_CERRADO = re.compile(rb"\A\s*<think>[^<>]*</think>")
_ETIQUETA_PREGUNTA = b"<question>"
_APERTURA = "¿".encode("utf-8")
_LIMITE_ESPACIO_APERTURA = 12

_PRESENCE_ARTICLE = re.compile(rb"\A(\xc2\xbf(?:hay|ves|se ve) )(alg\xc3\xban|alguna) (?=[^?]+\?$)", re.I)
_INDEFINITE_EQUIVALENCE = {b"alg\xc3\xban": b"un", b"alguna": b"una"}
_QUANTITY = re.compile(rb"\b(?:solo|solamente|exactamente|en total|por cada|o (?:dos|tres))\b", re.I)


def _presence_question_key(question):
    if _QUANTITY.search(question):
        return question
    return _PRESENCE_ARTICLE.sub(
        lambda match: match[1] + _INDEFINITE_EQUIVALENCE[match[2].lower()] + b" ", question,
    )



class ExactQuestionRepetition:
    """Conserva el veto literal histórico y aplica controles físicos cuando se solicitan."""

    def __init__(self, tokenizer, prompt_tokens, history, *, physical_question=False,
                 require_concrete_question=False, presence_probe=False):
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
        self.rejected_question = None
        self.rejected_presence_key = None
        self.output = bytearray()
        self.observed_tokens = 0
        self.masked_steps = 0
        self.opening_masked_steps = 0
        self.reference_tokens = {}
        self.physical_question = physical_question
        if physical_question:
            self._configure_physical_question(require_concrete_question, presence_probe)

    def _configure_physical_question(self, require_concrete_question, presence_probe):
        self.malformed_closers = [
            token for token, piece in self.closers
            if not self._valid_close(piece.partition(b"?")[2]) or b"<" in piece.partition(b"?")[0]
        ]
        self.reference_tokens = self._reference_tokens(require_concrete_question)
        # El procesador controla únicamente la envoltura y los vetos públicos.
        self.end_tokens = sorted(self.special)
        closing_fragments = {_CLOSE[start:end] for start in range(len(_CLOSE)) for end in range(start + 1, len(_CLOSE) + 1)}
        self.close_tokens = {
            token: raw for piece, token in self.tokenizer.get_vocab().items()
            if token not in self.special and (raw := self._bytes(piece))
            and (not raw.strip() or raw.lstrip() in closing_fragments)
        }
        self.presence_probe = presence_probe
        self.presence_transitions = {}
        self.presence_endings = set()
        self.leading_whitespace = {token: raw for token, raw in self.close_tokens.items() if not raw.strip()}
        if presence_probe:
            for phrase in ("¿Hay algún", "¿Hay alguna", "¿Hay un", "¿Hay una", "¿Ves algún", "¿Ves alguna",
                           "¿Se ve algún", "¿Se ve alguna"):
                prefix = b""
                for token in self.tokenizer.encode(phrase, add_special_tokens=False):
                    self.presence_transitions.setdefault(prefix, set()).add(token)
                    prefix += self._bytes(self.tokenizer.convert_ids_to_tokens(token))
                self.presence_endings.add(prefix)

        openings = []
        self.continuation_openers = []
        self.forbidden_boundary = {_ETIQUETA_PREGUNTA[index:]: [] for index in range(len(_ETIQUETA_PREGUNTA))}
        for piece, token in self.tokenizer.get_vocab().items():
            if token in self.special:
                continue
            raw = self._bytes(piece)
            stripped = raw.lstrip()
            if raw.startswith(_APERTURA[1:]):
                self.continuation_openers.append(token)
            if raw and (not stripped or _APERTURA.startswith(stripped) or stripped.startswith(_APERTURA)):
                openings.append((token, len(raw) - len(stripped), bool(stripped)))
            for suffix, blocked in self.forbidden_boundary.items():
                candidate = stripped if suffix == _ETIQUETA_PREGUNTA else raw
                if candidate.startswith(suffix):
                    tail = candidate[len(suffix):].lstrip()
                    if tail and not (_APERTURA.startswith(tail) or tail.startswith(_APERTURA)):
                        blocked.append(token)
        self.opening_by_space_left = {
            allowance: [token for token, count, substantive in openings
                        if count <= allowance and (substantive or count)]
            for allowance in range(_LIMITE_ESPACIO_APERTURA + 1)
        }
        if not (self.opening_by_space_left[0] and self.continuation_openers):
            raise ValueError("El tokenizer no permite construir el signo de apertura")

    def _reference_tokens(self, require_concrete_question):
        phrases = set(_PHYSICAL_REFERENCES)
        if require_concrete_question:
            phrases.update((" iluminación", "-iluminación", " iluminacion", "-iluminacion"))
            phrases.update(("¿qué propiedad", "¿cuál es la propiedad"))
        previous_types = {match["noun"].lower() for question in self.previous
                          if (match := _TYPE_QUESTION.match(question.decode("utf-8")))}
        for forms in _TYPE_REFERENTS.values():
            if previous_types.intersection(forms):
                phrases.update(f"¿qué tipo de {article}{noun}" for article in ("", "los ")
                               for noun in forms)
        endings = {}
        for text in phrases:
            phrase = text.encode("utf-8")
            for cut in range(1, len(phrase)):
                endings.setdefault(phrase[cut:], set()).add(phrase[:cut])
        maximum = max(map(len, endings))
        candidates = {}
        for piece, token in self.tokenizer.get_vocab().items():
            if token in self.special:
                continue
            value = self._bytes(piece).lower()
            for length in range(1, min(len(value), maximum) + 1):
                for before in endings.get(value[:length], ()):
                    # Una referencia que termina el token también puede continuar en el plural.
                    if length == len(value) or not chr(value[length]).isascii() or not chr(value[length]).isalpha():
                        candidates.setdefault(before, []).append(token)
        return candidates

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
            repeated = [token for token, piece in self.closers if self._repeats(tail + piece)]
            if self.reference_tokens:
                current = tail.lower()
                repeated.extend(token for prefix, tokens in self.reference_tokens.items()
                                if current.endswith(prefix) for token in tokens)
            return repeated
        blocked = []
        # También cubre un token que complete la etiqueta de apertura.
        for token, piece in self.opening_closers:
            combined = _OPEN_BLOCK.match(self.output + piece)
            if combined and self._repeats(combined[1]):
                blocked.append(token)
        return blocked

    def bind_semantic_retry(self, recovery):
        from src.tfg_phase0 import dq_recovery_policy

        self.rejected_question = self.rejected_presence_key = None
        if recovery and recovery.get("version") in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS:
            # La v8 conserva solo la estructura de la envoltura. La revisión de la
            # pregunta completa decide sobre repetición, referencias y composición.
            self.reference_tokens.clear()
            self.previous.clear()
            self.presence_probe = False
            return
        if not recovery or recovery.get("retry") != "semantic" or "rejected_question" not in recovery:
            return
        version = recovery.get("version")
        presence_equivalence = (version == dq_recovery_policy.NEUTRAL_FLEXIBLE_VERSION
                                and recovery.get("review_issue") == "nonredundant")
        if version != dq_recovery_policy.SIMPLE_RETRY_VERSION and not presence_equivalence:
            return
        rejected = recovery["rejected_question"]
        if not dq_recovery_policy.valid_rejected_question(rejected):
            raise ValueError("Literal rechazado divergente en la decodificación")
        self.rejected_question = b" ".join(rejected.encode("utf-8").split())
        if presence_equivalence:
            self.rejected_presence_key = _presence_question_key(self.rejected_question)

    def _repeats(self, suffix):
        public = re.split(rb"[<>]", suffix, maxsplit=1)[0]
        for part in _QUESTION.findall(public):
            question = b" ".join(part.split())
            if question in self.previous or question == self.rejected_question:
                return True
            if self.rejected_presence_key is not None and _presence_question_key(question) == self.rejected_presence_key:
                return True
        return False

    def _public_structure(self):
        block = _OPEN_BLOCK.match(self.output)
        if block is None:
            return None, []
        tail = bytes(self.output[block.start(1):])
        public, separator, closing = tail.partition(b"?")
        if not separator:
            # Una etiqueta que ya se abrió necesita una interrogativa completa.
            return None, [*self.end_tokens, *self.malformed_closers] if b"<" not in public else []
        if not self._valid_close(closing) or closing.strip() == _CLOSE:
            return None, []
        allowed = [token for token, fragment in self.close_tokens.items()
                   if self._valid_close(closing + fragment)]
        return allowed, []

    @staticmethod
    def _valid_close(value):
        prefix = value.lstrip()
        return len(value) - len(prefix) <= _MAX_CLOSE_WHITESPACE and _CLOSE.startswith(prefix)

    def _presence_tokens(self):
        if not self.presence_probe or not (block := _OPEN_BLOCK.match(self.output)):
            return None
        raw = block[1]
        question = raw.lstrip()
        if any(question.startswith(value) for value in self.presence_endings):
            return None
        allowed = set(self.presence_transitions.get(question, ()))
        if not question:
            allowed.update(token for token, piece in self.leading_whitespace.items()
                           if len(raw) + len(piece) <= _MAX_CLOSE_WHITESPACE)
        return sorted(allowed)

    def __call__(self, input_ids, scores):
        if input_ids.shape != (1, self.prompt_tokens + self.observed_tokens):
            raise ValueError("La secuencia greedy y el streamer de DQ-Pilot divergen")
        allowed, extra = None, []
        if self.physical_question:
            allowed, extra = self._public_structure()
            if (presence := self._presence_tokens()) is not None:
                allowed = presence
        if allowed:
            retained = scores[0, allowed].clone()
            scores[0].fill_(float("-inf"))
            scores[0, allowed] = retained
            self.masked_steps += 1
        if blocked := [*self._blocked(), *extra]:
            scores[0, blocked] = float("-inf")
            self.masked_steps += 1
        if self.physical_question:
            return self._mask_opening(scores)
        return scores

    def _mask_opening(self, scores):
        block = _CUADRO_PUBLICO.match(self.output)
        if block is None:
            reasoning = _RAZONAMIENTO_CERRADO.match(self.output)
            if reasoning:
                prefix = bytes(self.output[reasoning.end():]).lstrip()
                if _ETIQUETA_PREGUNTA.startswith(prefix):
                    missing = _ETIQUETA_PREGUNTA[len(prefix):]
                    if blocked := self.forbidden_boundary.get(missing):
                        scores[0, blocked] = float("-inf")
                        self.opening_masked_steps += 1
            return scores
        tail = bytes(self.output[block.end():])
        pending = tail.lstrip()
        if pending == _APERTURA[:1]:
            allowed = self.continuation_openers
        elif not pending:
            allowed = self.opening_by_space_left[max(0, _LIMITE_ESPACIO_APERTURA - len(tail))]
        else:
            return scores
        inherited = scores[0, allowed].clone()
        scores[0].fill_(float("-inf"))
        scores[0, allowed] = inherited
        self.opening_masked_steps += 1
        return scores
