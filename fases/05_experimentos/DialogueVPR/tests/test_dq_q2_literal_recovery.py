from copy import deepcopy

import pytest

from research.dq_pilot_supervised_visual_v1 import QUESTION_CHECKS, ContractError, digest, digest_text
from importlib import import_module

recovery = import_module("fases.05_experimentos.DialogueVPR.scripts.recover_dq_q2_literal")
Snapshot = import_module("fases.04_integracion_ia.DialogueVPR.tests.test_dq_native_es").Snapshot


def test_literal_requires_matching_bytes_and_offsets(monkeypatch):
    prefix = '<think>á</think>\n<question>\n'
    raw = f'{prefix}{recovery.QUESTION} ¿Aclaración?\n</question>'
    offset = len(prefix.encode('utf-8'))
    monkeypatch.setattr(recovery, 'RAW_SHA', digest_text(raw))
    monkeypatch.setattr(recovery, 'SPAN', (offset, offset + len(recovery.QUESTION.encode('utf-8'))))
    assert recovery.literal(raw) == recovery.QUESTION
    with pytest.raises(ContractError, match='salida original'):
        recovery.literal(raw.replace('á', 'a'))
    monkeypatch.setattr(recovery, 'SPAN', (offset - 1, recovery.SPAN[1]))
    with pytest.raises(ContractError, match='offsets'):
        recovery.literal(raw)


def test_recovered_question_needs_perceptual_review_but_no_translation_or_model():
    snap = Snapshot()
    snap.bridge['visual']['E1'] = visual = snap.bridge['visual'].pop('E0')
    snap.bridge['state'].update(round_index=1, rounds=[{}, {}], turns=[{'answer': {'literal': 'fixture'}}])
    visual['generation'] = generation = dict(contract_version=recovery.LITERAL_RECOVERY_CONTRACT,
        session_id=recovery.SESSION_ID, stage='E1', question=recovery.QUESTION,
        question_sha256=recovery.QUESTION_SHA, administrative_id=recovery.REQUEST_ID,
        approval=dict(textual_selection_approved=True, native_es_confirmed=True, source='owner_conversation'))
    received = {'terminal': {'status': 'FAILED', 'result': None}}
    snap.bridge['receipts'] = {recovery.OPERATION_ID: deepcopy(received)}
    review = dict(ground_truth_used=False, reviewer_declaration='Solo fixture.',
        generation_sha256=digest(generation), panel_sha256=digest(visual['approved_panel']),
        image_sha256s=[r['sha256'] for r in visual['rows']])
    with pytest.raises(ContractError):
        snap.question_review(recovery.SESSION_ID, approved=True, operation_id='owner', functional_owner=True,
                             review=dict(review, source_question_sha256=recovery.QUESTION_SHA))
    with pytest.raises(KeyError):  # El servicio real lo traduce a conflicto, sin modificar el snapshot.
        snap.answer(recovery.SESSION_ID, answer='fixture', turn_index=2, question_id='wrong',
                    question_sha256=recovery.QUESTION_SHA, operation_id='early', user_requests_stop=False)
    checks = dict.fromkeys(QUESTION_CHECKS, True)
    with pytest.raises(ContractError, match='otra pregunta'):
        snap.question_review(recovery.SESSION_ID, approved=True, operation_id='wrong',
                             review=dict(review, checks=checks, generation_sha256='0' * 64))
    snap.question_review(recovery.SESSION_ID, approved=True, operation_id='review', review=dict(review, checks=checks))
    assert snap.bridge['state']['controller_state'] == 'AWAITING_USER'
    assert snap.bridge['state']['pending_question']['question_es'] == recovery.QUESTION
    assert snap.bridge['state']['turns'][1]['answer'] is None and snap.bridge['expected'] is None
    assert snap.bridge['receipts'][recovery.OPERATION_ID] == received
    assert snap.bridge['visual']['E1']['translation_review']['confirmation_source'] == 'owner_conversation'
