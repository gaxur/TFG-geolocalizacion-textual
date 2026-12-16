import json
from pathlib import Path
import subprocess
import sys

import pytest

from research.lmfe_transformers_compat_v1 import (
    COMPATIBILITY_ID,
    LmfeTransformersCompatibilityError,
    install_lmfe_transformers_compatibility,
)


MODEL_PATH = Path("/home/dataai/models/hf/Qwen3-VL-8B-Instruct-0c351dd01ed8")
ROOT = Path(__file__).resolve().parents[4]


def test_alias_is_same_canonical_class_and_is_idempotent():
    import transformers.tokenization_utils as tokenization_utils
    from transformers import PreTrainedTokenizerBase
    from transformers.tokenization_utils_base import PreTrainedTokenizerBase as CanonicalBase

    if hasattr(tokenization_utils, "PreTrainedTokenizerBase"):
        del tokenization_utils.PreTrainedTokenizerBase
    first = install_lmfe_transformers_compatibility()
    second = install_lmfe_transformers_compatibility()
    assert first.compatibility_id == COMPATIBILITY_ID
    assert first.alias_installed is True
    assert second.alias_installed is False
    assert tokenization_utils.PreTrainedTokenizerBase is PreTrainedTokenizerBase is CanonicalBase


def test_existing_incompatible_alias_is_never_overwritten():
    import transformers.tokenization_utils as tokenization_utils
    from transformers import PreTrainedTokenizerBase

    original = getattr(tokenization_utils, "PreTrainedTokenizerBase", None)
    tokenization_utils.PreTrainedTokenizerBase = object
    try:
        with pytest.raises(LmfeTransformersCompatibilityError):
            install_lmfe_transformers_compatibility()
    finally:
        tokenization_utils.PreTrainedTokenizerBase = original or PreTrainedTokenizerBase


@pytest.mark.skipif(not MODEL_PATH.is_dir(), reason="tokenizer Qwen3-VL local ausente")
def test_real_qwen_tokenizer_builds_decoder_and_filters_prefix():
    import torch
    from transformers import AutoTokenizer, PreTrainedTokenizerBase
    from src.tfg_phase0.fail_closed_lmfe import build_fail_closed_transformers_prefix

    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    result = install_lmfe_transformers_compatibility(tokenizer=tokenizer)
    assert isinstance(tokenizer, PreTrainedTokenizerBase)
    assert result.tokenizer_class
    schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["action"],
        "properties": {"action": {"const": "STOP"}},
    }
    prefix = build_fail_closed_transformers_prefix(tokenizer=tokenizer, schema=schema, eos_token_ids=[tokenizer.eos_token_id])
    prompt = tokenizer.encode("prompt", add_special_tokens=False)
    allowed = prefix(0, torch.tensor(prompt))
    assert allowed
    assert tokenizer.eos_token_id not in allowed


@pytest.mark.skipif(not MODEL_PATH.is_dir(), reason="tokenizer Qwen3-VL local ausente")
def test_real_ask_stop_schema_builds_with_qwen_tokenizer():
    import torch
    from transformers import AutoTokenizer
    from src.tfg_phase0.fail_closed_lmfe import build_fail_closed_transformers_prefix

    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    install_lmfe_transformers_compatibility(tokenizer=tokenizer)
    schema = json.loads((ROOT / "schemas/dialogue_visual_generative_decision_v1.schema.json").read_text())
    prefix = build_fail_closed_transformers_prefix(tokenizer=tokenizer, schema=schema, eos_token_ids=[tokenizer.eos_token_id])
    prompt = tokenizer.encode("prompt", add_special_tokens=False)
    allowed = prefix(0, torch.tensor(prompt))
    assert allowed
    assert tokenizer.eos_token_id not in allowed
    stop = json.dumps({"schema_version":"1.0","contract_version":"dialogue-visual-generative-decision-v1","action":"STOP","question":None,"intent_summary":None,"candidate_contrast":[],"expected_answer_type":None,"abstention_reason":"NO_DISCRIMINATIVE_VISIBLE_FEATURE"}, separators=(",", ":"))
    sequence = list(prompt)
    for token_id in tokenizer.encode(stop, add_special_tokens=False):
        assert token_id in prefix(0, torch.tensor(sequence))
        sequence.append(token_id)
    assert tokenizer.eos_token_id in prefix(0, torch.tensor(sequence))


@pytest.mark.skipif(not MODEL_PATH.is_dir(), reason="tokenizer Qwen3-VL local ausente")
def test_transformers_59_generate_invokes_prefix_callback_on_cpu():
    import torch
    from transformers import AutoTokenizer, GPT2Config, GPT2LMHeadModel
    from src.tfg_phase0.fail_closed_lmfe import build_fail_closed_transformers_prefix

    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH, local_files_only=True)
    install_lmfe_transformers_compatibility(tokenizer=tokenizer)
    schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["action"],
        "properties": {"action": {"const": "STOP"}},
    }
    prefix = build_fail_closed_transformers_prefix(tokenizer=tokenizer, schema=schema, eos_token_ids=[tokenizer.eos_token_id])
    calls = 0

    def observed_prefix(batch_id, sent):
        nonlocal calls
        calls += 1
        return prefix(batch_id, sent)

    torch.manual_seed(7)
    model = GPT2LMHeadModel(GPT2Config(vocab_size=len(tokenizer), n_positions=64, n_ctx=64, n_embd=16, n_layer=1, n_head=1, bos_token_id=tokenizer.bos_token_id, eos_token_id=tokenizer.eos_token_id, pad_token_id=tokenizer.eos_token_id)).eval()
    input_ids = torch.tensor([[tokenizer.encode("x", add_special_tokens=False)[0]]])
    with torch.inference_mode():
        generated = model.generate(input_ids=input_ids, max_new_tokens=32, do_sample=False, prefix_allowed_tokens_fn=observed_prefix)
    raw = tokenizer.decode(generated[0, input_ids.shape[1]:], skip_special_tokens=True, clean_up_tokenization_spaces=False)
    assert calls > 0
    assert json.loads(raw) == {"action": "STOP"}


def test_compatibility_is_process_local():
    code = "import transformers.tokenization_utils as u; print(hasattr(u,'PreTrainedTokenizerBase'))"
    clean = subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, text=True)
    assert clean.stdout.strip() == "False"


def test_profile_template_remains_non_authorizing_and_schema_valid():
    from jsonschema import Draft202012Validator

    profile = json.loads((ROOT / "fases/05_experimentos/DialogueVPR/config/dialogue_visual_generative_profile.template.json").read_text())
    schema = json.loads((ROOT / "schemas/dialogue_visual_generative_profile_v1.schema.json").read_text())
    Draft202012Validator(schema).validate(profile)
    assert profile["approved"] is False
    assert profile["gpu_inference_permitted"] is False
    assert profile["dependency_identity"]["compatibility_id"] == COMPATIBILITY_ID
