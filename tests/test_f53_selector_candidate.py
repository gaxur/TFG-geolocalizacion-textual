import json

import pytest

from backend.atlas_api import dialogue_refinement_conditioned as baseline
from backend.atlas_api import dialogue_refinement_selector_candidate as candidate
from src.tfg_phase0.osm_geometry_verifier import RefinementResult


def source(text):
    return RefinementResult(text, text, (), "E0", {}, tuple(f"control-{index}" for index in range(50)))


@pytest.mark.parametrize(("literal", "options", "answer", "status"), [
    ("Veo un parque y una iglesia. Estoy junto a ella. No hay un río. Tal vez haya un edificio.",
     [["una iglesia"]], ["1"], "admitted"),
    ("Veo una avenida y una plaza. Estoy junto a ella. No hay una fuente.",
     [["una avenida", "una plaza"]], ["?"], "coverage_blocked"),
    ("Veo un puente y una plaza. Estoy junto a ella. Veo una calle y una estación. Estoy junto a ella.",
     [["una plaza"], ["una calle", "una estación"]], ["1", "?"], "coverage_blocked"),
    ("Veo una plaza y una iglesia. Estoy junto a ella. Tal vez haya un río.",
     [["una plaza", "una iglesia"]], ["3"], "invalid_selection"),
])
def test_candidate_payload_and_common_admission(literal, options, answer, status):
    observation = source(literal)
    old = baseline.prepare_conditioned_extraction(observation, "case")
    proposed = candidate.prepare(observation, "case")
    packet = proposed["selection"]
    old_packet = old["selection"]
    payload = packet["prompt"].split("\n", 1)[1]
    assert payload == old_packet["prompt"].split("\n", 1)[1]
    assert packet["schema"] == old_packet["schema"]
    assert proposed["plan"] == old["plan"]
    assert packet["sha256"] != old_packet["sha256"]
    groups = json.loads(payload)["grupos"]
    assert [[offer["object"] for offer in group["alternatives"].values()] for group in groups] == options
    raw = json.dumps(dict(zip(packet["schema"]["required"], answer, strict=True)))
    assert candidate.admit(observation, "case", answer=raw,
                           selection_sha256=old_packet["sha256"])["status"] == "invalid_selection"
    result = candidate.admit(observation, "case", answer=raw, selection_sha256=packet["sha256"])
    assert result["status"] == status
    if status == "admitted":
        evidence = result["audit"]["qwen"]["evidence"].extraction
        assert any(row["predicate"] == "next_to" for row in evidence["relations"])
        assert any("No hay un río" in row["evidence"]["text"] for row in evidence["negations"])
        assert any("Tal vez" in row["evidence"]["text"] for row in evidence["ambiguities"])
    else:
        assert result["decisions"] == ()
