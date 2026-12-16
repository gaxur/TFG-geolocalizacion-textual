import pytest

from src.tfg_phase0.dq_observation_ledger import ObservationLedger, literal_review_correction, native_property_choices
from src.tfg_phase0.dq_observation_ledger import open_observer_prompt


@pytest.mark.parametrize(("description", "question", "expected"), [
    ("Veo una puerta roja junto a una farola.", "¿Qué color tiene la puerta?", "nonredundant"),
    ("Veo una puerta roja junto a una farola.", "¿De qué color es la farola?", None),
    ("Veo una puerta. No es roja.", "¿Qué color tiene la puerta?", "nonredundant"),
    ("No veo ni un puente.", "¿Ves algún puente?", "nonredundant"),
    ("Quizá hay una fuente.", "¿De qué material es la fuente?", "grounded_options_or_neutral"),
    ("Veo una puerta roja. La rectifico por un cartel.", "¿Qué forma tiene la puerta?", "grounded_options_or_neutral"),
    ("A mi derecha veo una valla.", "¿Qué material tiene la reja a la derecha?", None),
    ("A mi derecha veo una valla.", "¿Qué material tiene la reja a la izquierda?", "grounded_options_or_neutral"),
    ("El panel negro tiene una base. Hay una puerta detrás.", "¿De qué color es la puerta?", None),
    ("Veo una puerta de madera y una verja negra.", "¿Qué material tiene la reja?", None),
    ("Veo un banco. Más allá hay otro banco.", "¿De qué material es el banco?", "grounded_options_or_neutral"),
    ("Veo una puerta.", "¿Qué color tiene la puerta y de qué material es?", "grounded_options_or_neutral"),
    ("Veo ventanas en el edificio.", "¿Cuántas ventanas ves?", None),
    ("Veo dos ventanas en el edificio.", "¿Cuántas ventanas ves?", "nonredundant"),
    ("Veo columnas bajo una cubierta con figuras en relieve. A través de los huecos distingo un pedestal.",
     "¿Qué figura se puede ver en relieve en el pedestal?", "grounded_options_or_neutral"),
    ("A mi izquierda veo una barandilla junto al borde del paseo.",
     "¿Qué se puede ver en el borde del paseo?", "incomplete_question"),
    ("Veo ramas. Sus ramas se cruzan por encima del camino.",
     "¿Cómo se distribuyen las ramas?", "nonredundant"),
])
def test_checks_literals_against_entity_and_property(description, question, expected):
    ledger = ObservationLedger(description)
    assert ledger.check(question)[1] == expected


def test_history_blocks_semantic_paraphrase_and_negative_observations():
    ledger = ObservationLedger("Veo una valla y unas ventanas.", [
        {"question":"¿Qué material tiene la reja?", "answer":"No distingo el material de la valla."},
        {"question":"¿Ves alguna farola?", "answer":"No se ve ninguna."},
    ], ["¿Qué forma tienen las ventanas?"])
    assert ledger.check("¿De qué material es la valla?")[1] == "nonredundant"
    assert ledger.check("¿Ves alguna luminaria?")[1] == "nonredundant"
    assert ledger.check("¿De qué forma son las ventanas?")[1] == "nonredundant"
    assert ledger.check("¿Qué color presenta la reja?")[1] is None


@pytest.mark.parametrize(('description', 'question', 'expected'), [
    ('Veo una plaza con bancos. Hay una fuente delante de los bancos.',
     '¿Qué tipo de fuente ves delante de los bancos?', True),
    ('Veo una plaza con bancos. Hay una fuente delante de los bancos.',
     '¿Qué tipo de fuente ves detrás de los bancos?', False),
    ('Veo una plaza con bancos. Hay una fuente delante de los bancos.',
     '¿Qué tipo de suelo hay en la plaza cerca de los bancos?', True),
    ('Veo una plaza con bancos. Hay una fuente delante de los bancos.',
     '¿Qué tipo de suelo hay en la plaza cerca de la escalera?', False),
    ('Veo una plaza con bancos. En la plaza no distingo el pavimento.',
     '¿Qué tipo de suelo hay en la plaza cerca de los bancos?', False),
    ('Veo una plaza con bancos. Quizá hay una fuente delante de los bancos.',
     '¿Qué tipo de fuente ves delante de los bancos?', False),
    ('Veo una plaza con bancos. Detrás de los bancos hay árboles.',
     '¿Qué tipo de árboles ves detrás de los bancos?', True),
])
def test_exterior_type_review_requires_confirmed_scope(description, question, expected):
    request = {'description': description, 'turns': [], 'question': question}
    result = literal_review_correction(request, 'P', premise_control=True, exterior_evidence=True)
    assert bool(result) is expected
    assert literal_review_correction(request, 'H', premise_control=True, exterior_evidence=True) is None


