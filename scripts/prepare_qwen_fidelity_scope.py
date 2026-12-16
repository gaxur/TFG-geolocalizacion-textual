#!/usr/bin/env python3
"""Prepara y coteja dos operaciones textuales futuras. No despacha modelos."""

import argparse
from difflib import unified_diff
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import subprocess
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
CONSTRAINED_FIXTURES = ROOT / "tests/fixtures/qwen_fidelity_constrained_e0.json"
CONSTRAINED_ACCEPTANCE = ACCEPTANCE + (
    "native_e0_array_accepted_by_token_grammar_and_cartographic_decoder",
    "preserve_definite_referents_visibility_presence_and_observer_scope",
    "comparator_v4_and_predeclared_reference_both_admit_each_case",
)
LEGACY_CONTRACT = "atlas-qwen-independent-fidelity-scope/v1"
ORIGINAL_CONSTRAINED_CONTRACT = "atlas-qwen-independent-constrained-e0-scope/v1"
CONSTRAINED_CONTRACT = "atlas-qwen-independent-constrained-e0-scope/v2"
LEXICAL_CONTRACT = "atlas-qwen-independent-lexical-e0-scope/v1"
LEXICAL_FIXTURES = ROOT / "tests/fixtures/qwen_fidelity_lexical_e0.json"
LEXICAL_ACCEPTANCE = CONSTRAINED_ACCEPTANCE[:-1] + (
    "comparator_v4_with_contextual_lexicon_and_predeclared_reference_both_admit_each_case",
    "retain_explicit_lexical_sense_and_specificity_without_repair",
    "retain_quantities_spatial_participants_negation_and_explicit_uncertainty",
    "same_v4_plus_lexical_policy_in_ordinary_and_factorial_candidate",
)
CONSTRAINED_CONTRACTS = (ORIGINAL_CONSTRAINED_CONTRACT, CONSTRAINED_CONTRACT, LEXICAL_CONTRACT)


