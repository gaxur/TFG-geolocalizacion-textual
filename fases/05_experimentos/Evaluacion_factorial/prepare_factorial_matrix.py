#!/usr/bin/env python3
"""Genera el CSV sintético del factorial. No lee descripciones ni lanza modelos."""

import argparse
import csv
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from src.tfg_phase0.refinement_pipeline import (
    FACTORIAL_PROVISIONAL_STRATA,
    FACTORIAL_REGIONS,
    plan_factorial_runs,
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    locations = [
        {"location_id": f"synthetic-{region}-{length}-{index:02}",
         "region": region, "description_length": length}
        for region in FACTORIAL_REGIONS
        for length, count in FACTORIAL_PROVISIONAL_STRATA.items()
        for index in range(1, count + 1)
    ]
    rows = plan_factorial_runs(locations)
    with args.output.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("location_id", "region", "description_length", "variant", "qwen", "ct2l",
                         "dialogue", "osm", "vlm", "status"))
        for row in rows:
            modules = row["modules"]
            writer.writerow((row["location_id"], row["region"], row["description_length"], row["variant"],
                             1, 1, int(modules.dialogue), int(modules.osm), int(modules.vlm), "synthetic"))


if __name__ == "__main__":
    main()
