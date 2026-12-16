#!/usr/bin/env python3
"""Audita tres operaciones archivadas DQ-Pilot y prepara la pareja concisa sin inferir."""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import json
from math import prod
from pathlib import Path

from jinja2 import Environment, StrictUndefined
from PIL import Image
from tokenizers import Tokenizer, __version__ as tokenizers_version

from research.dq_pilot_flexible_v1 import CONCISE_SYSTEM_PROMPT, NATIVE_OUTPUT, project_flexible_round
from research.dq_pilot_generation_transaction_v1 import DurableJsonWriter, canonical, sha_bytes, sha_file
from research.dq_pilot_zero_shot_v1 import DQPilotHostError, canonical_sha256, sha256_text

REVISION = "cf5c7b8a79ce055a83706fcbe0b94edf31b1cb40"
TOKENIZER_SHA = "9c5ae00e602b8860cbd784ba82a8aa14e8feecec692e7076590d014d7b7fdafa"
CHECKPOINT_MANIFEST_SHA = "a966a6acdc2de262e58a2c8905c830fbd2f2cf54d2cb8b3ef13bcdae8a66f8b2"
TEMPLATE_SHA = "a0bc6f6fc7a29a80017a433e8f03a1cc1236e838a944a2d034295a60c4f2fddb"
PROCESSOR_SHA = "c1c9d43adb750cc52f317b130734fefa8edba78a5814066f6c10ecc1826e98af"
PAD = "<|image_pad|>"


def read(path: Path):
    return json.loads(path.read_bytes())


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def retokenize(raw, tokenizer):
    encoded = tokenizer.encode(raw, add_special_tokens=False)
    match = NATIVE_OUTPUT.fullmatch(raw)
    require(match is not None, "bloques nativos archivados inválidos")
    spans = {label: match.span(label) for label in ("think", "question")}
    counts = Counter(dict(think=0, question=0, delimiters_or_boundary=0))
    thought_ids = []
    for token_id, (start, end) in zip(encoded.ids, encoded.offsets, strict=True):
        block = next((key for key, (a, b) in spans.items() if a <= start < end <= b),
                     "delimiters_or_boundary")
        counts[block] += 1
        if block == "think":
            thought_ids.append(token_id)
    # Cobertura de apariciones posteriores, sin sumar dos veces ventanas solapadas.
    seen = set()
    repeat_positions = set()
    for pos in range(len(thought_ids) - 7):
        chunk = tuple(thought_ids[pos:pos + 8])
        if chunk in seen:
            repeat_positions.update(range(pos, pos + 8))
        seen.add(chunk)
    return dict(counts, total=len(encoded.ids), repeated_think_positions_8gram=len(repeat_positions))


def expanded_prompt_ids(tokenizer, template, messages, visual_counts):
    rendered = template.render(messages=messages, add_generation_prompt=True, add_vision_id=False)
    parts = rendered.split(PAD)
    require(len(parts) == len(visual_counts) + 1, "cantidad de marcadores visuales divergente")
    expanded = parts[0] + "".join(PAD * n + part for n, part in zip(visual_counts, parts[1:], strict=True))
    return tokenizer.encode(expanded, add_special_tokens=False).ids


