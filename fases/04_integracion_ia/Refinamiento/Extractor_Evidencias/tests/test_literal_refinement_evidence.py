from dataclasses import replace
from threading import Event
from types import SimpleNamespace

from backend.atlas_api.dialogue_catalogs import ExpansionSessions
from backend.atlas_api.dialogue_literal_refinement import literal_osm_decisions, literal_visual_review
from backend.atlas_api.dialogue_workers import StageStopped
from src.tfg_phase0.osm_geometry_verifier import RefinementResult
from src.tfg_phase0.refinement_pipeline import (
    OptionalStage, RefinementModules, ReleasedOptionalFailure, run_refinements,
)


RESERVE = tuple(f"cell-{i}" for i in range(50))


def source(description, answers=(), questions=()):
    return RefinementResult(description, "transcript", answers, f"E{len(answers)}", {}, RESERVE,
                            human_questions=questions)


def test_extractors_ignore_ct2l_and_bind_the_literal_e0_e3_observations():
    original = "Estoy dentro de un parque. Veo una fuente ornamental."
    answers = ("No distingo el balcón.", "Veo una torre.", "Estoy dentro de un parque.")
    questions = ("¿Hay un balcón junto a una farmacia?", "¿Ves una iglesia?", "¿Dónde estás?")
    row = source(original, answers, questions)
    alternate = replace(row, cartographic_description="A motorway with a hotel.",
                        reviewed_text_blocks={"english": ["Contradictory output"]})
    assert literal_osm_decisions(row, "dev") == literal_osm_decisions(alternate, "dev")
    assert literal_visual_review(row) == literal_visual_review(alternate)
    osm, coverage = literal_osm_decisions(row, "dev")
    assert [entry.turn for entry in osm if entry.status == "eligible"] == [0]
    assert any(entry.turn == 3 and entry.reason == "same_active_constraint" for entry in osm)
    assert {item["turn"] for item in coverage} == {0, 1, 2, 3}
    for entry in osm:
        start, end = entry.claim.source_span
        assert "\n".join((original, *answers))[start:end] == entry.claim.text
    visual, _, _ = literal_visual_review(row)
    assert [(item["source_turn"], item["claim"]["value"]["object_type"]) for item in visual] == [
        (0, "ornamental_fountain"), (2, "tower"),
    ]


def test_only_conflicting_or_uncertain_observations_are_excluded():
    row = source("Estoy dentro de un parque. Veo un balcón y no distingo el balcón. "
                 "Veo un cenador. No sé si hay una torre.")
    accepted, exclusions, _ = literal_visual_review(row)
    assert [item["claim"]["value"]["object_type"] for item in accepted] == ["gazebo"]
    assert any(item["reason"] == "contradictory_reference" for item in exclusions)
    assert any(item["reason"] == "uncertain_or_hypothetical" for item in exclusions)
    osm, _ = literal_osm_decisions(row, "dev")
    assert sum(entry.status == "eligible" for entry in osm) == 1


def test_a_location_denial_does_not_remove_other_supported_observations():
    row = source("Estoy dentro de un parque. No estoy dentro de un parque. Estoy dentro de una plaza. "
                 "Distingo un arco de ladrillo.")
    osm, coverage = literal_osm_decisions(row, "dev")
    assert [entry.claim.text for entry in osm if entry.status == "eligible"] == ["Estoy dentro de una plaza"]
    assert any(item.get("reason") == "contradictory_reference" for item in coverage)
    visual, _, details = literal_visual_review(row)
    assert any(item["claim"]["value"]["object_type"] == "arch" for item in visual)
    assert [item["claim"]["evidence"]["text"] for item in details] == ["arco de ladrillo"]


def test_question_and_uncertainty_alone_support_no_evidence():
    row = source("¿Ves una fuente ornamental? Quizá hay un cenador. "
                 "No puedo confirmar si estoy dentro de un parque.")
    osm, _ = literal_osm_decisions(row, "dev")
    assert not osm and not literal_visual_review(row)[0]


