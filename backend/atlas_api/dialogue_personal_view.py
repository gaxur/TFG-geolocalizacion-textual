"""Datos de ejecución para el titular de una consulta interactiva supervisada."""
from datetime import datetime
import json
import re


COMPONENTS = {"text", "retrieval", "panel", "question", "osm", "vlm"}


def output_units(raw, index):
    # La gramática permite solo bloques de unidades. Una salida libre o privada queda fuera de esta vista.
    try:
        blocks = json.loads(raw)
    except (ValueError, TypeError):
        return []
    if not isinstance(blocks, list):
        return []
    units = []
    for block in blocks:
        if not isinstance(block, dict) or set(block) != {"turn", "units"} or block["turn"] != index:
            continue
        if not isinstance(block["units"], list):
            continue
        for unit in block["units"]:
            text = unit.get("text") if isinstance(unit, dict) else None
            if isinstance(text, str) and 0 < len(text) <= 1200 and "<" not in text and ">" not in text:
                units.append(text)
    return units


def personal_view(session, *, authorized_session):
    if (session["id"] != authorized_session or session["mode"] != "normal"
            or session["source"] != "supervised"):
        return {}
    turns = []
    for number, item in session.get("text_admissions", {}).items():
        index = int(number)
        admitted = item.get("admitted_units")
        reason = item.get("final_verdict", {}).get("reason") or ""
        turns.append({"round": index, "verified": isinstance(admitted, list),
                      "units": admitted if isinstance(admitted, list) else output_units(item.get("raw_output"), index),
                      "reason": reason if re.fullmatch(r"[a-z0-9_]{1,96}", reason) else None})
    times = []
    for current, following in zip(session["events"], session["events"][1:]):
        if current["status"] in COMPONENTS:
            seconds = (datetime.fromisoformat(following["at"]) - datetime.fromisoformat(current["at"])).total_seconds()
            if seconds >= 0:
                times.append({"round": current["round"], "stage": current["status"], "seconds": seconds})
    refinements = []
    human = [session["description"], *(t["answer"] for t in session["turns"] if t["answer"])]
    for name in ("osm", "vlm"):
        optional = (session.get("refinement") or {}).get(name)
        if not optional:
            continue
        evidence = optional["evidence"]
        claims = []
        if name == "osm":
            rows = ((d.get("claim") or {}).get("text") for d in evidence.get("decisions", []) if d.get("status") == "eligible")
        else:
            rows = ((d.get("claim") or {}).get("evidence", {}).get("text") for d in evidence.get("plan", {}).get("reviewed_claims", []))
        for text in rows:
            if isinstance(text, str) and text:
                matches = [i for i, observation in enumerate(human) if text in observation]
                if len(matches) == 1 and {"source_turn": matches[0], "text": text} not in claims:
                    claims.append({"source_turn": matches[0], "text": text})
        fallback = optional.get("fallback") or ""
        refinements.append({"stage": name, "claims": claims, "fallback": fallback if re.fullmatch(r"[a-z0-9_]{1,96}", fallback) else None,
                            "photos_considered": len(evidence.get("plan", {}).get("assets", {})) if name == "vlm" else None,
                            "positive_adjustments": sum((row.get(name + "_adjustment") or 0) > 0 for row in optional.get("scores", {}).values())})
    return {"interpretations": turns, "queries": [{"round": q["round"], "text": q["text"]} for q in session["queries"]],
            "durations": times, "refinements": refinements}
