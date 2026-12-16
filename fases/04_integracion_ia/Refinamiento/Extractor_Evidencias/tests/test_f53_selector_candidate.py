from dataclasses import replace
import json

import pytest

from backend.atlas_api import dialogue_refinement_conditioned as baseline
from backend.atlas_api import dialogue_refinement_selector_candidate as candidate
from src.tfg_phase0.osm_geometry_verifier import RefinementResult


def source(text):
    return RefinementResult(text, text, (), "E0", {}, tuple(f"control-{index}" for index in range(50)))


@pytest.mark.parametrize(("literal", "eligible"), [
    ("Me encuentro en una plaza.", ["inside"]),
    ("Estoy en un parque.", ["inside"]),
    ("Veo una plaza.", []),
    ("Estoy junto a una plaza.", []),
    ("Estoy en una carretera.", []),
    ("No estoy en una plaza.", []),
    ("Estoy en una plaza o en un parque.", []),
    ("Estoy en una plaza. Hay un río del que no puedo dar detalles.", []),
])
def test_observer_location_in_a_defined_area_preserves_full_clause_coverage(literal, eligible):
    report = baseline.admit_conditioned_extraction(source(literal), "case")
    assert [row.claim.relation for row in report["decisions"] if row.status == "eligible"] == eligible
    if "Estoy en una plaza." in literal and not eligible:
        assert report["status"] == "coverage_blocked"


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


def test_visual_detail_does_not_discard_independent_literal_geometry():
    observation = source("Estoy en una plaza. Veo un arco de ladrillo. Hay una torre con un reloj.")
    report = baseline.admit_conditioned_extraction(observation, "case")

    assert report["status"] == "admitted"
    assert [row["status"] for row in report["coverage"]["clauses"]] == [
        "resolved", "non_scorable", "non_scorable",
    ]
    assert [row.claim.relation for row in report["decisions"] if row.status == "eligible"] == ["inside"]


def test_visual_observations_and_unconfirmed_street_property_preserve_their_roles():
    observation = source("Estoy en una plaza. Veo una fuente ornamental. La calle es asfaltada. "
                         "No puedo confirmar la anchura de la calle.")
    report = baseline.admit_conditioned_extraction(observation, "case")

    assert report["status"] == "admitted"
    assert [row["status"] for row in report["coverage"]["clauses"]] == [
        "resolved", "non_scorable", "non_scorable", "resolved",
    ]
    extraction = report["audit"]["qwen"]["evidence"].extraction
    assert not extraction["negations"]
    assert [row["evidence"]["text"] for row in extraction["ambiguities"]] == [
        "No puedo confirmar la anchura de la calle",
    ]
    assert not any(row.claim.target and "fuente" in row.claim.text for row in report["decisions"])


@pytest.mark.parametrize(("literal", "pick", "admitted"), [
    ("Veo una plaza y una fachada. Estoy allí.", "1", False),
    ("Veo una plaza y una fachada. Estoy allí. Estoy dentro de la plaza.", "1", True),
    ("Veo una fachada y una plaza. Estoy allí. Estoy dentro de la plaza.", "2", True),
    ("Veo una plaza y una fachada. Estoy allí. Estoy dentro de la plaza.", "2", False),
    ("Veo una plaza y una fachada. Estoy allí. Veo la plaza.", "1", False),
    ("Veo una plaza y una fachada. Estoy allí.\nEstoy dentro de la plaza.", "1", False),
    ("Veo una plaza y una plaza. Estoy allí. Estoy dentro de la plaza.", "1", False),
    ("Veo una plaza Norte y una plaza Sur. Estoy allí. Estoy dentro de la plaza Sur.", "2", True),
])
def test_ambiguous_locative_requires_independent_position_confirmation(literal, pick, admitted):
    observation = source(literal)
    packet = candidate.prepare(observation, "case")["selection"]
    group, = packet["schema"]["required"]
    result = candidate.admit(observation, "case", answer=json.dumps({group: pick}),
                             selection_sha256=packet["sha256"])
    assert result["status"] == ("admitted" if admitted else "coverage_blocked")
    assert result["coverage_accredited"] is admitted
    assert set(result["selection_vetoes"]) == (set() if admitted else {group})
    assert bool(result["decisions"]) is admitted