@pytest.mark.parametrize('answer', ['Es rectangular y está apaisado.',
                                    'Se ve rectangular y apaisado, con un borde inferior recto.'])
def test_unqualified_arrangement_cannot_repeat_an_observed_orientation(answer):
    ledger = ObservationLedger('Veo un cartel en una fachada.', [
        {'question': '¿Qué forma tiene el cartel?', 'answer': answer},
    ])
    assert ledger.generative_check('¿Cómo está dispuesto el cartel?')[1] == 'nonredundant'
    assert 'cartel|disposición' not in ledger.choices()
    assert ledger.generative_check('¿Qué material tiene el cartel?')[1] is None


def test_ceramic_does_not_assert_the_color_blue():
    ledger = ObservationLedger('Veo una placa de azulejos.')
    assert ledger.generative_check('¿Qué color tiene la placa?')[1] is None


def test_guided_retry_only_shows_concepts_and_preserves_images_and_rejection():
    description = 'Veo una puerta roja. Veo otra puerta azul. Quizá hay una fuente.'
    raw = {'iterative_context': {'original': description, 'turns': []}, 'question_recovery': {}}
    hint = {'incomplete_question': 'Pide un detalle concreto.'}
    photo = {'type': 'image', 'image_ref': 'imagen-1'}

    def render(request, guided):
        native = {'messages': [{'content': ''}, {'content': [photo]}]}
        return open_observer_prompt(native, request, hint, semantic_context=True,
                                    premise_control=True, guided_exploration=guided), native

    assert render(raw, False) == render(raw, True)
    rejected = '¿Qué ves allí?'
    retry = {**raw, 'question_recovery': {'retry': 'semantic', 'rejected_question': rejected,
                                         'review_issue': 'incomplete_question'}}
    prompt, native = render(retry, True)
    assert rejected in prompt and hint['incomplete_question'] in prompt
    assert 'la puerta roja' in prompt and 'la puerta azul' in prompt
    assert '\n- la fuente' not in prompt
    assert prompt.count('¿') == 1
    assert native['messages'][1]['content'][1] is photo
    assert 'Rasgos posibles' not in render(retry, False)[0]


def test_catalogue_contains_only_admissible_literals_and_reserve_obeys_same_ledger():
    description = "Veo una valla negra de metal. Tiene forma rectangular."
    ledger = ObservationLedger(description)
    request = {"history":{"native_text":"Witness: " + description}, "question_recovery":{"contingency":True}}
    assert native_property_choices(request) == {}
    reserve = ledger.choices(reserve=True)
    assert reserve == {"reja|altura":"¿Qué altura aproximada tiene la reja?"}
    assert ledger.check(next(iter(reserve.values())))[1] is None


def test_presence_plural_in_observations_rules_out_singular_confirmation():
    ledger = ObservationLedger("Hay bancos junto al seto.")
    assert ledger.check("¿Ves algún banco?")[1] == "nonredundant"


def test_locative_qualifier_applies_only_to_entities_in_its_clause():
    ledger = ObservationLedger(
        "En la plaza veo varios bancos y unos bolardos. Al fondo se ve un edificio junto al césped.")
    assert ledger.check("¿Qué color tienen los bancos en la plaza?")[1] is None
    assert ledger.check("¿Qué color tienen los bolardos en la plaza?")[1] is None
    assert ledger.check("¿Cómo están dispuestos los bancos en la zona?")[1] is None
    assert ledger.check("¿Qué color tiene el edificio en la plaza?")[1] == "grounded_options_or_neutral"


