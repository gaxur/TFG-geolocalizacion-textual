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
