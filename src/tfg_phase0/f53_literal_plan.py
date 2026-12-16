"""Reconocedor literal F5.3 y catálogo de participantes sustentados."""

from dataclasses import dataclass, replace
import re

from .f53_budgeted_contract import FIELDS, codebooks, lexemes
from .f53_closure_evidence import (
    CLAUSE_BOUNDARY, NEGATION, UNCERTAINTY, UNRESOLVED_CONFIRMATION_DETAIL, polarity_scopes,
)


HEADS = {
    "park": r"parques?|jard[ií]n(?:es)?",
    "square": r"plazas?",
    "street": r"calles?|avenidas?",
    "road": r"carreteras?",
    "building": r"edificios?",
    "bridge": r"puentes?",
    "church": r"iglesias?",
    "station": r"estaci[oó]n(?:es)?",
    "river": r"r[ií]os?",
    "intersection": r"(?:cruces?|intersecci[oó]n(?:es)?)(?:\s+convencional(?:es)?)?(?:\s+de\s+(?:cuatro|tres|dos)\s+calles)?",
    "other": r"(?:zonas?|espacios?)\s+peatonal(?:es)?(?:\s+(?:ampli[ao]s?|estrech[ao]s?))?|senderos?|caminos?|estanques?|fuentes?|fachadas?",
}
ARTICLE = r"el|la|los|las|un|una|unos|unas|varios|varias"
MENTION_RULES = {kind: re.compile(
    rf"\b(?i:(?:(?:{ARTICLE})\s+)?(?P<head>{head}))\b(?: (?P<name>[A-ZÁÉÍÓÚÑ][a-záéíóúñ]+))?"
) for kind, head in HEADS.items()}
POSITION = r"(?:yo\s+)?(?:estoy|me encuentro|me sitúo) "
ATTRIBUTE = re.compile(r"(?: (?:no )?tiene |, con )(?P<key>altura|entrada) (?P<value>\w+)", re.I)
CORRECTION = re.compile(r"(?:me corrijo|rectifico),\s*", re.I)
ORIENTATION = re.compile(r"miro al (?P<name>norte|este|sur|oeste), rumbo (?P<bearing>\d+(?:[,.]\d+)?) grados", re.I)
CARDINAL = {"norte": "a", "este": "c", "sur": "e", "oeste": "g"}
OBSERVATION = r"(?:veo|observo|hay|se ve[n]?|queda[n]?) "
EMPHASIS = r"(?:destaca[n]?|sobresale[n]?) "
LINKS = (
    (r" cruza[n]? ", "intersects"),
    (r" est[áa]n? cerca de(?:l)? ", "near"),
    (r" est[áa]n? junto (?:a|al) ", "next_to"),
    (r" est[áa]n? dentro de(?:l)? ", "inside"),
)
ARCHITECTURAL_DETAIL = (
    r" (?:de|con) fachadas?(?: de (?:ladrillo|piedra|madera|hormigón))?"
    r"(?: (?:rojiz|clar|blanc|gris|oscur)[ao]s?)?"
    r"(?: y balcones(?: de (?:hierro|madera))?"
    r"| con elementos decorativos de (?:ladrillo|piedra|madera)(?: (?:clara|oscura))?"
    r" alrededor de las ventanas(?: y los balcones)?)?"
)
STOREYS = r"(?: de (?:una|dos|tres|cuatro|varias|\d+) plantas?)?"
NON_SCORABLE = (
    r"(?:el suelo|la superficie) est[áa] pavimentad[oa] con (?:piedra|ladrillo|adoquines|asfalto)"
    r"(?: y apenas hay vegetaci[oó]n)?|"
    r"(?:veo|observo|hay) (?:muy )?poca vegetaci[oó]n"
)
VISUAL_DESCRIPTION = (
    rf"(?:{POSITION}en (?:una |la )?(?:calle|avenida) "
    r"(?:estrecha|ancha)(?: y (?:asfaltada|adoquinada|pavimentada))?"
    rf"|{OBSERVATION}(?:el |un )?arco de (?:piedra|ladrillo|madera|metal)"
    rf"|{OBSERVATION}(?:la |una )?torre con (?:un |el )?reloj"
    rf"|{OBSERVATION}(?:(?:{ARTICLE}) )?(?:farmacias?|fuentes? ornamental(?:es)?|"
    r"surtidor(?:es)? de agua potable|bancos? para sentarse|cenador(?:es)?|setos?|monumentos?)"
    r"|(?:la|una) (?:calle|avenida) (?:es|está) (?:asfaltada|adoquinada|pavimentada)"
    r"|es una torre (?:alta|baja) de ladrillo (?:rojizo|claro|oscuro)"
    rf"|{OBSERVATION}(?:los |unos )?balcones con barandillas? "
    r"(?:metálicas?|de (?:hierro|metal|madera))"
    rf"|{OBSERVATION}(?:los |unos )?edificios{STOREYS}{ARCHITECTURAL_DETAIL}"
    rf"|{OBSERVATION}(?:(?:el|un|los|unos) )?(?:gran )?edificios?"
    rf"(?: hist[oó]ric[oa]s?)?{STOREYS}"
    r"(?: de (?:ladrillo|piedra|madera|hormigón)(?: (?:rojiz|clar|blanc|gris|oscur)[ao]s?)?)?"
    r"|(?:suelo de |pavimento de )?(?:losas|adoquines) de (?:piedra|ladrillo)(?: clar[ao]| oscur[ao])?)"
)
IRRELEVANT = r"(?:hola|muchas gracias|gracias|buenos d[ií]as|buenas tardes|buenas noches)"
COORDINATOR = r"(?:,\s*|\s+y\s+)"
TERMINAL_POLARITY = re.compile(rf"(?:{NEGATION.pattern}|{UNCERTAINTY.pattern})$", re.I)
FLOOR_USE = r" hay (?:soportales?(?: con arcos)?|(?:un|varios) locales?|(?:un|varios) establecimientos?)(?: y (?:varios )?(?:locales|establecimientos))?"
ACCESS_ORIGIN = r"desde (?:este (?:espacio|lugar)|esta zona) (?:se accede|se puede acceder|se llega) a "
ACCESS_DETAIL = (r"(?: (?:más )?(?:estrech|anch)[ao]s?)?"
                 r"(?:(?: a través de| por) (?:distintos |varios )?(?:pasos|pasajes|senderos)"
                 r"(?: entre (?:los )?edificios)?)?")