def test_reviewer_premise_arbitration_only_certifies_an_unqualified_pending_attribute():
    from src.tfg_phase0.dq_observation_ledger import confirmed_attribute_premise

    request = {"description":"En la plaza hay varios bancos y unos bolardos.",
               "turns": [], "question":"¿De qué color son los bolardos?"}
    assert confirmed_attribute_premise(request)["entity"] == "bolardo:plural"
    assert confirmed_attribute_premise({**request,"description":"No hay bolardos."}) is None
    assert confirmed_attribute_premise({**request,"description":"Hay bolardos grises."}) is None
    assert confirmed_attribute_premise({**request,"question":"¿De qué color son los bolardos junto a la fuente?"}) is None
    assert confirmed_attribute_premise({**request,"turns":[
        {"question":"¿Qué color tienen los bolardos?","answer":"No lo distingo."} ]}) is None


def test_owner_is_supported_only_for_the_component_attached_to_it():
    ledger = ObservationLedger(
        "Veo un edificio con un remate triangular. En el remate veo figuras. Hay un pedestal aparte.")
    assert ledger.check("¿Qué color tiene el remate del edificio?")[1] is None
    assert ledger.check("¿Qué color tienen las figuras del remate?")[1] is None
    assert ledger.check("¿Qué color tienen las figuras del pedestal?")[1] == "grounded_options_or_neutral"


@pytest.mark.parametrize(("description", "question", "relation", "frame", "status", "issue"), [
    ("La farmacia está junto a la iglesia.", "¿Está la iglesia al lado de la farmacia?",
     "adjacent", "object", "observado", "nonredundant"),
    ("La calle cruza el paseo.", "¿Se cruza el paseo con la calle?",
     "intersects", "object", "observado", "nonredundant"),
    ("La fuente está en el centro del estanque.", "¿Está la fuente dentro del estanque?",
     "center_of", "object", "observado", "nonredundant"),
    ("El cartel está en la pared.", "¿Está el cartel dentro de la pared?",
     "at", "object", "observado", None),
    ("El puente está al norte del parque.", "¿Está el parque al sur del puente?",
     "norte", "cardinal", "observado", "nonredundant"),
    ("El portal mira hacia el parque.", "¿Mira el portal hacia el parque?",
     "faces", "object", "observado", "nonredundant"),
    ("El banco no está delante de la farmacia.", "¿Está el banco delante de la farmacia?",
     "in_front_of", "viewpoint", "negado", "nonredundant"),
    ("Quizá el banco está detrás de la farmacia.", "¿Está el banco detrás de la farmacia?",
     "behind", "viewpoint", "incierto", None),
    ("El banco queda lejos de la valla.", "¿Queda la valla lejos del banco?",
     "far", "object", "observado", "nonredundant"),
    ("Las plantas están alrededor de la fuente.", "¿Están las plantas en torno a la fuente?",
     "around", "object", "observado", "nonredundant"),
    ("A mi derecha veo una valla.", "¿Qué material tiene la valla a la izquierda?",
     "right_of", "viewpoint", "observado", "grounded_options_or_neutral"),
    ("La valla no está a la izquierda.", "¿Qué material tiene la valla a la izquierda?",
     "left_of", "viewpoint", "negado", "grounded_options_or_neutral"),
])
def test_spatial_observation_preserves_roles_and_evidence(description, question, relation, frame, status, issue):
    ledger = ObservationLedger(description)
    row, = ledger.relations
    assert row.source != row.target and row.provenance == "description"
    assert row.literal in description
    assert (row.relation, row.frame, row.status) == (relation, frame, status)
    assert ledger.generative_check(question)[1] == issue


def test_qualified_referents_do_not_share_properties_and_gaps_reach_the_reviewer():
    ledger = ObservationLedger("Veo una puerta roja. Veo otra puerta azul.")
    red, blue = ledger.instances["puerta"]
    assert red["id"] != blue["id"]
    assert {(fact["entity"], fact["value"]) for fact in ledger.entities["puerta"].property_observations} == {
        (red["id"], "roja"), (blue["id"], "azul")}
    assert ledger.generative_check("¿Qué color tiene la puerta azul?")[1] == "nonredundant"
    assert ledger.generative_check("¿De qué material es la puerta azul?")[1] is None
    assert ledger.generative_check("¿De qué material es la marquesina?")[1] is None


def test_spatial_qualifier_can_identify_one_of_two_referents_of_the_same_class():
    ledger = ObservationLedger("Veo un banco azul junto a una farola. Veo otro banco junto al seto.")
    assert ledger.generative_check("¿Qué color tiene el banco junto a la farola?")[1] == "nonredundant"
    assert ledger.generative_check("¿Qué color tiene el banco junto al seto?")[1] is None


