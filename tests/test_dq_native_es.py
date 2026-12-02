"""Prueba de transiciones de identidad ES en memoria; no ejecuta modelos ni respuestas."""
from copy import deepcopy

import pytest

from backend.atlas_api.dq_supervised_visual import SupervisedVisual
from research.dq_pilot_supervised_visual_v1 import ContractError, digest, digest_text


class Snapshot(SupervisedVisual):
    mode = 'real'

    def __init__(self):
        visual = {'generation': {'question': '¿Qué se ve frente a la plaza?'},
                  'approved_panel': {}, 'rows': [{'sha256': str(i) * 64} for i in range(4)]}
        self.bridge = {'state': {'controller_state': 'AWAITING_QUESTION_REVIEW', 'round_index': 0,
                                 'rounds': [{}], 'turns': []},
                       'visual': {'E0': visual}, 'artifacts': {}, 'expected': None, 'events': []}

    def _change(self, session_id, apply, **kwargs):
        meta = {'session_id': session_id, 'supervised': deepcopy(self.bridge)}
        applied = apply(meta, meta['supervised'])
        self.bridge = meta['supervised']
        return meta, applied

    def _event(self, bridge, *row):
        bridge['events'].append(row)


def test_native_identity_requires_explicit_human_language_confirmation():
    snap = Snapshot()
    visual = snap.bridge['visual']['E0']
    text = visual['generation']['question']
    gen, source = digest(visual['generation']), digest_text(text)
    declaration = dict(ground_truth_used=False, reviewer_declaration='Declaración de fixture, no de la sesión real.')
    owner = dict(**declaration, generation_sha256=gen, source_question_sha256=source,
                 panel_sha256=digest(visual['approved_panel']), image_sha256s=[r['sha256'] for r in visual['rows']])
    with pytest.raises(ContractError):
        snap.question_review('session', approved=True, review=owner, operation_id='normal')
    snap.question_review('session', approved=True, review=owner, operation_id='owner', functional_owner=True)
    assert snap.bridge['visual']['E0']['question_review']['scope'] == 'functional_owner_only'
    assert 'checks' not in snap.bridge['visual']['E0']['question_review']
    for stage, generation in [('E1', gen), ('E0', '0' * 64)]:
        with pytest.raises(ContractError):
            snap.prepare_native_es('session', stage=stage, source_hash=source, generation_sha=generation, operation_id='wrong')
    snap.prepare_native_es('session', stage='E0', source_hash=source, generation_sha=gen, operation_id='identity')
    identity = snap.bridge['artifacts']['rounds/round-0/spanish-translation.json']
    assert identity['source_question'] == identity['translated_question'] == text
    assert snap.bridge['expected'] is None and 'pending_question' not in snap.bridge['state']
    review = dict(**declaration, translation_sha256=digest(identity),
                  source_question_sha256=source, translated_question_sha256=source)
    for confirmation in ({}, {'native_language_confirmed': False},
                         {'native_language_confirmed': True, 'translated_question_sha256': '0' * 64}):
        with pytest.raises(ContractError):
            snap.translation_decision('session', decision='accept_for_this_technical_pilot',
                                      review={**review, **confirmation}, operation_id='bad')
    snap.translation_decision('session', decision='accept_for_this_technical_pilot',
                              review={**review, 'native_language_confirmed': True}, operation_id='confirm')
    state = snap.bridge['state']
    assert state['controller_state'] == 'AWAITING_USER' and state['pending_question']['question_es'] == text
    assert state['turns'][0]['answer'] is None and snap.bridge['expected'] is None
    assert snap.bridge['visual']['E0']['translation_review']['native_language_confirmed'] is True
