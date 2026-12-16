"""Contraste sin despacho de dos rondas DQ en desarrollo.

El cálculo de identidad no lee la respuesta del destino. La proyección permanece
fuera de los controladores y nunca produce un terminal, un permiso o una admisión.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from uuid import UUID

from research.dq_pilot_flexible_v1 import project_flexible_round
from src.tfg_phase0.dialogue_text_blocks import digest, text_digest


class Mismatch(ValueError):
    """El cálculo requiere una ejecución independiente."""


def check(ok, field):
    if not ok:
        raise Mismatch(field)


def read(path):
    check(not path.is_symlink() and path.is_file(), "fichero sin vínculo verificable")
    return json.loads(path.read_bytes())


def binding(path, wanted):
    check(path.is_file() and not path.is_symlink(), "falta un archivo regular")
    data = path.read_bytes()
    check(sha256(data).hexdigest() == wanted, f"huella de {path.name}")
    return data


def without(obj, *fields):
    check(set(fields) <= obj.keys(), "campo de identidad ausente")
    return {k: v for k, v in obj.items() if k not in fields}


def strong_request(request, sid, expected):
    round_id = request["round_index"]
    check(type(round_id) is int and 0 <= round_id <= 2, "ronda")
    check(request["session_id"] == expected["session_id"] and
          request["query_id"] == f"{sid}-E{round_id}", "consulta")
    check(request["request_id"] == "dq-pilot13-round-request-sha256-" +
          digest(without(request, "request_id")), "identidad de solicitud")
    generation = request["generation"]
    check(generation["do_sample"] is False and generation["num_beams"] == 1
          and generation["automatic_retries"] == generation["fallbacks"] == 0, "muestreo")
    check(request["question_recovery"]["version"] == "dq-flexible-admission-v11-variable-panel",
          "política de diálogo")
    return without(request, "session_id", "query_id", "request_id")


def check_receipt(native, decision, lease, execution, release, expected):
    op = digest(expected)
    check(native == decision["terminal"] and native["status"] == "SUCCEEDED", "terminal")
    check(native["result"]["status"] == "generated" and native["ground_truth_used"] is False
          and native["result"]["ground_truth_used"] is False, "estado de generación")
    check(native["component"] == "dq_pilot" and native["mode"] == "real", "origen")
    for field in ("component", "stage", "operation_id", "configuration_sha256", "input_sha256",
                  "session_id", "mode", "model_revision"):
        check(native[field] == expected[field], f"terminal {field}")
    check(lease == release["lease"] and lease["lease_id"] == execution["lease_id"]
          and execution["execution_id"] == release["execution_id"] == native["process"]["execution_id"]
          and release["cgroup_state"] == "removed" and release["terminal_sha256"] == digest(native),
          "liberación")
    for field in ("operation_id", "session_id", "component", "mode"):
        check(lease[field] == expected[field], f"reserva {field}")
    check(all(native["release"][k] is True for k in (
        "verified", "policy_compliant", "worker_released", "cuda_released")), "recursos")
    post = decision["postflight"]
    check(post["lease_operation_sha256"] == op == native["operation_sha256"] == lease["operation_sha256"],
          "operación")
    check(digest(post) == native["evidence"]["postflight_sha256"] == release["postflight_sha256"]
          and post["policy_sha256"] == expected["policy_sha256"] == native["release"]["policy_sha256"]
          and post["cuda_pids"] == [] and post["stop_reason"] is None and post["timed_out"] is False
          and post["process"]["oom_killed"] is False and all(post[k] is True for k in (
              "worker_close_verified", "resource_release_verified", "exclusive_lease_verified",
              "policy_compliant")), "postflight")


def retrieval_identity(state, index, input_data):
    by_round = {w["operation"]["round"]: w for w in state["workers"]
                if w["operation"]["stage"] == "retrieval"}
    current = by_round[index]
    check(current["status"] == "SUCCEEDED" and current["terminal"]["released"] is True,
          "recuperación no liberada")
    telemetry = current["terminal"]["telemetry"]
    if proof := telemetry.get("ct2l_projection"):
        check(proof["sha256"] == digest(without(proof, "sha256")) == input_data["ct2l_terminal_sha256"]
              and proof["ground_truth_used"] is False
              and proof["new_native_launches"] == proof["new_model_forwards"] == 0
              and proof["destination"]["operation"] == current["operation"], "proyección de CT2L")
        origin = proof["origin"]["operation"]
        check(origin["round"] < index and by_round[origin["round"]]["operation"] == origin, "ronda fuente")
        prior = by_round[origin["round"]]["terminal"]
        telemetry = prior["telemetry"]
        check(current["terminal"]["result"] == prior["result"]
              and proof["origin"]["terminal_sha256"] == digest(telemetry["supervisor_terminal"])
              and proof["live_assets_sha256"] == telemetry["ct2l_asset_continuity"]["assets_sha256"],
              "linaje CT2L")
    else:
        check(digest(telemetry["supervisor_terminal"]) == input_data["ct2l_terminal_sha256"], "CT2L")
    native = telemetry["supervisor_terminal"]
    check(native["ground_truth_used"] is False and native["release_verified"] is True, "terminal CT2L")
    return {k: native[k] for k in ("ranking_sha256", "runtime_profile")}


@dataclass(frozen=True)
class Packet:
    directory: Path
    lease_root: Path
    expected: dict
    signature: str
    slot: int
    panel_size: int


def inspect(directory, lease_root, *, projected_prior=None):
    """Verifica el material de entrada sin leer la inferencia de ese intento."""
    folder = Path(directory)
    attempt = folder.parents[1]
    sid = attempt.parent.name
    case = attempt.parents[2]
    match = re.fullmatch(r"dq-q([123])-slot([123])", attempt.name)
    check(match and str(UUID(sid)) == sid and folder.parent.name == "packets"
          and attempt.parent.parent.name == "question-work" and case.name == "personal-referentes",
          "estructura")
    index, slot = int(match[1]) - 1, int(match[2])
    scope = read(case / "scope.json")
    check(scope["ground_truth_used"] is False and scope["campaign_authorized"] is False,
          "custodia")
    state = read(case / "expanded/sessions" / f"{sid}.json")
    check(state["visual_profile"] == "B_adaptive" and state["question_maximum_attempts"] == 3
          and state["reserve_size"] == 50 and scope["question_policy"] == state["question_policy"],
          "perfil")
    pending = read(folder / "pending.json")
    check(set(pending) == {"expected", "plan"}, "paquete")
    expected, plan = pending["expected"], pending["plan"]
    inp = expected["input"]
    req = inp["request"]
    op, session = expected["operation_id"], expected["session_id"]
    check(str(UUID(op)) == op and session == "dq-dev-b-flexible-" + op
          and plan["container_name"] == "atlas-dq53-" + op and inp["pgx_session_id"] == sid,
          "identidad de operación")
    check(digest(expected) == folder.name == plan["operation_sha256"]
          and digest(inp) == expected["input_sha256"] == plan["input_sha256"], "sellado")
    check(expected["component"] == "dq_pilot" and expected["ground_truth_used"] is False
          and expected["mode"] == "real" and plan["execution_variant"] == "gb10_ats_sequential"
          and plan["maximum_launches"] == 1 and plan["retries"] == 0, "perfil de ejecución")
    for field in ("stage", "operation_id", "configuration_sha256", "session_id",
                  "policy_sha256", "mode", "model_revision"):
        check(expected[field] == plan[field], f"plan {field}")
    check(req["round_index"] == index and expected["stage"] == f"E{index}", "etapa")
    request_core = strong_request(req, sid, expected)
    files = plan["files"]
    packet = folder / "packet"

    def material(name, filename):
        return json.loads(binding(packet / filename, files[name]))

    check(inp["request_sha256"] == plan["request_sha256"] == files["request"]
          and req == material("request", "request.json"), "petición")
    check(text_digest(state["description"]) == inp["description_sha256"]
          and state["queries"][index]["text"] == req["accumulated_description"]
          and text_digest(req["accumulated_description"]) == inp["accumulated_description_sha256"],
          "contexto")
    prior = material("prior", "prior-run.json")
    target = material("host_target", "host-target.json")
    lineage = material("lineage", "lineage.json")
    processor = material("processor", "processor.json")
    check(prior["operation_sha256"] == folder.name and prior["approved"] is False
          and Path(target["packet"]) == packet and Path(target["output"]) == folder / "execution"
          and processor["request_sha256"] == files["request"] and all(
              lineage[k] == inp[k] for k in lineage), "linaje de archivos")
    panel = material("panel", "panel.json")
    check(panel["ground_truth_used"] is False and digest(panel) == inp["panel_sha256"]
          == req["source_panel_sha256"] == plan["panel_sha256"] and
          digest({"session_id": session, "panel": panel}) == inp["panel_envelope_sha256"], "panel")
    for name in ("reserve", "ranking"):
        check(digest(material(name, f"{name}.json")) == inp[f"{name}_sha256"] ==
              plan[f"{name}_sha256"], name)
    check(req["source_ranking_sha256"] == inp["ranking_sha256"], "ranking")
    view = state["panels"][index]
    check(len(panel["images"]) == len(req["images"]) == len(view["images"]) > 0, "cobertura")
    seen = set()
    for image, item, source in zip(req["images"], panel["images"], view["images"]):
        ref = image["image_ref"]
        check(ref not in seen and re.fullmatch(r"I(?:[1-9]|10)", ref)
              and source["logical_path"] == ref + ".jpg" and image["candidate_ref"] == item["candidate_ref"],
              "referente de fotografía")
        seen.add(ref)
        path = f"media/{ref}.jpg"
        check(image["logical_path"] == path and image["image_ref"] == item["image_ref"]
              and item["image_id"] == source["image_id"] and
              image["sha256"] == item["sha256"] == source["sha256"], "orden de fotografías")
        check(len(binding(packet / path, image["sha256"])) == image["size_bytes"] ==
              item["size_bytes"] == source["size_bytes"], "tamaño de fotografía")
    retries = [r["attempt"] for r in state["question_recoveries"].get(str(index), [])]
    origins = retries + [w for w in state["workers"] if w["operation"]["stage"] == "question"
                         and w["operation"]["round"] == index]
    check(len(origins) >= slot and origins[slot - 1]["operation"]["operation_id"] == op, "posición")
    variable = ["lineage", "prior", "host_target", "processor", "request"]
    if slot == 3:
        # El tercer intento depende de dos cierres previos. Una incidencia técnica
        # y un veto de contenido no son el mismo antecedente.
        parent = json.loads(binding(attempt / "contingency-recovery.json", files["contingency_parent"]))
        check(len(parent["previous"]) == 2, "antecedentes")
        for pos, entry in enumerate(parent["previous"]):
            check(entry["status"] == retries[pos]["status"] == "SUCCEEDED", "antecedente no generativo")
            expected_path = attempt.parent / f"dq-q{index+1}-slot{pos+1}" / "native.json"
            previous_operation = retries[pos]["operation"]["operation_id"]
            if "projection" in entry:
                check(projected_prior is not None, "requiere comprobación de la procedencia")
                expected_path, previous_operation = projected_prior(entry, expected_path.parent, retries[pos])
            check(expected_path == Path(entry["terminal"]["path"]), "ruta del antecedente")
            native = json.loads(binding(expected_path, entry["terminal"]["sha256"]))
            check(native["status"] == entry["status"] and
                  native["operation_id"] == previous_operation, "terminal previo")
            for key in ("release", "review_release"):
                if not entry.get(key):
                    check(key == "review_release" and "receipt_sha256" not in
                          retries[pos].get("question_review", {}), "revisión previa")
                    continue
                prev = Path(entry[key]["path"])
                check(prev.parent == lease_root and re.fullmatch("[a-f0-9]{64}\\.release\\.json", prev.name),
                      "ruta de la liberación")
                release = json.loads(binding(prev, entry[key]["sha256"]))
                check(release["cgroup_state"] == "removed" and
                      (key == "review_release" or digest(native) == release["terminal_sha256"]),
                      "liberación previa")
        variable.append("contingency_parent")
    else:
        check("contingency_parent" not in files, "contingencia imprevista")
    identity = {
        "step": [index, slot], "profile": state["question_policy"],
        "history": state["turns"][:index], "panel": without(view, "media_directory"),
        "retrieval": retrieval_identity(state, index, inp), "request": request_core,
        "expected": without(expected, "operation_id", "input", "input_sha256", "session_id"),
        "input": without(inp, "ct2l_terminal_sha256", "panel_envelope_sha256", "pgx_session_id",
                         "request", "request_sha256"),
        "plan": without(plan, "input_sha256", "operation_id", "operation_sha256", "request_sha256",
                        "session_id", "container_name", "files"),
        "files": without(files, *variable), "prior": without(prior, "operation_sha256"),
        "target": without(target, "output", "packet"), "lineage": without(lineage, "ct2l_terminal_sha256"),
        "processor": without(processor, "request_sha256"),
    }
    return Packet(folder, lease_root, expected, digest(identity), slot, len(req["images"]))


def released(source):
    folder, lease = source.directory, source.lease_root
    work = folder.parents[1]
    decision = read(work / "native-state" / folder.name / "decision.json")
    native = read(work / "native.json")
    check_receipt(native, decision, *(read(lease / f"{folder.name}.{suffix}.json")
                  for suffix in ("claim", "execution", "release")), source.expected)
    result = native["result"]
    private = json.loads(binding(folder / "execution/private/native-output.json",
                                 result["private_output_sha256"]))
    inp = source.expected["input"]
    check(private["request_sha256"] == result["request_sha256"] == inp["request_sha256"]
          and inp["request"]["request_id"] == result["request_id"]
          and text_digest(private["raw_output"]) == private["raw_output_sha256"] ==
          result["raw_output_sha256"], "generación")
    return private["raw_output"], result["question"]


def project(source, target):
    check(source.signature == target.signature, "claves distintas")
    check(source.directory != target.directory and source.expected["input"]["pgx_session_id"] !=
          target.expected["input"]["pgx_session_id"], "misma sesión")
    raw, literal = released(source)
    inp = target.expected["input"]
    result = project_flexible_round(raw, request=inp["request"], request_sha256=inp["request_sha256"])
    check(literal == result["public_question"] and not result["automatic_approval"]
          and result["semantic_review_required"] and result["perceptual_review_required"], "proyección")
    return result
