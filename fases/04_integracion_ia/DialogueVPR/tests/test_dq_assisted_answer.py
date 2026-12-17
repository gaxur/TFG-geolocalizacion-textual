from importlib import import_module
from copy import deepcopy
import pytest
from pydantic import ValidationError
from backend.atlas_api.models import DQIterativeAnswerRequest
from scripts.run_dq_cpu_resident import valid_answer_source
Snapshot = import_module("fases.04_integracion_ia.DialogueVPR.tests.test_dq_native_es").Snapshot
from research.dq_pilot_supervised_visual_v1 import digest, digest_text

PROVENANCE = dict(kind="ai_assisted", author="Codex", source="original_query_image_unavailable",
    functional_validation_only=True, owner_authorized=True, ground_truth_used=False, candidate_images_used=False)

def test_assisted_contract_cannot_attest_human_or_use_candidates():
    request=dict(schema_version="1.0", contract_version="atlas-dialogue-freetext-answer-request-v2",turn_index=2,
        question_id="question", answer_literal="No puedo identificarlo.", human_attested=False,
        external_context_used=False, client_operation_id="test", answer_provenance=PROVENANCE)
    # El contrato HTTP solo admite respuestas humanas. El registro del piloto es independiente.
    for change in ({}, dict(human_attested=True), dict(answer_provenance=None)):
        with pytest.raises(ValidationError):
            DQIterativeAnswerRequest.model_validate({**request, **change})
    human = {k: v for k, v in request.items() if k != "answer_provenance"}
    assert DQIterativeAnswerRequest.model_validate({**human, "human_attested": True}).human_attested
    for change in (dict(candidate_images_used=True), dict(ground_truth_used=True), dict(owner_authorized=False),
                   dict(functional_validation_only=False), dict(source="original_query_image"), dict(image_sha256="b"*64)):
        assert not valid_answer_source(dict(human_attested=False, provenance={**PROVENANCE, **change}))
    assert valid_answer_source(dict(human_attested=False,provenance=PROVENANCE))
    assert not valid_answer_source(dict(human_attested=False))
    assert not valid_answer_source(dict(human_attested=True,provenance=PROVENANCE))

def test_owner_confirmation_preserves_previous_review_and_question():
    snap=Snapshot(); visual=snap.bridge['visual']['E0']; text=visual['generation']['question']
    visual['question_review']={"reviewer_declaration":"prior diagnostic"}
    snap.bridge['state'].update(controller_state="AWAITING_USER",pending_question={"question_es":text},turns=[{"answer":None}])
    prior=deepcopy(snap.bridge['state'])
    review=dict(ground_truth_used=False, reviewer_declaration="Owner expressly approves for functional validation",
        source_question_sha256=digest_text(text), generation_sha256=digest(visual['generation']),
        panel_sha256=digest(visual['approved_panel']),image_sha256s=[r['sha256'] for r in visual['rows']])
    snap.question_review("session",approved=True,review=review,operation_id="confirmation",functional_owner=True)
    assert snap.bridge['state']==prior
    assert snap.bridge['visual']['E0']['question_review']==visual['question_review']
    assert snap.bridge['visual']['E0']['owner_confirmation']['approved']


def test_assisted_answer_is_persisted_without_human_attestation(monkeypatch):
    import backend.atlas_api.dq_supervised_visual as visual_module
    monkeypatch.setattr(visual_module, "operation", lambda *args: {"component":"qwen","stage":"E2"})
    snap=Snapshot(); text="¿Qué pavimento?"; answer="No puedo identificarlo."
    snap.bridge["registration"]={}
    snap.bridge["state"].update(controller_state="AWAITING_USER",round_index=1,original_description="Veo una plaza.",
        pending_question={"turn_index":2,"question_id":"q2","question_es":text},
        turns=[{"index":1,"answer":{"literal":"Respuesta previa."}}, {"index":2,"answer":None}])
    snap.answer("session",answer=answer,turn_index=2,question_id="q2",question_sha256=digest_text(text),
        operation_id="answer",user_requests_stop=False,answer_provenance=PROVENANCE)
    result=snap.bridge["state"]["turns"][1]["answer"]
    assert result["literal"]==answer and result["human_attested"] is False
    assert result["provenance"]["kind"]=="ai_assisted"
    assert snap.bridge["state"]["accumulated_description"]=="Veo una plaza.\nRespuesta 1: Respuesta previa.\nRespuesta 2: No puedo identificarlo."
    assert snap.bridge["expected"]=={"component":"qwen","stage":"E2"}


def test_owner_panel_authorization_is_not_perceptual_review(monkeypatch):
    from research.dq_pilot_supervised_visual_v1 import ContractError
    import backend.atlas_api.dq_supervised_visual as visual_module

    snap = Snapshot()
    panel = {'status': 'prepared_pending_review', 'review_required': True}
    envelope = dict(panel=panel, panel_sha256=digest(panel))
    visual = dict(envelope=envelope, rows=[{'sha256': str(i)*64} for i in range(4)])
    snap.bridge['visual']['E2'] = visual
    snap.bridge['state']['controller_state'] = 'AWAITING_PANEL_REVIEW'
    snap.bridge['registration'] = {}
    monkeypatch.setattr(snap, '_visual_context', lambda _: dict(stage='E2', ranking_sha256='a'*64))
    checked = []
    monkeypatch.setattr(snap, '_read_visual_blob', checked.append, raising=False)
    monkeypatch.setattr(visual_module, 'visual_operation', lambda *args, **kw: dict(component='dq_pilot', stage=args[1]['round_index']))
    review = dict(panel_sha256=digest(panel), source_ranking_sha256='a'*64, ground_truth_used=False,
                  reviewer_declaration='Autorización administrativa para fixture.')
    with pytest.raises(ContractError):
        snap.panel_review('session', approved=True, review=dict(review, panel_sha256='0'*64),
                          operation_id='crossed-panel', administrative=True)
    result = snap.panel_review('session', approved=True, review=review, operation_id='fixture', administrative=True)
    updated = result['supervised']['visual']['E2']
    assert 'panel_review' not in updated
    assert updated['panel_administrative_authorization']['perceptual_human_review'] is False
    assert updated['approved_panel']['panel_review_sha256'] == digest(updated['panel_administrative_authorization'])
    assert checked == visual['rows'] and result['current_stage'] == 'DQ_E2'
