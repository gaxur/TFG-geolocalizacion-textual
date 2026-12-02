#!/usr/bin/env python3
"""Registra decisiones ciegas del candidato común y las puntúa en una segunda fase."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.tfg_phase0 import dialogue_proposition_history as history, dialogue_text_blocks as blocks


def read(path):
    payload = path.read_bytes()
    return json.loads(payload), sha256(payload).hexdigest()


def write(path, document):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(document, stream, ensure_ascii=False, sort_keys=True, indent=2)
        stream.write("\n")


def validate(manifest):
    if (set(manifest) != {"contract", "partition", "cases"}
            or manifest["contract"] != "blind-dialogue-admission-input/v1"
            or manifest["partition"] not in ("development_holdout", "calibration_holdout")
            or not manifest["cases"]):
        raise ValueError("Se requiere un manifiesto de casos inéditos y autorizados")
    ids = set()
    for case in manifest["cases"]:
        if (set(case) != {"case_id", "authorization_reference", "ordinary", "factorial"}
                or case["case_id"] in ids or not case["authorization_reference"]
                or not all(set(case[mount]) == {"state", "proposal"} for mount in ("ordinary", "factorial"))):
            raise ValueError("Identidad, autorización o entradas ciegas divergentes")
        ids.add(case["case_id"])


def decide(manifest, input_hash):
    validate(manifest)
    results = {}
    for case in manifest["cases"]:
        observed = {}
        for mount in ("ordinary", "factorial"):
            row = case[mount]
            state, proposal = row["state"], row["proposal"]
            try:
                result = history.assess(state, proposal)
            except blocks.BlockError as error:
                result = {"decision": "contract_error", "reason": str(error)}
            observed[mount] = {"state_sha256": blocks.digest(state), "proposal_sha256": blocks.digest(proposal),
                               "result": result}
        results[case["case_id"]] = {**observed, "parity": observed["ordinary"] == observed["factorial"]}
    return {"contract": "blind-dialogue-admission-receipt/v1", "input_sha256": input_hash,
            "policy": history.POLICY, "cases": results}


def facts(items):
    return Counter(json.dumps(item, sort_keys=True, ensure_ascii=False) for item in items)


def score(receipt, receipt_hash, reference):
    results, labels = receipt["cases"], reference["cases"]
    if (receipt["contract"] != "blind-dialogue-admission-receipt/v1"
            or set(reference) != {"contract", "input_sha256", "reviewer_reference", "cases"}
            or reference["contract"] != "blind-dialogue-admission-reference/v1"
            or receipt["input_sha256"] != reference["input_sha256"]
            or not reference["reviewer_reference"] or results.keys() != labels.keys()):
        raise ValueError("La referencia independiente debe cubrir todos los casos sellados")
    detailed = {}
    for case_id, observed in results.items():
        label = labels[case_id]
        if (set(label) != {"decision", "active_fact_count", "phenomena", "translated_facts", "retired_unit_ids"}
                or label["decision"] not in ("admitted", "rejected", "unresolved", "contract_error")
                or (label["decision"] == "admitted"
                    and (type(label["active_fact_count"]) is not int or label["active_fact_count"] <= 0
                         or not label["translated_facts"]))
                or type(label["translated_facts"]) is not list or type(label["retired_unit_ids"]) is not list
                or not label["phenomena"]):
            raise ValueError("Etiqueta independiente incompleta")
        actual = observed["ordinary"]["result"]
        decision = actual["decision"]
        expected_count = label["active_fact_count"]
        admitted = decision == "admitted"
        translated = facts(row["fact"] for row in actual.get("translation", [])) if admitted else Counter()
        retired = sorted(actual.get("retire", {})) if admitted else []
        preserved = all(actual.get("checkpoint", {}).get(unit) == trace
                        for unit, trace in actual.get("before", {}).items() if unit not in retired)
        detailed[case_id] = {"expected": label["decision"], "observed": decision, "parity": observed["parity"],
                             "active_fact_count": actual.get("active_fact_count"), "phenomena": label["phenomena"],
                             "decision_match": decision == label["decision"], "prior_units_preserved": preserved,
                             "translated_facts_match": translated == facts(label["translated_facts"]),
                             "retired_unit_ids_match": retired == sorted(label["retired_unit_ids"]),
                             "fact_count_match": expected_count is None or actual.get("active_fact_count") == expected_count}
    false_admissions = sum(row["observed"] == "admitted" and row["expected"] != "admitted" for row in detailed.values())
    false_blocks = sum(row["observed"] != "admitted" and row["expected"] == "admitted" for row in detailed.values())
    return {"contract": "blind-dialogue-admission-scoring/v1", "receipt_sha256": receipt_hash,
            "input_sha256": receipt["input_sha256"], "false_admissions": false_admissions,
            "false_blocks": false_blocks, "mount_mismatches": sum(not row["parity"] for row in detailed.values()),
            "decision_matches": sum(row["decision_match"] for row in detailed.values()),
            "fact_count_matches": sum(row["fact_count_match"] for row in detailed.values()),
            "translated_facts_matches": sum(row["translated_facts_match"] for row in detailed.values()),
            "retirement_matches": sum(row["retired_unit_ids_match"] for row in detailed.values()),
            "history_preservation_failures": sum(not row["prior_units_preserved"] for row in detailed.values()),
            "cases": detailed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    decision = commands.add_parser("decide")
    decision.add_argument("input", type=Path)
    decision.add_argument("output", type=Path)
    scoring = commands.add_parser("score")
    scoring.add_argument("receipt", type=Path)
    scoring.add_argument("reference", type=Path)
    scoring.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.action == "decide":
        write(args.output, decide(*read(args.input)))
    else:
        write(args.output, score(*read(args.receipt), read(args.reference)[0]))


if __name__ == "__main__":
    main()