def test_absence_unknown_and_unobservable_keep_distinct_meanings():
    description = "Veo una puerta. No es roja. No distingo el material de la puerta."
    turns = [{"question": "¿Qué altura tiene la puerta?", "answer": "No lo sé."}]
    ledger = ObservationLedger(description, turns)
    rows = ledger.entities["puerta"].property_observations
    assert {(row["property"], row["status"], row["turn"]) for row in rows} >= {
        ("color", "negado", 0), ("material", "no_observable", 0), ("altura", "desconocido", 1)}
    assert ledger.original == description and ledger.turns == tuple(turns)
    assert ledger.generative_check("¿De qué color es la puerta?")[1] is None
    assert ledger.generative_check("¿De qué material es la puerta?")[1] == "nonredundant"


def test_spatial_epistemic_state_preserves_uncertain_negative_polarity():
    ledger = ObservationLedger("Quizá la farmacia no está junto a la iglesia.")
    relation, = ledger.relations
    assert (relation.polarity, relation.certainty) == ("negative", "incierto")
    assert ledger.generative_check("¿Está la farmacia junto a la iglesia?")[1] is None


def test_generic_ending_does_not_make_an_earlier_question_new():
    ledger = ObservationLedger("Veo una fachada.", rejected=["¿Qué color tiene la fachada?"])
    assert ledger.generative_check("¿Qué color tiene la fachada en la escena principal?")[1] == "nonredundant"
    assert ledger.generative_check("¿Qué color tiene la fachada junto al quiosco?")[1] is None


def test_visible_text_question_names_a_subject_for_semantic_review():
    ledger = ObservationLedger("Veo un panel fijado a la pared.")
    assert ledger.generative_check("¿Qué se ve escrito en el panel?")[1] is None
    assert ledger.generative_check("¿Qué hay alrededor del panel?")[1] == "incomplete_question"


def test_bounded_spatial_question_can_ask_for_a_new_detail():
    ledger = ObservationLedger("La fuente está en el centro de un espacio abierto.")
    assert ledger.generative_check("¿Qué hay en el centro del espacio abierto?")[1] == "nonredundant"
    assert ledger.generative_check("¿Qué hay en el centro de la fuente?")[1] is None


def test_reviewer_category_for_nonphysical_detail_requires_a_proven_property_to_be_corrected():
    from src.tfg_phase0.dq_observation_ledger import literal_review_correction

    request = {"description": "Veo una fuente en el centro de un espacio abierto.", "turns": [],
               "question": "¿De qué color es la fuente?"}
    assert literal_review_correction(request, "F", spatial=True)["property"] == "color"
    assert literal_review_correction(request, "H", spatial=True) is None
    assert literal_review_correction({**request, "question": "¿De qué época es la fuente?"}, "F", spatial=True) is None
    assert literal_review_correction({**request, "description": "Veo una fuente verde."}, "F", spatial=True) is None


def test_previous_question_repeats_when_only_a_known_qualifier_was_added():
    turns = [{"question": "¿Qué ves dibujado en el panel?", "answer": "Veo una figura con abrigo."}]
    lecture = "Veo un panel fijado a la pared."
    repeated = "¿Qué ves dibujado en el panel fijado a la pared?"
    assert ObservationLedger(lecture, turns).generative_check(repeated)[1] == "nonredundant"
    different = "Veo otro panel. Está separado de la pared."
    assert ObservationLedger(lecture + " " + different, turns).generative_check(repeated)[1] is None


def test_open_prompt_keeps_runtime_text_first_and_the_literal_turns():
    from src.tfg_phase0.dq_observation_ledger import open_observer_prompt

    view = {"type": "image", "image_ref": "I1"}
    native = {"messages": [{"role": "system", "content": "anterior"},
                           {"role": "user", "content": [view, {"type": "text", "text": "anterior"}]}]}
    question, answer = "¿Ves una puerta?", "Sí. Está a mi derecha."
    original = "La farmacia está junto a la iglesia."
    prompt = open_observer_prompt(native, {
        "iterative_context": {"original": original, "turns": [{"question": question, "answer": answer}]},
        "question_recovery": {"retry": "semantic", "review_issue": "nonredundant"},
    }, {"nonredundant": "La relación ya está descrita."})
    first, actual_view, last = native["messages"][1]["content"]
    assert first["type"] == "text" and actual_view == view and last["text"] == prompt
    assert all(literal in prompt for literal in (original, question, answer, "La relación ya está descrita."))
    assert "pares comprobados" not in prompt


