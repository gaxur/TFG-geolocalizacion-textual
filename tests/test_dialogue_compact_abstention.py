"""Pruebas del contrato versionado sin cargar pesos ni generar."""
from types import SimpleNamespace

import pytest

from src.tfg_phase0 import dq_flexible_abstention as dq

CONTRACT = dq.COMPACT_CONTRACT
QUESTION = "<think>Las vistas ofrecen un contraste.</think><question>¿Hay soportales?</question>"
LINE = "ABSTENER: evidencia_ambigua"
EOS = "eos_or_stop_token"


@pytest.mark.parametrize("raw,reason,kind", [
    (QUESTION, dq.QUESTION_CLOSED, "question"), (QUESTION, EOS, "question"),
    (LINE, EOS, "no_useful_question"),
])
def test_complete_outcomes(raw, reason, kind):
    assert dq.parse_output(raw, reason, contract=CONTRACT)[0] == kind


@pytest.mark.parametrize("raw,reason", [
    ("", EOS), ("<no_useful_question>", EOS), ("ABSTENER:", EOS),
    ("ABSTENER: desconocido", EOS), (LINE + "\n" + QUESTION, EOS),
    (QUESTION + "\n" + LINE, EOS), (QUESTION.removesuffix("</question>"), EOS),
    (LINE[:-1], EOS), (LINE, "maximum_new_tokens"), (LINE, "other"),
    (LINE, dq.QUESTION_CLOSED),
    ("<think>Contraste insuficiente.</think><no_useful_question>evidencia_ambigua</no_useful_question>", EOS),
])
def test_incomplete_or_ambiguous_outcomes(raw, reason):
    with pytest.raises(ValueError):
        dq.parse_output(raw, reason, contract=CONTRACT)


def test_compact_stop_uses_only_generated_suffix_and_does_not_intercept_eos():
    import torch
    from tokenizers import Tokenizer, decoders
    from tokenizers.models import BPE
    from transformers import PreTrainedTokenizerFast

    opening = "<no_useful_question>"
    vocab = sorted(set(QUESTION + LINE + opening))
    vocab += ["<EOS>", "<PAD>"]
    raw = Tokenizer(BPE(dict(zip(vocab, range(len(vocab)))), []))
    raw.decoder = decoders.Fuse()
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=raw, eos_token="<EOS>", pad_token="<PAD>")
    eos = tokenizer.eos_token_id
    prompt = tokenizer.encode(QUESTION + LINE)
    stopper = dq.generation_stopper(tokenizer, len(prompt), [eos], contract=CONTRACT)

    def check(text, *, eos_last=False):
        ids = tokenizer.encode(text) + ([eos] if eos_last else [])
        return stopper(torch.tensor([prompt + ids]), None).item()

    assert len(tokenizer.encode("</question>")) > 1
    assert not check("")
    assert not check(opening)
    assert not check(opening, eos_last=True)
    assert not check(QUESTION[:-1])
    assert not check(LINE)
    assert not check(LINE, eos_last=True)
    assert check(QUESTION)
    assert stopper.termination_reason == dq.QUESTION_CLOSED


def test_private_evidence_records_exact_token_even_if_decoder_hides_it():
    class Tokenizer:
        def decode(self, ids, *, skip_special_tokens, clean_up_tokenization_spaces):
            assert not clean_up_tokenization_spaces
            return "".join({1: "texto", 151645: "" if skip_special_tokens else "<|im_end|>"}[i] for i in ids)

    evidence = dq.termination_evidence(
        Tokenizer(), [1, 151645], eos_ids=[151645, 151643], pad_id=151643, maximum=1024,
        stopper=SimpleNamespace(termination_reason=None, matched_at=None), reason=EOS,
    )
    assert evidence["generated_token_ids"] == [1, 151645]
    assert evidence["token_decodings"] == ["texto", "<|im_end|>"]
    assert evidence["decoded_with_special_tokens"] == "texto<|im_end|>"
    assert evidence["decoded_without_special_tokens"] == "texto"
    assert evidence["final_token_id"] == 151645 and evidence["final_token_is_eos"]


def test_new_abstention_is_explicitly_versioned():
    result = dq.abstention_result(LINE, EOS, "a" * 64, contract=CONTRACT)
    assert result["contract_version"] == CONTRACT and result["reason"] == "evidencia_ambigua"
    with pytest.raises(ValueError):
        dq.parse_output(LINE, EOS)


@pytest.mark.parametrize(("tokens", "matched", "reason", "expected"), [
    ([1, 2], 2, dq.QUESTION_CLOSED, dq.QUESTION_CLOSED),
    ([1, 2], 2, "batch_question_block_closed", "batch_question_block_closed"),
    ([1, 2], 1, "other", None),
    ([1, 3], 2, EOS, None),
])
def test_legacy_question_stopper_records_only_a_matching_question_close(tokens, matched, reason, expected):
    class Tokenizer:
        def decode(self, ids, **kwargs):
            return str(ids)

    evidence = dq.termination_evidence(
        Tokenizer(), tokens, eos_ids=[3], pad_id=0, maximum=1024,
        stopper=SimpleNamespace(matched_at=matched), reason=reason,
    )
    assert evidence["stopping_criteria_reason"] == expected
    assert evidence["stopping_criteria_matched_at"] == matched
