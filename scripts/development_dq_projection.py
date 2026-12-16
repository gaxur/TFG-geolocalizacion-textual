"""Reutiliza una pregunta ya generada en GB10 solo en copias selladas de desarrollo.

Una coincidencia antecede a la autorización nativa. No hay lanzamiento, reserva,
terminal de supervisor, aprobación semántica ni transferencia de permisos. El
controlador vuelve a someter cada literal a los filtros y al revisor de la sesión.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from uuid import UUID
import json
import re
from time import monotonic

from scripts import development_dq_shadow as shadow
from src.tfg_phase0.dialogue_text_blocks import digest
from scripts.development_dq_shadow import check, read, binding

VERSION = "development-gb10-exact-question/v1"


class Projected(Exception):
    """Resultado explícito de solo lectura previo a cualquier autorización."""


def stamp(path):
    check(not path.is_symlink() and path.is_file(), "fuente no regular")
    return {"path":str(path), "sha256":sha256(path.read_bytes()).hexdigest()}


def model_identity(entry):
    """Prueba de continuidad desde el despacho que verificó los cuatro pesos."""
    packet = entry.directory / "packet"
    plan = read(entry.directory / "pending.json")["plan"]
    settings = json.loads(binding(packet/"runtime.json", plan["files"]["runtime"]))["model"]
    proof = json.loads(binding(packet/"processor.json", plan["files"]["processor"]))
    path = Path(settings["checkpoint_root"])
    check(path.resolve(strict=True) == path and path == Path(read(packet/"host-target.json")["checkpoint"])
          and settings["revision"] == proof["revision"] == entry.expected["model_revision"]
          and settings["checkpoint_manifest_sha256"] == proof["checkpoint_manifest_sha256"]
          and entry.expected["configuration_sha256"] == plan["files"]["runtime"], "identidad del modelo")
    manifest = json.loads(binding(path/"atlas-checkpoint-manifest.json", settings["checkpoint_manifest_sha256"]))
    check(manifest["revision"] == settings["revision"] and len(manifest["shards"]) == 4, "modelo GB10")
    for name, value in proof["auxiliary_sha256"].items():
        check(Path(name).name == name and name not in (".",".."), "ruta auxiliar")
        binding(path/name, value)
    start = (entry.lease_root/(entry.directory.name+".claim.json")).stat().st_mtime_ns
    stamps = {}
    for item in manifest["shards"]:
        name = item["filename"]
        check(name not in stamps and re.fullmatch(r"model-0000[1-4]-of-00004\.safetensors",name), "shard")
        f = path/name
        info = f.stat()
        check(not f.is_symlink() and f.is_file() and info.st_size == item["size_bytes"]
              and max(info.st_mtime_ns, info.st_ctime_ns) < start, "cambió el modelo desde la inferencia")
        stamps[name] = [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, item["sha256"]]
    return digest([settings,proof["auxiliary_sha256"],stamps])


def source_record(source):
    work = source.directory.parents[1]
    lease = source.lease_root
    key = source.directory.name
    native = read(work/"native.json")
    execution = read(lease/(key+".execution.json"))
    cgroups = Path("/sys/fs/cgroup")
    cgroup = cgroups/execution["cgroup_path"].lstrip("/")
    check(cgroup.is_relative_to(cgroups) and cgroup.resolve() == cgroup and not cgroup.exists(),
          "cgroup de origen aún presente")
    return {"pending":stamp(source.directory/"pending.json"), "terminal":stamp(work/"native.json"),
            "release":stamp(lease/(key+".release.json")), "source_operation_sha256":key,
            "signature":source.signature, "native_output_sha256":native["result"]["raw_output_sha256"],
            "model_continuity_sha256":model_identity(source)}


def build_index(case, lease_root):
    cfg = read(case.parent/"permiso-personal.json")
    sid = cfg["start"]["id"]
    check(case.name == "personal-referentes" and str(UUID(sid)) == sid
          and case.parent.name == "consulta-personal-8080-"+sid and not cfg["campaign_authorized"]
          and not cfg["ground_truth_used"] and cfg["development_dialogue_fixes"] is True, "sesión de origen")
    state_path = case/"expanded/sessions"/(sid+".json")
    state = read(state_path)
    check(state["id"] == sid and state["status"] == "completed" and len(state["turns"]) == 3
          and len(state["final_ranking"]["results"]) == 10 and not (case/"dq-index.json").exists(),
          "origen incompleto o ya proyectado")
    entries = {}
    for p in sorted((case/"question-work"/sid).glob("dq-q*-slot*/packets/*/pending.json")):
        where = p.parents[2]
        native = read(where/"native.json")
        if native["status"] != "SUCCEEDED":
            continue
        try:
            source = shadow.inspect(p.parent, lease_root)
        except shadow.Mismatch as error:
            if str(error) == "antecedente no generativo":
                continue
            raise
        shadow.released(source)
        check(where.name not in entries, "origen repetido")
        entries[where.name] = source_record(source)
    check(0 < len(entries) <= 9, "no hay despachos reutilizables")
    return {"contract":VERSION, "source_session":sid, "session":stamp(state_path),
            "development_only":True,"ground_truth_used":False,"campaign_authorized":False,"entries":entries}


def current_source(directory, lease):
    case = directory.parents[2]
    base = case.parent.parent
    index_path = case/"dq-index.json"
    scope = read(case/"scope.json")
    check(scope["development_dq_index"] == stamp(index_path) and not scope["ground_truth_used"]
          and not scope["campaign_authorized"] and case.name == "personal-referentes"
          and directory.resolve(strict=True) == directory, "sello de la caché DQ")
    index = read(index_path)
    sid = index["source_session"]
    check(str(UUID(sid)) == sid and sid != directory.parent.name and index["contract"] == VERSION
          and index["development_only"] is True and index["ground_truth_used"] is False
          and index["campaign_authorized"] is False, "procedencia DQ")
    entry = index["entries"].get(directory.name)
    if not entry:
        return None
    origin = base/("consulta-personal-8080-"+sid)/"personal-referentes"
    check(origin.resolve(strict=True)==origin and not (origin/"dq-index.json").exists()
          and stamp(origin/"expanded/sessions"/(sid+".json")) == index["session"], "sesión fuente alterada")
    packet = origin/"question-work"/sid/directory.name/"packets"/entry["source_operation_sha256"]
    check(packet.resolve(strict=True) == packet and stamp(packet/"pending.json") == entry["pending"],
          "paquete de origen")
    source = shadow.inspect(packet, lease.root)
    check(source_record(source) == entry, "cambió la evidencia de origen")
    return source, entry, digest(index)


def calculate(directory, lease):
    check(not lease.owner.exists(), "hay una reserva en curso")
    item = current_source(directory, lease)
    if item is None:
        return None
    source, entry, index_sha = item
    packet, = (directory/"packets").iterdir()
    check(not any((packet/x).exists() for x in ("authorization.operator.json","dispatch-intent.json",
          "mount.json","execution/private/native-output.json")) and not (directory/"native.json").exists()
          and not any((lease.root/f"{packet.name}.{kind}.json").exists()
                      for kind in ("claim","execution","release")), "el destino ya se ha despachado")

    def verify_prior(row, prior, record):
        origin = validate(prior, record, lease)
        check(row["projection"] == stamp(prior/"dq-projection.json") and
              row["terminal"] == origin["terminal"] and row["release"] == origin["release"],
              "antecedente de caché no liberado")
        path = Path(origin["terminal"]["path"])
        return path, read(path)["operation_id"]

    target = shadow.inspect(packet, lease.root, projected_prior=verify_prior)
    if source.signature != target.signature:
        return None
    projection = shadow.project(source, target)
    data = {"contract":VERSION,"source":entry,"index_sha256":index_sha,"target":stamp(packet/"pending.json"),
            "operation_sha256":packet.name,"session_id":directory.parent.name,"new_native_launches":0,
            "new_authorizations":0,"new_model_forwards":0,"projection":projection,
            "ground_truth_used":False,"campaign_authorized":False}
    check(not lease.owner.exists(), "cambio de reserva durante la lectura")
    return {**data,"sha256":digest(data)}


def before_grant(folder, lease, event):
    """En caso de no coincidencia el flujo nativo conserva todos sus controles."""
    start = monotonic()
    check(not event.is_set(), "sesión interrumpida")
    proof = calculate(folder.parents[1], lease)
    check(not event.is_set(), "sesión interrumpida")
    if proof:
        raise Projected(proof, monotonic()-start)


def finish(projected, directory, operation, payload, store, terminal_class, write_once):
    proof, elapsed = projected.args
    packet, = (directory/"packets").iterdir()
    pending = read(packet/"pending.json")
    expected = pending["expected"]
    check(operation["stage"]=="question" and operation["input_sha256"] == digest(payload)
          and expected["operation_id"] == operation["operation_id"]
          and expected["input"]["pgx_session_id"] == operation["session_id"]
          and proof["target"] == stamp(packet/"pending.json"), "operación de destino")
    destination = store.workers.root/operation["operation_id"]
    destination.mkdir(mode=0o700,parents=True,exist_ok=True)
    write_once(destination/"pending.json", pending)
    write_once(directory/"dq-projection.json", proof)
    output = proof["projection"]
    return terminal_class(**operation,status="SUCCEEDED",released=True,
        telemetry={"dq_projection":proof,"read_seconds":elapsed},
        result={"main_question":output["main_question"],"clarifications":output["clarifications"],
                "validated":True,"panel_sha256":digest(payload["panel"])})


def validate(directory, record, lease):
    """El revisor y cada reintento vuelven a ligar el destino a la liberación original."""
    proof = calculate(directory, lease)
    op = record["operation"]
    target = record["terminal"]
    check(proof is not None and proof == read(directory/"dq-projection.json") == target["telemetry"]["dq_projection"]
          and "supervisor_terminal" not in target["telemetry"] and record["status"] == target["status"] == "SUCCEEDED"
          and target["released"] is True and op["stage"] == "question" and all(target[k] == v for k,v in op.items()),
          "proyección obsoleta")
    operation = directory.parents[2]/"expanded/operations"/op["operation_id"]
    expected = read(operation/"pending.json")["expected"]
    req = expected["input"]["request"]
    check(digest(expected) == proof["operation_sha256"] and op["operation_id"] == expected["operation_id"]
          and req["round_index"] == op["round"] and proof["session_id"] == op["session_id"]
          and target["result"]["main_question"] == proof["projection"]["main_question"]
          and target["result"]["clarifications"] == proof["projection"]["clarifications"], "pregunta no vinculada")
    return proof["source"]


def verified_projection(root, record, payload=None):
    from research.dq_pilot_stage_lease_v1 import StageLease
    proof = record["terminal"]["telemetry"]["dq_projection"]
    op = record["operation"]
    packet = Path(proof["target"]["path"])
    check(packet.name == "pending.json" and packet.parents[5] == root.parents[2]
          and root.name == op["operation_id"] and packet.parents[3].name == op["session_id"],
          "fuera del expediente")
    validate(packet.parents[2],record,StageLease.for_host())
    inp = read(root/"pending.json")["expected"]["input"]
    req = inp["request"]
    if payload is not None:
        check(op["input_sha256"] == digest(payload) and record["terminal"]["result"]["panel_sha256"] ==
              digest(payload["panel"]), "la entrada de la revisión ha cambiado")
    return proof["projection"], req["observer_context_version"], req["images"]


def recovery_proof(session, round_index, recorded, prior, lease, statuses):
    check(recorded["operation"]["round"] == round_index and recorded["operation"]["session_id"] == session["id"]
          and "SUCCEEDED" in statuses, "reintento ajeno")
    origin = validate(prior,recorded,lease)
    return {"projection":stamp(prior/"dq-projection.json"),"terminal":origin["terminal"],
            "release":origin["release"],"status":"SUCCEEDED","device":"gb10_ats_sequential"}
