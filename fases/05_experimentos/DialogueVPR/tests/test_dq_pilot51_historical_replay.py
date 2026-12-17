"""Reproduce bytes archivados de H27; las acciones del operador son fixtures CPU."""
from importlib import import_module
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from backend.atlas_api.dq_historical_replay import CASE, SOURCES, HistoricalReplay, validate_media, verified_bytes
from backend.atlas_api.dq_iterative_sessions import DQIterativeConflict, IterativeDialogueSessionService
_fixture_dq_pilot45_session_flow = import_module("fases.05_experimentos.DialogueVPR.tests.test_dq_pilot45_session_flow")
build_app = _fixture_dq_pilot45_session_flow.build_app
_fixture_dq_pilot46_supervised_sessions = import_module("fases.04_integracion_ia.Backend.tests.test_dq_pilot46_supervised_sessions")
PRIVATE = _fixture_dq_pilot46_supervised_sessions.PRIVATE
PUBLIC = _fixture_dq_pilot46_supervised_sessions.PUBLIC
client_for = _fixture_dq_pilot46_supervised_sessions.client_for
prepare = _fixture_dq_pilot46_supervised_sessions.prepare


EN = 'What specific feature can be seen on the building to the left of the witness?'
ES = '¿Qué rasgo específico se ve en el edificio situado a la izquierda del testigo?'
REPLY = 'Respuesta de prueba: veo un reloj.'


def replay_app(tmp, root):
    service = IterativeDialogueSessionService(session_root=tmp / 'sessions', enabled=True,
        fixture_mode=True, supervised_inbox=tmp / 'inbox', historical_root=root)
    return build_app(service), service


@pytest.fixture(scope='module')
def root():
    if 'ATLAS_DQ_HISTORICAL_TEST_ROOT' not in os.environ:
        pytest.skip('Caso H27 local no configurado')
    return Path(os.environ['ATLAS_DQ_HISTORICAL_TEST_ROOT'])


def start(client, op=None, **extra):
    op = op or f'dq-replay-{uuid4()}'
    return client.post(f'{PUBLIC}/iterative/historical-replays', json={'client_operation_id': op, **extra},
        headers={'Idempotency-Key': op})


def post(client, path, **body):
    response = client.post(path, json=body)
    assert response.status_code == 200, response.text
    return response.json()


def path_for(session):
    return f"{PUBLIC}/sessions/{session['session_id']}"


def test_integrity_is_fail_closed(tmp_path):
    (tmp_path / 'source').write_bytes(b'altered')
    with pytest.raises(DQIterativeConflict, match='hash'):
        verified_bytes(tmp_path, 'source', sha256(b'original').hexdigest())
    outside = tmp_path.parent / f'{uuid4()}.not-there'
    with pytest.raises(FileNotFoundError):
        HistoricalReplay(outside)
    app, _ = replay_app(tmp_path, None)
    assert start(client_for(app)).status_code == 404


def test_real_source_chain_and_bad_associations(root):
    replay = HistoricalReplay(root)
    assert replay.original == EN
    assert replay.provenance['top20_sha256'] == '0b0fecb837997db556df21b1b1f37fcf292dad8bb25fa75ed707e72d4fa579d0'
    assert len({row['candidate_id'] for row in replay.rows}) == 253
    assert [row['rank'] for row in replay.images] == [1, 2, 3, 12]
    for image in replay.images:
        assert sha256(replay.media[image['ref']]).hexdigest() == image['sha256']
        assert image['candidate_id'] == replay.rows[image['rank']-1]['candidate_id']
    docs = {k: json.loads(verified_bytes(root.resolve(), *SOURCES[k])) for k in ['panel', 'lineage', 'request', 'package']}
    lineage = deepcopy(docs['lineage']['records'])
    lineage[-1]['ct2l_rank'] = 11
    with pytest.raises(DQIterativeConflict, match='otra celda'):
        validate_media(docs['panel']['images'], lineage, docs['request']['images'], docs['package']['images'], replay.rows)


def test_replay_never_enters_supervised_inbox_and_media_are_scoped(tmp_path, root):
    app, service = replay_app(tmp_path, root)
    client = client_for(app)
    assert start(TestClient(app, client=('192.0.2.1', 5000))).status_code == 403
    assert start(client, execution_mode='real').status_code == 422
    op = f'dq-replay-{uuid4()}'
    first = start(client, op)
    assert first.status_code == 200, first.text
    snapshot = first.json()
    assert start(client, op).json() == client.get(f'{PUBLIC}/iterative/operations/{op}').json() == snapshot
    assert snapshot['historical_replay']['provenance']['case_id'] == CASE
    assert snapshot['execution_mode'] == 'historical_replay' and not any(snapshot[k] for k in ['gpu_used', 'search_executed', 'supervised'])
    assert snapshot['current_question'] is snapshot['pending_translation_review'] is None
    sid = snapshot['session_id']
    history = service.load(sid)['historical']
    assert len(history['ranking']) == 253 and history['reserve'] == history['ranking'][:20]
    assert snapshot['stage_snapshots'][0]['results'] == history['ranking'][:10]
    for image in snapshot['visual_evidence']:
        response = client.get('/api/v1'+image['media_path'])
        assert response.status_code == 200 and response.headers['content-type'] == 'image/jpeg'
        assert response.headers['cache-control'] == 'private, no-store'
        assert sha256(response.content).hexdigest() == image['sha256']
    assert client.get(f'{path_for(snapshot)}/historical-media/I5').status_code == 404
    assert client.post(f'{PRIVATE}/{sid}/register-e0').status_code == 409
    assert client.post(f'{PRIVATE}/{sid}/terminals/{uuid4()}').status_code == 409
    assert client.get(f'{PRIVATE}/{sid}/expected').status_code == 409
    assert not list((tmp_path / 'inbox').glob('**/*.json'))
    ordinary, _ = prepare(client, tmp_path, f'dq-iterative-{uuid4()}')
    assert client.get(f'{PUBLIC}/sessions/{ordinary}/historical-media/I1').status_code == 404