def test_semantic_prompt_shares_observations_without_a_closed_question_catalogue():
    from src.tfg_phase0.dq_observation_ledger import open_observer_prompt

    original = "Veo una puerta. No es roja. No distingo el material de la puerta. A mi derecha veo un banco."
    question, answer = "¿Qué altura tiene la puerta?", "No lo sé."
    rejected = "¿De qué material es la puerta?"
    hint = "Pregunta por un dato que el testigo pueda distinguir."
    request = {
        "iterative_context": {"original": original, "turns": [{"question": question, "answer": answer}]},
        "question_recovery": {"retry": "semantic", "rejected_question": rejected, "review_issue": "human_answerable"},
    }
    view = {"type": "image", "image_ref": "I1"}
    native = {"messages": [{"role": "system", "content": ""}, {"role": "user", "content": [view]}]}

    prompt = open_observer_prompt(native, request, {"human_answerable": hint}, semantic_context=True)

    first, actual_view, last = native["messages"][1]["content"]
    assert first["type"] == "text" and "Una observación nueva" in first["text"]
    assert actual_view == view and last["text"] == prompt
    for literal in (original, question, answer, rejected, hint, "color negado", "material no distinguible",
                    "altura pendiente según el testigo", "A mi derecha veo un banco"):
        assert literal in prompt
    assert "forma" not in prompt
    assert "pares comprobados" not in prompt


def test_open_questions_about_bounded_spaces_reach_review():
    ledger = ObservationLedger("Veo un portal de madera. Veo una fuente. El seto está detrás de la fuente.")
    question = "¿Qué ves en el interior del portal?"
    assert ledger.generative_check(question)[1] == "incomplete_question"
    assert ledger.generative_check(question, bounded_open=True)[1] is None
    assert ledger.generative_check("¿Qué hay detrás de la fuente?", bounded_open=True)[1] == "nonredundant"
    assert ledger.generative_check("¿Qué hay en la zona?", bounded_open=True)[1] == "incomplete_question"
    assert ledger.generative_check("¿Qué material tiene el portal?", bounded_open=True)[1] == "nonredundant"


@pytest.mark.parametrize(('description', 'question', 'code'), [
    ('Veo una torre de piedra.', '¿Qué forma tiene la segunda torre?', 'P'),
    ('La segunda torre tiene un reloj.', '¿Qué forma tiene la segunda torre?', None),
    ('Veo una torre de piedra.', '¿Puedes ver alguna otra torre?', None),
    ('Veo un banco azul.', '¿Qué tipo de banco ves junto al banco azul?', 'P'),
    ('Veo un banco azul.', '¿Qué clase de banco se aprecia delante del banco azul?', 'P'),
    ('Veo un banco azul junto a un banco verde.', '¿Qué clase de banco se aprecia junto al banco azul?', None),
    ('Veo un edificio de pared clara.', '¿Qué tipo de edificio se observa junto al edificio de pared clara?', 'P'),
    ('Veo un banco azul. Veo un banco verde.', '¿De qué material es el banco?', 'G'),
    ('Veo un banco azul. Veo un banco verde.', '¿De qué material es el banco verde?', None),
    ('Creo que veo una torre.', '¿Puedes ver alguna otra torre?', None),
    ('Veo una iglesia.', '¿De qué color son las paredes interiores?', 'H'),
    ('Veo una iglesia.', '¿Qué ves al entrar al edificio?', 'H'),
    ('Veo una farmacia.', '¿Qué se ve a través del escaparate de la farmacia?', None),
    ('Veo una fuente.', '¿Qué hay en el centro de la fuente?', None),
])
def test_outdoor_premises_distinguish_referent_from_attribute(description, question, code):
    assert ObservationLedger(description).premise_check(question)[0] == code