DESIGN_COMPARISON = (
    r"su (?:diseño|aspecto|fachada) es (?:más|menos) (?:ornamentad|decorad|elaborad|sobri)[ao]"
    r" que (?:el|la) de "
)
ACCESS_DISTRIBUTION = r"sus accesos est[áa]n distribuidos(?: de manera (?:irregular|regular))? entre (?:los )?edificios"
ACCESS_COVER = r"(?:algunos|varios) accesos (?:est[áa]n cubiertos por|tienen) arcos"


@dataclass(frozen=True)
class Mention:
    start: int
    end: int
    kind: str
    head: str
    literal: str
    name: tuple[int, int] | None

    @property
    def identifier(self):
        return f"m{self.start}_{self.end}"

    @property
    def plural(self):
        return self.head.split()[0].endswith("s")


def mentions(text):
    proposed = []
    for kind, pattern in MENTION_RULES.items():
        for match in pattern.finditer(text):
            name = match.span("name") if match.group("name") else None
            proposed.append(Mention(*match.span(), kind, match["head"].casefold(), match[0], name))
    ordered = []
    for item in sorted(proposed, key=lambda row: (row.start, -row.end, row.kind)):
        if not ordered or item.start >= ordered[-1].end:
            ordered.append(item)
    return ordered


def evidence_plan(text, base_schema, *, conditioned=False, contextual=False):
    """Consume exclusivamente el testimonio y devuelve filas, omisiones y opciones."""
    pieces = lexemes(text)
    starts = {start: i for i, (start, _) in enumerate(pieces, 1)}
    ends = {end: i for i, (_, end) in enumerate(pieces, 1)}
    aliases = {kind: {value: key for key, value in book.items()} for kind, book in codebooks(base_schema).items()}
    all_mentions = mentions(text)
    scopes = tuple(polarity_scopes(text))
    wire = {key: [] for key in FIELDS} | {"z": "c"}
    unresolved = []
    proposals = []
    denials = {}
    coverage = []
    trace_ambiguities = []
    observer_areas = {}
    surrounding_buildings = None
    street_link = None
    foreground = None
    access_group = None
    trace = None

    def span(start, end):
        first, last = starts[start], ends[end]
        return str(first) if first == last else f"{first}-{last}"

    def entity(item):
        suffix = "@" + span(*item.name) if item.name else ""
        return f"{aliases['e'][item.kind]}@{span(item.start, item.end)}{suffix}"

    def relation(predicate, subject, objects, start, end, *, interpreted=False):
        left = entity(subject) if subject else "0"
        right = ",".join(entity(item) if item else "0" for item in objects)
        return f"{aliases['r'][predicate]}:{left}:{right}:{span(start, end)}" + ("!" if interpreted else "")

    def attribute(item, match, end):
        key, value = (span(item.end + match.start(label), item.end + match.end(label)) for label in ("key", "value"))
        return f"{entity(item)}:{key}:{value}:{span(item.start, end)}"

    def fits(pattern, value):
        return bool(re.fullmatch(pattern, value, re.I))

    def semantic_options(start, end, current, previous, previous_subject):
        # Tercera persona de plural con complemento expreso y sujeto abierto.
        if len(current) != 1:
            return
        target, = current
        if not fits(r"no (?:forman|constituyen|conectan) ", text[start:target.start]) or target.end != end:
            return
        possible = [item for item in previous if item.plural]
        if conditioned:
            if target.kind != "intersection" or not fits(r"no (?:forman|constituyen) ", text[start:target.start]):
                return
            possible = [item for item in possible if item.kind in {"street", "road"}]
        if not possible:
            return
        scope = span(start, end)
        options = {}
        for index, candidate in enumerate(possible, 1):
            row = relation("unknown", candidate, (target,), candidate.start, end, interpreted=True)
            options[str(index)] = {
                "subject": candidate.identifier, "object": target.identifier, "predicate": "unknown",
                "polarity": "negative_relation", "row": f"{scope}:r:{row}", "citation": text[candidate.start:end],
            }
        if conditioned and len(possible) == 1 and possible[0] == previous_subject:
            return [options["1"]["row"]]
        proposals.append({"id": f"p{start}", "anchor": scope, "literal": text[start:end],
                          "field": "n", "options": options})

    def anaphora(start, end, previous):
        clause = text[start:end]
        if fits(POSITION + r"all[íá]", clause):
            predicate, candidates = "unknown", previous
        elif fits(POSITION + r"junto a ella", clause):
            predicate = "next_to"
            candidates = [item for item in previous
                          if re.match(r"(?i)(?:la|una) ", item.literal)]
        else:
            return False
        if not candidates:
            return False
        scope = span(start, end)
        options = {}
        for index, candidate in enumerate(candidates, 1):
            row = relation(predicate, None, (candidate,), candidate.start, end, interpreted=True)
            options[str(index)] = {
                "subject": None, "object": candidate.identifier, "predicate": predicate,
                "polarity": "affirmative_relation", "row": row, "citation": text[candidate.start:end],
            }
        proposals.append({"id": f"p{start}", "anchor": scope, "literal": clause, "field": "r", "options": options})
        return True

    def negative(scope, current, previous, previous_subject):
        start, end = scope.start, scope.end
        cited = span(start, end)
        if current:
            first, last = current[0], current[-1]
            head = text[start:first.start]
            gaps = [text[a.end:b.start] for a, b in zip(current, current[1:])]
            if fits(r"no (?:hay|existe[n]?|queda[n]?) ", head) and last.end == end and all(
                fits(r" ni ", gap) for gap in gaps
            ):
                return [f"{cited}:e:{entity(item)}" for item in current]
            if conditioned and len(current) == 2 and first.start == start and last.end == end:
                middle = text[first.end:last.start]
                for cue, predicate in LINKS:
                    if fits(" no" + cue, middle):
                        return [f"{cited}:r:{relation(predicate, first, (last,), start, end)}"]
            if len(current) == 1:
                if last.end == end and fits(r"(?:nunca cruzo|no cruzo|no accedo por) ", head):
                    return [f"{cited}:r:{relation('unknown', None, (last,), start, end, interpreted=True)}"]
                match = ATTRIBUTE.fullmatch(text[first.end:end])
                if first.start == start and match and "no tiene" in match[0].casefold():
                    return [f"{cited}:t:{attribute(first, match, end)}"]
        if rows := semantic_options(start, end, current, previous, previous_subject):
            return rows
        unresolved.append({"span": cited, "kind": "unresolved_negation", "literal": text[start:end]})
        return []

    def affirmative(start, end, current):
        if match := CORRECTION.match(text, start, end):
            start = match.end()
        if match := ORIENTATION.fullmatch(text[start:end]):
            bearing = span(start + match.start("bearing"), start + match.end("bearing"))
            wire["o"].append(f"{span(start, end)}:{CARDINAL[match['name'].casefold()]}:{bearing}")
            return True
        if not current:
            return False
        first, last = current[0], current[-1]
        prefix, suffix = text[start:first.start], text[last.end:end]
        if len(current) == 1:
            property_match = ATTRIBUTE.fullmatch(suffix)
            recognized_position = {
                "inside": r"(?:dentro de|en el interior de)(?:l)? ",
                "near": r"cerca de(?:l)? ",
                "next_to": r"junto (?:a|al) ",
            }
            if contextual and first.kind in {"park", "square"}:
                # The observer's explicit location in an area is geometric evidence.
                inside = recognized_position["inside"]
                recognized_position["inside"] = rf"(?:{inside}|en )"
            for predicate, cue in recognized_position.items():
                if fits(POSITION + cue, prefix) and (not suffix or property_match):
                    wire["r"].append(relation(predicate, None, (first,), start, last.end))
                    if contextual and predicate == "inside" and first.kind in {"park", "square"}:
                        observer_areas[first.identifier] = first
                    if property_match:
                        wire["t"].append(attribute(first, property_match, end))
                    return True
            if not prefix and property_match:
                wire["t"].append(attribute(first, property_match, end))
                return True
            for side, predicate in (("izquierda", "left_of_observer"), ("derecha", "right_of_observer")):
                if fits(r"veo ", prefix) and fits(f" a mi {side}", suffix):
                    wire["r"].append(relation(predicate, first, (None,), start, end))
                    return True
            if fits(r"(?:veo|hay) ", prefix) and not suffix:
                wire["e"].append(entity(first))
                return True
        if len(current) == 2 and not suffix:
            middle = text[first.end:last.start]
            if fits(POSITION + r"entre ", prefix) and fits(r" y ", middle):
                wire["r"].append(relation("between", None, (first, last), start, end))
                return True
            links = LINKS if conditioned else ((r" cruza ", "intersects"), (r" est[áa] cerca de ", "near"),
                                               (r" est[áa] junto a ", "next_to"))
            for cue, predicate in links:
                if not prefix and fits(cue, middle):
                    wire["r"].append(relation(predicate, first, (last,), start, end))
                    return True
        return False

    def extended_affirmative(start, end, current):
        """Cubre construcciones cerradas con citas íntegras y colas descriptivas acotadas."""
        nonlocal foreground, street_link, surrounding_buildings
        if not current:
            return None, None
        first, *others = current
        prefix = text[start:first.start]
        suffix = text[first.end:end]
        if (first.kind == "building" and fits(EMPHASIS, prefix)
                and (fits(ARCHITECTURAL_DETAIL, suffix) or contextual and not suffix)):
            wire["e"].append(entity(first))
            foreground = first
            return "building_with_visual_description", None
        if not others:
            if fits(OBSERVATION, prefix) and not suffix:
                wire["e"].append(entity(first))
                return "explicit_presence", None
            return None, None
        second = others[0]
        middle, suffix = text[first.end:second.start], text[second.end:end]
        if (first.kind == "other" and fits(r"(?:zonas?|espacios?) peatonal(?:es)?(?: (?:ampli|estrech)[ao]s?)?",
                                          first.head)
                and second.kind == "building" and fits(POSITION + r"en ", prefix)
                and fits(r", rodead[oa] de ", middle)
                and re.fullmatch(STOREYS + rf"(?:{ARCHITECTURAL_DETAIL})?", suffix, re.I)):
            second_end = second.end + re.match(STOREYS, suffix, re.I).end()
            buildings = replace(second, end=second_end, literal=text[second.start:second_end])
            wire["r"].append(relation("unknown", first, (buildings,), first.start, second_end, interpreted=True))
            if contextual:
                observer_areas[first.identifier] = first
                surrounding_buildings = buildings if second.plural else None
            return "surrounding_with_descriptive_context", None
        if len(others) != 1:
            return None, None
        if (first.kind in {"street", "road"} and not prefix
                and fits(r"(?: son (?:estrech|anch)[ao]s? y)? desemboca[n]? en ", middle)
                and fits(r"(?: desde (?:distintas|varias) direcciones)?", suffix)):
            wire["r"].append(relation("unknown", first, (second,), start, end, interpreted=True))
            street_link = first, second
            return "street_access_without_catalog_predicate", first
        if fits(OBSERVATION, prefix) and not suffix and fits(r" y ", middle):
            wire["e"].extend(entity(item) for item in current)
            return "coordinated_presence", None
        return None, None

    def contextual_affirmative(start, end, current):
        """Proyecta relaciones espaciales y conserva detalles arquitectónicos en el recibo."""
        nonlocal trace, access_group
        clause = text[start:end]

        def participant(item):
            return {"type": item.kind, "literal": item.literal, "span": [item.start, item.end]}

        if current:
            first = current[0]
            prefix, suffix = text[start:first.start], text[first.end:end]
            if (surrounding_buildings and len(observer_areas) == 1 and first.kind == "building" and first.plural
                    and fits(r"en la planta (?:baja|primera|superior) de ", prefix) and fits(FLOOR_USE, suffix)):
                trace = {"building_group": participant(surrounding_buildings), "detail": clause,
                         "osm": "floor_and_anonymous_architecture"}
                return "non_scorable_floor_context"
            if (first.kind in {"street", "road"} and len(observer_areas) == 1
                    and fits(ACCESS_ORIGIN, prefix) and fits(ACCESS_DETAIL, suffix)):
                origin, = observer_areas.values()
                wire["r"].append(relation("unknown", origin, (first,), origin.start, end, interpreted=True))
                trace = {"origin": participant(origin), "destination": participant(first),
                         "detail": suffix.strip(), "osm": "access_without_catalog_predicate"}
                return "explicit_access_with_grounded_origin"
            if (foreground and len(current) == 1 and first.kind == "building"
                    and fits(DESIGN_COMPARISON, prefix) and fits(r" contigu[oa]s?", suffix)):
                adjacent = replace(first, end=end, literal=text[first.start:end])
                wire["r"].append(relation("next_to", foreground, (adjacent,), foreground.start, end, interpreted=True))
                trace = {"subject": participant(foreground), "object": participant(adjacent),
                         "detail": clause, "osm": "adjacency_without_scoring"}
                return "adjacency_with_visual_comparison"
        if street_link and fits(ACCESS_DISTRIBUTION, clause):
            access_group = {"literal": clause, "span": [start, end]}
            cited = span(start, end)
            row = f"{aliases['a']['ambiguous_reference']}:{cited}"
            trace_ambiguities.append(row)
            alternatives = {
                item.identifier: {"possessor": participant(item), "projection": row} for item in street_link
            }
            trace = {"id": f"p{start}", "alternatives": alternatives, "selection_required": False,
                     "detail": clause, "osm": "one_anonymous_building_group_without_a_spatial_selector"}
            return "non_scorable_access_distribution"
        if access_group and fits(ACCESS_COVER, clause):
            trace = {"access_group": access_group, "detail": clause, "osm": "visual_property"}
            return "non_scorable_access_cover"
        return None

    def incomplete_or_conflicting_polarity(clause):
        if TERMINAL_POLARITY.search(clause):
            return "unresolved_terminal_polarity"
        if match := ORIENTATION.fullmatch(clause):
            bearing = float(match["bearing"].replace(",", "."))
            cardinal = "aceg".index(CARDINAL[match["name"].casefold()]) * 90
            if 0 <= bearing < 360 and abs((bearing - cardinal + 180) % 360 - 180) > 45:
                return "conflicting_orientation"
        return None

    def supported_uncertainty(scope, current):
        prefix = text[scope.start:scope.marker_start]
        after = text[scope.marker_end:scope.end].strip()
        if scope.kind == "unconfirmed" and not prefix.strip() and fits(UNRESOLVED_CONFIRMATION_DETAIL, after):
            return True
        if prefix:
            return (len(current) == 1 and current[0].end <= scope.marker_start
                    and fits(OBSERVATION, text[scope.start:current[0].start])
                    and not text[current[0].end:scope.marker_start].strip()
                    and fits(r"(?:baj|alt|estrech|anch)[ao]s?", after))
        if len(current) == 1:
            target, = current
            return (target.start >= scope.marker_end and fits(r"(?:hay|haya|existe[n]?|exista[n]?) ",
                    text[scope.marker_end:target.start].lstrip()) and target.end == scope.end)
        return not current and fits(
            r"(?:hay|haya|existe[n]?|exista[n]?) (?:(?:un|una|unos|unas) )?(?:[áa]rboles?|bancos?|puestos?)"
            r"(?: ni (?:decir|determinar|confirmar) de qu[ée] tipo son)?", after,
        )

    def covered_polar_composition(start, end, polar, current):
        if polar[-1].end != end or any(
            not fits(COORDINATOR, text[a.end:b.start]) for a, b in zip(polar, polar[1:])
        ):
            return False
        if polar[0].start == start:
            return True
        joint = re.search(COORDINATOR + "$", text[start:polar[0].start], re.I)
        if joint is None:
            return False
        prefix_end = start + joint.start()
        return affirmative(start, prefix_end, [item for item in current if item.end <= prefix_end])

    previous = []
    previous_subject = None
    left = 0
    for boundary in [*CLAUSE_BOUNDARY.finditer(text), None]:
        right = boundary.start() if boundary else len(text)
        clause = text[left:right]
        start, end = left + len(clause) - len(clause.lstrip()), left + len(clause.rstrip())
        current = [item for item in all_mentions if start <= item.start < item.end <= end]
        polar = [scope for scope in scopes if start <= scope.start < scope.end <= end]
        missing_at, menus_at = len(unresolved), len(proposals)
        reason, subject = None, None
        trace = None
        before = {key: len(rows) for key, rows in wire.items() if key != "z"} if conditioned else None
        traces_at = len(trace_ambiguities)
        question = conditioned and boundary and "?" in boundary[0]
        invalid = "question_without_assertion" if question else (
            incomplete_or_conflicting_polarity(text[start:end]) if contextual else None
        )
        if invalid and start < end:
            reason = invalid
            unresolved.append({"span": span(start, end), "kind": reason, "literal": text[start:end]})
        elif polar:
            for scope in polar:
                local = [item for item in current if scope.start <= item.start < item.end <= scope.end]
                if scope.kind == "negated":
                    denials[scope.start] = negative(scope, local, previous, previous_subject)
                else:
                    prior = [item for item in local if item.end <= scope.marker_start]
                    link = f":e:{entity(prior[0])}" if len(prior) == 1 else ""
                    wire["a"].append(f"{aliases['a']['other']}:{span(scope.start, scope.end)}{link}")
                    if conditioned and not supported_uncertainty(scope, local):
                        unresolved.append({"span": span(scope.start, scope.end), "kind": "uncertainty_scope_open",
                                           "literal": text[scope.start:scope.end]})
            single = len(polar) == 1 and (start, end) == (polar[0].start, polar[0].end)
            if not single and not (conditioned and covered_polar_composition(start, end, polar, current)):
                unresolved.append({"span": span(start, end), "kind": "mixed_scope", "literal": text[start:end]})
            reason = "literal_polarity"
        elif start < end:
            if contextual and CORRECTION.match(text, start, end):
                observer_areas.clear()
                surrounding_buildings = foreground = access_group = street_link = None
            if affirmative(start, end, current):
                reason = "closed_affirmative"
            elif conditioned:
                reason, subject = extended_affirmative(start, end, current)
                if reason is None and contextual:
                    reason = contextual_affirmative(start, end, current)
                    if reason is None and fits(VISUAL_DESCRIPTION, text[start:end]):
                        reason = "non_scorable_visual_description"
                if reason is None and not current:
                    if fits(NON_SCORABLE, text[start:end]):
                        reason = "non_scorable_surface_or_vegetation_amount"
                    elif fits(IRRELEVANT, text[start:end]):
                        reason = "irrelevant_social_formula"
            if reason is None:
                reason = "ambiguous_reference" if not current and anaphora(start, end, previous) else "outside_rules"
                unresolved.append({"span": span(start, end), "kind": reason, "literal": text[start:end]})
        if conditioned and start < end:
            emitted = {key: wire[key][count:] for key, count in before.items() if len(wire[key]) > count}
            if negative_rows := [row for scope in polar for row in denials.get(scope.start, ())]:
                emitted["n"] = negative_rows
            if len(trace_ambiguities) > traces_at:
                emitted.setdefault("a", []).extend(trace_ambiguities[traces_at:])
            coverage.append({"span": [start, end], "anchor": span(start, end), "literal": text[start:end],
                             "rule": reason, "rows": emitted, "open": unresolved[missing_at:],
                             "groups": [item["id"] for item in proposals[menus_at:]],
                             **({"trace": trace} if trace else {})})
        if contextual:
            if reason not in {"building_with_visual_description"}:
                foreground = None
            if reason != "non_scorable_access_distribution":
                access_group = None
            continued_denial = (street_link and previous_subject == street_link[0] and reason == "literal_polarity"
                                and re.match(r"no (?:forman|constituyen) ", text[start:end], re.I))
            if (reason != "street_access_without_catalog_predicate" and not continued_denial) or unresolved[missing_at:]:
                street_link = None
            conflicting_place = any(
                (item.kind in {"park", "square"} or item.kind == "other" and item.head.startswith(("zona", "espacio")))
                and (polar or item.identifier not in observer_areas) for item in current
            )
            if unresolved[missing_at:] or conflicting_place:
                observer_areas.clear()
                surrounding_buildings = None
            if boundary and "\n" in boundary[0]:
                observer_areas.clear()
                surrounding_buildings = street_link = foreground = access_group = None
        previous = [] if invalid or polar or (boundary and "\n" in boundary[0]) else current
        previous_subject = subject if previous else None
        if boundary:
            left = boundary.end()
    wire["n"] = [rows[0] for rows in denials.values() if rows] + [row for rows in denials.values() for row in rows[1:]]
    wire["a"].extend(trace_ambiguities)
    result = {"wire": wire, "mentions": all_mentions, "unresolved": unresolved, "proposals": proposals}
    return {**result, "coverage": coverage} if conditioned else result