def test_reviewer_fixture_answer_idempotence_restart_and_sse(tmp_path, root, monkeypatch):
    app, service = replay_app(tmp_path, root)
    client = client_for(app)
    one, two = start(client).json(), start(client).json()
    review_path, draft_path = '/pilot-translation-decisions', '/historical-translation'
    draft = dict(translated_question_es=ES, source_question_sha256=one['historical_replay']['source_question_sha256'],
                 client_operation_id=f'dq-replay-translation-{uuid4()}')
    first = post(client, path_for(one)+draft_path, **draft)
    assert post(client, path_for(one)+draft_path, **draft)['session_sha256'] == first['session_sha256']
    assert client.post(path_for(one)+draft_path, json={**draft, 'translated_question_es':'¿Otra pregunta?'}).status_code == 409
    assert first['current_question'] is None and first['status'] == 'waiting_review'
    second = post(client, path_for(two)+draft_path, **draft)
    pending = first['pending_translation_review']
    assert pending['source_question_en'] == EN and pending['translated_question_es'] == ES
    assert 'no Qwen' in pending['translator']['translator_id'] and not pending['formal_translation_validated']
    body = dict(decision='accept_for_this_technical_pilot', client_operation_id=f'pilot-translation-{uuid4()}',
        review={**{k: pending[k] for k in ('translation_sha256', 'source_question_sha256', 'translated_question_sha256')},
                'ground_truth_used':False, 'reviewer_declaration':'Declaración de prueba CPU; no es aprobación del operador.'})
    assert client.post(path_for(two)+review_path, json=body).status_code == 409
    assert client.post(path_for(one)+review_path, json={**body,'review':{**body['review'],'reviewer_declaration':''}}).status_code == 409
    answered_one = post(client, path_for(one)+review_path, **body)
    post(client, path_for(two)+review_path, **{**body, 'review':{**body['review'],
        'translation_sha256':second['pending_translation_review']['translation_sha256']}})
    q = answered_one['current_question']
    assert q['question_sha256'] == sha256(ES.encode()).hexdigest()
    op = f'dq-iterative-answer-{uuid4()}'
    answer = {**{k: q[k] for k in ('turn_index', 'question_id', 'question_sha256')},
        'schema_version':'1.0', 'contract_version':'atlas-dialogue-freetext-answer-request-v2',
        'human_attested':True, 'external_context_used':False,
        'answer_literal':REPLY, 'client_operation_id':op, 'user_requests_stop':False}
    headers = {'Idempotency-Key':op}
    assert client.post(path_for(two)+'/answers', json=answer, headers=headers).status_code == 409
    # El SSE no publica un evento cuyo snapshot no se pudo guardar.
    with monkeypatch.context() as patch:
        def fail_write(*args, **kwargs):
            raise OSError('fixture: disco no disponible')
        patch.setattr(service, '_persist_meta', fail_write)
        bad = client_for(app, raise_server_exceptions=False)
        assert bad.post(path_for(one)+'/answers', json=answer, headers=headers).status_code == 500
        assert [e['event_id'] for e in service.events(one['session_id'])] == ['1', '2', '3', '4']
    completed = client.post(path_for(one)+'/answers', json=answer, headers=headers)
    assert completed.status_code == 200, completed.text
    assert completed.json()['stop_reason'] == 'historical_replay_answer_saved_no_new_inference'
    assert completed.json()['stage_snapshots'] == one['stage_snapshots']
    restarted = client_for(replay_app(tmp_path, root)[0])
    assert restarted.get(path_for(one)).json() == completed.json()
    assert restarted.post(path_for(one)+'/answers', json=answer, headers=headers).json() == completed.json()
    assert restarted.post(path_for(one)+'/answers', json={**answer, 'answer_literal':'Cambiada'}, headers=headers).status_code == 409
    stream = restarted.get(path_for(one)+'/events/stream', headers={'Last-Event-ID':'3'})
    assert [row for row in stream.text.splitlines() if row.startswith('id:')] == ['id: 4', 'id: 5']
    assert 'replay_answer' in stream.text and 'qwen' not in stream.text.lower()
