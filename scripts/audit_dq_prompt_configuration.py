#!/usr/bin/env python3
"""Coteja la propuesta DQ en los montajes ordinario y factorial aislados."""

import argparse
import asyncio
from difflib import unified_diff
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts import prepare_qwen_text_independent as archive
from src.tfg_phase0 import dq_iterative_context as context


AUDIT = archive.BASE / "ct2l-qwen-dq-vlm-followup-20261201"
CONFIG = ROOT / "config/dq_prompt_configuration_candidate.json"
HISTORICAL_CASES = (
    "mapillary-q1-novedad-20261130",
    "mapillary-q2-anchored-20261130",
    "mapillary-q3-compact-history-20261201",
)


def prompt_diff(before, after):
    return {
        "system": list(unified_diff(before["system"].splitlines(), after["system"].splitlines(),
                                    fromfile="antes", tofile="después", lineterm="")),
        "user_text": list(unified_diff(before["user_text"], after["user_text"],
                                       fromfile="antes", tofile="después", lineterm="")),
    }


def rendered(messages):
    return {"system": messages[0]["content"],
            "user_text": [item["text"] for item in messages[1]["content"] if "text" in item]}


def render_as(request, version):
    from research.dq_pilot_gb10_runtime_v1 import concise_request_messages

    rebuilt = {**request, "observer_context_version": version}
    for key in ("native_messages", "native_prompt_identity", "request_id"):
        rebuilt.pop(key, None)
    return rendered(concise_request_messages(rebuilt)["messages"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    config = archive.read(CONFIG)
    assert config["status"] == "offline_candidate"
    assert config["profile"] == "gb10_ats_sequential" and config["compact_history"] is True
    assert config["rounds"] == [context.OBSERVER_CONTEXT_VERSION, context.ANCHORED_OBSERVER_VERSION,
                                context.COMPACT_OBSERVER_VERSION]
    spec = spec_from_file_location("dq_mount_audit", AUDIT / "check-models.py")
    harness = module_from_spec(spec)
    spec.loader.exec_module(harness)
    output.mkdir(mode=0o700, exist_ok=True)
    if any(output.iterdir()):
        raise FileExistsError(output)
    harness.mounts = output / "mounts"
    original_checks = harness.dq_checks
    original_selector = context.observer_version

    def select(index, *, compact=False, archived=None):
        assert compact == config["compact_history"]
        return archived if archived is not None else config["rounds"][index]

    def check(store):
        rows = original_checks(store)
        for index, (row, area) in enumerate(zip(rows, HISTORICAL_CASES, strict=True)):
            operation_id = row["operation_id"]
            prepared = archive.read(store.workers.root / operation_id / "pending.json")
            old_path = archive.BASE / area / "expanded/operations" / operation_id / "pending.json"
            original = archive.read(old_path)
            observed = prepared["expected"]["input"]["request"]
            historical = original["expected"]["input"]["request"]
            assert row["identical_request"] and observed == historical
            current = original_selector(index, compact=True)
            candidate = config["rounds"][index]
            row.update(
                request_sha256=archive.digest(observed),
                historical_request_sha256=archive.digest(historical),
                current_default=current,
                candidate=candidate,
                current_to_candidate=prompt_diff(render_as(historical, current), rendered(observed["native_messages"])),
            )
            if index == 2:
                row["anchored_to_compact"] = prompt_diff(
                    render_as(historical, context.ANCHORED_OBSERVER_VERSION), rendered(observed["native_messages"])
                )
                assert row["anchored_to_compact"]["user_text"]
        return rows

    # El VLM conserva el cotejo ya archivado. Aquí solo se construyen
    # peticiones DQ mediante los dos puntos de entrada y se valida su identidad.
    with (
        patch.object(context, "observer_version", select),
        patch.object(harness, "dq_checks", check),
        patch.object(harness, "vlm_checks", lambda store: None),
    ):
        report = asyncio.run(harness.run())
    report.update(contract="dq-pilot-prompt-configuration-audit/v1",
                  configuration=config, configuration_sha256=archive.sha256(CONFIG),
                  archived_model_entrypoints_sha256=archive.sha256(AUDIT / "model-entrypoints.json"))
    report.pop("vlm")
    archive.publish(output / "prompt-audit.json", archive.native_bytes(report))
    print(archive.sha256(output / "prompt-audit.json"))


if __name__ == "__main__":
    main()
