#!/usr/bin/env python3
"""Fase 5. Ejecuta y evalúa el factorial con entradas sintéticas reproducibles."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from src.tfg_phase0.factorial_execution import evaluate_campaign, export_report, run_campaign
from src.tfg_phase0.refinement_pipeline import FACTORIAL_PROVISIONAL_STRATA, FACTORIAL_REGIONS


def fixture():
    cohort = [
        {"location_id": f"fixture-{region}-{length}-{i}", "region": region, "description_length": length,
         "description": f"Fixture de software {i}, {region}, {length}."}
        for region in FACTORIAL_REGIONS
        for length, count in FACTORIAL_PROVISIONAL_STRATA.items()
        for i in range(count)
    ]
    catalog = [f"fixture-cell-{i:03d}" for i in range(60)]
    return cohort, catalog


def fixture_adapter(catalog):
    def execute(job, description):
        if not description.startswith("Fixture de software "):
            raise ValueError("Se requieren entradas sintéticas")
        modules = job["modules"]

        def ranking(ids):
            return [{"candidate_id": cid, "cosine_similarity": 1 - index / len(ids)}
                    for index, cid in enumerate(ids)]

        e0 = ranking(catalog)
        terminal = ranking(catalog[1:] + catalog[:1]) if modules["dialogue"] else e0
        reserve = [row["candidate_id"] for row in terminal[:50]]
        final = reserve[1:2] + reserve[:1] + reserve[2:] if modules["osm"] else reserve
        return {
            "stages": [
                {"name": name, "status": "fallback" if name == "vlm" else "succeeded", "elapsed_seconds": 0.0}
                for name, enabled in modules.items() if enabled
            ],
            "ct2l_e0": e0, "ct2l_terminal": terminal, "reserve_order": reserve, "final_order": final,
        }

    return execute


def fixture_references(cohort, catalog):
    centers = {cid: (40.4, -3.7 + i / 1000) for i, cid in enumerate(catalog)}
    references = {
        item["location_id"]: {"assignment_status": "assigned", "candidate_id": cid,
                              "latitude": centers[cid][0], "longitude": centers[cid][1]}
        for item, cid in zip(cohort, catalog)
    }
    return references, centers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    run = sub.add_parser("run")
    run.add_argument("directory", type=Path)
    run.add_argument("--maximum-new", type=int)
    evaluate = sub.add_parser("evaluate")
    evaluate.add_argument("directory", type=Path)
    evaluate.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    cohort, catalog = fixture()
    if args.action == "run":
        print(run_campaign(args.directory, cohort=cohort, catalog=catalog, runtime={"fixture": "factorial/v1"},
                           execute=fixture_adapter(catalog), maximum_new=args.maximum_new))
        return
    report = evaluate_campaign(args.directory, catalog=catalog,
                               load_references=lambda: fixture_references(cohort, catalog))
    args.output.mkdir(parents=True)
    export_report(args.output, report)
    print(f"Evaluadas {len(report['rows'])} filas sintéticas")


if __name__ == "__main__":
    main()