def test_failure_continues_only_after_release_and_never_skips_memory_protection():
    op = {"stage": "osm", "round": 0, "operation_id": "id"}
    terminal = {**op, "status": "FAILED", "released": True}
    row = {"round": 0, "workers": [{"operation": op, "status": "FAILED", "terminal": terminal}]}
    store = SimpleNamespace(workers=SimpleNamespace())
    assert ExpansionSessions.released_optional_failure(store, row, Event(), "osm", StageStopped("FAILED"))
    terminal["released"] = False
    assert not ExpansionSessions.released_optional_failure(store, row, Event(), "osm", StageStopped("FAILED"))
    terminal.update(status="STOPPED_MEMORY", released=True)
    row["workers"][0]["status"] = "STOPPED_MEMORY"
    assert not ExpansionSessions.released_optional_failure(store, row, Event(), "osm", StageStopped("STOPPED_MEMORY"))


def test_vlm_can_continue_after_released_osm_failure_and_vlm_failure_preserves_osm():
    handoff = {"refinement_result": {"contract_version": "refinement_result/v1", "cartographic_description": "Park",
                                    "final_stage": "E0", "human_answers": [], "reserve_top_n": RESERVE,
                                    "last_valid_ranking": {"results": [{"candidate_id": item} for item in RESERVE]}},
               "provenance": {"dialogue_enabled": False}}
    stage = OptionalStage(RESERVE[::-1], dict.fromkeys(RESERVE, {}), {})

    def vlm(_, osm):
        assert osm is None
        return stage

    modules = RefinementModules(osm=True, vlm=True)
    result = run_refinements(handoff, modules, osm=lambda _: ReleasedOptionalFailure("FAILED"), vlm=vlm)
    assert result["osm"] is None and result["final_order"] == stage.candidate_order
    assert result["released_failures"] == {"osm": "FAILED"}
    result = run_refinements(handoff, modules, osm=lambda _: stage,
                             vlm=lambda *_: ReleasedOptionalFailure("TIMED_OUT"))
    assert result["vlm"] is None and result["final_order"] == stage.candidate_order
    assert result["released_failures"] == {"vlm": "TIMED_OUT"}
def test_depictions_do_not_promote_their_contents_through_either_factor():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction
    row = source("Veo un mural que representa una iglesia y una fuente ornamental. "
                 "En la fotografía hay un hotel. Veo una torre de piedra.")
    reviewed, details, audit = literal_visual_extraction(row)
    assert {q["claim"]["value"]["object_type"] for q in reviewed} == {"tower", "mural"}
    assert any(q["claim"]["evidence"]["text"] == "torre de piedra" for q in details)
    osm, coverage = literal_osm_decisions(row, "dev")
    assert not [d for d in osm if d.status == "eligible"]
    assert any(c.get("reason") == "depicted_content" for c in coverage)
    assert {f["subject_type"] for f in audit["observations"]} == {"mural", "torre"}
    assert audit["observations"] == [obs for c in coverage for obs in c["observations"]]


def test_identity_quantity_and_frames_have_exact_source_offsets():
    from src.tfg_phase0.literal_refinement_evidence import witness_inventory
    row = source("Veo una puerta roja. Veo otra puerta azul. Estoy en la calle Mayor.",
                 ("En el borde de ese sendero hay un seto, y por encima asoma la copa de varios árboles. "
                  "A mi derecha hay dos bolardos negros.",))
    facts = witness_inventory(row)
    doors = [f for f in facts if f["property"] == "color" and f["subject_type"] == "puerta"]
    assert {f["value"] for f in doors} == {"roja", "azul"} and len({f["source"] for f in doors}) == 2
    relations = [f for f in facts if f["property"] == "relación"]
    assert {(f["subject_type"], f["value"], f["target_literal"], f["frame"]) for f in relations} == {
        ("seto", "edge_of", "sendero", "object"), ("bolardo", "right_of", "@observer", "viewpoint"),
        ("observador", "at", "calle", "object")}
    count, = [f for f in facts if f["property"] == "cantidad" and f["subject_type"] == "bolardo"]
    trees, = [f for f in facts if f["property"] == "presencia" and f["subject_type"] == "árbol"]
    assert trees["visible_as"] == "copa"
    assert (count["source"], count["value"]) == (relations[-1]["source"], "dos")
    name, = [f for f in facts if f["property"] == "topónimo"]
    assert (name["value"], name["verifiers"]) == ("Mayor", ["OSM"])
    for f in facts:
        assert (row.original_description, *row.human_answers)[f["turn"]][slice(*f["span"])] == f["literal"]