def test_type_question_keeps_adjacency_on_the_observed_referent():
    description = ("A mano derecha hay un edificio con soportales. "
                   "Junto al primer arco veo un cartel, pero desde aquí no leo lo que pone.")
    turns = [{"question": "¿Cómo describirías la plaza donde estás?", "answer": "No distingo ese detalle."}]
    question = "¿Qué tipo de edificio hay junto al primer arco?"
    ledger = ObservationLedger(description, turns)
    assert ledger.generative_check(question, bounded_open=True, premise_control=True)[1] == "grounded_options_or_neutral"
    assert ledger.premise_check("¿Qué tipo de cartel ves junto al primer arco?")[0] is None
    assert ledger.premise_check("¿Ves algún edificio junto al primer arco?")[0] is None
    confirmed = ObservationLedger(description + " El edificio está junto al primer arco.", turns)
    assert confirmed.premise_check(question)[0] is None
    unrelated = ObservationLedger("Veo un edificio. Veo el primer arco.", turns)
    assert unrelated.premise_check(question)[0] is None


@pytest.mark.parametrize(("question", "expected"), [
    ("¿Qué tipo de edificios puedo ver en la calle estrecha a mi izquierda?", "P"),
    ("¿Cómo está iluminada la calle estrecha de mi izquierda?", "P"),
    ("¿De qué material es la valla de mi derecha?", "P"),
    ("¿De qué material es la valla frente a mí?", "P"),
    ("¿De qué material es la valla frente a ti?", None),
    ("¿Qué tipo de superficie ves en la calle estrecha a tu izquierda?", None),
    ("¿El cartel dice «Desde donde estoy»?", None),
    ("¿El cartel dice «A mi izquierda»?", None),
])
def test_outdoor_questions_address_the_witness(question, expected):
    ledger = ObservationLedger("A mi izquierda veo una calle estrecha. Frente a mí hay una valla y un cartel.")
    assert ledger.premise_check(question)[0] == expected


def test_historical_distal_scope_and_unsupported_parallel():
    desc = 'Veo una fuente en el centro de un espacio abierto. Hay vegetación alrededor y árboles más lejos.'
    turns = [{'question': '¿Qué se ve alrededor de la fuente?', 'answer': 'Alrededor de la pila hay un seto bajo y recortado.'}]
    request = {'description': desc, 'turns': turns, 'question': '¿Qué tipo de árboles hay más allá del seto?'}
    correction = literal_review_correction(request, 'P', spatial=True, premise_control=True)
    assert correction['entity'] != correction['landmark']
    assert [row['provenance'] for row in correction['evidence']] == ['description', 'answer']
    assert literal_review_correction({**request, 'turns': []}, 'P', spatial=True, premise_control=True) is None
    assert literal_review_correction({**request, 'description': desc.replace('árboles más lejos', 'árboles')},
                                     'P', spatial=True, premise_control=True) is None


@pytest.mark.parametrize(('description', 'entity', 'question', 'new_question'), [
    ('Miro hacia arriba junto a un edificio de pared clara con varias filas de ventanas.', 'ventana:plural',
     '¿Cómo están dispuestas las ventanas?', '¿De qué color son las ventanas?'),
    ('Veo una acera con dos hileras de bolardos.', 'bolardo:plural',
     '¿Cómo se distribuyen los bolardos?', '¿De qué material son los bolardos?'),
])
def test_grouping_is_an_attribute_of_the_members(description, entity, question, new_question):
    ledger = ObservationLedger(description)
    grouping, = [row for row in ledger.entities[entity].property_observations if row['property'] == 'disposición']
    assert grouping['status'] == 'observado'
    assert grouping['entity'] == ledger.instances[entity][0]['id']
    assert ledger.generative_check(question, premise_control=True)[1] == 'nonredundant'
    assert ledger.generative_check(new_question, premise_control=True)[1] is None
    assert question not in ledger.choices().values()
@pytest.mark.parametrize(("description", "question", "expected"), [
    ("Al otro lado de la calle veo un quiosco. Más allá se abre un parque.",
     "¿Qué tipo de quiosco se encuentra en el parque más allá de la calle?", "grounded_options_or_neutral"),
    ("En el borde de ese paseo hay una farola, y por encima se ven ramas.",
     "¿Qué tipo de ramas están presentes en el borde del paseo?", "grounded_options_or_neutral"),
    ("En el borde de ese paseo hay una farola, y por encima se ven ramas.",
     "¿Qué tipo de farola está en el borde del paseo?", None),
    ("A la izquierda del banco hay una puerta.", "¿Qué tipo de puerta está a la izquierda del banco?", None),
])
def test_location_used_to_identify_the_subject(description, question, expected):
    ledger = ObservationLedger(description)
    assert ledger.generative_check(question, bounded_open=True, premise_control=True)[1] == expected


