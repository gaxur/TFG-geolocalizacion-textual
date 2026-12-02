"""Contrato Batch para una generación y turnos humanos secuenciales."""
from copy import deepcopy
import re

from research.dq_pilot_zero_shot_v1 import DQPilotHostError

SESSION = re.compile(r'dq-dev-b-(flexible|batch)-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')
BATCH_CLOSE = '</questions>'
BATCH_REASON = 'batch_question_block_closed'
BATCH_BLOCK = re.compile(
    r'\A\s*<think>(?P<think>[^<>]+)</think>\s*<questions>'
    r'(?P<turns>(?:\s*<question>[^<>]*</question>)+)\s*</questions>\s*'
)
BATCH_PROMPT = (
    'Escribe un contraste visual breve entre <think> y </think>. A continuación escribe '
    '<questions> seguido de uno a tres bloques <question>...</question> y cierra con </questions>. '
    'Cada bloque contiene una pregunta principal en español sobre un rasgo visual nuevo y '
    'discriminativo y hasta dos aclaraciones breves relacionadas solo si ayudan a una respuesta conjunta. '
    'Las preguntas principales se responderán en secuencia, con una respuesta humana conjunta por bloque. '
    'Cada bloque debe ser útil con el historial actual, sin suponer respuestas futuras. '
    'Evita repetir información conocida o preguntas entre bloques. Usa referentes observables y '
    'perspectivas espaciales explícitas cuando hagan falta. Omite menciones a fotos, etiquetas o candidatos. '
    'Termina al cerrar </questions>.'
)


def development_arm(session_id):
    match = SESSION.fullmatch(str(session_id))
    return match[1] if match else None


def is_batch(request):
    return development_arm(request.get('session_id')) == 'batch'


def project_batch(raw, *, request, request_sha256):
    from research.dq_pilot_flexible_v1 import _question_key, project_flexible_round

    if request['round_index'] != 0 or request['history']['turn_count'] != 0 or request['history']['prior_questions']:
        raise DQPilotHostError(['batch:requires_E0'])
    block = BATCH_BLOCK.fullmatch(raw)
    if not block:
        raise DQPilotHostError(['batch:format_invalid'])
    parts = re.findall(r'<question>([^<>]*)</question>',block['turns'])
    if not 1 <= len(parts) <= 3:
        raise DQPilotHostError(['batch:round_limit'])

    projected, keys = [], set()
    prior = deepcopy(request)
    for index, part in enumerate(parts):
        prior['round_index'] = index
        prior['history']['turn_count'] = index
        result = project_flexible_round(f"<think>Contraste.</think><question>{part}</question>",
                                        request=prior,request_sha256=request_sha256)
        turn_keys = {_question_key(q) for q in [result['main_question'], *result['clarifications']]}
        if keys.intersection(turn_keys):
            raise DQPilotHostError(['question:redundant'])
        keys.update(turn_keys)
        prior['history']['prior_questions'].append(result['main_question'])
        projected.append(result['public_question'])
    return {'rounds':projected,'public_question':'\n'.join(projected)}


def validate_public_batch(text, request, request_sha256):
    if not isinstance(text,str) or len(text)>1502:
        raise DQPilotHostError(['batch:format_invalid'])
    content = ''.join(f'<question>{question}</question>' for question in text.split('\n'))
    projected = project_batch(f'<think>Contraste.</think><questions>{content}</questions>',
                              request=request, request_sha256=request_sha256)
    if projected['public_question'] != text:
        raise DQPilotHostError(['batch:format_invalid'])
    return projected['rounds']