def test_negation_nonvisibility_and_hypothetical_are_separate_from_positive_support():
    from src.tfg_phase0.literal_refinement_evidence import witness_inventory
    facts = witness_inventory(source("No hay una torre. No distingo la placa. La puerta no es roja. "
                                     "Supongamos que hay una fuente."))
    assert {(f["subject_type"], f["property"], f["status"]) for f in facts} == {
        ("torre", "presencia", "negado"), ("placa", "presencia", "no_observable"),
        ("puerta", "color", "negado"), ("fuente", "presencia", "incierto")}
    assert all(f["verifiers"] == [] for f in facts)


def test_explicit_indoor_viewpoint_withholds_observations_and_quoted_places_are_text_only():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction
    indoor = source("Estoy dentro de un museo. Veo una torre.")
    assert not literal_visual_extraction(indoor)[0]
    assert not literal_visual_extraction(indoor)[2]["observations"]
    sign = source("Veo un cartel que dice «Plaza Mayor».")
    reviewed, _, audit = literal_visual_extraction(sign)
    assert all(f["subject_type"] != "plaza" for f in audit["observations"])
    assert not [r for r in reviewed if r["claim"]["value"].get("object_type") == "square"]


def test_stated_route_shape_is_bound_to_its_subject_without_dialogue():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction
    for row, subject, expected in (
        (source("El camino forma una Y."), "camino", "Y"),
        (source("La calle tiene forma de U."), "calle", "U"),
        (source("Veo un banco.", ("El cruce tiene la forma de una T.",)), "cruce", "T"),
    ):
        _, _, audit = literal_visual_extraction(row)
        fact, = [f for f in audit["observations"] if f["property"] == "forma"]
        assert (fact["subject_literal"], fact["value"], fact["verifiers"]) == (subject, expected, ["VLM"])
        block = (row.original_description, *row.human_answers)[fact["turn"]]
        assert block[slice(*fact["span"])] == fact["literal"]
        _, clauses = literal_osm_decisions(row, "dev")
        assert fact in [item for clause in clauses for item in clause["observations"]]
    for description in ("El camino no forma una Y.", "Quizás el camino forma una Y.",
                        "El camino junto al cruce forma una Y.", "Veo una placa que dice «El camino forma una Y».",
                        "En la foto el camino forma una Y.", "Estoy dentro de un museo. El camino forma una Y."):
        _, _, audit = literal_visual_extraction(source(description))
        assert not any(f["property"] == "forma" and f["verifiers"] for f in audit["observations"])


def test_counted_parts_belong_to_the_named_physical_owner():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction
    for desc, owner, part, count in (("El banco tiene dos patas.", "banco", "patas", "dos"),
                                     ("El puente tiene cuatro pilares.", "puente", "pilares", "cuatro"),
                                     ("La farola tiene 3 brazos.", "farola", "brazos", "3")):
        _, details, audit = literal_visual_extraction(source(desc))
        number, link = audit["observations"]
        assert (number["subject_literal"], number["property"], number["value"]) == (part, "cantidad", count)
        assert (link["source"], link["value"], link["target_literal"]) == (number["source"], "part_of", owner)
        assert link["verifiers"] == number["verifiers"] == ["VLM"]
        assert {r["claim"]["kind"] for r in details} >= {"attribute", "object_relation"}
    for desc in ("El banco tiene dos pilares.", "El puente quizá tiene dos pilares.",
                 "El banco no tiene dos patas.", "El banco de al lado tiene dos patas pintadas en un cartel.",
                 "Veo una placa que dice «El banco tiene dos patas»."):
        _, _, audit = literal_visual_extraction(source(desc))
        assert not any(f["property"] == "cantidad" and f["verifiers"] for f in audit["observations"])