def load_executor(path):
    spec = spec_from_file_location("qwen_fidelity_executor", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def overlay(directory, *, constrained=False, lexical=False, frozen_e0=False):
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
    if constrained:
        base = replace(base, '        tfg_phase0.__path__.append(project_modules)',
                       '        tfg_phase0.__path__.insert(0, project_modules)')
        base = replace(base, """    if sys.argv[3:] == ["--verify-contextual-plan"]:
        expected, plan = pending["expected"], pending["plan"]
        require("cartographic_fidelity" in expected
                and plan == build(expected, files=text_assets(expected), image_id=None), "Plan contextual divergente")
        print(digest(plan))
    else:
        require(not sys.argv[3:], "Argumentos del worker desconocidos")
        worker(Path(sys.argv[1]).resolve(strict=True), runtime)""",
                       """    directory = Path(sys.argv[1]).resolve(strict=True)
    if sys.argv[3:] == ["--verify-plan"]:
        packet = directory / "pending.json"
        data = read(packet)
        expected, plan = data["expected"], data["plan"]
        port = Port(directory, expected, plan, lease=StageLease.for_host(),
                    fetch_expected=lambda: read(packet)["expected"], cancelled=Event())
        port.verify_packet()
        print(digest(plan))
    else:
        require(not sys.argv[3:], "Argumentos del worker desconocidos")
        worker(directory, runtime)""")
        base = replace(base, "import qwen_fidelity_candidate as fidelity",
                       "import qwen_fidelity_constrained as fidelity")
        ats = replace(ats, "import qwen_fidelity_candidate as fidelity",
                      "import qwen_fidelity_constrained as fidelity")
        base = replace(base, "Path(fidelity.__file__),",
                       "Path(fidelity.__file__), Path(fidelity.prior.__file__), "
                       "Path(fidelity.blocks.__file__),")
        base = replace(base, "== fidelity.VERSION\n",
                       "== fidelity.VERSION\n"
                       "            and expected['fidelity']['grammar_sha256'] == text_digest(fidelity.GRAMMAR)\n")
        ats = replace(ats, "    if decoder_root is not None:\n        if not installed_decoder:",
                      "    text_constraint = None\n"
                      "    if decoder_root is None:\n"
                      "        from src.tfg_phase0 import qwen_fidelity_constrained as fidelity\n\n"
                      "        text_constraint = fidelity.constraint(fidelity.tokenizer_data(tokenizer))\n"
                      "        kwargs['prefix_allowed_tokens_fn'] = text_constraint\n"
                      "    if decoder_root is not None:\n        if not installed_decoder:")
        ats = replace(ats, "    require(first is not None and telemetry",
                      "    format_proof = {}\n"
                      "    if text_constraint is not None:\n"
                      "        format_proof = f53_parser_state(text_constraint.token_enforcer, inputs['input_ids'][0].tolist(),\n"
                      "                                        completion, telemetry['eos_token_id'], config['eos_token_id'])\n"
                      "        format_proof['grammar_sha256'] = expected['fidelity']['grammar_sha256']\n"
                      "        if completion_receipt is not None:\n"
                      "            completion_receipt({**telemetry, **format_proof, 'raw_output': raw})\n"
                      "        require(format_proof['parser_can_end'] and format_proof['observed_eos_allowed'],\n"
                      "                'EOS textual fuera de la gramática E0')\n"
                      "        fidelity.decode(inp['request'], raw)\n"
                      "    require(first is not None and telemetry")
        ats = replace(ats, "**telemetry, forwards=None, generations=1,",
                      "**telemetry, **format_proof, forwards=None, generations=1,")
        base = replace(base, '                if environment := expected.get("text_independent_runtime"):',
                       """                if expected.get("fidelity", {}).get("version") == fidelity.VERSION:
                    require(proof["grammar_sha256"] == expected["fidelity"]["grammar_sha256"]
                            and proof["parser_can_end"] is True and proof["observed_eos_allowed"] is True,
                            "Recibo de gramática E0 divergente")
                    fidelity.decode(inp["request"], result["raw_output"])
                if environment := expected.get("text_independent_runtime"):""")
        base = replace(base, "    options = {}\n",
                       "    options = {} if f53 else {'completion_receipt': lambda row: publish(\n"
                       "        output / 'qwen-e0-completion.json', native_bytes({'operation_sha256': key, **row}))}\n")
        base = replace(base, 'required_packages=("torch", "transformers", "tokenizers", "safetensors"))',
                       'required_packages=("torch", "transformers", "tokenizers", '
                       '"safetensors", "lmformatenforcer", "interegular"))')
    if lexical:
        module = "qwen_fidelity_frozen_e0" if frozen_e0 else "qwen_fidelity_lexical"
        new_import = f"import {module} as fidelity"
        base = replace(base, "import qwen_fidelity_constrained as fidelity",
                       new_import)
        old_import = "import qwen_fidelity_constrained as fidelity"
        preparation.require(ats.count(old_import) == 2, "Plantilla Qwen léxica divergente")
        ats = ats.replace(old_import, new_import)
        base = replace(base, "Path(fidelity.prior.__file__),",
                       "Path(fidelity.constrained.__file__), Path(fidelity.constrained.prior.__file__), "
                       "Path(fidelity.comparator.__file__), Path(fidelity.comparator.v4.__file__),")
        if frozen_e0:
            base = replace(base, "Path(fidelity.__file__),",
                           "Path(fidelity.__file__), Path(fidelity.lexical.__file__), Path(fidelity.original.__file__),")
    directory.mkdir()
    for name, body in (("qwen_fidelity_supervised_text.py", base), ("qwen_fidelity_ats_text.py", ats)):
        compile(body, name, "exec")
        (directory / name).write_text(body, encoding="utf-8")
    return directory / "qwen_fidelity_supervised_text.py"


def verify(scope_path, seal):
    preparation.require(preparation.checksum(scope_path) == seal, "Alcance candidato divergente")
    scope = preparation.read(scope_path)
    acceptance = {LEGACY_CONTRACT: ACCEPTANCE,
                  ORIGINAL_CONSTRAINED_CONTRACT: CONSTRAINED_ACCEPTANCE,
                  CONSTRAINED_CONTRACT: CONSTRAINED_ACCEPTANCE,
                  LEXICAL_CONTRACT: LEXICAL_ACCEPTANCE}
    preparation.require(tuple(scope["acceptance"]) == acceptance.get(scope["contract"])
                        and scope["comparison_design"] == DESIGN
                        and scope["future_operation_requires_passive_window"] is True, "Criterios candidatos divergentes")
    assets = [scope[key] for key in ("executor", "comparator", "grammar", "prompt_diff")]
    if scope["contract"] in CONSTRAINED_CONTRACTS:
        assets.extend(scope[key] for key in ("native_decoder", "offline_proof"))
    if scope["contract"] == LEXICAL_CONTRACT:
        assets.extend(scope["lexical_assets"])
    if superseded := scope.get("supersedes"):
        assets.append(superseded)
    if scope["contract"] in CONSTRAINED_CONTRACTS:
        proof = preparation.read(Path(scope["offline_proof"]["path"]))
        preparation.require(proof["generation_calls"] == 0
                            and all(case["reference"]["eos_allowed"] for case in proof["cases"]),
                            "Recibo offline de gramática incompleto")
    for case in scope["cases"]:
        assets.extend(case[key] for key in ("packet", "reference", "source"))
    for asset in assets:
        preparation.require(preparation.binding(Path(asset["path"])) == asset, "Activo candidato divergente")
    if superseded:
        original = preparation.read(Path(superseded["path"]))
        def functional_case(case):
            return (case["id"], case["source"]["sha256"], case["reference"]["sha256"], case["budget"])

        preparation.require(original["execution"] == scope["execution"]
                            and original["acceptance"] == scope["acceptance"]
                            and list(map(functional_case, original["cases"])) ==
                            list(map(functional_case, scope["cases"])),
                            "El sucesor altera el presupuesto o los controles de referencia")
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
        if scope["contract"] in (CONSTRAINED_CONTRACT, LEXICAL_CONTRACT):
            check = subprocess.run(
                [plan["independent_runtime"]["python"], "-IB", scope["executor"]["path"],
                 str(packet.parent), str(executor.host.ROOT), "--verify-plan"],
                check=True, capture_output=True, text=True, timeout=30,
                env={**executor.host.ENV, "CUDA_VISIBLE_DEVICES": ""},
            )
            preparation.require(check.stdout.strip() == case["plan_sha256"],
                                "Plan divergente bajo el intérprete aislado del worker")
    return scope


def grammar_replay(enforcer, tokenizer, input_ids, raw):
    prefix = list(input_ids)
    tokens = tokenizer.encode(raw, add_special_tokens=False)
    for index, token in enumerate(tokens):
        if token not in enforcer.get_allowed_tokens(prefix).allowed_tokens:
            return {"all_tokens_allowed": False, "rejected_at": index, "tokens": len(tokens), "eos_allowed": False}
        prefix.append(token)
    allowed = enforcer.get_allowed_tokens(prefix).allowed_tokens
    return {"all_tokens_allowed": True, "tokens": len(tokens), "eos_allowed": tokenizer.eos_token_id in allowed}


def constrained_controls(fidelity, tokenizer, enforcer, ids, inp, reference, limit):
    rows = [{"turn": 0, "units": [{"text": text, "replaces": []} for text in reference]}]
    payload = json.dumps(rows, ensure_ascii=False)
    def replay(raw):
        return grammar_replay(enforcer, tokenizer, ids, raw)

    valid = replay(payload)
    preparation.require(valid["all_tokens_allowed"] and valid["eos_allowed"] and valid["tokens"] + 1 <= limit
                        and fidelity.assess(inp, payload)["decision"] == "admit", "Referencia E0 no acreditada")
    invalid = {
        "object_root": json.dumps({**rows[0], "source": "diagnóstico de forma"}),
        "empty_array": "[]",
        "empty_units": '[{"turn":0,"units":[]}]',
        "wrong_turn": payload.replace('"turn": 0', '"turn": 1'),
        "extra_field": payload.replace('"turn": 0', '"turn": 0, "source": "fixture"'),
        "duplicate_key": payload.replace('"turn": 0', '"turn": 0, "turn": 0'),
        "extra_row": json.dumps(rows * 2),
        "replacements": payload.replace('"replaces": []', '"replaces": ["0.1"]'),
        "truncated": payload[:-1],
    }
    rejected = {key: replay(raw) for key, raw in invalid.items()}
    preparation.require(all(not row["eos_allowed"] for row in rejected.values()),
                        "La gramática permite cerrar una salida inválida")
    return {"reference": valid, "malformed": rejected}


def prepare(directory, *, constrained=False, lexical=False, supersedes=None):
    preparation.require(not (lexical and supersedes), "La validación léxica usa controles nuevos")
    constrained |= lexical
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
    superseded = None
    if supersedes is not None:
        superseded_scope = preparation.read(supersedes)
        preparation.require(constrained and superseded_scope["contract"] == ORIGINAL_CONSTRAINED_CONTRACT
                            and superseded_scope["authorization"] is None,
                            "Solo se puede sustituir un alcance restringido sin autorización")
        superseded = preparation.binding(supersedes)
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
    if constrained:
        from src.tfg_phase0 import qwen_fidelity_constrained as fidelity

        compare = fidelity.comparator
    if lexical:
        from src.tfg_phase0 import qwen_fidelity_lexical as fidelity

        compare = fidelity.comparator
    entry = overlay(directory / "executor", constrained=constrained, lexical=lexical)
    executor = load_executor(entry)
    publish = lambda path, body: executor.publish(path, executor.native_bytes(body))
    tokenizer = AutoTokenizer.from_pretrained(previous["checkpoint"], local_files_only=True, trust_remote_code=False)
    enforcer = fidelity.constraint(fidelity.tokenizer_data(tokenizer)).token_enforcer if constrained else None
    cases, diffs, controls = [], [], []
    fixtures = LEXICAL_FIXTURES if lexical else CONSTRAINED_FIXTURES if constrained else FIXTURES
    for row in preparation.read(fixtures):
        folder = directory / row["id"]
        folder.mkdir()
        source = folder / "source.json"
        reference = directory / "references" / f'{row["id"]}.json'
        publish(source, {"id": row["id"], "literal": row["source"], "classification": "synthetic_independent_development"})
        publish(reference, {"id": row["id"], "units": row["reference"], "assessment": row["assessment"]})
        session, operation = str(uuid4()), str(uuid4())
        inp = fidelity.operation_input(blocks.begin_cartographic(session, row["source"]), [])
        baseline = fidelity.baseline_input(inp, stage="E0")
        if lexical:
            baseline = fidelity.constrained.operation_input(inp["state"], [])
        diffs.extend(unified_diff(baseline["prompt"].splitlines(keepends=True), inp["prompt"].splitlines(keepends=True),
                                 fromfile=f'{row["id"]}/vigente', tofile=f'{row["id"]}/candidato'))
        tokens, count = tokenize(tokenizer, {"generation": GEN, "prompt": inp["prompt"]})
        budget = {"version": fidelity.VERSION, "input_tokens": count, "input_ids_sha256": f53_tokenization(tokens, count)}
        if constrained:
            budget["grammar_sha256"] = blocks.text_digest(fidelity.GRAMMAR)
            proof = constrained_controls(fidelity, tokenizer, enforcer, tokens["input_ids"][0].tolist(),
                                         inp, row["reference"], GEN["max_new_tokens"])
            controls.append({"case_id": row["id"], **proof})
            if lexical:
                controls[-1]["comparison"] = {
                    "v4_legacy": compare.v4.assess(row["source"], row["reference"]),
                    "v4_contextual": compare.assess(row["source"], row["reference"]),
                }
        expected = {**previous, "operation_id": operation, "session_id": "dq-iterative-" + session,
                    "input": inp, "input_sha256": executor.digest(inp), "fidelity": budget}
        plan = executor.build(expected, files=executor.text_assets(expected), image_id=None)
        packet = folder / "pending.json"
        publish(packet, {"expected": expected, "plan": plan})
        preparation.require(compare.assess(row["source"], row["reference"])["decision"] == "admit",
                            "Referencia independiente fuera de cobertura en el ensayo offline")
        raw_fixture = json.dumps([{"turn": 0, "units": [{"text": text, "replaces": []} for text in row["reference"]]}])
        blocks.decode_cartographic(inp["request"], raw_fixture)
        if lexical:
            preparation.require(all(text not in inp["prompt"] for text in row["reference"]),
                                "Referencia de validación visible en el prompt")
        cases.append({"id": row["id"], "source": preparation.binding(source), "packet": preparation.binding(packet),
                      "reference": preparation.binding(reference), "operation_sha256": executor.digest(expected),
                      "plan_sha256": executor.digest(plan), "budget": {**budget, "max_new_tokens": GEN["max_new_tokens"]}})
    diff = directory / "prompt.diff"
    diff.write_text("".join(diffs), encoding="utf-8")
    native = {}
    if constrained:
        proof_path = directory / "offline-proof.json"
        publish(proof_path, {"generation_calls": 0, "native_eos_token_id": tokenizer.eos_token_id,
                             "grammar_sha256": blocks.text_digest(fidelity.GRAMMAR), "cases": controls})
        native = {"native_decoder": preparation.binding(Path(fidelity.__file__)),
                  "offline_proof": preparation.binding(proof_path)}
    if superseded:
        native["supersedes"] = superseded
    if lexical:
        native["lexical_assets"] = [preparation.binding(path) for path in (
            Path(fidelity.constrained.__file__), Path(compare.v4.__file__), fixtures,
            ROOT / "tests/test_qwen_fidelity_lexical.py",
        )]
    contract = LEXICAL_CONTRACT if lexical else CONSTRAINED_CONTRACT if constrained else LEGACY_CONTRACT
    acceptance = LEXICAL_ACCEPTANCE if lexical else CONSTRAINED_ACCEPTANCE if constrained else ACCEPTANCE
    scope_path = directory / "scope.json"
    publish(scope_path, {"contract": contract, **native,
                        "status": "PENDING_EXPLICIT_AUTHORIZATION_AND_LIVE_PREFLIGHT",
                        "authorization": None, "predecessor_scope_sha256": PREVIOUS_SEAL,
                        "executor": preparation.binding(entry), "prompt_diff": preparation.binding(diff),
                        "comparator": preparation.binding(Path(compare.__file__)),
                        "grammar": preparation.binding(Path(grammar.__file__)), "cases": cases,
                        "acceptance": list(acceptance),
                        "comparison_design": DESIGN,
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
    parser.add_argument("--constrained-e0", action="store_true")
    parser.add_argument("--lexical-e0", action="store_true")
    parser.add_argument("--supersedes", type=lambda value: Path(value).resolve(strict=True))
    args = parser.parse_args()
    if args.verify_sha256:
        verify(args.destination / "scope.json", args.verify_sha256)
        print(args.verify_sha256)
    else:
        prepare(args.destination, constrained=args.constrained_e0, lexical=args.lexical_e0, supersedes=args.supersedes)
