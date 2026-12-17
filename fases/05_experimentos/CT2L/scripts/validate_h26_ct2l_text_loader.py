#!/usr/bin/env python3
"""Valida offline la transferencia de la torre textual de CT2L y sella el recibo."""

from dataclasses import replace
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch


PROJECT = Path(__file__).resolve().parents[4]
RUNTIME = PROJECT / ".runtime/mvp-general-development"
NATIVE = RUNTIME / "native-ct2l-text"


def verify():
    sys.path[:0] = [str(PROJECT), str(NATIVE)]
    import clip
    from clip.model import CLIP
    import numpy as np
    import torch
    from torch._subclasses.fake_tensor import FakeTensorMode

    from backend.atlas_api.dialogue_h26 import CT2L_TEXT_LOADER, CT2L_TEXT_VALIDATION
    import src.tfg_phase0 as phase0

    phase0.__path__.append(str(NATIVE / "src/tfg_phase0"))
    from scripts.prepare_dq_pilot52_visual import file_digest, native_bytes, publish

    spec = spec_from_file_location("src.tfg_phase0._h26_ct2l_validation",
                                   NATIVE / "src/tfg_phase0/crosstext2loc_runtime.py")
    ct2l = module_from_spec(spec)
    sys.modules[spec.name] = ct2l
    spec.loader.exec_module(ct2l)
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(26)

    def fixture():
        return CLIP(768, 16, 1, 64, 8, 8, 32, 64, 1, 1)

    def meta_fixture(torch_module, clip_module):
        with torch_module.device("meta"):
            return fixture()

    with TemporaryDirectory(prefix="atlas-ct2l-text-") as work:
        checkpoint = Path(work) / "clip.pth"
        torch.save(fixture().float().state_dict(), checkpoint)
        config = ct2l.ModelConfig(checkpoint, checkpoint, PROJECT, "", "cpu", "direct_mmap")
        with patch.object(ct2l, "_new_checkpoint_clip", meta_fixture):
            old, _, _ = ct2l._load_checkpoint_direct(config, torch, clip, None)
            selected, _, _ = ct2l._load_checkpoint_direct(
                replace(config, loader=CT2L_TEXT_LOADER), torch, clip, None)
            assert all(torch.equal(value, selected.state_dict()[name])
                       for name, value in old.state_dict().items())
            with torch.inference_mode():
                tokens = torch.randint(0, 32, (3, 8))
                base = old.encode_text(tokens)
                result = selected.encode_text(tokens)
            assert torch.equal(base, result)
            generator = np.random.default_rng(26)
            gallery = np.stack([ct2l.normalize_l2(row, label="candidato")
                                for row in generator.normal(size=(253, 768)).astype("float32")])
            for before, after in zip(base.numpy(), result.numpy(), strict=True):
                before_scores = gallery @ ct2l.normalize_l2(before, label="consulta")
                after_scores = gallery @ ct2l.normalize_l2(after, label="consulta")
                np.testing.assert_array_equal(before_scores, after_scores)
                np.testing.assert_array_equal(np.argsort(-before_scores), np.argsort(-after_scores))

            visual_storage = selected.visual.conv1.weight.data_ptr()
            ct2l._transfer_text_encoder(selected, torch, "meta")
            assert all(weight.device.type == "cpu" for weight in selected.visual.parameters())
            assert selected.visual.conv1.weight.data_ptr() == visual_storage
            assert selected.dtype == torch.float32
            assert selected.logit_scale.device.type == "cpu"
            assert selected.positional_embedding.is_meta and selected.text_projection.is_meta
            assert all(weight.is_meta for module in (selected.token_embedding, selected.transformer,
                                                     selected.ln_final) for weight in module.parameters())

    config = json.loads((NATIVE / "config/madrid_f46_retriever.json").read_bytes())
    checkpoint = PROJECT / config["model"]["checkpoint"]
    with FakeTensorMode():
        metadata = torch.load(checkpoint, map_location="cpu", weights_only=True, mmap=True)
    assert all(tensor.dtype == torch.float32 for tensor in metadata.values())
    size = {key: tensor.numel() * tensor.element_size() for key, tensor in metadata.items()}
    visual_bytes = sum(value for key, value in size.items() if key.startswith("visual."))
    text_keys = {"positional_embedding", "text_projection"} | {
        key for key in size if key.startswith(("token_embedding.", "transformer.", "ln_final."))
    }
    assert size.keys() - text_keys - {"logit_scale"} == {key for key in size if key.startswith("visual.")}
    sources = dict(retrieval=NATIVE / "src/tfg_phase0/crosstext2loc_runtime.py",
                   worker=NATIVE / "scripts/dq_supervised_ct2l_worker.py",
                   adapter=NATIVE / "research/dq_supervised_ct2l.py")
    receipt = dict(status="PASS_TEXT_TRANSFER_EQUIVALENCE", loader=CT2L_TEXT_LOADER,
                   source_sha256={name: file_digest(path.read_bytes()) for name, path in sources.items()},
                   fixture_queries=3, fixture_candidates=253, fixture_cosine_max_abs_error=0.0,
                   fixture_ranks_identical=True, checkpoint_fp32_parameters=len(size),
                   checkpoint_parameter_bytes=sum(size.values()), visual_transfer_bytes_avoided=visual_bytes,
                   text_parameter_bytes=sum(size[key] for key in text_keys))
    publish(RUNTIME / CT2L_TEXT_VALIDATION, native_bytes(receipt))
    print(json.dumps(receipt))


if __name__ == "__main__":
    verify()