def test_short_answers_require_a_single_observed_antecedent_and_trace_both_turns():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction
    row = source("Veo una puerta. Enfrente veo un edificio.", ("De madera.", "Azul.", "No lo sé."),
                 ("¿De qué material es la puerta?", "¿Qué color tiene la puerta?", "¿De qué forma es la puerta?"))
    _, details, audit = literal_visual_extraction(row)
    answers = [f for f in audit["observations"] if f["provenance"] == "answer"]
    assert [(f["property"], f["status"], f["literal"]) for f in answers] == [
        ("material", "observado", "De madera"), ("color", "observado", "Azul"),
        ("forma", "desconocido", "No lo sé")]
    assert {f["source"] for f in answers} == {"E0:8-14"}
    assert [r["antecedent_turn"] for r in details if "context_question" in r] == [0, 0]
    _, coverage = literal_osm_decisions(row, "dev")
    assert audit["observations"] == [f for c in coverage for f in c["observations"]]
    for desc in ("Veo una puerta. Hay otra puerta.", "Veo una fuente.", "No veo la puerta."):
        _, _, a = literal_visual_extraction(source(desc, ("Roja.",), ("¿Qué color tiene la puerta?",)))
        assert not [f for f in a["observations"] if f["turn"] == 1]


def test_physical_parts_depicted_subjects_and_viewpoint():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction
    row = source("Enfrente veo un edificio bajo con un acceso ancho y varias ventanas altas. "
                 "A la izquierda del banco sale un camino estrecho. "
                 "Veo un mural de piedra que muestra un hotel. Veo la torre de la fotografía. "
                 "En la ilustración hay una iglesia. Veo una rampa.")
    _, _, audit = literal_visual_extraction(row)
    facts = audit["observations"]
    assert not {f["subject_type"] for f in facts} & {"hotel", "torre", "iglesia"}
    assert {(f["subject_literal"], f["value"]) for f in facts if f["property"] in {"altura", "anchura"}} == {
        ("edificio", "bajo"), ("acceso", "ancho"), ("ventanas", "altas"), ("camino", "estrecho")}
    assert {(f["subject_literal"], f["value"], f["target_literal"], f["frame"]) for f in facts
            if f["property"] == "relación"} == {("edificio", "in_front_of", "@observer", "viewpoint"),
                                                ("camino", "left_of", "banco", "viewpoint"),
                                                ("acceso", "part_of", "edificio", "object"),
                                                ("ventanas", "part_of", "edificio", "object")}


def test_fronted_spatial_clause_resolves_only_an_explicit_unambiguous_landmark():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction

    def behind(description):
        _, _, audit = literal_visual_extraction(source(description))
        return [fact for fact in audit["observations"] if fact["value"] == "behind" and fact["verifiers"]]

    for text, landmark in (("Delante veo una torre. Detrás del muro se ven árboles de copa amplia.", "muro"),
                           ("Casi enfrente tengo una fuente y detrás de ella se ven dos árboles.", "fuente")):
        edge, = behind(text)
        assert (edge["subject_literal"], edge["target_literal"], edge["frame"], edge["verifiers"]) == (
            "árboles", landmark, "viewpoint", ["VLM"])
        for field, literal in (("source", "árboles"), ("target", landmark)):
            left, right = map(int, edge[field].split(":")[1].split("-"))
            assert text[left:right] == literal
        assert text[slice(*edge["span"])] == edge["literal"]
    for text in ("Veo una torre con una bicicleta y detrás de ella se ven árboles.",
                 "Veo una torre y oigo una voz y detrás de ella se ven árboles.",
                 "Veo un banco y detrás de ella se ven árboles.",
                 "Veo una postal que muestra una torre y detrás de ella se ven árboles."):
        assert not behind(text)


def test_corrections_withdraw_material_support_and_unambiguous_painted_figures():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction
    row = source("Estoy dentro de un parque. Veo una torre. Rectifico: estoy fuera del parque.")
    decisions, coverage = literal_osm_decisions(row, "dev")
    assert not [d for d in decisions if d.status=="eligible"]
    assert [c["reason"] for c in coverage if c["literal"].startswith("Estoy")] == ["superseded_by_correction"]
    visible, _, audit = literal_visual_extraction(row)
    assert {q["claim"]["value"]["object_type"] for q in visible} == {"tower"}
    assert all(not f["verifiers"] for f in audit["observations"] if f["status"]=="sustituido")
    row = source("Veo una puerta roja. Rectifico: es azul. Sobre la pared hay pintada una iglesia.")
    visible, details, _ = literal_visual_extraction(row)
    assert not visible and not details


