"""Proyección de progreso efímero: no altera sesión, ranking ni terminal."""
import json
import re

from backend.atlas_api.dq_supervised_sessions import _read_document
from research.dq_pilot_supervised_visual_v1 import digest

STAGES = {'MODEL_LOADING', 'PROCESSING', 'GENERATING', 'RELEASING'}


def cpu_progress(service, meta):
    supervisor = getattr(service, 'supervisor', None)
    bridge = meta.get('supervised') or {}
    operation = bridge.get('expected') or {}
    operation_id = operation.get('operation_id', '')
    if (supervisor is None or meta.get('status') != 'pending' or operation.get('component') != 'dq_pilot'
            or operation.get('session_id') != meta.get('session_id') or operation.get('mode') != 'real'
            or not re.fullmatch(r'[0-9a-f-]{36}', operation_id)):
        return None
    root = supervisor.inbox.parent/f'dialoguevpr-q1-{operation_id}'/'dq56-control'
    try:
        status = json.loads(_read_document(root, 'progress.json', 1024))
        if (set(status) == {'operation_sha256', 'stage'} and status['operation_sha256'] == digest(operation)
                and status['stage'] in STAGES):
            return {'variant': 'cpu_resident', 'stage':status['stage']}
    except (OSError, ValueError, TypeError):
        pass
    return None