def audit(operation, tokenizer, template, processor, *, round_index):
    packet = operation / "packet"
    execution = operation / "execution"
    private = execution / "private"
    request_path = packet / "request.json"
    request = read(request_path)
    request_sha = sha_file(request_path)
    require(request["round_index"] == round_index and request["constraints"]["ground_truth_used"] is False,
            "operación fuera de orden o con GT")
    raw_doc = read(private / "native-output.json")
    metadata = read(private / "generation-metadata.json")
    commit = read(private / "raw-commit.json")
    terminal = read(execution / "terminal-commit.json")
    decision = read(execution / "host-decision.json")
    raw = raw_doc["raw_output"]
    raw_sha = sha256_text(raw)
    commit_sha = sha_file(private / "raw-commit.json")
    require(
        all(doc["request_sha256"] == request_sha for doc in (raw_doc, metadata, commit, terminal, decision))
        and all(doc["raw_output_sha256"] == raw_sha for doc in (raw_doc, metadata, commit))
        and raw_doc["public"] is False and metadata["private"] is True
        and commit["native_output_file_sha256"] == sha_file(private / "native-output.json")
        and commit["generation_metadata_sha256"] == sha_file(private / "generation-metadata.json")
        and terminal["refs"]["raw_commit_sha256"] == decision["raw_commit_sha256"] == commit_sha
        and terminal["refs"]["host_decision_sha256"] == sha_file(execution / "host-decision.json"),
        "procedencia de la generación divergente",
    )
    generation = metadata["generation"]
    grid = generation["image_grid_thw"]
    expectation = request["processor_expectation"]
    require(all(generation[key] == expectation[key] for key in ("image_grid_thw", "input_tokens", "pixel_values_shape")),
            "processor observado divergente")
    visual_per_image = [prod(row) // processor["merge_size"] ** 2 for row in grid]
    messages = request["native_messages"]
    baseline_ids = expanded_prompt_ids(tokenizer, template, messages, visual_per_image)
    require(
        len(baseline_ids) == generation["input_tokens"]
        and baseline_ids.count(tokenizer.token_to_id(PAD)) == sum(visual_per_image),
        "reconstrucción de entrada divergente",
    )
    concise = deepcopy(messages)
    require(concise[0]["role"] == "system", "mensaje de sistema ausente")
    concise[0]["content"] = CONCISE_SYSTEM_PROMPT
    concise_ids = expanded_prompt_ids(tokenizer, template, concise, visual_per_image)
    draft = deepcopy(request)
    draft.pop("request_id")
    draft["native_messages"] = concise
    draft["native_prompt_identity"]["system_prompt_sha256"] = sha256_text(CONCISE_SYSTEM_PROMPT)
    draft["processor_expectation"]["input_tokens"] = len(concise_ids)
    draft["request_id"] = "dq-pilot13-round-request-sha256-" + canonical_sha256(draft)

    panel = read(packet / "panel.json")
    ranking = read(packet / "ranking.json")
    reserve = read(packet / "reserve.json")
    require(canonical_sha256(panel) == request["source_panel_sha256"]
            and canonical_sha256(ranking) == request["source_ranking_sha256"]
            and reserve["results"] == ranking["results"][:20], "linaje visual divergente")
    images = []
    for panel_row, row, candidate, size, visual in zip(
        panel["images"], request["images"], panel["candidates"], grid, visual_per_image, strict=True
    ):
        file_path = packet / row["logical_path"]
        require(row["image_ref"] == panel_row["image_ref"] and panel_row["candidate_ref"] == candidate["candidate_ref"]
                and row["sha256"] == panel_row["sha256"] == sha_file(file_path), "foto archivada divergente")
        with Image.open(file_path) as photo:
            original_size = list(photo.size)
        images.append({
            "source_rank": candidate["source_rank"], "candidate_id": candidate["candidate_id"],
            "sha256": row["sha256"], "jpeg_width_height": original_size,
            "processed_width_height": [size[2] * processor["patch_size"], size[1] * processor["patch_size"]],
            "visual_tokens": visual, "association": panel_row["association"]["classification"],
        })

    try:
        projection = project_flexible_round(raw, request=request, request_sha256=request_sha)
        flexible = {"status": "DIRECTED_REVIEW_REQUIRED", "interrogatives": 1 + len(projection["clarifications"])}
    except DQPilotHostError as error:
        flexible = {"status": "REJECTED", "reason_codes": list(error.reasons)}

    tail_ms = generation["generation_ms"] - generation["time_to_first_token_ms"]
    cpu_runtime = read(packet / "host-runtime.json")
    return {
        "case": f"FLEX-CPU-E{round_index}", "source_operation_id": operation.name.split("-", 2)[-1],
        "source_request_id": request["request_id"], "source_request_sha256": request_sha,
        "draft_request_id": draft["request_id"], "draft_request_sha256": sha_bytes(canonical(draft) + b"\n"),
        "host_runtime_sha256": sha_file(packet / "host-runtime.json"),
        "historical_cpu_runtime": {key: cpu_runtime[key] for key in ("machine", "python", "versions")},
        "cpu_policy_sha256": sha_file(operation / "cpu-policy.json"),
        "source_panel_sha256": request["source_panel_sha256"],
        "source_ranking_sha256": request["source_ranking_sha256"], "native_output_sha256": raw_sha,
        "raw_commit_sha256": commit_sha, "baseline_messages_sha256": canonical_sha256(messages),
        "concise_messages_sha256": canonical_sha256(concise), "concise_input_tokens": len(concise_ids),
        "gallery_candidates": len(ranking["results"]), "reserve_candidates": len(reserve["results"]),
        "images": images, "unique_image_hashes": len({row["sha256"] for row in images}),
        "input_visual_tokens": sum(visual_per_image),
        "input_text_and_control_tokens": len(baseline_ids) - sum(visual_per_image),
        "metrics": dict(generation, prefill_ms=None, visual_forward_ms=None, decode_tail_ms=tail_ms,
                        post_first_tokens_per_second=(generation["generated_tokens"] - 1) / (tail_ms / 1000)),
        "retokenized": retokenize(raw, tokenizer), "historical_status": terminal["status"],
        "historical_reason_codes": decision["reason_codes"], "flexible_offline": flexible,
    }, draft


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--draft-dir", type=Path, help="Directorio privado nuevo para los tres borradores")
    parser.add_argument("operations", type=Path, nargs=3, metavar="OPERACION")
    args = parser.parse_args()
    root = args.checkpoint
    tokenizer_path = root / "tokenizer.json"
    manifest = root / "atlas-checkpoint-manifest.json"
    require(sha_file(manifest) == CHECKPOINT_MANIFEST_SHA and read(manifest)["revision"] == REVISION
            and sha_file(tokenizer_path) == TOKENIZER_SHA and tokenizers_version == "0.22.2"
            and sha_file(root / "chat_template.jinja") == TEMPLATE_SHA
            and sha_file(root / "preprocessor_config.json") == PROCESSOR_SHA,
            "checkpoint o tokenizer divergente")
    report = {
        "contract_version": "dq-pilot-flexible-baseline-audit-v1",
        "checkpoint_revision": REVISION, "checkpoint_manifest_sha256": CHECKPOINT_MANIFEST_SHA,
        "tokenizer_sha256": TOKENIZER_SHA, "tokenizers_version": tokenizers_version,
        "chat_template_sha256": TEMPLATE_SHA, "processor_sha256": PROCESSOR_SHA,
        "maximum_interrogatives": 3,
        "status": "OFFLINE_DRAFT_PENDING_VARIANT_PREFLIGHT_AND_AUTHORIZATION",
        "variant": "FLEX-CPU-CONCISE-01", "system_prompt_sha256": sha256_text(CONCISE_SYSTEM_PROMPT),
        "model_loads": 0, "inferences": 0, "authorized": False,
    }
    template = Environment(undefined=StrictUndefined, keep_trailing_newline=True).from_string(
        (root / "chat_template.jinja").read_text(encoding="utf-8")
    )
    tokenizer = Tokenizer.from_file(str(tokenizer_path))
    processor = read(root / "preprocessor_config.json")
    audited = [
        audit(operation, tokenizer, template, processor, round_index=index)
        for index, operation in enumerate(args.operations)
    ]
    report["pairs"] = [pair for pair, _ in audited]
    if args.draft_dir is not None:
        args.draft_dir.mkdir(mode=0o700, exist_ok=False)
        writer = DurableJsonWriter()
        for pair, draft in audited:
            path = args.draft_dir / f"{pair['case']}.request.draft.json"
            written_sha = writer.write_once(path, draft, mode=0o600, stage="offline_draft")
            require(written_sha == pair["draft_request_sha256"], "borrador divergente")
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