def test_cartographic_attributes_retain_the_named_antecedent_and_answer_span():
    from backend.atlas_api.dialogue_literal_refinement import named_attribute_claims
    desc = "Veo el hotel Mirador."
    row = source(desc, ("De ladrillo.",), ("¿De qué material es el hotel?",))
    _, coverage = literal_osm_decisions(row, "dev")
    claim, = named_attribute_claims(coverage)
    assert claim.target.name=="Mirador" and claim.target.any_tags==(("tourism","hotel"),)
    assert claim.target_entity=="E0:7-12" and claim.expected_tag==("building:material","brick")
    assert "\n".join((desc,*row.human_answers))[slice(*claim.source_span)]==claim.text=="De ladrillo"
    for different in ("Veo un hotel.", "Veo el hotel Mirador. Veo el hotel Faro.",
                      "La postal representa el hotel Mirador."):
        _, uncertain = literal_osm_decisions(source(different,row.human_answers,row.human_questions),"dev")
        assert not named_attribute_claims(uncertain)


def test_named_attribute_keeps_its_literal_and_respects_the_identity_of_a_denial():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction, named_attribute_claims

    text = ("Veo el hotel Mirador de la Sierra de ladrillo. El hotel Faro no es de ladrillo. "
            "La iglesia San Miguel es de piedra. Veo el hotel Bahía junto a una torre de metal.")
    row = source(text)
    _, coverage = literal_osm_decisions(row, "dev")
    claims = named_attribute_claims(coverage)
    assert [(claim.target.name, claim.expected_tag) for claim in claims] == [
        ("Mirador de la Sierra", ("building:material", "brick")),
        ("San Miguel", ("building:material", "stone")),
    ]
    assert [text[slice(*claim.source_span)] for claim in claims] == [claim.text for claim in claims] == [
        "hotel Mirador de la Sierra de ladrillo", "iglesia San Miguel es de piedra",
    ]
    _, details, _ = literal_visual_extraction(row)
    assert set(claim.text for claim in claims) <= {entry["claim"]["evidence"]["text"] for entry in details}

    row = source("Veo el hotel Mirador de la Sierra de ladrillo. No veo el hotel Faro.")
    _, coverage = literal_osm_decisions(row, "dev")
    _, details, audit = literal_visual_extraction(row)
    claim, = named_attribute_claims(coverage)
    asserted, = details
    unobserved, = [fact for fact in audit["observations"] if fact["property"] == "topónimo"
                   and fact["status"] == "no_observable"]
    assert claim.target.name == "Mirador de la Sierra" and asserted["claim"]["evidence"]["text"] == claim.text
    assert (unobserved["value"], unobserved["literal"], unobserved["verifiers"]) == ("Faro", "No veo el hotel Faro", [])

    for denied in ("El hotel Mirador de la Sierra no es de ladrillo.", "El hotel no es de ladrillo."):
        row = source(f"Veo el hotel Mirador de la Sierra de ladrillo. {denied}")
        _, coverage = literal_osm_decisions(row, "dev")
        _, details, audit = literal_visual_extraction(row)
        assert not named_attribute_claims(coverage) and not details
        denied_fact, = [fact for fact in audit["observations"] if fact["status"] == "negado"]
        assert denied_fact["verifiers"] == []


def test_color_shade_and_uncertainty_remain_attached_to_the_visible_component():
    from backend.atlas_api.dialogue_literal_refinement import literal_visual_extraction
    witness = source("Veo dos ventanas altas con marcos de color verde oscuro. "
                     "No puedo precisar de qué material es la puerta.")
    _, _, audit = literal_visual_extraction(witness)
    colors = [f for f in audit["observations"] if f["property"] == "color"]
    color, = colors
    assert (color["subject_literal"], color["value"]) == ("marcos", "verde oscuro")
    owner, = [f for f in audit["observations"] if f["value"]=="part_of" and f["source"]==color["source"]]
    assert owner["target_literal"] == "ventanas"
    unknown, = [f for f in audit["observations"] if f["status"]=="desconocido"]
    assert (unknown["subject_literal"], unknown["property"], unknown["value"], unknown["verifiers"]) == (
        "puerta", "material", None, [])
    for record in (color, owner, unknown):
        assert witness.original_description[slice(*record["span"])] == record["literal"]