def test_visual_description_and_missing_confirmation_keep_osm_neutral():
    observation = source("Veo una plaza. Veo un arco de piedra. No puedo confirmarlo.")
    report = baseline.admit_conditioned_extraction(observation, "case")

    assert report["status"] == "admitted"
    assert not report["decisions"]
    extraction = report["audit"]["qwen"]["evidence"].extraction
    assert extraction["negations"] == []
    assert [row["evidence"]["text"] for row in extraction["ambiguities"]] == ["No puedo confirmarlo"]


@pytest.mark.parametrize(("question", "eligible"), [
    ("¿Qué tipo de vegetación se puede ver en la plaza?", ["inside"]),
    ("¿Estás en la plaza?", []),
])
def test_identical_uncertainty_answers_keep_separate_ranges(question, eligible):
    description = "Me encuentro en una plaza. Hay una torre con un reloj."
    answers = ("No puedo confirmarlo.", "No puedo confirmarlo.")
    observation = replace(source(description), human_answers=answers,
                          human_questions=("¿Qué hay en el centro de la plaza?", question), final_stage="E2")

    report = baseline.admit_conditioned_extraction(observation, "case")

    assert report["status"] == "admitted"
    assert report["coverage_accredited"]
    evidence = report["audit"]["qwen"]["evidence"].extraction
    ambiguities = [row["evidence"] for row in evidence["ambiguities"]]
    assert [row["text"] for row in ambiguities] == ["No puedo confirmarlo"] * 2
    assert ambiguities[0]["span"]["end"] < ambiguities[1]["span"]["start"]
    assert evidence["negations"] == []
    assert [row.claim.relation for row in report["decisions"] if row.status == "eligible"] == eligible


def test_described_building_does_not_add_spatial_claims():
    observation = source("Me encuentro en una plaza. Se ve un gran edificio histórico de ladrillo rojizo.")
    report = baseline.admit_conditioned_extraction(observation, "case")

    assert report["status"] == "admitted"
    assert [row["status"] for row in report["coverage"]["clauses"]] == ["resolved", "non_scorable"]
    assert [row.claim.relation for row in report["decisions"] if row.status == "eligible"] == ["inside"]


def test_clock_tower_material_preserves_only_literal_observer_placement():
    observation = replace(
        source("Me encuentro en una plaza. Hay una torre con un reloj."),
        human_answers=("Es una torre alta de ladrillo rojizo.",),
        human_questions=("¿Qué tipo de torre con un reloj se puede ver en la plaza?",), final_stage="E1",
    )
    report = baseline.admit_conditioned_extraction(observation, "case")

    assert report["status"] == "admitted" and report["coverage_accredited"]
    assert report["coverage"]["clauses"][-1]["status"] == "non_scorable"
    assert [row.claim.relation for row in report["decisions"] if row.status == "eligible"] == ["inside"]


@pytest.mark.parametrize("open_clause", [
    "Estoy en una plaza o en un parque.",
    "Veo una torre con un reloj o un cartel.",
    "No veo una torre con un reloj.",
    "Es una torre alta de ladrillo rojizo junto a un parque.",
])
def test_visual_coverage_still_blocks_open_or_negated_composition(open_clause):
    report = baseline.admit_conditioned_extraction(source(f"Estoy en una plaza. {open_clause}"), "case")

    assert report["status"] == "coverage_blocked"
    assert not report["decisions"]


@pytest.mark.parametrize(("question", "eligible"), [
    ("¿Cuántas plantas tiene la torre con un reloj en la plaza?", ["inside"]),
    ("¿En qué planta de la torre estás?", []),
    ("¿La torre está en la misma plaza en la que estás?", []),
    ("¿Sigues en la plaza?", []),
])
def test_unknown_storey_count_is_not_an_uncertainty_about_observer_location(question, eligible):
    description = "Me encuentro en una plaza. Hay una torre con un reloj."
    observation = replace(
        source(description),
        human_answers=("Es una torre alta de ladrillo rojizo.", "No puedo confirmarlo."),
        human_questions=("¿Qué tipo de torre con un reloj se puede ver en la plaza?", question), final_stage="E2",
    )
    report = baseline.admit_conditioned_extraction(observation, "case")

    assert report["status"] == "admitted" and report["coverage_accredited"]
    assert [row.claim.relation for row in report["decisions"] if row.status == "eligible"] == eligible