def choose(plan, choices):
    """Acepta solo IDs de cada grupo y conserva las abstenciones."""
    catalog = {item["id"]: item for item in plan["proposals"]}
    if set(choices) != set(catalog):
        raise ValueError("Grupos de selección divergentes")
    wire = {key: list(plan["wire"][key]) for key in FIELDS} | {"z": "c"}
    resolved = set()
    for key, selection in choices.items():
        group = catalog[key]
        if selection == "?":
            continue
        if selection not in group["options"]:
            raise ValueError("Opción fuera del grupo de evidencia")
        wire[group["field"]].append(group["options"][selection]["row"])
        resolved.add(group["anchor"])
    denial_anchors = list(dict.fromkeys(row.split(":", 1)[0] for row in sorted(
        wire["n"], key=lambda row: int(row.split(":", 1)[0].split("-", 1)[0])
    )))
    grouped = [[row for row in wire["n"] if row.split(":", 1)[0] == anchor] for anchor in denial_anchors]
    wire["n"] = [rows[0] for rows in grouped] + [row for rows in grouped for row in rows[1:]]
    unresolved = [item for item in plan["unresolved"]
                  if item["kind"] not in {"unresolved_negation", "ambiguous_reference"} or item["span"] not in resolved]
    return wire, unresolved
