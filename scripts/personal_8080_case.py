"""Prepara una consulta con los módulos elegidos en el controlador personal de PGX."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from inspect import getsource
import json
from pathlib import Path
import subprocess
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / ".runtime/mvp-general-development"
TEMPLATE = BASE / "sesion-personal-parque-v08"
WEB = BASE / "personal-8080"
PROPOSITION_TEMPLATE = WEB / "perfiles" / "proposiciones-v3"
SCOPED_CLIP_TEMPLATE = WEB / "perfiles" / "proposiciones-clip-v4"
VERSIONED_TEMPLATE = WEB / "perfiles" / "proposiciones-v7-api"
COVERAGE_TEMPLATE = WEB / "perfiles" / "qwen-avisos-v10"
FIRST_CONTINUITY_TEMPLATE = WEB / "perfiles" / "qwen-continuidad-v11"
CONTINUITY_TEMPLATE = WEB / "perfiles" / "qwen-continuidad-v11-final"
FIRST_LITERAL_REFINEMENT_TEMPLATE = WEB / "perfiles" / "qwen-v11-evidencia-literal"
QUALIFIED_LITERAL_REFINEMENT_TEMPLATE = WEB / "perfiles" / "qwen-v11-evidencia-literal-final"
LITERAL_REFINEMENT_TEMPLATE = WEB / "perfiles" / "qwen-v11-evidencia-literal-cierre"
EXTERIOR_REFINEMENT_TEMPLATE = BASE / "punto7-cotejo-visual-1211" / "perfil-exterior-custodia"
COORDINATED_REFINEMENT_TEMPLATE = BASE / "punto5-evidencia-exterior-1211" / "perfil-coordinado"
ATTRIBUTE_REFINEMENT_TEMPLATE = BASE / "punto5-evidencia-exterior-1211" / "perfil-atributos"
PARK_REFINEMENT_TEMPLATE = BASE / "punto6-identidad-osm-1211" / "perfil-parques"
SHAPE_REFINEMENT_TEMPLATE = BASE / "punto5-evidencia-exterior-1211" / "perfil-formas"
AUTOMATIC_VISUAL_REFINEMENT_TEMPLATE = BASE / "punto7-automatico-1212" / "perfil-final"
FACTORIAL_RUNTIME_ARCHIVE = BASE / "punto7-automatico-1212" / "original/scripts/run_factorial_runtime.py"
EXTERIOR_REFINEMENT_TEMPLATES = (EXTERIOR_REFINEMENT_TEMPLATE, COORDINATED_REFINEMENT_TEMPLATE,
                                ATTRIBUTE_REFINEMENT_TEMPLATE, PARK_REFINEMENT_TEMPLATE, SHAPE_REFINEMENT_TEMPLATE,
                                AUTOMATIC_VISUAL_REFINEMENT_TEMPLATE)
AUTOMATIC_VISUAL_MODULES = (
    "src.tfg_phase0.interactive_mapillary", "src.tfg_phase0.visual_reranking",
    "backend.atlas_api.dialogue_refinement_native",
)
EXTERIOR_REFINEMENT_MODULES = (
    "src.tfg_phase0.witness_spatial", "src.tfg_phase0.witness_facts",
    "src.tfg_phase0.osm_geometry_verifier", "src.tfg_phase0.dialogue_visual_refinement",
    "src.tfg_phase0.literal_refinement_evidence", "src.tfg_phase0.refinement_pipeline",
    "backend.atlas_api.dialogue_catalogs", "backend.atlas_api.dialogue_literal_refinement",
    "backend.atlas_api.dialogue_literal_refinement_view",
)
FIRST_DIALOGUE_TEMPLATE = WEB / "perfiles" / "dialogue-observable-v10"
DIALOGUE_PORT_TEMPLATE = WEB / "perfiles" / "dialogue-observable-v10-puerto"
DIALOGUE_PANEL_TEMPLATE = WEB / "perfiles" / "dialogue-observable-v10-panel"
DIALOGUE_FORMAT_TEMPLATE = WEB / "perfiles" / "dialogue-observable-v10-formato"
DIALOGUE_TEMPLATE = WEB / "perfiles" / "dialogue-observable-v10-cierre"
FIRST_VARIABLE_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-piloto"
PILOT_VARIABLE_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-piloto-6"
DIALOGUE_SIX_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-seis"
DIALOGUE_HYBRID_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-hibrido-v4"
FIRST_TRIPLE_DIALOGUE_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-tres-min0"
DIALOGUE_VARIABLE_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-tres-min0-estabilidad"
DIALOGUE_CONTINUITY_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-tres-min0-continuidad-v2"
DIALOGUE_REFERENCES_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-tres-min0-referencias"
DIALOGUE_REJECTION_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-tres-min0-rechazos"
FIRST_CPU_PRIOR_ROUND_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-cpu-ronda-previa"
DIALOGUE_CPU_PRIOR_ROUND_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-cpu-ronda-previa-v2"
FIRST_GB10_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-nocturno"
DIALOGUE_GB10_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-nocturno-r2"
DIALOGUE_PREFAULT_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-prefault-r3"
DIALOGUE_BUFFER_REUSE_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-vision-cache-v4"
DIALOGUE_SEMANTIC_RETRY_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-semantic-retry-v2"
DIALOGUE_NORMALIZED_RETRY_FIRST_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-normalized-retry-v2"
DIALOGUE_NORMALIZED_RETRY_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-normalized-retry-v3"
DIALOGUE_ADDITIONAL_COHORT_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-normalized-retry-v5"
DIALOGUE_CONCRETE_QUESTION_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-concrete-questions-v2"
DIALOGUE_CONCRETE_QUESTION_FINAL_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-concrete-questions-v3"
DIALOGUE_SIMPLE_RECOVERY_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-simple-recovery"
DIALOGUE_SIMPLE_RECOVERY_CLOSE_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-simple-recovery-v2"
DIALOGUE_ANSWERED_HISTORY_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-simple-recovery-v3"
DIALOGUE_ANSWERED_HISTORY_COHORT_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-answered-history-cohort"
DIALOGUE_SELECTION_TEMPLATE = WEB / "perfiles" / "dialogue-seleccion-presencia-v1"
DIALOGUE_GB10_PROPERTY_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-property-selection-v1"
DIALOGUE_GB10_LEDGER_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-v3"
DIALOGUE_GB10_LEDGER_REVIEW_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-v6"
DIALOGUE_GB10_OPEN_LEDGER_FIRST_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-open-v2"
DIALOGUE_GB10_OPEN_LEDGER_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-open-v3"
DIALOGUE_GB10_OPEN_LEDGER_PROPOSED_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-open-v4"
DIALOGUE_GB10_OPEN_LEDGER_SEMANTIC_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-open-v5.1"
DIALOGUE_GB10_OUTDOOR_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-open-v6"
DIALOGUE_GB10_GROUPED_OUTDOOR_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-open-v6.1"
DIALOGUE_GB10_REVIEWED_OUTDOOR_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-open-v6.2"
DIALOGUE_GB10_SPATIAL_OUTDOOR_TEMPLATE = WEB / "perfiles" / "dialogue-variable-v11-gb10-observation-ledger-open-v6.3"
DIALOGUE_OUTDOOR_PREFLIGHT = WEB / "perfiles" / "punto4-exterior-a"
DIALOGUE_OUTDOOR_COMPARISON_A = WEB / "perfiles" / "punto4-comparacion-a"
DIALOGUE_OUTDOOR_COMPARISON_B = WEB / "perfiles" / "punto4-comparacion-b"
DIALOGUE_OUTDOOR_COMPARISON = (DIALOGUE_OUTDOOR_COMPARISON_A, DIALOGUE_OUTDOOR_COMPARISON_B)
DIALOGUE_OUTDOOR_WITNESS_FRAME = WEB / "perfiles" / "punto4-exterior-perspectiva"
DIALOGUE_OUTDOOR_INTENT = WEB / "perfiles" / "punto4-exterior-intencion"
DIALOGUE_OUTDOOR_RETAINED = WEB / "perfiles" / "punto4-exterior-conservado"
DIALOGUE_OPEN_LEDGER_TEMPLATES = (DIALOGUE_GB10_OPEN_LEDGER_TEMPLATE, DIALOGUE_GB10_OPEN_LEDGER_PROPOSED_TEMPLATE,
                                DIALOGUE_GB10_OPEN_LEDGER_SEMANTIC_TEMPLATE, DIALOGUE_GB10_OUTDOOR_TEMPLATE,
                                DIALOGUE_GB10_GROUPED_OUTDOOR_TEMPLATE, DIALOGUE_GB10_REVIEWED_OUTDOOR_TEMPLATE,
                                DIALOGUE_GB10_SPATIAL_OUTDOOR_TEMPLATE, DIALOGUE_OUTDOOR_PREFLIGHT,
                                *DIALOGUE_OUTDOOR_COMPARISON, DIALOGUE_OUTDOOR_WITNESS_FRAME,
                                DIALOGUE_OUTDOOR_INTENT, DIALOGUE_OUTDOOR_RETAINED)
DIALOGUE_DEVELOPMENT_LEDGER_TEMPLATES = (DIALOGUE_GB10_LEDGER_REVIEW_TEMPLATE, *DIALOGUE_OPEN_LEDGER_TEMPLATES)
DIALOGUE_ANSWERED_HISTORY_TEMPLATES = (
    DIALOGUE_ANSWERED_HISTORY_TEMPLATE, DIALOGUE_ANSWERED_HISTORY_COHORT_TEMPLATE, DIALOGUE_SELECTION_TEMPLATE,
    DIALOGUE_GB10_PROPERTY_TEMPLATE, DIALOGUE_GB10_LEDGER_TEMPLATE, DIALOGUE_GB10_OPEN_LEDGER_FIRST_TEMPLATE,
    *DIALOGUE_DEVELOPMENT_LEDGER_TEMPLATES,
)
DIALOGUE_CONCRETE_QUESTION_TEMPLATES = (
    DIALOGUE_CONCRETE_QUESTION_TEMPLATE, DIALOGUE_CONCRETE_QUESTION_FINAL_TEMPLATE, DIALOGUE_SIMPLE_RECOVERY_TEMPLATE,
    DIALOGUE_SIMPLE_RECOVERY_CLOSE_TEMPLATE, *DIALOGUE_ANSWERED_HISTORY_TEMPLATES,
)
ACTIVE_TEMPLATE = DIALOGUE_OUTDOOR_RETAINED
ORDINARY_PROFILE = "exterior-interactivo-nativo-v9"
EXTERIOR_SHA256 = "937810658b7d87c1d1071e2224cee8c5e46e55abc154f4a1edeaf0ad168c6b52"
ORIGIN = "http://127.0.0.1:8080"
MODULES = {"dialogue": True, "osm": True, "vlm": True}
CONTROLLERS = ("personal-referentes", "rama-referentes")
REVIEWER = "local-qwen3-vl-2b-abc-v1"
REVIEW_SOURCES = ("scripts.personal_review_worker", "scripts.personal_review_runtime",
                  "backend.atlas_api.dialogue_personal_question_review")


def substitute_once(source, original, replacement):
    if source.count(original) != 1:
        raise ValueError("El controlador de origen ha cambiado.")
    return source.replace(original, replacement)


def ordinary_qwen_format(data):
    """Limitar el espaciado JSON en el generador y el lector de la misma sesión."""
    # Los saltos de línea fuera de cadenas pueden consumir todo el presupuesto
    # sin llegar a la unidad siguiente. No transformar texto ni reparar salidas.
    code = substitute_once(data.decode(), r'_SPACE = r"[ \t\r\n]*"', '_SPACE = r"[ ]?"')
    compile(code, "qwen_fidelity_constrained.py", "exec")
    return code.encode()


def _witness_area(ledger, target, qualifier):
    """Verificar el grupo nominal completo antes de aceptar «en la plaza» y similares."""
    if not _unique_landmark(ledger, target.entity):
        return False
    if qualifier == "que ves":
        noun = normalize(target.subject).split(" ", 1)[-1]
        return any(re.match(rf"^(?:veo|observo|distingo) (?:un |una |unos |unas |el |la |los |las )?{re.escape(noun)}\b",
                            normalize(cite)) and not re.search(r"\b(?:no|quizas?|parece|parcialmente|apenas)\b", normalize(cite))
                   for _, cite in target.evidence)
    if qualifier in {"en los pisos superiores", "en la planta baja", "en las plantas superiores"}:
        noun = normalize(target.subject).split(" ", 1)[-1]
        return any(re.search(rf"\b{re.escape(noun)} {qualifier}$", normalize(cite))
                   and not re.search(r"\b(?:no|sin|quiza|parece|solo|otra|otro|posible|segun)\b", normalize(cite))
                   for _, cite in target.evidence)
    if target.entity == "paso" and qualifier in {"de peatones", "de cebra"}:
        return any(re.search(rf"\bpaso {qualifier}\b", normalize(cite)) for _, cite in target.evidence)
    if target.attribute not in {"color", "forma", "material", "disposición", "anchura"}:
        return False
    match = re.fullmatch(r"en (el|la) ([a-z]+)", qualifier)
    if not match:
        return False
    area, article, _ = _NOUN_INDEX.get(match[2], (None, None, None))
    if (area not in _AREA_SURFACES or article != match[1] or area == target.entity
            or not _unique_landmark(ledger, area) or not _unique_landmark(ledger, target.entity)):
        return False
    noun = normalize(target.subject).split(" ", 1)[-1]
    direct = rf"en (?:un|una|el|la) {re.escape(match[2])} con (?:unos |unas )?"
    for citation in set(target.evidence).intersection(ledger.entities[area].spans):
        line = normalize(citation[1])
        if re.search(r"\b(?:no|ni|sin|parece|tal vez|quiza|solo|otra|otro|posible|segun)\b", line):
            continue
        found = re.fullmatch(rf"(?:estoy|me encuentro) {direct}([a-z]+)(?: y (?:unos |unas )?([a-z]+))?", line)
        if not found or noun not in found.groups():
            continue
        names = [name for name in found.groups() if name]
        groups = [_NOUN_INDEX.get(name, (None,))[0] for name in names]
        if (len(set(groups)) == len(names) and target.entity in groups
                and all(group and group.endswith(":plural") and _unique_landmark(ledger, group)
                        for group in groups)):
            return True
    return False


def ordinary_question_source(filename, data):
    """Mismo vocabulario en generador, revisión y cotejo del controlador ordinario."""
    packed = {"dq_iterative_context.py", "functional-review-ledger.py"}
    if filename not in packed | {"witness_spatial.py", "dq_observation_ledger.py"}:
        return data
    text = data.decode()
    if filename in packed | {"witness_spatial.py"}:
        text = substitute_once(text, "_NOUNS = (", """_NOUNS = (
    ("m", "balcón", "balcones"), ("m", "soportal", "soportales"),
    ("m", "semáforo", "semáforos"), ("f", "avenida", "avenidas"),
    ("f", "terraza", "terrazas"), ("f", "tienda", "tiendas"),
    ("m", "comercio", "comercios"), ("m", "escaparate", "escaparates"),
    ("f", "mesa", "mesas"), ("f", "silla", "sillas"),""")
    if filename in packed | {"dq_observation_ledger.py"}:
        text = substitute_once(text, 'before in {"y", "ademas"}',
                               'before in {"y", "ademas", "a ambos lados y", "en ambos lados y"}')
        text = substitute_once(text, "predominante se puede ver) en (.+)",
                               "predominante se puede ver|se (?:ve|observa|aprecia|puede (?:ver|observar|apreciar))) en (.+)")
        text = substitute_once(text, "(el color|el material|la forma)(?: predominante)?",
                               "(el color|el material|la forma)(?: predominante| principal)?")
        text = substitute_once(text, '_SUPPORTED["forma"] = ', '''_SUPPORTED["material"].update({"balcón", "soportal", "escaparate", "mesa", "silla"})
_SUPPORTED["anchura"].add("avenida")
_SUPPORTED["forma"] = ''')
        text = substitute_once(text, '_COMPOSITE_PLACES = {',
                               '_COMPOSITE_PLACES = {"avenida", "tienda", "comercio", "terraza", ')
    if filename == "dq_iterative_context.py":
        # El perfil adaptativo admite cero fotos. En ese caso orientar solo
        # con las palabras del testigo, sin afirmar ningún contraste visual.
        text = substitute_once(text, "if not panel or len(set(panel)) != len(panel) or ledger.corrected:",
            "if len(set(panel)) != len(panel) or ledger.corrected or (not panel and not ledger.original.strip()):")
        text = substitute_once(text,
            '    prompt = "\\n".join(lines)\n    views = [item for item in native["messages"][1]["content"] if item.get("type") == "image"]',
            '''    prompt = "\\n".join(lines)
    if not target.panel:
        if any(item.get("type") == "image" for item in native["messages"][1]["content"]):
            raise ValueError("Vista sin referencia en el panel")
        native["messages"][1]["content"] = [{"type": "text", "text": prompt}]
        return prompt
    views = [item for item in native["messages"][1]["content"] if item.get("type") == "image"]''')
        text = substitute_once(text,
            '"material": "material visible predominante"', '"material": "material"')
        text = substitute_once(text,
            '"Dato visual solicitado: " + detail,',
            '"Dato visual solicitado: " + detail,\n'
            '              ("Emplea el interrogativo cuál en singular para pedir la propiedad del referente. " \n'
            '               if target.attribute in {"forma", "material", "color", "anchura"} else "") + \n'
            '              "Termina justo después del referente. Omite cualquier complemento de lugar. "')
        # Comprobar la atribución para un complemento de lugar solo si se cita
        # el grupo entero y cada referente queda identificado sin ambigüedad.
        marker = '        if parsed.property == "cantidad" and parsed.qualifier.startswith("en "):'
        text = substitute_once(text, marker,
            '        if _witness_area(ledger, target, parsed.qualifier):\n            return None\n' + marker)
        text += "\n" + getsource(_witness_area)
        text = substitute_once(text,
            'order = ("plantas", "material", "color", "disposición", "forma", "cantidad")',
            'order = ("plantas", "color", "material", "disposición", "forma", "cantidad")')
    compile(text, filename, "exec")
    return text.encode()


def verified_exteriors(raw, expected_sha256):
    import re

    if sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("El índice de dictámenes de exterior ha cambiado.")
    document = json.loads(raw)
    approved = document.get("approved")
    if (document.get("schema") != "exterior-jpeg-v1" or not isinstance(approved, dict)
            or any(not re.fullmatch("[a-f0-9]{64}", fingerprint)
                   or not isinstance(receipts, list) or not receipts
                   or not all(isinstance(r, str) and re.fullmatch("[a-f0-9]{64}", r) for r in receipts)
                   for fingerprint, receipts in approved.items())):
        raise ValueError("El índice exterior carece de actas verificables.")
    return approved


def bind_ordinary_panel(scope, write):
    # La revisión protegida conserva su flujo externo. Aquí se incorpora solo
    # el índice de JPEG ya cotejados, independiente de la consulta y del orden.
    reference = scope["historical_sources"]["backend.atlas_api.dialogue_panel"]
    panel = Path(reference["path"])
    if binding(panel) != reference:
        raise ValueError("El selector de panel histórico ha cambiado.")
    catalog = (WEB / "actas-exterior-1412.json").read_bytes()
    approved = verified_exteriors(catalog, EXTERIOR_SHA256)
    scope["ordinary_exterior_sha256"] = EXTERIOR_SHA256
    marker = "    receipt = directory / f'{key}.decision.json'"
    source = substitute_once(panel.read_text(), marker, marker + f"""
    if receipt.exists():
        raise ValueError('Ya existe una decisión para este panel')
    if cancelled.is_set():
        raise InterruptedError('Cotejo exterior cancelado')
    ledger = {approved!r}
    evidence = {{}}
    for name, fingerprint in photos.items():
        path = source / name
        if (Path(name).name != name or path.is_symlink() or path.resolve(strict=True).parent != source.resolve(strict=True)
                or sha256(path.read_bytes()).hexdigest() != fingerprint):
            raise ValueError('El JPEG no coincide con la petición de exterior')
        evidence[name] = ledger.get(fingerprint, [])
    publish(directory / f'{{key}}.evidence.json', {{
        'catalog_sha256': {EXTERIOR_SHA256!r}, 'request_sha256': key,
        'receipts': evidence, 'unverified': [name for name, refs in evidence.items() if not refs],
    }})
    publish(receipt, {{'request_sha256': key, 'photos': {{n: bool(refs) for n, refs in evidence.items()}}}})
""")
    compile(source, panel.name, "exec")
    scope["historical_sources"]["backend.atlas_api.dialogue_panel"] = write(panel.name, source.encode())


def bind_ordinary_dispatch(wire):
    # La cancelación puede llegar mientras se prepara la pregunta. Antes de
    # publicar intención se puede vetar el despacho, sin confundirlo con una
    # discrepancia de identidad, de modalidad o de vigencia.
    wire = substitute_once(wire, 'expected["operation_id"]!=operation["operation_id"] or event.is_set()',
                           'expected["operation_id"]!=operation["operation_id"]')
    check = '            raise ValueError("Pregunta fuera del protocolo")'
    wire = substitute_once(wire, check, check + '\n'
        '        if event.is_set():\n'
        '            if (any((packet / f).exists() for f in ("dispatch-intent.json", "execution", "dq56-control"))\n'
        '                    or any((lease.root / f"{key}.{kind}.json").exists() for kind in ("claim", "execution", "release"))):\n'
        '                raise ValueError("La pregunta ya tiene un despacho")\n'
        '            raise StabilityVeto("Cancelada antes de iniciar la generación")')
    compile(wire, "wire-questions.py", "exec")
    return wire


REVIEW_PARENT_IMAGE = "sha256:0e7d364ee7ccddfe59c2d38fa52fdc3e60197c05a8915442c630569839e8f7df"
REVIEW_CPU_IMAGE = "sha256:e19d2217e9012df4dac5a28a2b818634ffac2649fc8c66878df060e8aeb01e88"


def review_cpu_image():
    """Comprobar el contenedor local antes de gastar inferencias de diálogo."""
    result = subprocess.run(["/usr/bin/docker", "image", "inspect", REVIEW_CPU_IMAGE,
                             "--format", "{{.Id}} {{.Architecture}}"], capture_output=True, text=True, timeout=5)
    if result.returncode or result.stdout.strip() != REVIEW_CPU_IMAGE + " arm64":
        raise ValueError("No está disponible la imagen del revisor personal")
    return REVIEW_CPU_IMAGE


def review_cpu_worker(payload, image):
    if image != REVIEW_CPU_IMAGE:
        raise ValueError("Imagen de revisión CPU fuera del alcance")
    source = substitute_once(payload.decode(), f'IMAGE = "{REVIEW_PARENT_IMAGE}"', f'IMAGE = "{image}"')
    compile(source, "personal_review_worker.py", "exec")
    return source.encode()


def bind_question_reviewer(scope, write):
    # Cada expediente conserva el verificador que aceptó al sellarse, incluidos los históricos.
    sources = scope["historical_sources"]
    validator = Path(sources["backend.atlas_api.dialogue_sessions"]["path"])
    if binding(validator) != sources["backend.atlas_api.dialogue_sessions"]:
        raise ValueError("El verificador histórico diverge del alcance.")
    successor = substitute_once(validator.read_text(), 'or receipt.get("reviewer") != "Codex" or receipt[',
        f'or scope.get("reviewer") != "{REVIEWER}" or receipt.get("reviewer") != "{REVIEWER}" or receipt[')
    successor = substitute_once(successor, '            scope["admission_policy"] = session["question_policy"]',
        f'            scope["reviewer"] = "{REVIEWER}"\n            scope["admission_policy"] = session["question_policy"]')
    sources["backend.atlas_api.dialogue_sessions"] = write("dialogue_sessions_personal.py", successor.encode())
    for module in REVIEW_SOURCES:
        source = ROOT.joinpath(*module.split(".")).with_suffix(".py")
        filename = source.name
        if module == "scripts.personal_review_worker" and (sealed := scope.get("personal_dq_observation_reviewer")):
            source = Path(sealed["path"])
            if binding(source) != sealed:
                raise ValueError("El revisor con registro estructurado diverge del perfil.")
        payload = source.read_bytes()
        if module == "scripts.personal_review_runtime" and scope.get("development_semantic_targets"):
            from scripts.development_target_profile import review_runtime_source
            if scope["campaign_authorized"] is not False or scope["ground_truth_used"] is not False:
                raise ValueError("El perfil de objetivos solo se admite en desarrollo")
            payload = review_runtime_source(payload.decode(), substitute_once).encode()
        if module == "scripts.personal_review_worker" and "review_cpu_image" in scope:
            if ("gpu_policy" not in scope or scope["campaign_authorized"] is not False
                    or scope["ground_truth_used"] is not False):
                raise ValueError("La imagen personal solo se admite en desarrollo")
            payload = review_cpu_worker(payload, scope["review_cpu_image"])
        if module == "scripts.personal_review_runtime" and "review_cpu_image" in scope:
            code = substitute_once(payload.decode(), "    def preflight(self, plan):",
                """    def wait(self, identity, *, timeout):
        return host.personal_review_wait(DockerCT2LPort.wait, self, identity, timeout)

    def postflight(self, identity):
        return host.personal_review_postflight(DockerCT2LPort.postflight, self, identity)

    def preflight(self, plan):""")
            compile(code, filename, "exec")
            payload = code.encode()
        sources[module] = write(filename, payload)
    scope["personal_question_reviewer"] = {"identity":REVIEWER,
        "worker_sha256":sources["scripts.personal_review_worker"]["sha256"]}


def valid_modules(value):
    return isinstance(value, dict) and value.keys() == MODULES.keys() and all(type(v) is bool for v in value.values())


def variant(modules):
    if not valid_modules(modules):
        raise ValueError("Selección de módulos inválida.")
    return f"V{1 + modules['osm'] + 2 * modules['vlm'] + 4 * modules['dialogue']:02}"


def read(path):
    return json.loads(path.read_bytes())


def binding(path):
    return {"path": str(path), "sha256": sha256(path.read_bytes()).hexdigest()}


def template_receipt(root):
    return {name: binding(root / name / "SHA256SUMS") for name in CONTROLLERS}


def template_for(permit):
    # Los permisos históricos preceden a la selección de perfil por expediente.
    if "qwen_template" not in permit:
        return TEMPLATE
    for template in (TEMPLATE, PROPOSITION_TEMPLATE, SCOPED_CLIP_TEMPLATE, WEB / "perfiles" / "proposiciones-v7",
                     VERSIONED_TEMPLATE, COVERAGE_TEMPLATE, FIRST_CONTINUITY_TEMPLATE, CONTINUITY_TEMPLATE,
                     FIRST_LITERAL_REFINEMENT_TEMPLATE, QUALIFIED_LITERAL_REFINEMENT_TEMPLATE,
                     LITERAL_REFINEMENT_TEMPLATE, *EXTERIOR_REFINEMENT_TEMPLATES,
                     FIRST_DIALOGUE_TEMPLATE, DIALOGUE_PORT_TEMPLATE, DIALOGUE_PANEL_TEMPLATE,
                     DIALOGUE_FORMAT_TEMPLATE, DIALOGUE_TEMPLATE, FIRST_VARIABLE_TEMPLATE, PILOT_VARIABLE_TEMPLATE, DIALOGUE_SIX_TEMPLATE,
                     DIALOGUE_HYBRID_TEMPLATE, FIRST_TRIPLE_DIALOGUE_TEMPLATE, DIALOGUE_VARIABLE_TEMPLATE,
                     DIALOGUE_CONTINUITY_TEMPLATE, DIALOGUE_REFERENCES_TEMPLATE, DIALOGUE_REJECTION_TEMPLATE, FIRST_CPU_PRIOR_ROUND_TEMPLATE,
                     DIALOGUE_CPU_PRIOR_ROUND_TEMPLATE, FIRST_GB10_TEMPLATE, DIALOGUE_GB10_TEMPLATE,
                     DIALOGUE_PREFAULT_TEMPLATE, DIALOGUE_BUFFER_REUSE_TEMPLATE,
                     DIALOGUE_SEMANTIC_RETRY_TEMPLATE, DIALOGUE_NORMALIZED_RETRY_FIRST_TEMPLATE,
                     DIALOGUE_NORMALIZED_RETRY_TEMPLATE, DIALOGUE_ADDITIONAL_COHORT_TEMPLATE,
                     *DIALOGUE_CONCRETE_QUESTION_TEMPLATES):
        if all((template / name / "SHA256SUMS").is_file() for name in CONTROLLERS):
            if template_receipt(template) == permit["qwen_template"]:
                return template
    raise ValueError("La plantilla Qwen del permiso difiere de sus huellas selladas.")


def bind_historical_factorial(scope):
    """Localiza los mismos bytes del ejecutor exigidos por la plantilla."""
    factorial_runtime = ROOT / "scripts/run_factorial_runtime.py"
    for item in scope["language_admission_sources"]:
        if item["path"] == str(factorial_runtime) and binding(factorial_runtime) != item:
            archived = binding(FACTORIAL_RUNTIME_ARCHIVE)
            if archived["sha256"] != item["sha256"]:
                raise ValueError("El ejecutor factorial histórico no coincide con su sello.")
            item.update(archived)


def verify_controller_sources():
    for name in CONTROLLERS:
        template = ACTIVE_TEMPLATE / name
        subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=template, check=True)
        scope = read(template / "scope.json")
        bind_historical_factorial(scope)
        dialogue = [scope["dq_launcher"]] if "dq_launcher" in scope else []
        for item in (*scope["language_admission_sources"], *dialogue):
            if binding(Path(item["path"]))["sha256"] != item["sha256"]:
                raise ValueError(f"El controlador requiere recuperar {Path(item['path']).name}.")


def seal(path, value):
    data = value if isinstance(value, bytes) else (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"El archivo sellado {path.name} ha cambiado.")
    else:
        temp = path.with_suffix("." + uuid4().hex)
        temp.write_bytes(data)
        temp.replace(path)
    return binding(path)


# Ubuntu 3.12.3-1ubuntu0.18, aarch64. Solo los paquetes personales nuevos
# emplean este intérprete. Conservar el inventario histórico completo en disco.
PERSONAL_PYTHON = "fe64b1ed12bf1c6b3fee2aa6ad1d77e57515b9771cdbc98cd97bf59272870dff"
INSTALLED_PYTHON = "1401f5c1ddd9e8f9d77622113a8d04b5f7ef57c0e3f40dd29db248a5aa91622e"
CT2L_SOURCE = "ecf5102b19fb5eca8104b5d42769c8b420b059c809929bd0d9b884debf3f5446"


def personal_interpreter():
    path = Path("/usr/bin/python3.12")
    if (path.resolve(strict=True) != path or path.stat().st_uid or path.stat().st_mode & 0o022
            or binding(path)["sha256"] != PERSONAL_PYTHON):
        raise ValueError("Se necesita verificar el intérprete de CT2L")
    return dict(path=str(path), sha256=PERSONAL_PYTHON, parent_sha256=INSTALLED_PYTHON)


def personal_runtime(source, interpreter):
    if (sha256(source).hexdigest() != CT2L_SOURCE or interpreter != personal_interpreter()):
        raise ValueError("Referencia de CT2L divergente")
    result = substitute_once(source.decode(), 'and checksum(Path(sys.executable)) == inventory["python_binary_sha256"]',
        f'and inventory["python_binary_sha256"] == "{INSTALLED_PYTHON}"\n'
        f'            and Path(sys.executable).absolute() == prefix / "bin/python"\n'
        f'            and checksum(Path(sys.executable)) == "{PERSONAL_PYTHON}"')
    compile(result, "ct2l_independent_worker.py", "exec")
    return result.encode()


def personal_dq_resources(probe, policy, assess):
    """Permitir una segunda ventana limpia antes de la primera carga de DQ."""
    import json
    from pathlib import Path
    from time import monotonic_ns

    def pressure():
        result = {}
        for line in Path("/proc/pressure/memory").read_text().splitlines():
            kind, *fields = line.split()
            result[kind] = int(dict(pair.split("=") for pair in fields)["total"])
        if set(result) != {"some", "full"}:
            raise ValueError("Telemetría PSI incompleta en la preparación de DQ")
        return result

    def report(attempt, snap, start):
        print(json.dumps(dict(event="personal_dq_resource_window", attempt=attempt,
              elapsed_ns=monotonic_ns() - start, vmstat=snap["vmstat_deltas"],
              available=snap["host_available_bytes"], psi=snap["memory_psi_avg10"],
              veto=assess(snap, policy))), flush=True)

    def valid(rows):
        if len(rows) != 5:
            return False
        return all(row["available"] >= 72 * 2**30 and row["psi"] == 0 and not row["gpu"] for row in rows)

    def quiet(a, b, allow_input):
        x, y = a["vmstat"], b["vmstat"]
        return (a["swap_used"] >= b["swap_used"] and
                0 <= y["pswpin"] - x["pswpin"] <= (16 if allow_input else 0)
                and all(x[key] == y[key] for key in ("pswpout", "oom_kill", "pgscan_direct", "pgsteal_direct")))

    start, initial = monotonic_ns(), pressure()
    first = dict(probe.snapshot())
    if not first["blocking_vmstat_deltas"]:
        return first
    report(1, first, start)
    deltas = first["blocking_vmstat_deltas"]
    rows = first["samples"]
    if (assess(first, policy) != ["active_swap_reclaim_or_oom"] or set(deltas) != {"pswpin"}
            or not 1 <= deltas["pswpin"] <= 16 or not valid(rows) or pressure() != initial
            or not 8_000_000_000 <= monotonic_ns() - start <= 12_000_000_000
            or not all(quiet(a, b, True) for a, b in zip(rows, rows[1:]))):
        return first

    start = monotonic_ns()
    second = dict(probe.snapshot())
    report(2, second, start)
    if assess(second, policy):
        return second
    tail = second["samples"]
    if (not valid(tail) or pressure() != initial or not 8_000_000_000 <= monotonic_ns() - start <= 12_000_000_000
            or not all(quiet(a, b, False) for a, b in zip([rows[-1], *tail], tail))):
        return first
    return second


def personal_dq_runtime(payload):
    parent = "8a7c554a996f83c58beabbad61a36cb4f394c49718561a897f70f57f80dfaa45"
    if sha256(payload).hexdigest() != parent:
        raise ValueError("La fuente del supervisor interno de DQ ha cambiado")
    code = substitute_once(payload.decode(), "class DQPilotRuntime:",
                           getsource(personal_dq_resources) + "\n\nclass DQPilotRuntime:")
    code = substitute_once(code, "snapshot = dict(self.probe.snapshot())",
                           "snapshot = personal_dq_resources(self.probe, self.policy, evaluate_resource_guard)")
    compile(code, "dq_pilot_gb10_runtime_v1.py", "exec")
    return code.encode()


def bind_device_files(write, permit):
    from scripts import personal_shared_gpu as gpu

    source = ROOT / "scripts/personal_shared_gpu.py"
    if (binding(source) != permit["gpu_policy"]["implementation"]
            or permit["gpu_policy"]["metadata"] != gpu.driver_metadata()):
        raise ValueError("El perfil de GPU cambió durante la preparación")
    base = BASE / "dialoguevpr-ordinary-stable-memory-r3-20261202/pgx_mount_worker.py"
    cpu = BASE / "tfg-autonomous-1204/ct2l-cpu-stage.py"
    if binding(cpu)["sha256"] != "d70182a07c35022dfdac951b9fc18a11bd5b3e7071440370ca0658ddb54aeabb":
        raise ValueError("Etapa CT2L divergente")
    stage = substitute_once(cpu.read_text(), "controlled_host(occupancy,end)",
                            "ct2l.host.personal_device.controlled_host(occupancy,end,cpu=True)")
    stage = substitute_once(stage, "occupancy.count()==0", "ct2l.host.personal_device.idle(occupancy)")
    stage = substitute_once(stage, "event, ct2l.CT2LMemoryGuard()",
                            "event, ct2l.host.personal_retrieval_guard(ct2l.CT2LMemoryGuard(), self.memory_guard)")
    module = ROOT / "scripts/ct2l_independent_worker.py"
    runtime = write(module.name, personal_runtime(module.read_bytes(), permit["personal_interpreter"]))
    stage = substitute_once(stage, "        cfg.update(entry=str(SOURCE)", f"""        runtime = {runtime!r}
        target = {str(module)!r}
        rows = [row for row in cfg["bindings"] if row["target"] == target]
        require(rows == [dict(source=target, target=target, type="file")] and
                binding(Path(runtime['path'])) == runtime, 'Verificador de CT2L divergente')
        rows[0]["source"] = runtime["path"]
        cfg.update(entry=str(SOURCE)""")
    stage = substitute_once(stage, "        require(not event.is_set() and ct2l.host.personal_device.idle(occupancy)",
        """        if event.is_set():
            verify_not_dispatched(folder, key, lease.root)
            return Terminal(**operation, status="CANCELLED", released=True, reason="Cancelada antes de lanzar CT2L")
        require(ct2l.host.personal_device.idle(occupancy)""")
    compile(stage, cpu.name, "exec")
    return dict(personal_interpreter=permit["personal_interpreter"], personal_runtime=runtime,
                gpu_policy=permit["gpu_policy"], personal_device=write(source.name, source.read_bytes()),
                personal_bootstrap=write(base.name, gpu.bootstrap(base.read_bytes())),
                personal_ct2l=write(cpu.name, stage.encode()))


def render_personal_device(server):
    server = substitute_once(server, "and passive and not event.is_set() and datetime.now(timezone.utc) < deadline",
                             "and passive and datetime.now(timezone.utc) < deadline")
    server = substitute_once(server, "            port.cancelled = event",
        """            if event.is_set():
                stability["verify_not_dispatched"](packet, actual, lease.root)
                raise StabilityVeto("Cancelada antes de lanzar Qwen")
            port.cancelled = event""")
    before = 'scope = archive["configure"]()'
    server = substitute_once(server, before, '''_gpu_source = CASE_ROOT / "personal_shared_gpu.py"
if sha256(_gpu_source.read_bytes()).hexdigest() != _header["personal_device"]["sha256"]:
    raise ValueError("Adaptador de GPU divergente")
_shared = runpy.run_path(str(_gpu_source))
scope = _shared["configure"](archive, _header, CASE_ROOT)''')
    before = 'runpy.run_path(str(bound(authorized["memory_policy"])))["install"](dq56_host_close, CASE_ROOT, authorized)'
    server = substitute_once(server, before, before + '''
personal_device = _shared["install"](dq56_host_close.host, authorized, CASE_ROOT)
controlled_host = personal_device.controlled_host
cpu_stage = runpy.run_path(str(bound(authorized["personal_ct2l"])),
    init_globals={"verify_not_dispatched": lambda *args: stability["verify_not_dispatched"](*args)})["retrieve"]''')
    server = substitute_once(server,
        "require(occupancy.count() == 0, 'El inicio personal requiere GB10 liberada')",
        '''at_start = _shared["measure"](occupancy)
                require(_shared["admitted"](at_start, personal_device.baseline, _shared["available_bytes"]()),
                        "Cambió la ocupación de GPU antes de la sesión")''')
    server = substitute_once(server, "'device_contexts':0", ''''device_contexts':at_start["contexts"],
                        "gpu_observation":at_start,"gpu_policy":authorized["gpu_policy"]''')
    return substitute_once(server, "require(occupancy.count() == 0, 'Refinamiento con GB10 ocupada')",
                           "require(personal_device.idle(occupancy), 'Refinamiento con GB10 ocupada')")


def render_personal_questions(wire, profile):
    wire = substitute_once(wire, 'controlled_host(occupancy, expires)',
                           'store.workers.stability_monitor.host.personal_device.controlled_host(occupancy, expires)')
    # El montaje se selecciona antes de sellar y verificar el paquete de la pregunta.
    marker = """        '            grouped["source"] = str(overlay["grouped_contract"])\\n'"""
    old = "1dd5e0d4d5d8fb293472405dc9f729b286df7dbbe5d8ea826a6225a7d31a307b"
    new = profile["sha256"]
    return substitute_once(wire, marker, marker + "\n" +
        f"""        '            if mounts["bootstrap_sha256"] != "{old}": raise ValueError("Montaje de pregunta divergente")\\n'
        '            mounts["bootstrap_sha256"] = "{new}"\\n'""")


def prepare(packet, start, *, origin=ORIGIN, gpu_baseline=None, development_deadline=None, development_template=None,
            development_fallback=None, development_dialogue_fixes=False, development_ct2l_projection=False,
            selected_development=False):
    packet.mkdir(mode=0o700, exist_ok=True)
    ticket = packet / "permiso-personal.json"
    if type(selected_development) is not bool:
        raise ValueError("Selección de desarrollo inválida")
    if selected_development and ticket.exists():
        raise ValueError("El perfil nuevo requiere un expediente sin permiso anterior")
    if not ticket.exists():
        now = datetime.now(timezone.utc)
        label = variant(start["modules"])
        expiry = now + timedelta(hours=3)
        latest = expiry - timedelta(minutes=10)
        source = f"Envío explícito del formulario personal {label} en 8080."
        exterior_refinement = development_template in EXTERIOR_REFINEMENT_TEMPLATES
        combined = exterior_refinement and start["modules"]["dialogue"]
        if exterior_refinement and (development_deadline is None or combined != (development_fallback is not None)):
            raise ValueError("El perfil exterior requiere una ventana y un permiso de respaldo solo si se activa DQ.")
        if development_deadline is not None:
            bounded_browser = (development_template in (DIALOGUE_OUTDOOR_INTENT, DIALOGUE_OUTDOOR_RETAINED) and label == "V05"
                               and development_fallback is not None)
            if (origin != "desarrollo-local-uds" and not (bounded_browser or exterior_refinement)) or not now < development_deadline <= expiry:
                raise ValueError("Ventana de desarrollo inválida")
            expiry = development_deadline
            latest = expiry - timedelta(minutes=5)
            source = f"Control sintético de desarrollo del flujo personal {label}."
        template = ACTIVE_TEMPLATE
        if exterior_refinement:
            template = DIALOGUE_OUTDOOR_RETAINED if combined else development_template
        elif development_template in DIALOGUE_DEVELOPMENT_LEDGER_TEMPLATES:
            if label != "V05" or development_fallback is None:
                raise ValueError("El revisor con registro requiere un expediente V05 de desarrollo.")
            template = development_template
        elif development_template is not None:
            if (development_template != DIALOGUE_CPU_PRIOR_ROUND_TEMPLATE
                    or development_deadline is None or label != "V05"):
                raise ValueError("La plantilla CPU se reserva para un expediente V05 de desarrollo preseleccionado.")
            template = development_template
            source = "Piloto de desarrollo autorizado el 11 de diciembre de 2026 para CPU tras un veto liberado en una ronda previa."
        extra = {"refinement_template": template_receipt(development_template)} if combined else {}
        if development_template is None and development_deadline is None:
            # Una selección nueva por envío. Los expedientes existentes conservan
            # su plantilla y su autoridad. Ningún testigo ni permiso factorial.
            from src.tfg_phase0.development_dialogue_profile import development_selection

            if development_fallback or selected_development or development_ct2l_projection or development_dialogue_fixes:
                raise ValueError("El perfil interactivo solo admite consultas ordinarias.")
            if gpu_baseline is not None:
                from scripts import personal_shared_gpu as gpu
                if not gpu.background(gpu_baseline):
                    raise ValueError("Línea de base de GPU inválida")
                if start["modules"]["dialogue"]:
                    extra["review_cpu_image"] = review_cpu_image()
                extra["personal_interpreter"] = personal_interpreter()
                extra["gpu_policy"] = dict(version=gpu.VERSION, baseline=gpu_baseline,
                    metadata=gpu.driver_metadata(), implementation=binding(ROOT / "scripts/personal_shared_gpu.py"))
            extra.update(ordinary_profile=ORDINARY_PROFILE, ordinary_selection=development_selection(ROOT),
                         refinement_template=template_receipt(AUTOMATIC_VISUAL_REFINEMENT_TEMPLATE),
                         memory_policy=binding(ROOT / "scripts/personal_memory_policy.py"),
                         stability_controller=binding(ROOT / "scripts/personal_8080_stability.py"))
        if selected_development:
            if development_template != AUTOMATIC_VISUAL_REFINEMENT_TEMPLATE or not exterior_refinement:
                raise ValueError("El candidato requiere la plantilla exterior de desarrollo")
            from src.tfg_phase0.development_dialogue_profile import development_selection

            template = DIALOGUE_OUTDOOR_RETAINED
            extra.update(development_selection=development_selection(ROOT),
                         refinement_template=template_receipt(development_template))
            development_dialogue_fixes = True
            development_ct2l_projection = combined
        if development_dialogue_fixes:
            if template != DIALOGUE_OUTDOOR_RETAINED or not (combined or selected_development):
                raise ValueError("Las correcciones requieren un expediente exterior de diálogo conservado.")
            extra["development_dialogue_fixes"] = True
        if development_ct2l_projection:
            if not development_dialogue_fixes:
                raise ValueError("La proyección de desarrollo requiere las correcciones de diálogo.")
            extra["development_ct2l_projection"] = True
        if development_fallback is not None:
            if ((label != "V05" and not combined) or template not in (DIALOGUE_GB10_LEDGER_TEMPLATE, *DIALOGUE_DEVELOPMENT_LEDGER_TEMPLATES) or
                    development_fallback != {"id":start["id"], "description":start["description"], "development_only":True}):
                raise ValueError("El permiso de respaldo debe coincidir con la consulta V05 de desarrollo.")
            extra["development_question_fallback"] = development_fallback
            source = (f"Control exterior de desarrollo {label} con el generador conservado en GB10 y los refinamientos seleccionados."
                      if combined else "Piloto de desarrollo para continuidad del punto 4 con DQ-Pilot GB10 y respaldo autorizado.")
        seal(ticket, {**extra, "start": start, "qwen_template": template_receipt(template), "variant": label, "branch": str(uuid4()), "origin": origin,
                      "registered_at": now.isoformat(), "deadline": expiry.isoformat(),
                      "last_new_stage": latest.isoformat(),
                      "source": source,
                      "question_reviewer": REVIEWER if start["modules"]["dialogue"] else None,
                      "campaign_authorized": False, "ground_truth_used": False})
    permit = read(ticket)
    if permit["start"] != start:
        raise ValueError("El UUID pertenece a una descripción ya sellada.")
    start = permit["start"]
    sid = start["id"]
    if "variant" in permit and permit["variant"] != variant(start["modules"]):
        raise ValueError("La variante difiere de los módulos sellados.")
    template_root = template_for(permit)
    ordinary = "ordinary_profile" in permit
    if ordinary:
        from src.tfg_phase0.development_dialogue_profile import development_selection

        if (permit["ordinary_profile"] != ORDINARY_PROFILE or permit["campaign_authorized"] is not False
                or permit["ground_truth_used"] is not False or template_root != ACTIVE_TEMPLATE
                or permit["refinement_template"] != template_receipt(AUTOMATIC_VISUAL_REFINEMENT_TEMPLATE)
                or any(k.startswith("development_") for k in permit) or not permit["stability_controller"]
                or permit["question_reviewer"] != (REVIEWER if start["modules"]["dialogue"] else None)):
            raise ValueError("Alcance de la consulta ordinaria divergente.")
    if "refinement_template" in permit:
        refinement_template = next((candidate for candidate in EXTERIOR_REFINEMENT_TEMPLATES
                                    if all((candidate / name / "SHA256SUMS").is_file() for name in CONTROLLERS)
                                    and template_receipt(candidate) == permit["refinement_template"]), None)
        if template_root != DIALOGUE_OUTDOOR_RETAINED or refinement_template is None:
            raise ValueError("El refinamiento exterior difiere de los manifiestos del permiso.")
    for name in CONTROLLERS:
        template = template_root / name
        dest = packet / name
        if (dest / "SHA256SUMS").is_file():
            subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=dest, check=True)
            if read(dest / "start-request.json") != start:
                raise ValueError("El controlador sellado pertenece a otro envío.")
            continue
        subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=template, check=True)
        for child in ("expanded/sessions", "history/sessions", "native-dispatch", "question-work"):
            (dest / child).mkdir(parents=True, exist_ok=True)
        scope = read(template / "scope.json")
        bind_historical_factorial(scope)
        if "refinement_template" in permit:
            refiner = refinement_template / name
            subprocess.run(["sha256sum", "--quiet", "--strict", "-c", "SHA256SUMS"], cwd=refiner, check=True)
            sources = read(refiner / "scope.json")["historical_sources"]
            optional = tuple(module for module in ("src.tfg_phase0.osm_park_areas",) if module in sources)
            if refinement_template == AUTOMATIC_VISUAL_REFINEMENT_TEMPLATE:
                optional += AUTOMATIC_VISUAL_MODULES
                scope["automatic_visual_grounding"] = start["modules"]["vlm"]
            for module in (*EXTERIOR_REFINEMENT_MODULES, *optional, "backend.atlas_api.dialogue_refinement"):
                item = sources[module]
                if binding(Path(item["path"])) != item:
                    raise ValueError("Una fuente del refinamiento difiere del perfil comprobado.")
                scope["historical_sources"][module] = item
        protocol = read(template / "protocol.json")
        if scope.get("automatic_visual_grounding") is True:
            protocol["expected_profile"]["vlm_max_views"] = 2
        decoder = read(template / "decoder-scope.json")
        dates = {key: permit[key] for key in ("registered_at", "deadline")}
        desc_hash = sha256(start["description"].encode()).hexdigest()
        parent = packet / CONTROLLERS[0]
        scope.update(**dates, last_new_stage=permit["last_new_stage"], parent=binding(template / "scope.json"),
                     authority_source=binding(ticket), preselection=binding(ticket),
                     source_case_preselection=binding(ticket), authorization_reference=permit["source"])
        slot, = scope["slots"]
        slot.update(id=sid, description=start["description"], description_sha256=desc_hash, modules=start["modules"])
        protocol.update(**dates, session=sid, preselection=binding(ticket))
        if "variant" in permit:
            slot["name"] = "PERSONAL-" + permit["variant"]
            protocol.update(variant=permit["variant"], modules=start["modules"])
        files = []
        def write(filename, value):
            if ordinary and filename == "qwen-functional/src/tfg_phase0/qwen_fidelity_constrained.py":
                value = ordinary_qwen_format(value)
            if ordinary and start["modules"]["dialogue"]:
                value = ordinary_question_source(filename, value)
            path = dest / filename
            path.parent.mkdir(parents=True, exist_ok=True)
            files.append(filename)
            return seal(path, value)
        def relocated(filename):
            return (template / filename).read_text().replace(str(template), str(dest))

        write("start-request.json", start)
        write("expanded/active-gallery", (template / "expanded/active-gallery").read_bytes())
        rebind = None
        if ordinary:
            from scripts.personal_dialogue_functional_fixes import bind_sources

            if permit["ordinary_selection"] != development_selection(ROOT):
                raise ValueError("La selección exterior ha cambiado desde la admisión.")
            rebind = bind_sources(scope, decoder, write, parallel_verification=True, semantic_targets=True)
            if "qwen-functional/src/tfg_phase0/qwen_fidelity_constrained.py" not in files:
                raise ValueError("No se vinculó la gramática de salida de Qwen.")
            protocol["ordinary_json_spacing"] = scope["ordinary_json_spacing"] = "compact-v1"
            if start["modules"]["dialogue"]:
                bind_ordinary_panel(scope, write)
                protocol["ordinary_exterior_sha256"] = EXTERIOR_SHA256
                protocol["ordinary_question_policy"] = scope["ordinary_question_policy"] = "dq-atributos-exteriores-v1"
            scope["ordinary_profile"] = protocol["ordinary_profile"] = ORDINARY_PROFILE
            policy = ROOT / "scripts/personal_memory_policy.py"
            if binding(policy) != permit["memory_policy"]:
                raise ValueError("La política de memoria difiere de la admisión.")
            scope["memory_policy"] = write(policy.name, policy.read_bytes())
            if scope["memory_policy"]["sha256"] != permit["memory_policy"]["sha256"]:
                raise ValueError("La copia de la política de memoria ha cambiado.")
            protocol["memory_policy"] = scope["memory_policy"]
            if "gpu_policy" in permit:
                items = bind_device_files(write, permit)
                scope.update(items)
                protocol.update(items)
            # Incluso ante una abstención, volver a calcular CT2L sobre las 1.671 filas.
            scope["projection_rounds"] = []
            protocol["qwen_profile"] = scope["qwen_profile"]
        elif permit.get("development_dialogue_fixes") is True:
            if template_root != DIALOGUE_OUTDOOR_RETAINED or "refinement_template" not in permit:
                raise ValueError("El permiso de corrección difiere del perfil de diálogo conservado.")
            from scripts.personal_dialogue_functional_fixes import bind_sources

            if "development_selection" in permit:
                from src.tfg_phase0.development_dialogue_profile import development_selection

                recipe = development_selection(ROOT)
                if (permit["development_selection"] != recipe or permit["campaign_authorized"] is not False
                        or permit["ground_truth_used"] is not False
                        or refinement_template != AUTOMATIC_VISUAL_REFINEMENT_TEMPLATE
                        or bool(permit.get("development_ct2l_projection")) != start["modules"]["dialogue"]
                        or bool(permit.get("development_question_fallback")) != start["modules"]["dialogue"]):
                    raise ValueError("La selección exterior no coincide con el permiso de desarrollo")
                rebind = bind_sources(scope, decoder, write, parallel_verification=True, semantic_targets=True)
                protocol["development_selection"] = scope["development_selection"] = recipe
            else:
                rebind = bind_sources(scope, decoder, write)
            protocol["qwen_profile"] = scope["qwen_profile"]
            if permit.get("development_ct2l_projection") is True:
                from scripts.personal_ct2l_exact_rounds import render

                projection = Path(scope["ct2l_exact_projection"]["path"])
                if binding(projection) != scope["ct2l_exact_projection"]:
                    raise ValueError("La proyección histórica CT2L ha cambiado.")
                updated = render(projection.read_text(), substitute_once)
                compile(updated, projection.name, "exec")
                scope["ct2l_exact_projection"] = write(projection.name, updated.encode())
                scope["projection_rounds"] = [1, 2, 3]
        for field, filename in (("candidate_preparer", "qwen-preparador-candidato.py"),
                                ("candidate_worker", "pgx_native_qwen_candidato.py")):
            contents = relocated(filename)
            if rebind is not None:
                contents = rebind(filename, contents)
            scope["qwen_mlp_candidate"][field] = write(filename, contents.encode())

        if name == CONTROLLERS[1]:
            branch = read(template / "permiso-rama.json")
            branch.update(scope={"session_id": permit["branch"], "source_session_id": sid, "original_sha256": desc_hash},
                          parent=binding(parent / "scope.json"), parent_permission=binding(ticket),
                          last_new_stage=permit["last_new_stage"], deadline=permit["deadline"],
                          authorization="Confirmación expresa ES/EN en el navegador para este expediente privado.")
            if "variant" in permit:
                branch["scope"]["modules"] = start["modules"]
            manual = write("permiso-rama.json", branch)
            scope.update(personal_review=manual, authority_source=manual, parent=binding(parent / "scope.json"))
            protocol.update(personal_review=manual, parent=binding(parent / "protocol.json"))
            for module in scope["manual_modules"]:
                filename = module.split(".")[-1] + ".py"
                source = template / filename
                if "variant" in permit and module == "backend.atlas_api.dialogue_personal_branch":
                    source = ROOT / "backend/atlas_api" / filename
                scope["manual_modules"][module] = write(filename, source.read_bytes())
        automatic = permit.get("question_reviewer") == REVIEWER and start["modules"]["dialogue"]
        fallback = automatic and name == CONTROLLERS[0] and permit.get("development_question_fallback")
        if fallback:
            scope["development_question_fallback"] = fallback
            scope["historical_sources"]["scripts.personal_dq_fallback"] = write(
                "personal_dq_fallback.py", (ROOT / "scripts/personal_dq_fallback.py").read_bytes())
        if automatic:
            if ordinary and "review_cpu_image" in permit:
                scope["review_cpu_image"] = protocol["review_cpu_image"] = permit["review_cpu_image"]
            bind_question_reviewer(scope, write)
            protocol["personal_question_reviewer"] = scope["personal_question_reviewer"]
        if ordinary and "gpu_policy" in permit and start["modules"]["dialogue"]:
            parent = Path(decoder["runtime"]["path"])
            if binding(parent) != decoder["runtime"] or parent.name != "dq_pilot_gb10_runtime_v1.py":
                raise ValueError("Sonda de carga DQ no verificada")
            decoder["parent_runtime"] = decoder["runtime"]
            decoder["runtime"] = write(parent.name, personal_dq_runtime(parent.read_bytes()))
            scope["personal_dq_runtime"] = protocol["personal_dq_runtime"] = decoder["runtime"]
        scope["predeclared_protocol"] = write("protocol.json", protocol)
        decoder.update(parent=write("scope.json", scope), deadline=permit["deadline"], session_id=sid)
        new_decoder = write("decoder-scope.json", decoder)
        old_hash = binding(template / "decoder-scope.json")["sha256"]
        wire = relocated("wire-questions.py")
        if ordinary:
            wire = bind_ordinary_dispatch(wire)
            if "gpu_policy" in permit and start["modules"]["dialogue"]:
                wire = render_personal_questions(wire, scope["personal_bootstrap"])
        if wire.count(old_hash) != 1:
            raise ValueError("La fuente del decodificador ha cambiado.")
        write("wire-questions.py", wire.replace(old_hash, new_decoder["sha256"]).encode())
        server = relocated("serve.py")
        if ordinary:
            server = substitute_once(server, 'cpu_stage = _ct2l["with_e3_projection"](cpu_stage, allow_e2=True)',
                'require(authorized["projection_rounds"] == [], "La consulta requiere recuperación nativa")')
            marker = 'from scripts import pgx_native_dq, dq56_host_close'
            server = substitute_once(server, marker, marker + '\n'
                'runpy.run_path(str(bound(authorized["memory_policy"])))["install"](dq56_host_close, CASE_ROOT, authorized)')
            # Reintentar solo la medición sin claim, bajo la caducidad original.
            server = substitute_once(server, "event, port.output.parent):",
                "event, port.output.parent, window_attempts=4, wait_until=deadline):")
            if start["modules"]["dialogue"] and start["modules"]["vlm"]:
                marker = '        return original_refinement(self, operation,'
                server = substitute_once(server, marker,
                    '        if expected["component"] == "qwen3_vl_final":\n'
                    '            advice = stability["prepare_headroom"](lease_root, before_visual=True)\n'
                    '            if advice is not None:\n'
                    '                write_once(directory / "paginas-inactivas.json", advice)\n' + marker)
            server = substitute_once(server, "terminal = supervisor.reconcile(expected, output=port.output)",
                'terminal = stability["reconcile_text"](supervisor, expected, plan, terminal, port.output)')
        if "stability_controller" in permit:
            helper = ROOT / "scripts/personal_8080_stability.py"
            if template_root != ACTIVE_TEMPLATE or binding(helper) != permit["stability_controller"]:
                raise ValueError("El control de estabilidad difiere del permiso personal.")
            write(helper.name, helper.read_bytes())
            server = substitute_once(server, "class ScopedStore(ExpansionSessions):",
                'stability = runpy.run_path(str(CASE_ROOT / "personal_8080_stability.py"))\n\n'
                "class ScopedStore(ExpansionSessions):")
            server = substitute_once(server, "raise Conflict('La ventana de estabilidad todavía está madurando.')",
                'raise stability["wait_error"](self.workers.stability_monitor)')
            server = substitute_once(server, "return original_refinement(self, operation,",
                'return stability["supervised_refinement"](original_refinement, self, operation,')
            compile(server, "serve.py", "exec")
        if ("refinement_template" in permit and refinement_template == AUTOMATIC_VISUAL_REFINEMENT_TEMPLATE
                and scope["automatic_visual_grounding"]):
            factory = "ScopedStore" if name == CONTROLLERS[0] else "ConfirmedStore"
            call = f"app = create_app(poll_dialogue_approvals=True, expanded_store_factory={factory}"
            server = substitute_once(server, call + ")", call + ", automatic_visual_grounding=True)")
        if automatic:
            server = substitute_once(server, "class ScopedStore(ExpansionSessions):",
                "from backend.atlas_api.dialogue_personal_question_review import PersonalQuestionReview\n\n"
                "class ScopedStore(PersonalQuestionReview, ExpansionSessions):")
        if fallback:
            server = substitute_once(server, "class ScopedStore(PersonalQuestionReview, ExpansionSessions):",
                "from scripts.personal_dq_fallback import DevelopmentQuestionFallback\n\n"
                "class ScopedStore(DevelopmentQuestionFallback, PersonalQuestionReview, ExpansionSessions):")
        # La consulta interactiva conserva el cliente acotado y la caché del
        # servicio. Únicamente la selección de ensayo está limitada al disco.
        if "development_selection" in permit:
            # La caché cotejada y las auditorías de exterior siguen activas.
            # El perfil seleccionado no adquiere fotografías por red. Aplicar
            # esta restricción antes del único sellado de ambos controladores.
            marker = "    def __init__(self, path, workers, *args, **kwargs):\n"
            server = substitute_once(server, marker, marker +
                "        if workers.acquisition is not None:\n"
                "            workers.acquisition.client = None\n")
            compile(server, "serve.py", "exec")
        if ordinary and "gpu_policy" in permit:
            server = render_personal_device(server)
            compile(server, "serve.py", "exec")
        write("serve.py", server.encode())
        for filename in ("arrancar.sh", "review-question.py"):
            write(filename, relocated(filename).encode())
        seal(dest / "SHA256SUMS", "".join(f"{binding(dest / f)['sha256']}  {f}\n" for f in files).encode())
    return permit


def launch(packet, name):
    case = packet / name
    # El lanzador coteja las huellas, la configuración efectiva y el presupuesto de vida.
    with (case / "arranque.log").open("a") as log:
        subprocess.run(["bash", case / "arrancar.sh", case], check=True, cwd=ROOT,
                       stdout=log, stderr=subprocess.STDOUT, timeout=60)