@pytest.mark.parametrize(("question", "eligible"), [
    ("¿Cómo es la forma de la torre con un reloj en la plaza?", ["inside"]),
    ("¿Estás al lado de la torre con un reloj en la plaza?", []),
])
def test_unknown_tower_details_remain_anchored_to_their_own_turns(question, eligible):
    description = "Me encuentro en una plaza. Hay una torre con un reloj."
    observation = replace(
        source(description),
        human_answers=("Es una torre alta de ladrillo rojizo.", "No puedo confirmarlo.", "No puedo confirmarlo."),
        human_questions=("¿Qué tipo de torre con un reloj se puede ver en la plaza?",
                         "¿Cuántas plantas tiene la torre con un reloj en la plaza?", question), final_stage="E3",
    )
    report = baseline.admit_conditioned_extraction(observation, "case")

    assert report["status"] == "admitted" and report["coverage_accredited"]
    ambiguities = report["audit"]["qwen"]["evidence"].extraction["ambiguities"]
    assert len(ambiguities) == 2
    assert ambiguities[0]["evidence"]["span"]["end"] < ambiguities[1]["evidence"]["span"]["start"]
    assert [row.claim.relation for row in report["decisions"] if row.status == "eligible"] == eligible


@pytest.mark.parametrize("pick, expected", [("1", "admitted"), ("?", "coverage_blocked")])
@pytest.mark.parametrize("persisted", [False, True])
def test_conditioned_refinement_dispatches_the_sealed_handoff_menu(tmp_path, monkeypatch, pick, expected, persisted):
    from dataclasses import asdict
    from threading import Event
    from types import SimpleNamespace

    from backend.atlas_api.dialogue_refinement import ExpansionRefinement
    from src.tfg_phase0.f53_selector_contract import FORMAT, validate_selection_input

    observed = source("Hay una plaza y una iglesia. Estoy junto a ella.")
    handoff = {
        "refinement_result": {"contract_version": "refinement_result/v1", **asdict(observed)},
        "provenance": {"ground_truth_used": False},
    }
    operation = {"session_id": "case", "operation_id": "test", "stage": "osm"}
    calls = []
    prepared = candidate.prepare(observed, "case", contextual=not persisted)
    if persisted:
        (tmp_path / "pending.json").write_text(json.dumps({"expected": {"input": {
            "selection_sha256": prepared["selection"]["sha256"],
        }}}))

    def extract(received_operation, received_handoff, inputs, folder, cancel):
        assert received_operation is operation and received_handoff is handoff
        assert inputs["native_format"] == FORMAT
        validate_selection_input(json.loads(json.dumps(inputs, sort_keys=True)))
        assert inputs["selection_sha256"] == prepared["selection"]["sha256"]
        group, = inputs["native_schema"]["required"]
        calls.append(inputs["selection_sha256"])
        return json.dumps({group: pick}), {"release_sha256": "0" * 64}

    infer = SimpleNamespace(conditioned_f53=True, f53_selector_runtime={"bound": True}, extract=extract)
    engine = ExpansionRefinement(None, tmp_path, infer, None)
    verify = SimpleNamespace(candidates=())
    score = SimpleNamespace(candidate_scores=(), candidate_order=observed.reserve_top_n, fallback_reason=None)
    from src.tfg_phase0.osm_candidate_scoring import ScoringPolicy

    policy = ScoringPolicy("test", {}, 0)
    monkeypatch.setattr(engine, "score_osm", lambda *_args: (verify, policy, score))
    result, telemetry = engine.osm(operation, {"handoff": handoff}, tmp_path, Event())
    assert len(calls) == telemetry["f53_model_calls"] == 1
    assert result.evidence["selection_sha256"] == calls[0]
    assert result.evidence["f53_status"] == expected
    assert result.candidate_order == observed.reserve_top_n
    assert result.fallback == ("f53_coverage_blocked" if pick == "?" else None)


@pytest.mark.parametrize("initial", ["Veo una plaza y una fachada.", "Veo una fachada y una plaza."])
def test_contextual_menu_canonicalizes_candidates_and_checks_literal_backing(initial):
    observation = source(f"{initial} Estoy allí. Estoy dentro de la plaza.")
    packet = candidate.prepare(observation, "case", contextual=True)["selection"]
    group, = json.loads(packet["prompt"].split("\n", 1)[1])["grupos"]
    assert [offer["object"] for offer in group["alternatives"].values()] == ["una fachada", "una plaza"]
    assert group["contexto_literal"] == {"anterior": initial[:-1], "posterior": "Estoy dentro de la plaza"}
    assert group["apoyo_locativo_literal"] == "la plaza"

    answer = json.dumps({group["id"]: "2"})
    selected = candidate.admit(observation, "case", answer=answer,
                               selection_sha256=packet["sha256"], contextual=True)
    assert selected["status"] == "admitted" and not selected["selection_vetoes"]
