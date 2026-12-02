#!/usr/bin/env python3
"""Audita el prefijo v5 y ejecuta el tokenizer, LMFE y caché v6 sin inferencia."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys


def compact(data):
    return json.dumps(data, ensure_ascii=True, separators=(",", ":"))


def audit_v5(tokenizer, file):
    receipt = json.loads(file.read_bytes())
    raw, ids = receipt["raw_output"], receipt["generated_ids"]
    assert len(ids) == 768 and tokenizer.decode(ids, skip_special_tokens=True,
                                                clean_up_tokenization_spaces=False) == raw
    root = re.search(r'"e":\s*', raw).end()
    entities, e_end = json.JSONDecoder().raw_decode(raw, root)
    start_r = re.search(r'"r":\s*', raw).end()
    relations = [json.loads(match.group()) for match in
                 re.finditer(r'\{[^{}]+\}', raw[start_r:])]
    assert (len(entities), len(relations)) == (12, 9)
    assert raw.rstrip().endswith(",") and len(raw) == receipt["json_error_offset"]

    by_section = ["root"] * len(raw)
    by_section[root:e_end] = ["entities"] * (e_end - root)
    by_section[start_r:] = ["relations"] * (len(raw) - start_r)
    by_role = ["json"] * len(raw)
    quoted = {}
    for match in re.finditer(r'("(?:[^"\\]|\\.)*")\s*(:)?', raw):
        if match[2]:
            continue
        category = "quote" if re.search(r'"q":\s*$', raw[:match.start()]) else "value"
        by_role[match.start()+1:match.end(1)-1] = [category] * (match.end(1)-match.start()-2)
        if category == "quote":
            quoted[match.start()+1] = (match.end(1)-1, json.loads(match[1]))
    for match in re.finditer(r'\d+', raw):
        if all(value == "json" for value in by_role[match.start():match.end()]):
            by_role[match.start():match.end()] = ["value"] * (match.end()-match.start())

    counts = Counter()
    duplicate_quotes = Counter()
    boundaries = 0
    start = 0
    for i in range(1, len(ids) + 1):
        prefix = tokenizer.decode(ids[:i], skip_special_tokens=True, clean_up_tokenization_spaces=False)
        if not raw.startswith(prefix):
            prefix = prefix.rstrip("�")
        assert raw.startswith(prefix) and len(prefix) >= start
        end = len(prefix)
        assert end > start, (i, start, end)
        section = Counter(by_section[start:end]).most_common(1)[0][0]
        role = Counter(by_role[start:end]).most_common(1)[0][0]
        counts[section, role] += 1
        boundaries += len(set(zip(by_section[start:end], by_role[start:end]))) != 1
        if role == "quote":
            for quote_start, (quote_end, quote) in quoted.items():
                if section == "relations" and start < quote_end and end > quote_start:
                    duplicate_quotes[quote] += 1
        start = end
    relation_signatures = {(row["p"], row["s"], tuple(row["o"])) for row in relations}
    assert len(relation_signatures) == 1
    assert {row["q"] for row in relations} <= {row["q"] for row in entities}
    totals = {section: {role: counts[section, role] for role in ("json", "quote", "value")}
              for section in ("root", "entities", "relations")}
    return {"archive_sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
            "observed_ids": len(ids), "counts": totals, "boundary_tokens": boundaries,
            "reused_relation_quote_tokens": sum(duplicate_quotes.values()),
            "reused_quote_tokens_by_relation": [duplicate_quotes[row["q"]] for row in relations],
            "unique_complete_rows": {"e": len({compact(row) for row in entities}), "r": len({compact(row) for row in relations})},
            "complete_relations": len(relations), "relation_signatures": len(relation_signatures),
            "entities": [{"type": row["t"], "literal": row["q"]} for row in entities],
            "relations": relations}


def audit_cpu(paths):
    results = {}
    for path in map(Path, paths):
        report = json.loads(path.read_bytes())
        scope_path = path.with_name("scope.json")
        scope = json.loads(scope_path.read_bytes())
        operation = scope["operation"]
        session = path.parent / "expanded/sessions" / f'{operation["session_id"]}.json'
        output = path.parent / "expanded/operations" / operation["operation_id"] / "execution/result.json"
        assert operation["operation_id"] == report["operation_id"]
        assert hashlib.sha256(scope_path.read_bytes()).hexdigest() == report["scope_sha256"]
        assert hashlib.sha256(session.read_bytes()).hexdigest() == report["snapshot_sha256"]
        digest = hashlib.sha256(output.read_bytes()).hexdigest()
        if recorded := report.get("result_bytes_sha256"):
            assert digest == recorded
        json.loads(json.loads(output.read_bytes())["result"]["raw_output"])
        count = report["worker_metadata"]["output_tokens"]
        results[str(count)] = {"path": str(output), "sha256": digest, "api_terminal": report["session_stop_code"],
                               "session_sha256": report["snapshot_sha256"], "scope_sha256": report["scope_sha256"]}
    assert set(results) == {"404", "423"}
    return results


def probe(native, pgx, checkpoint, packet):
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(native), str(root), str(root / "scripts")]
    from src import tfg_phase0
    tfg_phase0.__path__.extend(str(path / "src/tfg_phase0") for path in (root, pgx))
    import torch
    from transformers import AutoConfig, AutoTokenizer, GenerationMixin, PreTrainedTokenizerBase, StaticCache
    import transformers.tokenization_utils as tokenizer_utils
    from scripts.dq_pilot32_e0_contract import GEN
    from scripts.qwen_gb10_ats_text import f53_parser_state, f53_static_cache_spec, f53_tokenization, validate_f53_json
    from scripts.run_dq_pilot32_qwen_e0_worker import tokenize
    from src.tfg_phase0 import f53_budgeted_contract as bounded

    assert Path(bounded.__file__) == root / "src/tfg_phase0/f53_budgeted_contract.py"
    tokenizer_utils.PreTrainedTokenizerBase = PreTrainedTokenizerBase
    assert not torch.cuda.is_initialized() and not torch.cuda.is_available()
    tokenizer = AutoTokenizer.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False)
    tokenizer_data = bounded.ascii_tokenizer_data(tokenizer)
    grounded = "reference_controls" in packet
    fields = bounded.GROUNDED_FIELDS if grounded else bounded.FIELDS
    char_ids = {char: tokenizer.encode(char, add_special_tokens=False)[0]
                for char in '0123456789abcdefghijklmnopqrstuvwxyz!"-,:[]{}_'}
    assert all(tokenizer.decode([token]) == char for char, token in char_ids.items())
    eos = tokenizer.eos_token_id
    forbidden = {tokenizer.convert_tokens_to_ids(tag) for tag in ("<think>", "</think>")}
    assert eos == 151645 and eos in GEN["eos_token_id"] and forbidden == {151667, 151668}

    def context(plan):
        config = {**GEN, "max_new_tokens": plan["generation"]["max_new_tokens"]}
        inputs, size = tokenize(tokenizer, {"prompt": plan["prompt"], "generation": config})
        return inputs, size, inputs["input_ids"][0].tolist()

    def replay(plan, raw, *, ids=None):
        _, _, prompt = context(plan)
        prefix = list(prompt)
        constraint = bounded.constraint(tokenizer_data, plan)
        ids = tokenizer.encode(raw, add_special_tokens=False) if ids is None else ids
        for token in ids:
            allowed = constraint(0, torch.tensor(prefix))
            assert not forbidden.intersection(allowed)
            if token not in allowed:
                break
            prefix.append(token)
        seen = prefix[len(prompt):]
        state = f53_parser_state(constraint.token_enforcer, prompt, seen + [eos], eos, GEN["eos_token_id"])
        return {**state, "tokens": len(ids), "accepted_tokens": len(seen),
                "all_tokens_allowed": len(seen) == len(ids), "special_tokens_generated": 1 if state["observed_eos_allowed"] else 0}

    def dense(plan, raw, field):
        _, _, prompt = context(plan)
        controller = bounded.constraint(tokenizer_data, plan)
        prefix = list(prompt)

        def next_allowed():
            allowed = controller(0, torch.tensor(prefix))
            assert not forbidden.intersection(allowed)
            return allowed

        def emit(text):
            for char in text:
                token = char_ids[char]
                assert token in next_allowed(), (field, tokenizer.decode(prefix[len(prompt):]), char)
                prefix.append(token)

        doc = json.loads(raw)
        lead = {key: doc[key] for key in fields[:fields.index(field)]}
        emit(compact(lead)[:-1] + ("," if lead else "") + f'"{field}":[')
        base = doc[field][0].split(":")
        count = 0
        while char_ids["," if count else '"'] in next_allowed():
            left = 100 + count
            row = [*base]
            row[1 if field == "e" else 3] = f"{left}-{left + 1}"
            if field == "r":
                row[3] += "!"
            emit(("," if count else "") + compact(":".join(row)))
            count += 1
        assert char_ids["]"] in next_allowed()
        later = {key: [] for key in fields[fields.index(field) + 1:]}
        if grounded:
            later["n"] = ["e1:" + row.split(":")[1] for row in doc["n"]]
            later["a"] = doc["a"]
        emit("]" + ("," + compact(later)[1:-1] if later else "") + ',"z":"')
        assert char_ids["c"] not in next_allowed() and char_ids["x"] in next_allowed()
        emit('x"}')
        assert next_allowed() == [eos]
        seen = tokenizer.decode(prefix[len(prompt):])
        from jsonschema import Draft202012Validator

        Draft202012Validator(plan["native_schema"]).validate(json.loads(seen))
        assert len(prefix) - len(prompt) + 1 == len(seen) + 1 <= plan["generation"]["max_new_tokens"]
        accepted = f53_parser_state(controller.token_enforcer, prompt, prefix[len(prompt):] + [eos],
                                    eos, GEN["eos_token_id"])
        assert accepted["parser_can_end"] and accepted["observed_eos_allowed"]
        return {"rows_until_reserved_close": count, "worst_case_char_token_steps_including_eos": len(seen) + 1,
                "expansion_blocked": True, "overflow_forced": True, "json_closed": True}

    cases = packet["controls"]
    valid = {}
    for key, item in cases.items():
        plan, raw = item["extraction"], item["wire"]
        row = replay(plan, raw)
        assert row["all_tokens_allowed"] and row["parser_can_end"] and row["observed_eos_allowed"], (key, row)
        assert row["tokens"] + 1 <= plan["generation"]["max_new_tokens"]
        validate_f53_json(raw, plan["native_schema"], inp=plan)
        valid[key] = row

    plan, wire = cases["e3"]["extraction"], cases["e3"]["wire"]
    doc = json.loads(wire)
    negatives = {
        "missing_n": compact({key: value for key, value in doc.items() if key != "n"}),
        "missing_a": compact({key: value for key, value in doc.items() if key != "a"}),
        "empty_n": compact({**doc, "n": []}),
        "empty_a": compact({**doc, "a": []}),
        "incomplete": wire[:-3],
        "wrong_order": compact({fields[1]: doc[fields[1]], **doc}),
        "whitespace": wire.replace(',"a"', ', "a"'),
        "unbounded_row": wire.replace(doc["e"][0], doc["e"][0] + "88888"),
        "premature_close": "{}",
    }
    rejected = {key: replay(plan, raw) for key, raw in negatives.items()}
    for key, result in rejected.items():
        assert not (result["all_tokens_allowed"] and result["observed_eos_allowed"]), (key, result)
    rejected["premature_eos"] = replay(plan, "", ids=[eos])
    rejected["forbidden_tokens"] = {str(token): replay(plan, "", ids=[token]) for token in sorted(forbidden)}
    assert not rejected["premature_eos"]["all_tokens_allowed"]
    assert all(not row["all_tokens_allowed"] for row in rejected["forbidden_tokens"].values())
    old = Path(packet["archived_completion"])
    old_receipt = json.loads(old.read_bytes())
    rejected["archived_768"] = replay(plan, "", ids=old_receipt["generated_ids"])
    assert not rejected["archived_768"]["all_tokens_allowed"]
    original = audit_v5(tokenizer, old)
    extra = {}
    if grounded:
        references = {}
        for name, check in packet["reference_controls"].items():
            extraction = (packet["unresolved_negation_plan"] if name == "unresolved_negation"
                          else cases[check["case"]]["extraction"])
            raw = check["wire"]
            result = replay(extraction, raw)
            assert result["all_tokens_allowed"] is not check["blocked"], (name, result)
            assert result["observed_eos_allowed"] is not check["blocked"], (name, result)
            references[name] = result
        v6_path = Path(packet["archived_v6"])
        v6 = json.loads(v6_path.read_bytes())
        v6_wire = json.loads(v6["raw_output"])
        assert len(v6_wire["e"]) == 1 and v6_wire["t"][0].startswith("117:")
        assert tokenizer.decode(v6["generated_ids"], skip_special_tokens=True,
                                clean_up_tokenization_spaces=False) == v6["raw_output"]
        reordered = compact({name: v6_wire[name] for name in (*fields, "z")})
        replay_v6 = replay(plan, reordered)
        assert not replay_v6["all_tokens_allowed"] and not replay_v6["observed_eos_allowed"]
        simple_prefix = compact({"e": v6_wire["e"]})[:-1] + ',"t":["1'
        gate = bounded.constraint(tokenizer_data, plan)
        _, _, prompt = context(plan)
        prefix = list(prompt)
        for char in simple_prefix:
            token = char_ids[char]
            assert token in gate(0, torch.tensor(prefix))
            prefix.append(token)
        allowed = gate(0, torch.tensor(prefix))
        assert char_ids[":"] in allowed
        assert all(char_ids[digit] not in allowed for digit in "0123456789")
        proven = replay(plan, wire, ids=[char_ids[char] for char in wire])
        assert proven["all_tokens_allowed"] and proven["observed_eos_allowed"]
        rejected.update({name: trace for name, trace in references.items()
                         if packet["reference_controls"][name]["blocked"]})
        rejected["archived_115_reordered"] = replay_v6
        extra = {
            "declared_single_entity_prefix": {"colon_allowed": True, "digit_extensions_blocked": True},
            "archive_v6": {"archive_sha256": hashlib.sha256(v6_path.read_bytes()).hexdigest(),
                           "raw_output_sha256": hashlib.sha256(v6["raw_output"].encode()).hexdigest(),
                           "observed_ids": v6["output_tokens"], "v6_code": v6["json_error_code"]},
            "reference_controls": references,
        }
    dense_cases = {key: dense(plan, wire, key) for key in ("e", "r")}

    # Mide entrada real con la plantilla de producción y la sobrecarga especial.
    inputs, size, ids = context(plan)
    tokenizer_kwargs = {"add_special_tokens": False}
    content_ids = tokenizer.encode(plan["prompt"], **tokenizer_kwargs)
    maximum = plan["generation"]["max_new_tokens"]
    cache_spec = f53_static_cache_spec(size, maximum)
    assert cache_spec["max_cache_len"] <= 2139
    budgets = []
    for out in ((maximum,) if grounded else sorted({640, maximum, 1024, 1152, 2139 - size})):
        trial = {**plan, "generation": {**plan["generation"], "max_new_tokens": out},
                 "native_schema": bounded.schema_for(plan["native_base_schema"], plan["native_observations"], out,
                                                    native_format=plan["native_format"])}
        trace = replay(trial, wire)
        assert trace["all_tokens_allowed"] and trace["observed_eos_allowed"]
        budgets.append({"maximum_output_including_eos": out, "kv_positions": size + out,
                        "margin_positions": 2139 - size - out, "within_qualified_cache": size + out <= 2139,
                        "textual_witness_tokens_including_eos": trace["tokens"] + 1})
    model_config = AutoConfig.from_pretrained(checkpoint, local_files_only=True, trust_remote_code=False,
                                              attn_implementation="sdpa")
    cache = StaticCache(config=model_config, max_cache_len=cache_spec["max_cache_len"])

    class Preparation(GenerationMixin):
        main_input_name = "input_ids"
        config = model_config
        dtype = torch.bfloat16

        def is_remote_code(self):
            return False

    def prepare(ids, mask, step=None):
        return Preparation().prepare_inputs_for_generation(
            ids, next_sequence_length=step, past_key_values=cache, attention_mask=mask,
            position_ids=mask.long().cumsum(-1) - 1, is_first_iteration=step is None)

    capacity = cache_spec["max_cache_len"]
    first = prepare(inputs["input_ids"], inputs["attention_mask"])
    assert first["attention_mask"]["full_attention"].shape == (1, 1, size, capacity)
    assert first["attention_mask"]["full_attention"][0, 0, -1].sum() == size
    k = torch.zeros((1, model_config.num_key_value_heads, size, model_config.head_dim), dtype=torch.bfloat16)
    cache.update(k, k, 0)
    next_ids = torch.cat((inputs["input_ids"], torch.tensor([[tokenizer.encode("{", add_special_tokens=False)[0]]])), dim=1)
    step = prepare(next_ids, torch.ones_like(next_ids), 1)
    assert step["position_ids"].item() == size and cache.get_seq_length() == size
    assert step["attention_mask"]["full_attention"].shape == (1, 1, 1, capacity)
    assert step["attention_mask"]["full_attention"].sum() == size + 1
    assert not torch.cuda.is_initialized()

    return {**extra, "contract": f"atlas-f53-budgeted-decoder-probe/v{2 if grounded else 1}",
            "prompt_sha256": plan["prompt_sha256"],
            "native_schema_sha256": plan["native_schema_sha256"], "max_new_tokens": maximum,
            "controls_sha256": packet["controls_sha256"], "valid": valid["e3"], "valid_controls": valid,
            "rejected": {key: True for key in rejected}, "rejection_detail": rejected, "dense_cases": dense_cases,
            "archive": original, "historical_cpu": audit_cpu(packet["historical_cpu_receipts"]),
            "semantic_checks": packet["semantic_checks"], "budgets": budgets,
            "cache": cache_spec, "input_ids_sha256": f53_tokenization(inputs, size),
            "input_content_tokens": len(content_ids), "input_template_delta": len(ids) - len(content_ids),
            "input_special_token_ids": [token for token in ids if token in tokenizer.all_special_ids],
            "decoder_eos_token_id": eos, "worker_forbidden_token_ids": sorted(forbidden),
            "environment": sys.executable, "cuda_initialized": False, "model_loads": 0, "generation_calls": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("native", "pgx", "checkpoint", "controls"):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    payload = args.controls.read_bytes()
    packet = {**json.loads(payload), "controls_sha256": hashlib.sha256(payload).hexdigest()}
    print(json.dumps(probe(args.native.resolve(), args.pgx.resolve(), args.checkpoint.resolve(), packet), ensure_ascii=False))
