#!/usr/bin/env python3
"""Prepara y coteja dos operaciones textuales futuras. No despacha modelos."""

import argparse
from difflib import unified_diff
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import sys
from threading import Event
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import prepare_f53_selector_qualification as preparation

PREVIOUS = preparation.BASE / "validation-resumption-20261202/qwen-e0-successor/scope.json"
PREVIOUS_SEAL = "a2400b998fe06df77c23f4af82e40503e0db95dab66199a2e8ec561c2e79782c"
FIXTURES = ROOT / "tests/fixtures/qwen_fidelity_followup.json"
ACCEPTANCE = (
    "retain_raw_output_and_native_eos_receipt",
    "verified_process_cgroup_cuda_and_stagelease_release",
    "automatic_literal_admission_and_independent_reference_review_recorded_separately",
    "preserve_all_source_propositions_with_zero_added_links_or_material_changes",
    "both_cases_meet_acceptance_without_retry_or_fallback",
)
DESIGN = "synthetic_new_cases_reference_held_out_from_model_input"


def load_executor(path):
    spec = spec_from_file_location("qwen_fidelity_executor", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def overlay(directory):
    scripts = ROOT / "scripts"
    base = (scripts / "qwen_gb10_supervised_text.py").read_text()
    ats = (scripts / "qwen_gb10_ats_text.py").read_text()

    def replace(text, old, new):
        preparation.require(text.count(old) == 1, "Plantilla Qwen divergente")
        return text.replace(old, new)

    base = replace(base, "SOURCE = Path(__file__).resolve()",
                   f"SOURCE = Path(__file__).resolve()\nPROJECT = Path({str(ROOT)!r})")
    base = replace(base, "str(SOURCE.parents[1]), str(SOURCE.parent)",
                   'str(PROJECT), str(PROJECT / "scripts"), str(SOURCE.parent)')
    base = replace(base, 'str(SOURCE.parents[1] / "src/tfg_phase0")', 'str(PROJECT / "src/tfg_phase0")')
    base = replace(base, "from src.tfg_phase0.dialogue_text_blocks import text_digest",
                   "from src.tfg_phase0.dialogue_text_blocks import text_digest\n"
                   "from src.tfg_phase0 import qwen_fidelity_candidate as fidelity")
    base = replace(base, 'SOURCE.with_name("f53_independent_runtime.py")', 'PROJECT / "scripts/f53_independent_runtime.py"')
    base = replace(base, 'SOURCE.with_name("qwen_gb10_ats_text.py")', 'SOURCE.with_name("qwen_fidelity_ats_text.py")')
    for name in ("dq56_host_close.py", "run_gb10_ats_probe.py", "run_qwen3_gb10_load_worker.py",
                 "probe_qwen3_safetensors_dropbehind.py"):
        base = replace(base, f'SOURCE.with_name("{name}")', f'PROJECT / "scripts/{name}"')
    base = replace(base, 'SOURCE, host.HOST_CODE, isolation.CODE,',
                   'SOURCE, host.HOST_CODE, isolation.CODE, Path(fidelity.__file__),')
    base = replace(base, "    legacy = {**expected, \"configuration_sha256\": qwen.QWEN_CPU_CONFIG_SHA256,\n"
                         "              \"policy_sha256\": qwen.POLICY_B_SHA256}",
                   "    baseline = fidelity.baseline_input(expected['input'], stage=expected['stage'])\n"
                   "    require(expected['input_sha256'] == digest(expected['input']) and expected['stage'] == 'E0'\n"
                   "            and expected['fidelity']['version'] == fidelity.VERSION\n"
                   "            and type(expected['fidelity']['input_tokens']) is int\n"
                   "            and 0 < expected['fidelity']['input_tokens'] < 1024\n"
                   "            and re.fullmatch(r'[0-9a-f]{64}', expected['fidelity']['input_ids_sha256']),\n"
                   "            'Presupuesto candidato divergente')\n"
                   "    legacy = {**expected, 'configuration_sha256': qwen.QWEN_CPU_CONFIG_SHA256,\n"
                   "              'policy_sha256': qwen.POLICY_B_SHA256, 'input': baseline, 'input_sha256': digest(baseline)}")
    base = replace(base, "from qwen_gb10_ats_text import generate", "from qwen_fidelity_ats_text import generate")
    ats = replace(ats, '        blocks.validate_input(inp, stage=expected["stage"])',
                  '        from src.tfg_phase0 import qwen_fidelity_candidate as fidelity\n\n'
                  '        fidelity.baseline_input(inp, stage=expected["stage"])')
    ats = replace(ats, '    constraint = None\n',
                  '    bound = expected["fidelity"]\n'
                  '    require(size == bound["input_tokens"] and f53_tokenization(inputs, size) == bound["input_ids_sha256"],\n'
                  '            "IDs de entrada del sucesor divergentes")\n'
                  '    constraint = None\n')
    directory.mkdir()
    for name, body in (("qwen_fidelity_supervised_text.py", base), ("qwen_fidelity_ats_text.py", ats)):
        compile(body, name, "exec")
        (directory / name).write_text(body, encoding="utf-8")
    return directory / "qwen_fidelity_supervised_text.py"


def verify(scope_path, seal):
    preparation.require(preparation.checksum(scope_path) == seal, "Alcance candidato divergente")
    scope = preparation.read(scope_path)
    preparation.require(tuple(scope["acceptance"]) == ACCEPTANCE and scope["comparison_design"] == DESIGN
                        and scope["future_operation_requires_passive_window"] is True, "Criterios candidatos divergentes")
    assets = [scope[key] for key in ("executor", "comparator", "grammar", "prompt_diff")]
    for case in scope["cases"]:
        assets.extend(case[key] for key in ("packet", "reference", "source"))
    for asset in assets:
        preparation.require(preparation.binding(Path(asset["path"])) == asset, "Activo candidato divergente")
    preparation.paths()
    executor = load_executor(scope["executor"]["path"])
    lease = executor.StageLease.for_host()
    for case in scope["cases"]:
        packet = Path(case["packet"]["path"])
        data = preparation.read(packet)
        expected, plan = data["expected"], data["plan"]
        preparation.require(executor.digest(expected) == case["operation_sha256"]
                            and executor.digest(plan) == case["plan_sha256"], "Plan candidato divergente")
        port = executor.Port(packet.parent, expected, plan, lease=lease, cancelled=Event(),
                             fetch_expected=lambda: preparation.read(packet)["expected"])
        port.verify_packet()
    return scope


def prepare(directory):
    preparation.require(all(os.environ.get(key) == value for key, value in {
        "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
    }.items()), "Se requiere tokenización local con CUDA oculta")
    preparation.require(preparation.checksum(PREVIOUS) == PREVIOUS_SEAL, "Sucesor anterior divergente")
    parent = preparation.read(PREVIOUS)
    parent_packet = Path(parent["packet"]["path"])
    preparation.require(preparation.binding(parent_packet) == parent["packet"], "Paquete anterior divergente")
    previous = preparation.read(parent_packet)["expected"]
    preparation.require(sys.executable == previous["text_independent_runtime"]["python"],
                        "Se requiere el intérprete textual independiente")
    preparation.paths()
    from scripts.qwen_gb10_ats_text import f53_tokenization
    from scripts.dq_pilot32_e0_contract import GEN
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
    from src.tfg_phase0 import dialogue_text_blocks as blocks, dialogue_fidelity_candidate as compare
    from src.tfg_phase0 import dialogue_general_admission_candidate as grammar, qwen_fidelity_candidate as fidelity
    from transformers import AutoTokenizer

    os.umask(0o077)
    directory.mkdir()
    (directory / "references").mkdir()
    entry = overlay(directory / "executor")
    executor = load_executor(entry)
    publish = lambda path, body: executor.publish(path, executor.native_bytes(body))
    tokenizer = AutoTokenizer.from_pretrained(previous["checkpoint"], local_files_only=True, trust_remote_code=False)
    cases, diffs = [], []
    for row in preparation.read(FIXTURES):
        folder = directory / row["id"]
        folder.mkdir()
        source = folder / "source.json"
        reference = directory / "references" / f'{row["id"]}.json'
        publish(source, {"id": row["id"], "literal": row["source"], "classification": "synthetic_independent_development"})
        publish(reference, {"id": row["id"], "units": row["reference"], "assessment": row["assessment"]})
        session, operation = str(uuid4()), str(uuid4())
        inp = fidelity.operation_input(blocks.begin_cartographic(session, row["source"]), [])
        baseline = fidelity.baseline_input(inp, stage="E0")
        diffs.extend(unified_diff(baseline["prompt"].splitlines(keepends=True), inp["prompt"].splitlines(keepends=True),
                                 fromfile=f'{row["id"]}/vigente', tofile=f'{row["id"]}/candidato'))
        tokens, count = tokenize(tokenizer, {"generation": GEN, "prompt": inp["prompt"]})
        budget = {"version": fidelity.VERSION, "input_tokens": count, "input_ids_sha256": f53_tokenization(tokens, count)}
        expected = {**previous, "operation_id": operation, "session_id": "dq-iterative-" + session,
                    "input": inp, "input_sha256": executor.digest(inp), "fidelity": budget}
        plan = executor.build(expected, files=executor.text_assets(expected), image_id=None)
        packet = folder / "pending.json"
        publish(packet, {"expected": expected, "plan": plan})
        preparation.require(compare.assess(row["source"], row["reference"])["decision"] == "admit",
                            "Referencia independiente fuera de cobertura en el ensayo offline")
        raw_fixture = json.dumps([{"turn": 0, "units": [{"text": text, "replaces": []} for text in row["reference"]]}])
        blocks.decode_cartographic(inp["request"], raw_fixture)
        cases.append({"id": row["id"], "source": preparation.binding(source), "packet": preparation.binding(packet),
                      "reference": preparation.binding(reference), "operation_sha256": executor.digest(expected),
                      "plan_sha256": executor.digest(plan), "budget": {**budget, "max_new_tokens": GEN["max_new_tokens"]}})
    diff = directory / "prompt.diff"
    diff.write_text("".join(diffs), encoding="utf-8")
    scope_path = directory / "scope.json"
    publish(scope_path, {"contract": "atlas-qwen-independent-fidelity-scope/v1",
                        "status": "PENDING_EXPLICIT_AUTHORIZATION_AND_LIVE_PREFLIGHT",
                        "authorization": None, "predecessor_scope_sha256": PREVIOUS_SEAL,
                        "executor": preparation.binding(entry), "prompt_diff": preparation.binding(diff),
                        "comparator": preparation.binding(Path(compare.__file__)),
                        "grammar": preparation.binding(Path(grammar.__file__)), "cases": cases,
                        "acceptance": list(ACCEPTANCE), "comparison_design": DESIGN,
                        "future_operation_requires_passive_window": True,
                        "execution": {"launches": len(cases), "maximum_per_case": 1, "retries": 0, "cpu_fallbacks": 0,
                                      "downloads": 0, "device": "NVIDIA GB10", "dtype": "BF16", "attention": "SDPA",
                                      "preflight": True, "postflight": True, "watchdog_seconds": 240,
                                      "memory_max_bytes": 32 * 2**30, "stagelease": True, "dq56_v4": True},
                        "scientific_evaluation": False})
    seal = preparation.checksum(scope_path)
    verify(scope_path, seal)
    print(seal)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=lambda value: Path(value).resolve())
    parser.add_argument("--verify-sha256")
    args = parser.parse_args()
    if args.verify_sha256:
        verify(args.destination / "scope.json", args.verify_sha256)
        print(args.verify_sha256)
    else:
        prepare(args.destination)
