"""Contraste de referentes ya diferenciados en E0, para el perfil de desarrollo.

El nombre traducido se aprende del propio E0. Un sinónimo nuevo o un par
ambiguo no prueban una colisión. Este control nunca aprueba una traducción.
"""
import re

from . import qwen_grounded_clauses as clauses


def reference_conflicts(prior, active, source, units):
    """Detecta si el sujeto de una respuesta adopta el nombre de otro referente."""
    if not prior or not active or len(units) != 1 or not hasattr(active, "values"):
        return []
    # Exigir todas las unidades originales, en orden y sin rectificaciones.
    fragments = [part for _, _, part in clauses.fragments(prior[0])]
    keys = [f"0.{i+1}" for i in range(len(fragments))]
    if len(keys) < 2 or [k for k in active if k.startswith("0.")] != keys:
        return []
    # Nombres comunes de vías en singular. No inferir identidad de topónimos,
    # plurales, coordinaciones, comparativos o grupos de la misma clase.
    es = r"paseo|sendero|camino|calle|avenida|acera|calzada|carretera|senda|carril"
    en = r"walkway|promenade|path|pathway|trail|footpath|street|avenue|sidewalk|road|roadway|lane"
    subject = re.fullmatch(rf"(?:el|la) ({es}) es [a-záéíóúüñ]+[.]?", source.strip().casefold())
    translated = re.fullmatch(rf"the ({en}) is [a-z]+[.]?", units[0].strip().casefold())
    if not subject or not translated:
        return []

    matched = {}
    for key, fragment in zip(keys, fragments, strict=True):
        target = active[key]
        if (len(tuple(clauses.fragments(target))) != 1
                or any(symbol in fragment or symbol in target for symbol in ('"', "“", "”", "«", "»"))):
            return []
        left = re.findall(rf"\b(?:{es})\b", fragment.casefold())
        right = re.findall(rf"\b(?:{en})\b", target.casefold())
        if not (left or right):
            continue
        if (len(left) != 1 or len(right) != 1 or left[0] in matched
                or any(noun == right[0] for noun, _ in matched.values())
                or not re.search(rf"\b(?:un|una) {left[0]}\b", fragment.casefold())
                or not re.search(rf"\b(?:a|an) (?:[a-z]+ )?{right[0]}\b", target.casefold())
                or re.search(r"\b(?:no|sin|quizá|quizás|posible|parece)\b", fragment, re.I)
                or re.search(r"\b(?:no|not|without|possibly|perhaps|seems)\b", target, re.I)):
            return []
        matched[left[0]] = (right[0], key)
    if subject[1] not in matched:
        return []
    for other, (noun, key) in matched.items():
        if other != subject[1] and noun == translated[1]:
            return [dict(kind="reference_collision", source=source, target=units[0],
                         original_unit=matched[subject[1]][1], expected_noun=matched[subject[1]][0],
                         other_unit=key, other_source=other, observed_noun=noun)]
    return []