def test_material_of_every_branch_is_bound_only_to_its_path():
    turns = [{"question": "¿De qué color es el camino?", "answer": "Los dos ramales son de grava."}]
    ledger = ObservationLedger("Estoy en un camino. Veo una acera.", turns)
    q = "¿De qué material es el camino?"
    assert ledger.generative_check(q)[1] == "nonredundant"
    assert q not in ledger.choices(reserve=True).values()
    assert ledger.generative_check("¿De qué material es la acera?")[1] is None
    turns[0]["answer"] = "El ramal derecho es de grava."
    assert ObservationLedger("Estoy en un camino.", turns).generative_check(q)[1] is None


def test_intent_header_does_not_author_or_certify_a_question():
    from src.tfg_phase0.dq_observation_ledger import check_native_intent, intent_headers
    original = "Veo una puerta. Hay un banco."
    q = "¿De qué material parece hecha la puerta?"
    ledger = ObservationLedger(original)
    labels = intent_headers({"iterative_context": {"original": original, "turns": []}})
    assert "puerta | material" in labels and all("?" not in label for label in labels)
    for focus, issue in (("puerta | material", None), ("banco | material", "grounded_options_or_neutral"),
                         ("puerta | color", "grounded_options_or_neutral"), ("torre | forma", "invalid_output")):
        raw = f"<think>Foco: {focus}</think><question>{q}</question>"
        assert check_native_intent(raw, q, ledger)[1] == issue


@pytest.mark.parametrize(("description", "question", "expected"), [
    ("A la izquierda de la fuente sale un sendero más estrecho.",
     "¿Cómo se describe el sendero que sale de la fuente?", "grounded_options_or_neutral"),
    ("Junto al mercado nace una calle.",
     "¿De qué color es la calle que nace del mercado?", "grounded_options_or_neutral"),
    ("A la izquierda de la plaza sale una calle. La calle sale de la plaza.",
     "¿Cómo se describe la calle que sale de la plaza?", None),
    ("Junto al banco sale un sendero.",
     "¿El sendero sale del banco?", None),
])
def test_origin_and_lateral_position_are_distinct(description, question, expected):
    ledger = ObservationLedger(description)
    assert ledger.generative_check(question, bounded_open=True, premise_control=True)[1] == expected


def test_equivalent_rejected_intents_keep_number():
    from src.tfg_phase0.dq_observation_ledger import _intent_key
    assert _intent_key("¿Qué clase de árboles se distinguen?") == _intent_key("¿Qué tipo de árboles se ven?")
    assert _intent_key("¿Qué se observa?") != _intent_key("¿Qué se observan?")


def test_proximity_phrase_does_not_invent_a_fence():
    q = "¿Qué forma tiene la reja?"
    description = "Cerca de mi esquina hay una hilera de bolardos que separa la acera de la calzada."
    ledger = ObservationLedger(description)
    assert "reja" not in ledger.entities
    assert q not in ledger.choices().values()
    assert ledger.premise_check(q) == ("P", None)
    assert ledger.generative_check(q, premise_control=True)[1] == "grounded_options_or_neutral"
    assert ledger.generative_check("¿Ves alguna reja?", premise_control=True)[1] is None
    assert ledger.generative_check("¿Qué forma tienen los bolardos?", premise_control=True)[1] is None
    explicit = ObservationLedger("Cerca de mi esquina veo una cerca de madera.")
    assert explicit.check(q)[1] is None
    assert explicit.evidence(explicit.check(q)[0])["status"] == ["observado"]


def test_unobservable_surface_color_stays_with_the_identified_street():
    description = "A mi izquierda hay una calle estrecha. Enfrente veo un edificio con balcones."
    turn = {"question": "¿Cómo son los balcones?",
            "answer": "En la calle estrecha de mi izquierda veo adoquines, pero no distingo bien su color."}
    ledger = ObservationLedger(description, [turn])
    assert ledger.generative_check("¿De qué color es la calle?", premise_control=True)[1] == "nonredundant"
    assert ledger.generative_check("¿De qué color es el edificio?", premise_control=True)[1] is None
    [evidence] = ledger.entities["calle"].properties["color"]
    assert evidence == ("no_observable", turn["answer"])
    uncertain = {**turn, "answer": "En la calle estrecha veo un banco junto a los adoquines, pero no distingo bien su color."}
    assert "color" not in ObservationLedger(description, [uncertain]).entities["calle"].properties
