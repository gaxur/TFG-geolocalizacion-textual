"""Prepara una comparación reversible de DQ-Pilot sobre una Q1 sintética liberada."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
DEVELOPMENT = ROOT / ".runtime/mvp-general-development"
ARCHIVE = DEVELOPMENT / "punto4-cierre-conservado-1211"
TOOLS = DEVELOPMENT / "punto4-seleccion-1211/contraste-en"
COHORT = ROOT / "fases/05_experimentos/DialogueVPR/COHORTE_SINTETICA_PUNTO_4.json"
TRANSLATED = {
    "centro-cruce": "I am on a corner. To my left there is a narrow street. In front of me I see a building with balconies.",
}


def read(path):
    return json.loads(path.read_bytes())


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"El anclaje del código archivado ha cambiado: {old!r}")
    return source.replace(old, new, 1)


def native_runtime(source, feedback=""):
    # Los ordinales del mensaje son consecutivos. Los identificadores de los
    # JPEG conservan su vínculo con el candidato, incluso si hay huecos.
    opening = source.index("def concise_request_messages(request):\n")
    following = source.index("def load_and_validate_request(", opening)
    function = '''def concise_request_messages(request):
    from research.dq_pilot_zero_shot_v1 import build_native_messages

    rows = request["images"]
    if len(rows) != 4 or len({row["sha256"] for row in rows}) != 4:
        raise ValueError("El contraste nativo requiere cuatro fotografías distintas")
    native = build_native_messages(image_refs=["I1", "I2", "I3", "I4"],
                                   dialogue_history=request["history"]["native_text"])
    system, user = native["messages"]
    system["content"] += ("Ask the final question in Spanish about one stable detail visible outdoors "
                          "from the witness's position. Candidate views are hypotheses. "
                          "Address the witness directly and avoid references to the photos.")
    native["system_prompt_sha256"] = sha256_bytes(system["content"].encode())
    feedback = FEEDBACK
    if feedback:
        user["content"][0]["text"] += "\\n" + feedback
        native["instruction_sha256"] = sha256_bytes(user["content"][0]["text"].encode())
    images = [item for item in user["content"] if item["type"] == "image"]
    for item, row in zip(images, rows, strict=True):
        item["image_ref"] = row["image_ref"]
    native["observer_context_version"] = request["observer_context_version"]
    return native


'''
    source = source[:opening] + function.replace("FEEDBACK", repr(feedback)) + source[following:]
    masking = source.index('            if ats_cuda or recovery.get("version") == "dq-flexible-admission-v11-variable-panel":')
    next_step = source.index("        on_model_generate =", masking)
    return source[:masking] + source[next_step:]


def prepare(name, destination):
    cohort = read(COHORT)
    scene, = (row for row in cohort["escenas"] if row["id"] == name)
    if cohort["ground_truth"] is not None or cohort["fotografias_testigo"]:
        raise ValueError("La comparación solo admite la cohorte sintética sin fotografías testigo")
    sid = read(ARCHIVE / "inicios.json")[name]
    case = DEVELOPMENT / f"consulta-personal-8080-{sid}/personal-referentes"
    pending, = (case / f"question-work/{sid}/dq-q1-slot1/packets").glob("*/pending.json")
    packet = pending.parent / "packet"
    request = read(packet / "request.json")
    if request["history"]["native_text"] != "Witness: " + scene["descripcion"]:
        raise ValueError("El literal archivado difiere de la preselección")
    ranked = read(packet / "panel.json")["candidates"]
    ranks = {row["candidate_ref"]: index for index, row in enumerate(ranked, 1)}
    images = [{**{key: row[key] for key in ("candidate_ref", "image_ref", "sha256")},
               "rank": ranks[row["candidate_ref"]]} for row in request["images"]]
    if (len(ranked) != 10 or len(images) < 4 or len({row["sha256"] for row in images}) != len(images)
            or [row["rank"] for row in images] != sorted(row["rank"] for row in images)):
        raise ValueError("El panel archivado debe ser el prefijo elegible del Top-10 original")
    for row in request["images"]:
        if fingerprint(packet / row["logical_path"]) != row["sha256"]:
            raise ValueError("JPEG archivado divergente")

    runtime = read(case / "decoder-scope.json")["runtime"]
    upstream = Path(runtime["path"])
    if fingerprint(upstream) != runtime["sha256"]:
        raise ValueError("El runtime conservado ha cambiado")
    measure = (TOOLS / "medir.py").read_text()
    original_translation = measure[measure.index('    translated = '):measure.index('    prompt = runtime.')]
    runner = (TOOLS / "inferir.py").read_text()
    runner = replace_once(runner, 'assert decision["terminal"]["status"] == "SUCCEEDED"',
                          'assert decision["terminal"]["status"] in {"SUCCEEDED", "FAILED"}')
    runner = replace_once(runner, "Cotejo autorizado de cobertura y memoria del punto 4.",
                          "Comparación sintética autorizada de DialogueVPR del 12 de diciembre de 2026.")
    runner = replace_once(runner, 'assert not sys.argv[4:] or cpu_mode or keep_verified_pages',
                          'assert not sys.argv[4:]  # La comparación solo admite GB10.')
    reference = {"case": name, "source": str(pending.relative_to(ROOT)), "source_sha256": fingerprint(pending),
                 "ranking_sha256": fingerprint(packet / "ranking.json"), "top10": ranked,
                 "visual_inputs": {"A": images, "B": images[:4], "C": images[:4]}}
    if name in TRANSLATED:
        reference["visual_inputs"]["D"] = images[:4]
    destination.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination) as tmp:
        staging = Path(tmp)
        for arm in ("B", "C", "D"):
            if arm not in reference["visual_inputs"]:
                continue
            profile = staging / arm
            profile.mkdir(mode=0o700)
            translation = ('' if arm != "D" else
                           f'    translated = {"Witness: " + TRANSLATED[name]!r}\n'
                           '    reduced["history"].update(native_text=translated, sha256=sha256(translated.encode()).hexdigest())\n')
            (profile / "medir.py").write_text(replace_once(measure, original_translation, translation))
            (profile / "inferir.py").write_text(runner)
            if arm != "B":
                code = native_runtime(upstream.read_text())
                compile(code, upstream.name, "exec")
                (profile / upstream.name).write_text(code)
        (staging / "comparacion.json").write_text(json.dumps(reference, ensure_ascii=False, indent=2) + "\n")
        if any((destination / path.name).exists() for path in staging.iterdir()):
            raise ValueError("La comparación ya tiene un expediente sellado")
        for path in staging.iterdir():
            path.rename(destination / path.name)
    print(pending)


def prepare_followup(destination, arm, feedback):
    control = read(destination / "comparacion.json")
    previous_arm = "C" if arm == "E2" else "E2"
    previous = destination / previous_arm / "calificacion-4"
    previous_result = read(previous / "resultado.json")
    key = previous_result["operation_sha256"]
    decision = read(previous / "packets" / key / "execution/host-decision.json")
    if previous_result["native_status"] != "FAILED" or decision["decision"] != "REJECT":
        raise ValueError("El contraste solo repite tras un rechazo semántico registrado")
    release = Path(previous_result["release"]["path"])
    if fingerprint(release) != previous_result["release"]["sha256"] or read(release)["cgroup_state"] != "removed":
        raise ValueError("El intento anterior debe acreditar su liberación")
    sid = read(ARCHIVE / "inicios.json")[control["case"]]
    reference = DEVELOPMENT / f"consulta-personal-8080-{sid}/personal-referentes/decoder-scope.json"
    runtime = read(reference)["runtime"]
    source = Path(runtime["path"])
    if fingerprint(source) != runtime["sha256"]:
        raise ValueError("El runtime conservado ha cambiado")
    code = native_runtime(source.read_text(), feedback)
    compile(code, source.name, "exec")
    profile = destination / arm
    profile.mkdir(mode=0o700)
    (profile / source.name).write_text(code)
    for name in ("medir.py", "inferir.py"):
        (profile / name).write_bytes((destination / "C" / name).read_bytes())
    (profile / "orientacion.json").write_text(json.dumps({
        "previous_dispatch": key, "previous_reason": decision["reason_codes"], "instruction": feedback,
        "attempt": int(arm[-1]), "generation": "guided" if arm == "E2" else "alternative",
    }, ensure_ascii=False, indent=2) + "\n")
    print(ROOT / control["source"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=tuple(read(ARCHIVE / "inicios.json")))
    parser.add_argument("destination", type=Path)
    parser.add_argument("--followup", choices=("E2", "E3"))
    parser.add_argument("--feedback")
    args = parser.parse_args()
    destination = args.destination.resolve()
    if destination.parent != DEVELOPMENT:
        parser.error("El expediente debe estar directamente bajo el directorio de desarrollo")
    if args.followup:
        if not args.feedback or read(destination / "comparacion.json")["case"] != args.case:
            parser.error("El reintento requiere el mismo caso y un motivo concreto")
        prepare_followup(destination, args.followup, args.feedback)
    else:
        prepare(args.case, destination)
