"""Contratos de entrada CPU E1 para B y C. Identidades ajenas conservan 4/4."""
import re

from research.dq_pilot_development_batch import development_arm

PROFILES = {
    'DEV': {'edge':560, 'views':(1,)*10, 'visual_tokens':None},
    'B': {'edge': 560, 'views': (1,)*10, 'visual_tokens': 2720},
    'C': {'edge': 448, 'views': (4,)*9+(3,), 'visual_tokens': 6928},
}
SESSION = re.compile(r'dq-flex-es-stop-([bc])-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}')


def multi_profile(session_id):
    match = SESSION.fullmatch(str(session_id))
    return match[1].upper() if match else "DEV" if development_arm(session_id) else None


def image_layout(profile):
    views = PROFILES[profile]['views'] if profile else (1,)*4
    candidates = [f'C{index}' for index, count in enumerate(views, 1) for _ in range(count)]
    return list(zip((f'I{i}' for i in range(1,len(candidates)+1)), candidates, strict=True))


ADAPTIVE = 'B_adaptive'
ADAPTIVE_PROCESSOR = 'dq-development-profile-b-adaptive'


def request_image_layout(request):
    profile = multi_profile(request.get('session_id'))
    layout = image_layout(profile)
    if 'visual_profile' not in request and 'missing_candidate_refs' not in request:
        return layout
    missing = request.get('missing_candidate_refs')
    policy = request.get("question_recovery", {}).get("version")
    maximum_missing = len(layout) if policy == "dq-flexible-admission-v11-variable-panel" else 1
    if (request.get('visual_profile') != ADAPTIVE or development_arm(request.get('session_id')) != 'flexible'
            or not isinstance(missing, list) or len(missing) > maximum_missing
            or any(type(ref) is not str for ref in missing) or len(set(missing)) != len(missing)
            or any(ref not in [candidate for _, candidate in layout] for ref in missing)):
        raise ValueError('cobertura adaptativa fuera de contrato')
    return [(image, candidate) for image, candidate in layout if candidate not in missing]


def adaptive_messages(native, request):
    layout = dict((candidate, image) for image, candidate in request_image_layout(request))
    user = native['messages'][1]
    instruction, history = user['content'][0], user['content'][-1]
    content = [instruction]
    variable = request.get("question_recovery", {}).get("version") == "dq-flexible-admission-v11-variable-panel"
    for _, candidate in image_layout('DEV'):
        if variable and candidate not in layout:
            continue
        content.append({'type':'text','text':f'Candidate Place {candidate.removeprefix("C")}:\n'})
        if candidate in layout:
            content.append({'type':'image','image_ref':layout[candidate]})
        else:
            content.append({'type':'text','text':'Sin evidencia visual disponible.'})
    user['content'] = content + [history]
    return native


def grouped_messages(native, images):
    """Añade una sola cabecera por celda. Las vistas quedan contiguas tras ella."""
    user = native['messages'][1]
    instruction, history = user['content'][0], user['content'][-1]
    content = [instruction]
    previous = None
    for image in images:
        candidate = image['candidate_ref']
        if previous != candidate:
            content.append({'type':'text','text':f'Candidate Place {candidate.removeprefix("C")}:\n'})
            previous = candidate
        content.append({'type':'image','image_ref':image['image_ref']})
    user['content'] = content + [history]
    return native
