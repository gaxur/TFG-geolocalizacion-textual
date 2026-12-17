#!/usr/bin/env python3
"""Ejecuta el piloto geométrico offline y escribe el resultado en stdout."""
from importlib import import_module
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys


from src.tfg_phase0.f3_inputs import load_verified_f3_inputs

osm_development_pilot = import_module("fases.05_experimentos.Verificador_OSM.osm_development_pilot")
manual_evidence = osm_development_pilot.manual_evidence
run_pilot = osm_development_pilot.run_pilot
from src.tfg_phase0.osm_refinement_adapter import OSMRefinementAdapter, load_cartographic_provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("catalog", "snapshot", "region", "rules", "selection", "visual", "embedding", "annotation"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    args = parser.parse_args()
    handoff = json.load(sys.stdin)
    annotation = json.loads(args.annotation.read_bytes())
    if annotation["source_session_id"] != handoff["provenance"]["session_id"]:
        parser.error("La anotación pertenece a otra sesión")
    inputs = load_verified_f3_inputs(manifest_path=args.catalog, snapshot_dir=args.snapshot,
                                     config_path=args.region, rules_path=args.rules)
    cartography = load_cartographic_provenance(
        inputs, gallery_id=handoff["provenance"]["gallery_id"], selection_path=args.selection,
        visual_manifest_path=args.visual, embedding_manifest_path=args.embedding,
    )
    adapter = OSMRefinementAdapter(inputs, cartography)
    evidence = manual_evidence(adapter.prepare_dialogue_handoff(handoff), annotation)
    result = run_pilot(adapter, handoff, evidence, **annotation["pilot_parameters"])
    json.dump(result, sys.stdout, ensure_ascii=False, allow_nan=False, default=asdict)
    print()


if __name__ == "__main__":
    main()
