"""Candidato offline de F5.3 para el adaptador de refinamiento común."""

from src.tfg_phase0 import f53_hybrid as hybrid
from src.tfg_phase0.f53_budgeted_contract import ROWS_VERSION

from .dialogue_refinement import admit_osm_extraction, prepare_osm_extraction


def prepare_conditioned_extraction(source, session_id, *, version=hybrid.VERSION):
    rows = prepare_osm_extraction(source, session_id, version=ROWS_VERSION)
    text = rows["native_observations"]
    plan = hybrid.recognize(text, rows["native_base_schema"], version=version)
    coverage = hybrid.coverage(plan)
    route = hybrid.route(plan, coverage)
    packet = hybrid.selection_packet(text, plan, version=version) if route == "candidate_selection" else None
    return {"version": version, "rows": rows, "plan": plan, "coverage": coverage,
            "route": route, "selection": packet}


def admit_conditioned_extraction(source, session_id, *, answer=None, selection_sha256=None, version=hybrid.VERSION):
    """Solo una extracción completa y validada puede entregar decisiones a OSM."""
    prepared = prepare_conditioned_extraction(source, session_id, version=version)
    plan = prepared["plan"]
    report = {"version": prepared["version"], "route": prepared["route"], "coverage": prepared["coverage"],
              "selection_sha256": prepared["selection"]["sha256"] if prepared["selection"] else None,
              "coverage_accredited": False, "audit": None, "decisions": ()}
    if answer is not None or selection_sha256 is not None:
        if not prepared["selection"] or selection_sha256 != report["selection_sha256"] or answer is None:
            return {**report, "status": "invalid_selection"}
    if prepared["route"] == "blocked":
        return {**report, "status": "coverage_blocked"}
    wire = plan["wire"]
    if prepared["route"] == "candidate_selection":
        if answer is None:
            return {**report, "status": "selection_required"}
        try:
            wire, pending, choices = hybrid.apply_selection(plan, answer)
        except (ValueError, TypeError):
            return {**report, "status": "invalid_selection"}
        report["coverage"] = hybrid.coverage(plan, pending, choices)
        if not report["coverage"]["complete"]:
            return {**report, "status": "coverage_blocked"}
    audit = admit_osm_extraction(source, prepared["rows"], hybrid.compact(wire))
    report["audit"] = audit
    if not audit["qwen"]["validation"]["semantically_valid"]:
        return {**report, "status": "invalid_evidence"}
    return {**report, "status": "admitted", "coverage_accredited": True, "decisions": audit["evidence"].decisions}
