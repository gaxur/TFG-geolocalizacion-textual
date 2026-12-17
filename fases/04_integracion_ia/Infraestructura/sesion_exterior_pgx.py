"""Preparación de desarrollo de E0 y E3 en la entrega Atlas existente.

El administrador verifica el paquete antes de importar este módulo. Las ramas
de diálogo requieren el presupuesto de UID 995. Las ventanas de relevo siguen
limitadas a V05. El lote visual de desarrollo requiere una entrega sellada y su propio permiso.
"""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
from time import sleep
from uuid import uuid4

PARENT = "de661c833ee885ed98efedd0ce1b6fdff52ce26e080d8ff575e3ab70ce1cd986"
ROOT = Path("/srv/atlas-tfg")
ACTORS = {"runner": (994, 979), "operator": (1000, 1000), "issuer": (0, 0), "draft": (0, 0)}
SESSION = "pgx_development_session.py"
PROFILE = "config/dialogue-exterior-development.json"


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()+b"\n"


def safe(path):
    if not path.is_absolute() or ".." in path.parts or re.search(r"[\s:%\\\x00]", str(path)):
        raise ValueError("Ruta de montaje no admisible")
    return str(path)


# SHA-256 del mapa canónico ruta relativa -> huella calculado por literal_osm_assets.
LITERAL_MADRID = "ed844985752996e0718fca6081511e4e8754ca570a2902d2b0228773d5652d77"
OSM_VARIANTS = {"V02", "V04", "V06", "V08"}
DIALOGUE_VARIANTS = {"V05", "V06", "V07", "V08"}


VISUAL_VARIANTS = {"V03", "V04", "V07", "V08"}
VISUAL_INDEX = "520b2e05079402e9468a8701d03d1154d14b2599593afb6effa7fb60c1bff070"
VISUAL_METADATA = "bee6d97d903b8f86d40c3025b885cbf7ac5afa19c1ae67b1ae2c19e3103a48c4"
VISUAL_CONFIG = (
    "chat_template.json", "config.json", "generation_config.json", "merges.txt",
    "model.safetensors.index.json", "preprocessor_config.json", "tokenizer.json",
    "tokenizer_config.json", "video_preprocessor_config.json", "vocab.json",
)
# Identidades medidas del intérprete independiente, del entorno y de las reglas del decodificador.
VISUAL_ENV = {
    "python": "fe64b1ed12bf1c6b3fee2aa6ad1d77e57515b9771cdbc98cd97bf59272870dff",
    "pyvenv.cfg": "4ecf4894a49c3dbe63a970d59f8ea74e2d5393f11fd7dab1ffc4f98081079fd3",
    "artifact_lock": "4e6d849674c34e84612ba29bd104f54ee9dce40890cbc136bbc685ca62d1442c",
    "decoder_seal": "fdb483c2d6a0fb58c78ef74428ca27160b9c9b57cf157fac82a1d0f289a6288c",
}


def decoder_readers(python, source, pin):
    """Proyectar solo los archivos que installed_assets coteja con el sello independiente."""
    seal = json.loads(input_bytes(dict(source=source, sha256=pin)))
    if seal["contract"] != "atlas-f53-independent-decoder-seal/v1" or not seal["wheels"]:
        raise ValueError("Sello del decodificador visual incompatible")
    site = Path(python).parents[1] / "lib/python3.12/site-packages"
    targets = {}
    for wheel in seal["wheels"].values():
        for name, checksum in wheel["installed_files"].items():
            path = site / name
            if (not name or path.relative_to(site).as_posix() != name or path == site
                    or path in targets or not re.fullmatch(r"[a-f0-9]{64}", checksum)):
                raise ValueError("Archivo de entorno visual ajeno al sello")
            targets[path] = checksum
    return [(safe(path), safe(path), pin) for path, pin in sorted(targets.items())]


def visual_readers(qwen, binding):
    """El planificador verifica el entorno sellado y los metadatos sin montar pesos."""
    rt = binding["runtime"]
    if (rt.keys() != {"python", "artifact_lock", "decoder_seal", "decoder_seal_sha256"}
            or rt["python"] != qwen["python"] or rt["decoder_seal_sha256"] != VISUAL_ENV["decoder_seal"]):
        raise ValueError("Entorno visual ajeno al intérprete verificado")
    rows = {r["target"]:r for r in qwen["bindings"] if r["type"] == "file"}
    cfg = str(Path(rt["python"]).parents[1]/"pyvenv.cfg")
    result = []
    for key, pin in VISUAL_ENV.items():
        name = cfg if key == "pyvenv.cfg" else rt[key]
        if name not in rows:
            raise ValueError("Falta una dependencia del intérprete visual")
        src = rows[name]["source"]
        result.append((src, name, pin if key in ("pyvenv.cfg", "decoder_seal") else None))
    model = Path(binding["checkpoint"])
    for filename in VISUAL_CONFIG:
        name = safe(model/filename)
        result.append((name, name, None))
    result.extend(decoder_readers(rt["python"], rows[rt["decoder_seal"]]["source"], rt["decoder_seal_sha256"]))
    return result


def visual_profile(i, base, tree, files, qwen, text_model, binding):
    """Ampliación determinista de la vista del worker. No concede permisos ni carga pesos."""
    model = Path(binding["checkpoint"])
    text = Path(text_model)
    rt = binding["runtime"]
    i.require(binding.keys() == {"checkpoint","runtime","index_sha256","max_views","assets_sha256"}
              and type(binding["max_views"]) is int and 1 <= binding["max_views"] <= 4
              and model.name == "Qwen3-VL-8B-Instruct-0c351dd01ed8" and model != text
              and text.parent == model.parent and model.resolve(strict=True) == model
              and qwen["native_runtime"] == str(base), "Origen visual fuera de perfil")
    readers = visual_readers(qwen, binding)
    runtime_assets = {}
    for (source,target,_), pin in zip(readers[:4], VISUAL_ENV.values(), strict=True):
        src = Path(source)
        i.require(src.resolve(strict=True) == src and src.is_file() and i.file_hash(src) == pin,
                  "Archivo del entorno visual divergente")
        runtime_assets[safe(Path(target))] = pin
    helper = "scripts/f53_independent_runtime.py"
    runtime_assets[str(base/helper)] = sha256(files[helper]).hexdigest()
    i.require(i.digest(runtime_assets) == binding["assets_sha256"] and rt["python"] in runtime_assets,
              "El ejecutor y el supervisor no comparten entorno visual")
    metadata = {}
    for name in VISUAL_CONFIG:
        path = model/name
        i.require(path.resolve(strict=True) == path and path.is_file(), "Metadato visual no canónico")
        metadata[name] = i.file_hash(path)
    index = "model.safetensors.index.json"
    i.require(metadata[index] == binding["index_sha256"] == VISUAL_INDEX and i.digest(metadata) == VISUAL_METADATA,
              "Revisión visual distinta de la verificada")
    shards = set(json.loads(input_bytes(dict(source=str(model/index),sha256=VISUAL_INDEX)))["weight_map"].values())
    i.require(shards == {f"model-{k:05d}-of-00004.safetensors" for k in range(1,5)},
              "Conjunto de pesos VLM divergente")
    rows = {}
    def append(row):
        target = safe(Path(row["target"]))
        safe(Path(row["source"]))
        i.require(row["type"] in ("file","tree") and target not in rows and row.keys() == {"source","target","type"},
                  "Destino duplicado en el lote visual")
        rows[target] = dict(row)
    replaced = 0
    for row in qwen["bindings"]:
        src, dst = Path(row["source"]), Path(row["target"])
        if dst.is_relative_to(text):
            i.require(dst == src and dst.parent == text and row["type"] == "file", "Pesos textuales fuera de perfil")
            replaced += 1
            continue
        i.require(not src.is_relative_to(text) and not text.is_relative_to(src) and not text.is_relative_to(dst)
                  and not src.is_relative_to(model) and not dst.is_relative_to(model)
                  and not model.is_relative_to(dst) and not model.is_relative_to(src), "Solapamiento entre modelos")
        if dst.is_relative_to(base):
            rel = dst.relative_to(base).as_posix()
            i.require(rel in files and src == tree/rel and row["type"] == "file",
                      "Código visual ajeno a la entrega")
        append(row)
    i.require(replaced == 14, "No se pudo aislar el modelo textual")
    for name in sorted(set(VISUAL_CONFIG) | shards):
        asset = model/name
        i.require(asset.resolve(strict=True) == asset and asset.is_file(), "Activo visual fuera de perfil")
        append(dict(type="file",source=str(asset),target=str(asset)))
    entry = "scripts/qwen_vl_gb10_supervised.py"
    extras = {entry, "scripts/qwen_vl_gb10_ats_gate.py", "scripts/qwen_vl_gb10_ats_joint.py",
              "scripts/run_visual_fixture_v4.py", "scripts/pgx_cuda_context_close.py", helper,
              "src/tfg_phase0/qwen_visual_feature_cache.py", "src/tfg_phase0/visual_quality_gate.py"}
    # El plan nativo comprueba todos los módulos hermanos de la caché visual.
    extras.update(k for k in files if re.fullmatch(r"src/tfg_phase0/[A-Za-z0-9_]+\.py", k))
    for rel in sorted(extras):
        i.require(rel in files, "Falta una dependencia del lote visual")
        if str(base/rel) not in rows:
            append(dict(type="file",source=str(tree/rel),target=str(base/rel)))
    i.require(len(rows) + 3 + 5 * 50 <= 4096, "Demasiados montajes para la reserva completa")
    return dict(python=qwen["python"], entry=str(base/entry), entry_sha256=sha256(files[entry]).hexdigest(),
                native_runtime=str(base), bindings=list(rows.values()))


def matches_modules(i, doc, variant):
    """Impide presentar la propuesta de otro brazo bajo el mismo cupo de diálogo."""
    if doc.get("variant", "V05") != variant:
        return False
    fixed = doc["fixed_inputs"]
    if variant in DIALOGUE_VARIANTS and variant != "V05":
        return fixed.get("refinement_modules") == i.digest(dict(
            dialogue=True, osm=variant in OSM_VARIANTS, vlm=variant in VISUAL_VARIANTS))
    return "refinement_modules" not in fixed


def visual_channels(data):
    """La solicitud visual se detiene antes del permiso del lote."""
    if data.get("variant", "V05") not in VISUAL_VARIANTS:
        return {}
    return dict(refinement_profiles=["vlm-batch"], refinement_packets=data["mounts"]["packets"],
                vlm_assets=data["vlm_assets"])


def literal_sources(base, data):
    """El único origen permitido es el árbol de las 29 piezas de la misma galería."""
    pins = data.get("literal_osm")
    if data.get("variant", "V05") not in OSM_VARIANTS:
        if "literal_osm" in data:
            raise ValueError("Suplemento OSM fuera de variante")
        return {}
    if (type(pins) is not dict or len(pins) != 11
            or sha256(encoded(pins).removesuffix(b"\n")).hexdigest() != LITERAL_MADRID):
        raise ValueError("Suplemento OSM distinto de Madrid")
    gallery = data["gallery"]
    roots, targets = set(), set()
    for row in gallery:
        dest, src = Path(row["target"]), Path(row["source"])
        safe(dest)
        safe(src)
        rel = dest.relative_to(base)
        if not rel.is_relative_to("data/processed") or len(src.parts) <= len(rel.parts):
            raise ValueError("Galería ajena a Madrid")
        root = src.parents[len(rel.parts)-1]
        if root / rel != src or root == Path("/") or row["type"] != "file":
            raise ValueError("Origen de galería divergente")
        roots.add(root)
        targets.add(rel.as_posix())
    if len(roots) != 1 or len(targets) != len(gallery) or len(targets) != 29 or targets & pins.keys():
        raise ValueError("La galería no determina un origen único")
    root, = roots
    return {name:dict(source=safe(root/name),sha256=pin) for name,pin in sorted(pins.items())}


def stage_literal(i, base, data, runner):
    """Conservar cada origen intacto y fijar una sola vista de lectura para las tres identidades."""
    sources = literal_sources(base, data)
    if not sources:
        return
    directory = folder(runner/"osm", group=979, mode=0o2750)
    for item in sources.values():
        raw = input_bytes(item, limit=24*2**20)
        target = directory / item["sha256"]
        if not target.exists():
            i.save(target, raw, 0o640, gid=979)
        i.require(i.file_hash(target) == item["sha256"], "Error de copia cartográfica")


def bindings(base, tree, assets, actor):
    """En cada rol se ve solo su conjunto de recursos. El intérprete privilegiado siempre pertenece a Atlas."""
    result = []
    for folder in ("scripts", "src", "backend", "research", "config", "schemas"):
        result.append(safe(tree / folder) + ":" + safe(base / folder))
    if actor in {"draft", "issuer", "supervisor", "runner"}:
        result.extend(safe(Path(row["source"]))+":"+safe(Path(row["target"])) for row in assets["gallery"])
    if actor == "runner":
        result.append(safe(Path(assets["clip"])) + ":" + safe(base / ".venv-cvgtext"))
    if actor in {"issuer", "supervisor", "operator"}:
        result.extend(safe(Path(name)) for name in assets["runtime"][actor])
    return result


def verify_code_sources(i, base, tree, files, profiles):
    """Cotejar cada origen del catálogo con la entrega que quedará visible en el worker."""
    for profile in profiles.values():
        entries = 0
        for binding in profile["bindings"]:
            src, dst = Path(binding["source"]), Path(binding["target"])
            if not dst.is_relative_to(base):
                i.require(not src.is_relative_to(base.parent), "Origen de código sin destino en Atlas")
                continue
            key = dst.relative_to(base).as_posix()
            if key in files:
                i.require(binding["type"] == "file" and src == tree / key, "Origen de otra revisión exterior")
                if str(dst) == profile["entry"]:
                    i.require(sha256(files[key]).hexdigest() == profile["entry_sha256"], "Entrada nativa divergente")
                    entries += 1
            elif src.is_relative_to(base.parent):
                i.require(src == dst and src.resolve(strict=True) == src, "Origen de código no fijado")
        i.require(entries == 1, "Falta la entrada del perfil nativo")


def preview(install, update, delta, data):
    base = install.release_path(update.BASE)
    files = update.contents(base, delta)
    seal = sha256(files[PROFILE]).hexdigest()
    tree = base.parent / ("exterior-"+seal)
    visual = data.get("variant") in VISUAL_VARIANTS
    profiles = {"ct2l-text", "qwen-text", "dq-question"} | ({"vlm-batch"} if visual else set())
    install.require(("vlm_assets" in data) == visual and sha256(encoded(data["mounts"])).hexdigest() == data["mounts_sha256"]
                    and data["mounts"]["packets"] == str(ROOT/"operator/packets")
                    and set(data["mounts"]["profiles"]) == profiles
                    and data["mounts"]["profiles"]["ct2l-text"]["cpu"] is True
                    and data["assets"]["ct2l"]["profile"]["path"] == str(base/"fases/03_catalogo/perfil-madrid-20261014.json")
                    and data["template"]["contract"] == "atlas-development-trajectory-scope-candidate/v2",
                    "Catálogo ajeno a esta entrega")
    verify_code_sources(install,base,tree,files,data["mounts"]["profiles"])
    if visual:
        catalog = data["mounts"]["profiles"]
        planned = visual_profile(install,base,tree,files,catalog["qwen-text"],data["assets"]["qwen"]["checkpoint"],
                                 data["vlm_assets"])
        install.require(catalog["vlm-batch"] == planned, "Catálogo visual distinto de la entrega")
    gallery = [row for row in data["mounts"]["profiles"]["ct2l-text"]["bindings"]
               if Path(row["target"]).is_relative_to(base / "data/processed")]
    install.require(len(gallery) == 29 and gallery == data["gallery"] and all(
        row["type"] == "file" and Path(row["source"]).resolve(strict=True) == Path(row["source"])
        and "/data/processed/" in row["source"] and "/.runtime/" not in row["source"] for row in gallery),
        "El montaje de la galería no conserva la promoción")
    if data.get("variant") in OSM_VARIANTS:
        install.require(json.loads(files[PROFILE]).get("pgx_osm_files") == update.OSM_FILES,
                        "Falta el esquema de extracción OSM")
    for item in literal_sources(base, data).values():
        input_bytes(item, limit=24*2**20)
    required = {"scene.json", "exclusion.json", "pool.json", "actas-exterior-1412.json"}
    install.require(len(data["inputs"]) == 68 and {name for name in data["inputs"]
                    if not re.fullmatch("[0-9a-f]{64}\\.jpg", name)} == required, "Entradas imprevistas")
    private = {row["source"] for row in gallery if not Path(row["source"]).stat().st_mode & 4}
    install.require(private == set(data["private"]) and all(install.file_hash(Path(k)) == v
                    for k,v in data["private"].items()), "Las piezas privadas de Madrid han cambiado")
    for actor in (*ACTORS, "supervisor"):
        bindings(base, tree, data, actor)
    install.require(all(name in files for name in ("scripts/"+SESSION, "scripts/pgx_session_supply.py")),
                    "Entrega incompleta")
    return base, tree


def folder(path, *, owner=0, group=0, mode=0o700):
    path.mkdir(mode=0o700)
    os.chown(path, owner, group)
    path.chmod(mode)
    return path


def input_bytes(item, *, limit=2**21, allow_empty=False):
    path = Path(item["source"])
    if path.resolve(strict=True) != path:
        raise ValueError("Entrada privada divergente")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        import stat
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 1000 or not int(not allow_empty) <= info.st_size <= limit:
            raise ValueError("Propiedad o tamaño de la entrada no válidos")
        raw = stream.read(limit+1)
    if sha256(raw).hexdigest() != item["sha256"]:
        raise ValueError("La entrada del runner ha cambiado")
    return raw


def role(base, tree, data, home, actor, args, *, writable=(), environment=()):
    uid, gid = ACTORS[actor]
    settings = ["PrivateTmp=yes", "PrivateNetwork=yes", "NoNewPrivileges=yes", "ProtectSystem=strict",
                "ProtectHome=tmpfs", "UMask=0077", "RestrictAddressFamilies=AF_UNIX", "LimitCORE=0",
                "CapabilityBoundingSet=" + ("CAP_DAC_OVERRIDE" if uid == 0 else ""),
                "InaccessiblePaths=/srv/atlas-tfg/atlas-custody -/run/systemd/private -/run/dbus"]
    if actor != "issuer" or data.get("variant", "V05") not in DIALOGUE_VARIANTS:
        settings.append("InaccessiblePaths=/srv/atlas-tfg/atlas-observer")
    if actor != "operator":
        settings.append("InaccessiblePaths=-/run/docker.sock")
    if actor == "runner":
        settings.extend(["PrivateDevices=yes", "InaccessiblePaths=/srv/atlas-tfg/operator"])
    for item in bindings(base, tree, data, actor):
        source, sep, target = item.partition(":")
        if actor == "runner" and source in data["private"]:
            item = safe(home/"runner"/data["private"][source]) + sep + target
        settings.append("BindReadOnlyPaths="+item)
    if actor in {"draft", "issuer", "runner"}:
        for name, row in literal_sources(base, data).items():
            staged = home/"runner"/"osm"/row["sha256"]
            settings.append("BindReadOnlyPaths="+safe(staged)+":"+safe(base/name))
    if actor in {"draft","issuer","runner"} and data.get("variant") in VISUAL_VARIANTS:
        for src, dst, private in visual_readers(data["mounts"]["profiles"]["qwen-text"], data["vlm_assets"]):
            source = home/"runner"/private if private else Path(src)
            settings.append("BindReadOnlyPaths="+safe(source)+":"+safe(Path(dst)))
    settings.extend(("BindPaths=" if path.is_relative_to("/home") else "ReadWritePaths=")+safe(path)
                    for path in writable)
    return list(map(str, ["/usr/bin/systemd-run","--pipe","--quiet","--collect","--wait","--uid="+str(uid),
                          "--gid="+str(gid), "--working-directory="+safe(base),
                          *("--property="+opt for opt in settings), "/usr/bin/env","-i","PATH=/usr/bin:/bin",
                          "LANG=C.UTF-8","HOME=/nonexistent","OMP_NUM_THREADS=1","OPENBLAS_NUM_THREADS=1",
                          "HF_HUB_OFFLINE=1","TRANSFORMERS_OFFLINE=1","PYTHONDONTWRITEBYTECODE=1",
                          "CUDA_VISIBLE_DEVICES=","ATLAS_DIALOGUE_NATIVE_ROOT="+str(base),
                          *environment, base/"venv/bin/python", "-IB", base/"scripts"/args[0], *args[1:]]))


def restart(i, base, *, supervisor_only=False):
    i.systemctl("daemon-reload")
    i.systemctl("stop", i.UNIT.name)
    i.retire_stale_socket(i.IPC)
    if not supervisor_only:
        i.systemctl("restart", i.LAUNCHER)
    i.running(i.LAUNCHER, Path("/run/atlas-tfg-launcher/launch.sock"), 0, base)
    i.systemctl("start", i.UNIT.name)
    i.running(i.UNIT.name, i.IPC, 1000, base)
    i.running(i.OBSERVER, i.OBSERVER_IPC, 995, base)


# Reproduce el montaje en una unidad transitoria con los límites del lanzador.
# No conecta con el despachador, ni adquiere la reserva, ni carga modelos.
PROBE = r"""
import json,os,sys,re,time
from pathlib import Path
from hashlib import sha256
base, packet, seal, variant = sys.argv[1:]
sys.path.insert(0,base)
from scripts import pgx_launcher_service as app
assert __debug__ and os.getuid()==os.geteuid()==0
app.check_service_permissions(Path('/proc/self/status').read_text())
cfg=app.decode(app.bounded_file(Path(base)/'pgx/launcher.json',0))
assert cfg['supervisor_uid']==cfg['worker_gid']==1000 and cfg['probe_parent']=='/var/lib/atlas-tfg-launcher-probes'
group=Path('/sys/fs/cgroup')/Path('/proc/self/cgroup').read_text().strip().split('::/',1)[1]
assert group.name.startswith("atlas-tfg-v05-comprobar-") and os.statvfs(group).f_flag & os.ST_RDONLY
for path in (group/'memory.pressure',Path('/proc/pressure/memory')):
    assert {row.split()[0] for row in path.read_text().splitlines()}=={'some','full'}
mounts=[r.split()[4] for r in Path('/proc/self/mountinfo').read_text().splitlines()]
masked=any(row.startswith('/usr/lib/') for row in mounts)
pressure=any(row.startswith(str(group)+'/') for row in mounts)
report=dict(library_submount=masked,cgroup_submount=pressure,psi=True,passed=False)
if variant=="session":
    assert not masked and not pressure and not os.path.lexists('/usr/lib/modules')
    assert os.statvfs('/usr/lib').f_flag & os.ST_RDONLY
    app.configured_launcher(cfg)
class Reader(app.UserManager):
    def run(self,command,**kwargs):
        assert not kwargs and command[-1]=="--dq56-device-probe"
        result=super().run(command)
        if result.returncode:
            report.update(code=result.returncode,lines=re.findall(r'pgx_mount_worker.py", line ([0-9]+)',result.stderr)[-6:],
                          errno=re.findall(r'Errno ([0-9]+)',result.stderr)[-2:])
        return result
manager=Reader(1000,1000)
folder=Path(packet)
raw=app.bounded_file(folder/'mount.json',1000,limit=4194304)
assert sha256(raw).hexdigest()==seal
view=app.decode(raw)
assert folder.parent==Path(cfg['packets']) and view["operation_sha256"]==folder.name
ns=tuple(os.readlink('/proc/self/ns/'+s) for s in app.NAMESPACES)
# Sustituir las dos entradas de despacho por un archivo inerte. El resto de orígenes sí es real.
pending = {str(folder / n) for n in ("pending.json","authorization.operator.json")}
for row in view["bindings"]:
    if row["source"] in pending:
        pending.remove(row["source"])
        row["source"] = str(Path(base)/"manifest.json")
assert not pending and not any(Path(row["source"]).is_relative_to(folder)
                               and row["source"] != str(folder/"dq56-control") for row in view["bindings"])
view["operation_sha256"]=sha256(b"atlas-inert-mount-only").hexdigest()
view["arguments"]=[]
start=time.monotonic()
try:
    report["passed"]=app.mount_probe(manager,Path(cfg['probe_parent']),Path(cfg['bootstrap']),ns,
                                     dict(profile='qwen-text'),folder,{},{},view)
except ValueError as exc:
    report["error"]=str(exc) if re.fullmatch("PGX_[A-Z0-9_]+",str(exc)) else "INVALID"
report["seconds"]=round(time.monotonic()-start,3)
print(json.dumps(report,sort_keys=True))
"""


def launcher_libraries(i, destination, pinned):
    """Proyección mínima de bibliotecas de PGX. Nunca se cambia /usr/lib del host."""
    lib = Path("/usr/lib")
    target = destination/"aarch64-linux-gnu"
    target.mkdir(mode=0o755)
    target.chmod(0o755)
    (target/"systemd").mkdir()
    (target/"systemd").chmod(0o755)
    for name,pin in pinned.items():
        path=(lib/name).resolve(strict=True)
        dst=destination/name
        i.require(path.is_relative_to(lib/"aarch64-linux-gnu") and dst.parent in
                  (destination,target,target/"systemd") and ".." not in dst.parts,"Biblioteca desconocida")
        i.protected(path)
        raw=path.read_bytes()
        i.require(sha256(raw).hexdigest()==pin and len(raw)<=32_000_000,"Biblioteca modificada")
        i.save(dst,raw,0o555)
    for rel in ("python3.12","python3/dist-packages/PIL"):
        source=lib/rel
        for path in source.rglob("*"):
            if path.suffix not in (".py",".so") or path.is_symlink() or "__pycache__" in path.parts:
                continue
            i.protected(path)
            dst=destination / path.relative_to(lib)
            for parent in reversed(dst.parents):
                if parent.is_relative_to(destination) and not parent.exists():
                    parent.mkdir()
                    parent.chmod(0o755)
            raw=path.read_bytes()
            i.require(len(raw)<=12_000_000,"Módulo del sistema inesperado")
            i.save(dst,raw,0o555)
    destination.chmod(0o755)


def probe_launcher(i,base,home,previous,*,corrected):
    kind="session" if corrected else "base"
    props=["User=root","Group=dataai","WorkingDirectory=/","UMask=0077","NoNewPrivileges=yes",
           "CapabilityBoundingSet=CAP_CHOWN CAP_DAC_OVERRIDE CAP_KILL CAP_SETGID CAP_SETUID",
           "AmbientCapabilities=CAP_SETUID","PrivateNetwork=yes","PrivateTmp=yes","ProtectHome=read-only",
           "ProtectSystem=strict","ProtectKernelTunables=yes","ProtectKernelModules=yes","ProtectControlGroups=yes",
           "RestrictAddressFamilies=AF_UNIX","RuntimeMaxSec=40","LimitCORE=0","Restart=no",
           "InaccessiblePaths=-/run/docker.sock -/var/run/docker.sock -/run/user/1000/docker.sock -/run/systemd/private -/run/dbus",
           "ReadWritePaths=/var/lib/atlas-tfg-launcher-probes","MemoryAccounting=yes"]
    if corrected:
        props.extend(["MemoryPressureWatch=skip","BindReadOnlyPaths="+safe(home/"lib")+":/usr/lib"])
    path=ROOT/"operator/packets"/previous["native"]
    record=base/"pgx/operations"/(previous["dispatch"]+".json")
    seal=i.read_root_json(record)["scope"]["mount_sha256"]
    command=["/usr/bin/systemd-run","--quiet","--collect","--wait","--pipe","--expand-environment=no",
             "--unit=atlas-tfg-v05-comprobar-"+uuid4().hex+".service",
             *("--property="+opt for opt in props), *i.DROP_PRIVILEGES, i.PYTHON, "-IB","-c",PROBE, base,path,seal,kind]
    proc=subprocess.run(list(map(str,command)),capture_output=True,stdin=subprocess.DEVNULL,text=True,timeout=50)
    if proc.returncode:
        lines=re.findall(r'line [0-9]+|(?:[A-Za-z]+Error|PGX_[A-Z_0-9]+)',proc.stderr)
        raise ValueError(f"Sonda de {kind} ({proc.returncode}) "+" ".join(lines[-8:]))
    proof=json.loads(proc.stdout)
    i.save(home/("probe-"+kind+".json"),encoded(proof),0o640,gid=1000)
    print("Atlas · Vista",kind,proof,flush=True)
    return proof


def visual_supervisor(i, supervisor, grant, permission):
    """Mantener la política y el vencimiento al cambiar del permiso textual al del único lote."""
    window = supervisor["development_gpu_window"]
    origin, batch = i.digest(grant), i.digest(permission)
    i.require(origin == supervisor["derivation_authority_sha256"] == window["scope_sha256"]
              and window["purpose"] == "atlas_development" and window["expires_at"] == grant["expires_at"]
              and grant["approved"] is True and permission == dict(grant, manifest_sha256=permission["manifest_sha256"])
              and origin != batch and supervisor["refinement"]["profiles"] == ["vlm-batch"],
              "La ventana visual no procede de la sesión de texto")
    return dict(supervisor, derivation_authority_sha256=batch, development_gpu_window=dict(window, scope_sha256=batch))


def supervisor_mount(base, tree, data, home, *, visual):
    source = (home/"visual" if visual else home)/"supervisor.json"
    mounts = [safe(source)+":"+safe(base/"pgx/supervisor.json"), *bindings(base,tree,data,"supervisor")[6:]]
    if visual:
        # El supervisor reconstruye el plan antes de consumir el permiso nativo.
        # Solo el worker necesita los cuatro fragmentos de pesos del VLM.
        checkpoint = Path(data["vlm_assets"]["checkpoint"])
        mounts.extend(safe(checkpoint/name) for name in VISUAL_CONFIG)
    return ("[Service]\n"+"".join("BindReadOnlyPaths="+row+"\n" for row in mounts)).encode()


def activate_visual(i, base, tree, data, home):
    """Cambiar solo el supervisor de Atlas, tras el traspaso y antes de reservar VLM."""
    path = i.override_path(i.UNIT.name).with_name("zz-atlas-sesion.conf")
    before = supervisor_mount(base, tree, data, home, visual=False)
    after = supervisor_mount(base, tree, data, home, visual=True)
    master = i.read_root_json(base/"pgx/supervisor.json")
    with i.idle_lease(Path(master["lease_root"])):
        i.protected(path.parent, directory=True)
        i.protected(path)
        i.require(path.read_bytes() == before and not any((home/"visual/state").iterdir()),
                  "El perfil de texto ha cambiado o el lote ya se inició")
        i.save(path, after, 0o600, replace=True)
        try:
            restart(i, base, supervisor_only=True)
            pid = mounted_profile(i, base, home/"visual", i.UNIT.name, "supervisor")
            i.require(int(i.systemctl("show", i.UNIT.name, "-p", "MainPID", "--value")) == pid,
                      "Cambio de proceso visual")
        except BaseException:
            i.require(path.read_bytes() == after, "Cambio de perfil externo")
            i.save(path, before, 0o600, replace=True)
            restart(i, base, supervisor_only=True)
            raise


def service_window(i, base, tree, data, home, *, enable, retired=None, projection=None, verify=None):
    """Reversible con StageLease libre. Restituye los canales de la entrega instalada."""
    config = i.read_root_json(base/"pgx/supervisor.json")
    replacements = {}
    for unit, name in ((i.LAUNCHER, "launcher"), (i.UNIT.name, "supervisor")):
        path = i.override_path(unit).with_name("zz-atlas-sesion.conf")
        i.protected(path.parent, directory=True)
        if name == "supervisor":
            value = supervisor_mount(base, tree, data, home, visual=False)
        else:
            mount = safe(home/"launcher.json")+":"+safe(base/"pgx/launcher.json")
            value = ("[Service]\nBindReadOnlyPaths="+mount+"\n").encode()
        lib = projection if projection is not None else home/"lib"
        if name == "launcher" and (projection is not None or lib.is_dir()):
            i.protected(lib,directory=True)
            value += ("MemoryAccounting=yes\nMemoryPressureWatch=skip\nBindReadOnlyPaths="+safe(lib)+":/usr/lib\n").encode()
        i.require(os.path.lexists(path) != enable, "Otro relevo Atlas en curso")
        if not enable:
            i.protected(path)
            current = path.read_bytes()
            if name == "supervisor" and current != value and data.get("variant") in VISUAL_VARIANTS:
                i.protected(home/"visual/supervisor.json")
                value = supervisor_mount(base, tree, data, home, visual=True)
            i.require(current == value, "Cambio de perfil externo")
        replacements[path] = value
    with i.idle_lease(Path(config["lease_root"])):
        if enable:
            i.require(not any(Path(config["outbox"]).iterdir()), "Hay salidas previas")
            if retired is not None:
                retired()
            else:
                i.require(not any(Path(config["derived_operations"]).iterdir()), "Hay reservas previas")
        changed = []
        try:
            for path, value in replacements.items():
                if enable:
                    i.save(path, value, 0o600)
                else:
                    path.unlink()
                changed.append(path)
            restart(i, base)
            if enable and verify is not None:
                verify()
        except BaseException:
            for path in reversed(changed):
                if enable:
                    i.require(path.read_bytes() == replacements[path], "Cambio de montaje")
                    path.unlink()
                else:
                    i.save(path, replacements[path], 0o600)
            restart(i, base)
            raise


def prepare(i, update, base, tree, data, home, stop, *, staging=None):
    variant = data.get("variant", "V05")
    i.require(variant in ({"V01","V02","V03","V04"} | DIALOGUE_VARIANTS), "Rama fuera del perfil")
    dialogue = variant in DIALOGUE_VARIANTS
    assets = data["assets"] if dialogue else {k:data["assets"][k] for k in ("qwen","ct2l")}
    pgx = base/"pgx"
    supervisor = i.read_root_json(pgx/"supervisor.json")
    launcher = i.read_root_json(pgx/"launcher.json")
    i.require(supervisor["derivation_authority_sha256"] == launcher["derivation_authority_sha256"]
              and supervisor["derived_operations"] == launcher["derived_operations"] == str(pgx/"operations")
              and supervisor["packets"] == launcher["packets"] == data["mounts"]["packets"]
              and supervisor["runner_uid"] == 994 and supervisor["continuous_stability"] is True
              and "development_gpu_window" not in supervisor, "Cambió la identidad de los servicios")
    if dialogue:
        source = pgx if staging is None else staging
        expiry = update.EXPIRY if staging is None else stop.isoformat()
        manifest = i.read_root_json(source/"inputs/observer.manifest.json")
        budget = i.read_root_json(source/"inputs/observer.budget.json")
        i.require(manifest["runner_uid"] == 994 and manifest["observer_uid"] == 995 and manifest["max_calls"] == 3
                  and manifest["partition"] == "development_fixture" and budget["maximum_calls"] == 3
                  and budget["additional_spend_allowed"] is False and budget["expires_at"] == expiry
                  and budget == i.read_root_json(source/"grants"/(manifest["parent_sha256"]+".budget.json"))
                  and budget["observer_sha256"] == manifest["parent_sha256"]
                  and budget["sha256"] == i.digest({k:v for k,v in budget.items() if k != "sha256"})
                  and datetime.now(timezone.utc) < stop <= datetime.fromisoformat(expiry), "El presupuesto no corresponde")
    inbox = folder(home/"inbox", group=1000, mode=0o2750)
    runner = folder(home/"runner", group=979, mode=0o2750)
    envelopes = folder(home/"questions", group=979, mode=0o2750)
    tickets = folder(home/"bindings", group=979, mode=0o2750)
    state = folder(home/"state")
    job = folder(home/"case", owner=994, group=979)
    work = folder(home/"work", owner=1000, group=1000)
    def write(path, obj, group=0):
        i.save(path, encoded(obj), 0o640 if group else 0o600, gid=group)
    if dialogue:
        for name in ("observer.manifest.json", "observer.budget.json"):
            i.save(inbox/name, (source/"inputs"/name).read_bytes(), 0o600)
        write(runner/"observer.json", manifest, 979)
    write(runner/"selection.json", dict(variant=variant), 979)
    for name, item in data["inputs"].items():
        i.save(runner/name, input_bytes(item), 0o640, gid=979)
    # Solo las piezas 0400. No altera los permisos ni duplica los mapas de lectura pública.
    for source, seal in data["private"].items():
        raw = input_bytes(dict(source=source, sha256=seal), limit=4*2**20)
        if not (runner/seal).exists():
            i.save(runner/seal, raw, 0o640, gid=979)
    stage_literal(i,base,data,runner)
    if variant in VISUAL_VARIANTS:
        for src, _, pin in visual_readers(data["mounts"]["profiles"]["qwen-text"], data["vlm_assets"]):
            if pin:
                raw = input_bytes(dict(source=src, sha256=pin), limit=8*2**20, allow_empty=pin==sha256(b"").hexdigest())
                if not os.path.lexists(runner/pin):
                    i.save(runner/pin, raw, 0o640, gid=979)
                else:
                    i.protected(runner/pin)
                    i.require(i.file_hash(runner/pin) == pin, "Contenido del decodificador alterado")
    channels = dict(contract="atlas-factorial-pgx-runtime/v1", supervisor_uid=1000, question_publisher_uid=0,
                    dispatch_publisher_uid=0, supervisor_socket=supervisor["socket"], supervisor_outbox=supervisor["outbox"],
                    dispatch_bindings=str(tickets), question_envelopes=str(envelopes), timeout_seconds=540,
                    retrieval_profile=dict(device="CPU", dtype="float32", threads=4))
    channels.update(visual_channels(data))
    write(runner/"channels.json", channels, 979)
    write(home/"template.json", data["template"])
    write(home/"mounts.json", data["mounts"], 1000)
    write(home/"qwen.json", data["qwen"])
    custody = i.file_hash(Path(supervisor["custody_receipt"]))
    identity = dict(admin_uid=os.getuid(), deployment=tree.name, nonce=home.name, expires_at=stop.isoformat(),
                    purpose="development_"+variant.lower(), mounts=data["mounts_sha256"],
                    budget=budget["sha256"] if dialogue else None,
                    custody=custody, assets=i.digest(assets), inputs=i.digest(data["inputs"]))
    if variant in OSM_VARIANTS:
        identity["literal_osm_sha256"] = i.digest(data["literal_osm"])
    if variant in VISUAL_VARIANTS:
        identity["vlm_assets_sha256"] = i.digest(data["vlm_assets"])
    if q2_stop(data.get("last",{})):
        identity["prior_request_sha256"]=data["last"]["prior_request_sha256"]
    authority = i.digest(identity)
    write(home/"issuer.json", identity)
    params = dict(issuer=authority, custody=custody, mounts=data["mounts_sha256"], work=str(work),
                  assets=assets, budget=identity["budget"])
    write(home/"parameters.json", params)
    inventory = json.loads(update.check_role("qwen", *role(
        base, tree, data, home, "issuer", [SESSION, home, "--check-qwen"])))
    i.require(inventory == dict(assets_sha256=i.digest(assets["qwen"]), model_calls=0),
              "El inventario de Qwen no coincide con el perfil montado")
    output = json.loads(update.check_role("draft", *role(base,tree,data,home,"draft",[SESSION,home,"--draft"])))
    doc = output["candidate"]
    sid, fixed = doc["session_id"], doc["fixed_inputs"]
    i.require(doc["status"] == "DRAFT" and doc["campaign_authorized"] is False and doc["development_only"] is True
              and fixed["dialogue_profile"] == tree.name[9:] and fixed["custody_receipt"] == custody
              and doc["limits"]["retries"] == 0 and doc["limits"]["observer_calls"] == (3 if dialogue else 0)
              and matches_modules(i,doc,variant)
              and (len(doc["stage_order"]) == 33 and fixed["observer_budget"] == budget["sha256"] if dialogue else
                   doc["contract"] == "atlas-development-text-control/v1" and doc["variant"] == variant
                   and [x["id"] for x in doc["stage_order"]] == ["qwen-e0","ct2l-e0","handoff"]
                   and not {"observer_manifest", "observer_budget"}.intersection(fixed)),
              "Alcance de sesión divergente")
    for region in output["regions"]:
        i.require(re.fullmatch(r"[a-z0-9_-]+", region), "Nombre de región no válido")
        write(runner/(region+"-metadata.json"), [], 979)
    doc["status"] = "SEALED_FOR_APPROVAL"
    grant = dict(approved=True, manifest_sha256=i.digest(doc), authority_sha256=authority,
                 session_id=sid, expires_at=stop.isoformat())
    permission = i.digest(grant)
    write(home/"scope.json", doc, 1000)
    write(home/"permission.json", grant, 1000)
    write(runner/"runtime.json", dict(channels,authority_sha256=permission), 979)
    write(runner/"session.json", dict(session_id=sid, namespace=fixed["namespace"], catalogue=fixed["catalogue"],
          work=str(job), permission=permission, expires_at=stop.isoformat(), variant=variant,
          socket=str(i.OBSERVER_IPC) if dialogue else None), 979)
    gpu = dict(policy=output["policy"], scope_sha256=permission, purpose="atlas_development",
               starts_at=datetime.now(timezone.utc).isoformat(), expires_at=stop.isoformat())
    if variant in VISUAL_VARIANTS:
        gate = Path("src/tfg_phase0/visual_quality_gate.py")
        i.protected(tree/gate)
        supervisor["refinement"] = dict(profiles=["vlm-batch"], quality_gate=str(base/gate),
                                        quality_gate_sha256=i.file_hash(tree/gate))
        launcher["refinement_profiles"] = ["vlm-batch"]
    write(home/"supervisor.json",dict(supervisor, derivation_authority_sha256=permission,development_gpu_window=gpu),1000)
    write(home/"launcher.json",dict(launcher,derivation_authority_sha256=permission))
    spec = dict(contract="atlas-custodian-reviewed-session/v1", issuer_sha256=authority, inputs=str(inbox),
        config=dict(document=str(home/"scope.json"),permission=str(home/"permission.json"),
                    approved_manifest=i.digest(doc),approved_permission=permission,custody_sha256=custody,
                    state=str(state),operations=supervisor["derived_operations"],bindings=str(tickets),
                    packets=supervisor["packets"],packet_uid=1000),
        review_client=dict(state=supervisor["state"],outbox=supervisor["outbox"],supervisor_uid=1000),
        runner_evidence=dict(runner_uid=994,requests=str(job/"submissions/requests"),
                             sessions=str(job/"sessions"),assets=assets),
        observer=dict(grants=str(pgx/"grants"),envelopes=str(envelopes),sha256=manifest["sha256"],
                      answer_receipts=str(job/"observer-receipts"),release_cache=str(i.OBSERVER_HOME/"development/cache")) if dialogue else None,
        native_mounts=dict(path=str(home/"mounts.json"),sha256=data["mounts_sha256"]),operator_work=str(work))
    if not dialogue:
        spec["contract"] = "atlas-custodian-text-control/v1"
        del spec["operator_work"]
    if q2_stop(data.get("last",{})):
        i.require(variant=="V05","Q1 · continuidad fuera de V05")
        spec["prior_request_sha256"]=data["last"]["prior_request_sha256"]
    write(home/"supply.json",spec)
    check = json.loads(update.check_role("runner", *role(base,tree,data,home,"runner",
                        [SESSION, home, "--check-runner", job], writable=[job])))
    i.require(check == dict(session_id=sid, checked=True, model_calls=0), "El runner no reconoce la sesión")
    print("Atlas · Sesión verificada en UID 994.", variant if dialogue else "Control E0 "+variant, flush=True)
    env = ["ATLAS_QWEN_MODEL_PATH="+data["assets"]["qwen"]["checkpoint"],"ATLAS_QWEN_TEXT_PREFILL_MLP_TOKENS=256",
           "ATLAS_QWEN_TEXT_RUNTIME="+str(home/"qwen.json"),"ATLAS_QWEN_TEXT_RUNTIME_SHA256="+i.file_hash(home/"qwen.json"),
           "ATLAS_DQ_RECOVERY_POLICY=dq-flexible-admission-v11-variable-panel"]
    return {
        "issuer":role(base,tree,data,home,"issuer",["pgx_publish_reserved_operation.py",home/"supply.json",
                 "--session-sha256",i.digest(spec)],environment=env,
                 writable=[state,inbox,tickets,pgx/"operations"]+([envelopes,pgx/"grants"] if dialogue else [])),
        "operator":role(base,tree,data,home,"operator",["pgx_review_producer.py","--config",home/"supervisor.json",
                   "--native-config",home/"mounts.json","--consume",home/"scope.json",home/"permission.json",inbox,work],
                   writable=[Path(supervisor[k]) for k in ("outbox","state","lease_root","packets")]+[work]),
        "runner":role(base,tree,data,home,"runner",[SESSION, home, "--run", job],writable=[job]),
    }


def errors(i, home, actor):
    """Exporta solo códigos y localizaciones de código, nunca la entrada del modelo."""
    path = home / (actor+".log")
    i.protected(path)
    with path.open("rb") as stream:
        stream.seek(max(0,path.stat().st_size-8192))
        tail = stream.read().decode("utf-8","replace")
    matches = re.findall(r'(?:PGX|OBSERVER)_[A-Z_]{3,72}|[A-Za-z]+(?:Error|Failure|Exception)|[a-z_]+\.py", line [0-9]+',tail)
    return list(dict.fromkeys(matches))[-14:]


def metrics(i, home, sid):
    """Proyección de contadores al terminar UID 994. No lee fotos ni el almacén de cuenta."""
    import math
    import stat
    def read(path):
        i.require(path.resolve(strict=True)==path, "Ruta de diagnóstico divergente")
        fd=os.open(path,os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd,"rb") as f:
            info=os.fstat(fd)
            i.require(stat.S_ISREG(info.st_mode) and info.st_uid==994 and info.st_nlink==1
                      and info.st_size<=32*2**20,"Estado privado no verificable")
            return json.loads(f.read(32*2**20+1))
    i.require(re.fullmatch("[a-f0-9-]{36}",sid),"Sesión no verificable")
    job = home/"case"
    path = job/"sessions"/(sid+".json")
    if not path.exists():
        return {}
    state = read(path)
    i.require(state["id"]==sid,"Estado de otra sesión")
    result = dict(rankings=len(state["rankings"]),panels=len(state["panels"]),turns=len(state["turns"]),receipts=[])
    code=state.get("stop_code")
    detail=state.get("stop_detail")
    if code == "WORKER_INTERRUPTED" and state.get("workers"):
        last = state["workers"][-1]
        if last.get("status") == "interrupted":
            detail = last.get("reason")
    if isinstance(detail,str) and re.fullmatch("PGX_[A-Z0-9_]{2,72}",detail):
        result["diagnosis"]=detail
    if isinstance(code,str) and re.fullmatch("[A-Z_0-9]{2,64}",code):
        result["stop_code"]=code
    for n in (1,2,3):
        receipt=job/"observer-receipts"/sid/f"Q{n}.json"
        if not receipt.exists():
            continue
        row=read(receipt)
        answer=row["result"]
        times=(answer["elapsed_seconds"],row["exchange_seconds"])
        i.require(row["session_id"]==sid and row["sha256"]==i.digest({k:v for k,v in row.items() if k!="sha256"})
                  and type(answer["cached"]) is bool and all(type(v) in (float,int) and math.isfinite(v)
                  and 0<=v<=3600 for v in times),"Entrega no verificable")
        result["receipts"].append(dict(round=n,cached=answer["cached"],generated=answer["model"] is not None,
                                        elapsed_s=times[0],exchange_s=times[1],sha256=row["sha256"]))
    return result


def visual_commands(i, base, tree, data, home, commands):
    """Deriva un único lote del perfil visual de desarrollo seleccionado en esta ventana."""
    variant = data["variant"]
    spec = i.read_root_json(home/"supply.json")
    config = spec["config"]
    identity = i.read_root_json(home/"issuer.json")
    grant = i.read_root_json(home/"permission.json")
    previous = i.read_root_json(home/"scope.json")
    proposal = i.read_root_json(home/"state/refinement.proposal.json")
    fixed = proposal["fixed_inputs"]
    session = previous["session_id"]
    slot = "vlm-e3" if variant in DIALOGUE_VARIANTS else "vlm-e0"
    inbox = home/"inbox"
    request = i.read_root_json(inbox/(slot+".request.json"))
    batch = request["operation"]["operation_id"]
    prefix = i.read_root_json(home/("state/e3.json" if slot == "vlm-e3" else "state/e0.json"))
    terminal = i.read_root_json(home/"state/handoff.terminal.json")["terminal"]
    i.require(variant in VISUAL_VARIANTS and identity["purpose"] == "development_"+variant.lower()
              and identity["vlm_assets_sha256"] == i.digest(data["vlm_assets"])
              and identity["deployment"] == tree.name and identity["nonce"] == home.name
              and identity["mounts"] == data["mounts_sha256"] == spec["native_mounts"]["sha256"]
              and i.digest(identity) == grant["authority_sha256"] == spec["issuer_sha256"]
              and i.digest(grant) == config["approved_permission"] and grant["approved"] is True
              and grant["session_id"] == session and grant["expires_at"] == identity["expires_at"]
              and grant["manifest_sha256"] == config["approved_manifest"] == i.digest(previous)
              and previous["development_only"] is True and previous["campaign_authorized"] is False
              and matches_modules(i, previous, variant), "Rama visual fuera del permiso de desarrollo")
    i.require(terminal["status"] == "ADMITTED_AND_RELEASED" and terminal["output_sha256"] == i.digest(prefix)
              and prefix["pending_refinement"] == "vlm" and prefix["request_sha256"] == i.digest(request)
              and prefix["variant"] == variant and prefix["session_id"] == session
              and re.fullmatch(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}", batch)
              and proposal["contract"] == "atlas-pgx-refinement-stage/v1"
              and proposal["status"] == "SEALED_FOR_APPROVAL" and proposal["session_id"] == session
              and [s["id"] for s in proposal["stage_order"]] == [slot]
              and proposal["stage_order"][0]["kind"] == request["operation"]["stage"] == "vlm"
              and proposal["limits"]["operations"] == proposal["limits"]["total_model_calls"] == 1
              and fixed["handoff"] == request["handoff_sha256"] == prefix["refinement_sha256"]
              and fixed["stage_input"] == request["operation"]["input_sha256"]
              and fixed["native_plan"] == request["native_binding"]["plan_sha256"]
              and fixed["custody_receipt"] == config["custody_sha256"] == identity["custody"]
              and not os.path.lexists(home/"state/top10.json"), "Falta la entrega sellada al VLM")
    ticket = home/"bindings"/(batch+".json")
    i.require(not os.path.lexists(ticket) and datetime.now(timezone.utc)+timedelta(seconds=540)
              < datetime.fromisoformat(grant["expires_at"]), "No se puede reservar el lote en la ventana actual")
    target = folder(home/"visual", mode=0o711)
    state = folder(target/"state")
    permission = dict(grant, manifest_sha256=i.digest(proposal))
    i.require(i.digest(permission) != i.digest(grant), "Permisos de texto y lote coincidentes")
    i.save(target/"scope.json", encoded(proposal), 0o640, gid=1000)
    i.save(target/"permission.json", encoded(permission), 0o640, gid=1000)
    settings = dict(config, document=str(target/"scope.json"), permission=str(target/"permission.json"),
                    approved_manifest=i.digest(proposal), approved_permission=i.digest(permission), state=str(state))
    visual = dict(contract="atlas-custodian-session/v1", config=settings, issuer_sha256=i.digest(identity),
                  inputs=str(inbox), observer=None, native_mounts=spec["native_mounts"], review_client=spec["review_client"])
    i.save(target/"supply.json", encoded(visual), 0o600)
    supervisor = visual_supervisor(i, i.read_root_json(home/"supervisor.json"), grant, permission)
    i.save(target/"supervisor.json", encoded(supervisor), 0o640, gid=1000)
    args = {
        "issuer":role(base,tree,data,home,"issuer",["pgx_publish_reserved_operation.py",target/"supply.json",
                 "--session-sha256",i.digest(visual)],writable=[state,inbox,home/"bindings",Path(config["operations"])]),
        "operator":role(base,tree,data,home,"operator",["pgx_review_producer.py","--config",target/"supervisor.json",
                  "--native-config",home/"mounts.json","--consume",target/"scope.json",target/"permission.json",inbox,home/"work"],
                  writable=[Path(supervisor[k]) for k in ("outbox","state","lease_root","packets")]+[home/"work"]),
        "runner":commands["runner"],
    }
    return target, args, ticket, slot


def complete_visual(i, base, tree, data, home, commands, primary):
    """No se solicita un segundo trabajo textual ni una respuesta del observador."""
    if (data.get("variant") not in VISUAL_VARIANTS or primary["reservations"]
            or primary["closed"][-1:] != ["handoff"] or any(primary["actors"].values())
            or not os.path.lexists(home/"state/refinement.proposal.json")):
        return None
    target, args, ticket, slot = visual_commands(i, base, tree, data, home, commands)
    activate_visual(i, base, tree, data, home)
    record = follow(i, target, args, ticket=ticket)
    if record["reservations"] or record["closed"] != [slot] or any(record["actors"].values()):
        return record
    # El libro de texto ya está cerrado. Solo se reconcilian el trabajo y la salida visual.
    with (target/"ranking.log").open("xb") as log:
        last = subprocess.run(commands["issuer"], stdin=subprocess.DEVNULL, stdout=log, stderr=log)
    record["actors"]["ranking"] = last.returncode
    return record


def finish_stages(i, base, tree, data, home, commands, primary, *, projection=None):
    """Conservar los canales hasta que concluyan las reservas de ambos libros."""
    i.require(not primary["reservations"], "Reserva pendiente de conciliación")
    try:
        return complete_visual(i, base, tree, data, home, commands, primary)
    finally:
        state = home/"visual/state"
        if all(p.with_name(p.name.replace(".reserved.", ".terminal.")).exists()
               for p in state.glob("*.reserved.json")):
            service_window(i, base, tree, data, home, enable=False, projection=projection)


def check_primary_close(i, result):
    """Comunicar todos los fallos de cierre sin exportar entradas ni respuestas privadas."""
    failures = []
    if result["reservations"]:
        failures.append("reservas pendientes")
    if result["closed"][-1:] != ["handoff"]:
        failures.append("falta el traspaso final")
    actors = result["actors"]
    if set(actors) != {"issuer", "operator", "runner"}:
        failures.append("inventario de actores distinto")
    for role, name in (("issuer","emisor"), ("operator","operador"), ("runner","ejecutor")):
        code = actors.get(role)
        if type(code) is not int:
            failures.append(name+" sin código de salida")
        elif code:
            failures.append(name+" terminó con código "+str(code))
    i.require(not failures, "Cierre de sesión · " + " · ".join(failures))


def verify_delivery(i, home, variant, primary, visual):
    """Verificar el cierre de E0 o E3. El emisor ya ha reconstruido la puntuación."""
    check_primary_close(i, primary)
    state = home/"state"
    scope = i.read_root_json(home/"scope.json")
    dialogue = variant in DIALOGUE_VARIANTS
    requested = os.path.lexists(state/"refinement.proposal.json")
    i.require(matches_modules(i, scope, variant) and requested == (visual is not None)
              and (not requested or variant in VISUAL_VARIANTS), "Entrega ajena a la variante")
    metrics = primary["runner_metrics"]
    if requested:
        slot = "vlm-e3" if dialogue else "vlm-e0"
        i.require(not visual["reservations"] and visual["closed"] == [slot]
                  and visual["actors"] == {"issuer":0, "runner":0, "operator":0, "ranking":0},
                  "El lote visual quedó sin acreditar. Consultar el expediente de PGX")
        # La primera pasada pausa antes del VLM. Solo la reanudación tiene el código de parada final.
        resumed = visual["runner_metrics"]
        i.require(all(resumed[k] == metrics[k] for k in ("rankings","panels","turns","receipts")),
                  "El refinamiento cambió las recuperaciones o las respuestas del diálogo")
        metrics = resumed
    final = i.read_root_json(state/"top10.json")
    i.require(final["session_id"] == scope["session_id"] and final.get("variant","V05") == variant
              and len(final["top10"]) == 10 and "pending_refinement" not in final
              and (final.get("vlm_batches",0) == int(requested)), "Ranking incompleto o de otra sesión")
    if not requested:
        terminal = i.read_root_json(state/"handoff.terminal.json")["terminal"]
        i.require(terminal["status"] == "ADMITTED_AND_RELEASED" and terminal["output_sha256"] == i.digest(final),
                  "El ranking no coincide con la entrega liberada")
    return dict(primary, runner_metrics=metrics)




def follow(i, home, commands, *, ticket=None):
    """Solo exporta contadores, etapa y códigos de diagnóstico. Los datos quedan bajo sus roles."""
    processes = {}
    descriptor = i.read_root_json(home/"scope.json")
    stages = [x["id"] for x in descriptor["stage_order"]]
    state = home/"state"
    captured = {}
    def report():
        def present(slot, kind):
            return (state / (slot+"."+kind+".json")).is_file()
        closed = [s for s in stages if present(s, "terminal")]
        pending = [s for s in stages if present(s, "reserved") and s not in closed]
        status = {name: p.poll() for name,p in processes.items()}
        codes = {name:errors(i,home,name) for name, result in status.items() if result}
        if status.get("runner") is not None and not captured:
            try:
                captured["runner_metrics"] = metrics(i,home if ticket is None else home.parent,descriptor["session_id"])
            except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
                captured["runner_metrics"] = {"unverified":True}
        return dict(closed=closed, reservations=pending, actors=status, errors=codes, **captured,
                    recorded_at=datetime.now(timezone.utc).isoformat())
    def publish():
        record = report()
        i.save(home/"progress.json",encoded(record),0o640,gid=1000,replace=(home/"progress.json").exists())
        return record
    def start(name):
        with (home/(name+".log")).open("xb") as log:
            processes[name] = subprocess.Popen(commands[name],stdin=subprocess.DEVNULL,stdout=log,stderr=log)
    start("operator")
    start("issuer")
    old = None
    while True:
        if "runner" not in processes and (ticket is None or ticket.is_file()):
            start("runner")
        record = publish()
        check = record["closed"], record["reservations"], record["actors"]
        if check != old:
            print("Atlas ·",len(check[0]),"cierres · reservas",check[1],"· procesos",check[2],flush=True)
            old = check
        if all(code is not None for code in check[2].values()):
            break
        sleep(3)
    for name, result in record["actors"].items():
        if result:
            codes = errors(i, home, name)
            print("Atlas ·",name,"código",result,*codes[-6:],flush=True)
    return record


def active_release(i,update,base,tree,delta):
    files = update.contents(base,delta)
    i.protected(tree,directory=True)
    for path in tree.rglob("*"):
        i.protected(path,directory=path.is_dir())
    i.require({str(p.relative_to(tree)):p.read_bytes() for p in tree.rglob("*") if p.is_file()} == files,
              "Contenido de la revisión activa divergente")
    owner, observer = update.previous_settings(i,base,PARENT,files)
    active = update.settings(base,tree,(*update.FOLDERS,"schemas"))
    active[i.OBSERVER] = observer[i.OBSERVER]
    for unit,value in active.items():
        target = i.override_path(unit).with_name("zz-atlas-exterior.conf")
        i.protected(target)
        i.require(target.read_bytes()==value and i.systemctl("is-active",unit)=="active",
                  "Cambió la revisión exterior activa")
    return owner


def execute(i, update, delta, data, *, previous=None):
    i.require(os.getuid() == os.geteuid() == 0, "Se requiere sudo en la terminal de PGX")
    os.umask(0o077)
    base, tree = preview(i,update,delta,data)
    cutoff = datetime.fromisoformat(data["deadline"])
    i.require(datetime.now(timezone.utc)+timedelta(minutes=9) < cutoff <= datetime.fromisoformat(update.EXPIRY),
              "No queda margen de despacho y cierre en esta ventana")
    i.protected(ROOT,directory=True)
    for item in data["inputs"].values():
        input_bytes(item)
    retired = None
    if previous is None:
        update.activate(i,delta,parent=PARENT)
    else:
        same = tree.name == "exterior-" + previous["profile"]
        if same:
            # La imagen ya está activa. Cambiar solo el catálogo de la sesión.
            active_release(i,update,base,tree,delta)
        retired = retire_initial(i,update,base,data,previous)
        if not same:
            update.activate(i,delta,parent=previous["profile"],observer_parent=PARENT,retired=retired)
    variant = data.get("variant", "V05")
    i.require(variant in ("V01","V02","V03","V04","V05"), "Rama fuera del perfil")
    home = folder(ROOT / (variant.lower()+"-"+uuid4().hex),mode=0o711)
    print("Atlas · Expediente",home,flush=True)
    if previous and previous.get("reason")=="LAUNCHER_PREFLIGHT":
        report=probe_launcher(i,base,home,previous,corrected=False)
        if not report["passed"]:
            i.require(report.get("error")=="PGX_LAUNCH_ISOLATION_UNVERIFIED"
                      and (report["library_submount"] or report["cgroup_submount"]),
                      "El sondeo del lanzador no corresponde al fallo conocido")
            launcher_libraries(i,folder(home/"lib"),data["launcher_libraries"])
            final=probe_launcher(i,base,home,previous,corrected=True)
            i.require(final["passed"] and final["seconds"]<9.5 and final["psi"] is True,
                      "Falta acreditar el montaje del lanzador")
        else:
            raise ValueError("No se reprodujo el bloqueo del lanzador. La reserva previa queda retirada")
        i.require(datetime.now(timezone.utc)+timedelta(minutes=8)<cutoff,"Ventana agotada durante la sonda")
    commands = prepare(i,update,base,tree,data,home,cutoff)
    service_window(i,base,tree,data,home,enable=True,retired=retired)
    result = follow(i,home,commands)
    visual = finish_stages(i, base, tree, data, home, commands, result)
    verify_delivery(i, home, variant, result, visual)
    print("Atlas · Canales restituidos.", variant, "Top-10 verificado.", flush=True)


def revocation_state(i, pgx, home, permission):
    """Solo el emisor puede completar la segunda marca con la misma acta."""
    name = permission + ".revoked"
    operation, grant = (pgx / directory / name for directory in ("operations", "grants"))
    if not os.path.lexists(operation):
        i.require(not os.path.lexists(grant), "Orden de revocación incompatible")
        return "absent"
    expected = dict(permission=permission, receipt=i.digest(i.read_root_json(home / "retirement.json")))
    i.require(i.read_root_json(operation) == expected, "Acta de revocación distinta en operaciones")
    if not os.path.lexists(grant):
        return "pending_grant"
    i.require(i.read_root_json(grant) == expected, "Acta de revocación distinta en concesiones")
    return "complete"


def verify_initial(i,base,previous,*,revoked=False, pending_grant=False):
    """Admite solo el E0 preexistente y sin intención nativa del que se ha conservado la reserva."""
    home = ROOT/previous["name"]
    pgx = base/"pgx"
    i.require(re.fullmatch("v05-[a-f0-9]{32}",previous["name"]), "Identidad de expediente no admisible")
    i.protected(home,directory=True)
    for name in ("scope.json","permission.json","mounts.json"):
        i.protected(home/name)
        i.require(i.file_hash(home/name)==previous[name],"Cambió el expediente anterior")
    grant = i.read_root_json(home/"permission.json")
    doc = i.read_root_json(home/"scope.json")
    key, native = previous["dispatch"], previous["native"]
    permission = i.digest(grant)
    i.require(all(i.HEX.fullmatch(v) for v in (key,native,permission,previous["profile"]))
              and grant["manifest_sha256"]==i.digest(doc) and grant["approved"] is True
              and doc["development_only"] is True and doc["campaign_authorized"] is False
              and doc["session_id"]==grant["session_id"] and doc["fixed_inputs"]["dialogue_profile"]==previous["profile"],
              "Sesión previa ajena a la conciliación")
    settings = i.read_root_json(home/"supervisor.json")
    i.require(settings["derivation_authority_sha256"]==permission and settings["derived_operations"]==str(pgx/"operations"),
              "Autoridad anterior divergente")
    ops = pgx/"operations"
    files = previous["registry"]
    archived = previous.get("archived",{})
    prior_marks = {k for k in archived if k.endswith(".revoked")}
    for mark in prior_marks:
        i.require(re.fullmatch("[0-9a-f]{64}[.]revoked",mark)
                  and i.read_root_json(ops/mark)==i.read_root_json(pgx/"grants"/mark)
                  and i.read_root_json(ops/mark)["permission"]==mark[:-8], "Revocación previa divergente")
    i.require(set(files)=={key+".json",key+".launch.json",permission+".ledger"}|set(archived)
              and all(files[k]==seal for k,seal in archived.items())
              and all(i.file_hash(ops/k)==sha for k,sha in files.items()), "Registro inicial divergente")
    marker = permission+".revoked"
    expected = {marker} if revoked else set()
    state = "complete" if revoked else "pending_grant" if pending_grant else "absent"
    i.require(revocation_state(i, pgx, home, permission) == state, "Estado de revocación inesperado")
    operations = {marker} if pending_grant else expected
    budget = i.read_root_json(pgx/"inputs/observer.budget.json")
    i.require({f.name for f in ops.iterdir()}==set(files)|operations
              and {f.name for f in (pgx/"grants").iterdir()}=={budget["observer_sha256"]+".budget.json"}|expected|prior_marks
              and doc["fixed_inputs"]["observer_budget"]==budget["sha256"], "Hay más operaciones o preguntas")
    record = i.read_root_json(ops/(key+".json"))
    claim = record["scope"]
    i.require(i.digest(claim)==key and claim["native_operation_sha256"]==native and claim["profile"]=="qwen-text"
              and claim["session_id"]==doc["session_id"] and record["approval"]["authority_sha256"]==permission,
              "La operación previa pertenece a otro emisor")
    packet = Path(settings["packets"])/native
    for where in (packet,Path(settings["native_state"])/native,Path(settings["state"])):
        i.protected(where,uid=1000,directory=True)
    for name in ("execution","mount-root","dq56-control"):
        if previous.get("reason") in {"STALE_NATIVE_SOURCES","LAUNCHER_PREFLIGHT","UNSTARTED_E0"}:
            i.require(not os.path.lexists(packet/name),"Apareció un destino nativo")
            continue
        i.protected(packet/name,uid=1000,directory=True)
        i.require(not any((packet/name).iterdir()),"Evidencia de actividad en el destino")
    if previous.get("reason")=="STALE_NATIVE_SOURCES":
        entries = json.loads((packet/"mount.json").read_bytes())["bindings"]
        absent = [x for x in entries if not os.path.lexists(x["source"])]
        stale = base.parent/("exterior-"+previous["missing_profile"])
        i.require(len(absent)==118 and sum(Path(x["source"]).is_relative_to(stale) for x in absent)==117
                  and not os.path.lexists(stale), "Cambio en las rutas de montaje ausentes")
    if previous.get("reason") in {"LAUNCHER_PREFLIGHT","UNSTARTED_E0"}:
        entries = json.loads((packet/"mount.json").read_bytes())["bindings"]
        absent = [x["source"] for x in entries if not os.path.lexists(x["source"])]
        i.require(absent==[str(packet/"dq56-control")] and len(entries)==3111,
                  "La vista de E0 cambió tras la reserva")
    reserve = Path(settings["state"])/(key+".reserved.json")
    i.protected(reserve,uid=1000)
    i.require(i.file_hash(reserve)==previous["reserved"] and i.file_hash(packet/"pending.json")==previous["pending"]
              and i.file_hash(packet/"mount.json")==claim["mount_sha256"]
              and i.file_hash(packet/"authorization.operator.json")==claim["native_approval_sha256"]
              and not os.path.lexists(Path(settings["state"])/(key+".terminal.json"))
              and {p.name for p in (Path(settings["native_state"])/native).iterdir()}=={"supervisor.lock"}
              and not any(Path(settings["outbox"]).iterdir()) and not any(Path(settings["lease_root"]).glob(native+".*"))
              and not os.path.lexists(Path(settings["lease_root"])/"owner.json"),"Apareció evidencia de ejecución")
    return settings


def restore_retired_channels(i, base, tree, data, home, checks, *, projection=None):
    """Tras una retirada previa, comprobar el estado efectivo sin reiniciar de nuevo."""
    units = (i.LAUNCHER, i.UNIT.name)
    paths = [i.override_path(unit).with_name("zz-atlas-sesion.conf") for unit in units]
    if any(os.path.lexists(p) for p in paths):
        i.require(all(os.path.lexists(p) for p in paths), "Relevo Atlas incompleto")
        service_window(i,base,tree,data,home,enable=False,projection=projection)
    checks()
    for unit, name in zip(units, ("launcher", "supervisor"), strict=True):
        active = i.systemctl("show", unit, "-p", "BindReadOnlyPaths", "--value").split()
        destination = str(base / "pgx" / (name + ".json"))
        i.require(i.systemctl("is-active", unit) == "active"
                  and not any(row.partition(":")[2].split(":")[0] == destination
                              or row.startswith(str(home) + "/") for row in active),
                  "Queda una sesión vinculada a Atlas")


def retire_initial(i,update,base,data,previous,*,projection=None):
    home = ROOT/previous["name"]
    tree = base.parent/("exterior-"+previous["profile"])
    pgx = base/"pgx"
    spec = i.read_root_json(home/"supply.json")
    config = spec["config"]
    receipt = home/"retirement.json"
    old = i.read_root_json(home/"progress.json")
    i.require(old["closed"]==[] and old["reservations"]==["qwen-e0"] and old["actors"]["runner"]==1
              and (previous.get("reason") in {"STALE_NATIVE_SOURCES","LAUNCHER_PREFLIGHT","UNSTARTED_E0"} or i.read_root_json(home/"recovery.json").get("client")==1)
              and config["approved_permission"]==i.digest(i.read_root_json(home/"permission.json"))
              and config["operations"]==str(pgx/"operations") and spec["observer"]["grants"]==str(pgx/"grants"),
              "Solo se puede retirar la reserva preexistente de E0")
    checks = lambda: verify_initial(i,base,previous,revoked=True)
    if not receipt.exists():
        setup = verify_initial(i,base,previous)
        with i.idle_lease(Path(setup["lease_root"])):
            verify_initial(i,base,previous)
            evidence = dict(contract="atlas-development-unstarted-e0/v1", dispatched=previous["dispatch"],
                            native=previous["native"], permission=config["approved_permission"],
                            consumed=True, terminal_observed=False, worker_started=False,
                            reason=previous.get("reason","PREEXISTING_EMPTY_OUTPUT"), at=datetime.now(timezone.utc).isoformat())
            if previous.get("reason") in {"LAUNCHER_PREFLIGHT","UNSTARTED_E0"}:
                counters=metrics(i,home,i.read_root_json(home/"scope.json")["session_id"])
                i.require(counters==old["runner_metrics"] or {k:v for k,v in counters.items()
                          if k!="diagnosis"}==old["runner_metrics"], "Datos de cierre distintos")
                evidence["runner_metrics"]=counters
            i.save(receipt,encoded(evidence),0o640,gid=1000)
    permission = config["approved_permission"]
    act = i.read_root_json(receipt)
    i.require(act["contract"] == "atlas-development-unstarted-e0/v1" and act["permission"] == permission
              and act["dispatched"] == previous["dispatch"] and act["native"] == previous["native"]
              and act["reason"] == previous.get("reason", "PREEXISTING_EMPTY_OUTPUT")
              and act["consumed"] is True and act["worker_started"] is False and act["terminal_observed"] is False,
              "Acta de revocación ajena a la reserva")
    state = revocation_state(i, pgx, home, permission)
    if state != "complete":
        verify_initial(i, base, previous, pending_grant=state == "pending_grant")
        cmd = role(base,tree,data,home,"issuer",["pgx_publish_reserved_operation.py",home/"supply.json",
                   "--session-sha256",i.digest(spec),"--revoke-sha256",i.digest(act)],
                   writable=[home/"state",pgx/"operations",pgx/"grants"])
        response = json.loads(update.check_role("revoke",*cmd))
        i.require(response==dict(status="REVOKED",permission_sha256=config["approved_permission"]),
                  "El emisor no confirmó la retirada de E0")
    checks()
    for _ in range(45):
        if all(code is not None for code in i.read_root_json(home/"progress.json")["actors"].values()):
            break
        sleep(1)
    else:
        raise ValueError("Hay roles de la sesión anterior sin cerrar")
    i.require(not any((home/"questions").iterdir()),"Hay preguntas pendientes")
    restore_retired_channels(i,base,tree,data,home,checks,projection=projection)
    print("Atlas · Reserva de E0 conservada y revocada sin ejecución nativa. Cero preguntas.",flush=True)
    return checks


# Solo UID 995 consulta su propio perfil y las ventanas de uso. No se exportan
# datos de la cuenta, nombres de imágenes, sesiones ni respuestas.
QUOTA = r"""
import json,os,sys,stat
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from scripts import run_pgx_session_observer as observer
assert os.getuid()==os.geteuid()==995 and Path.home()==observer.HOME
cfg=observer.photo_profile(Path(sys.argv[2]),0)
observer.check_operational_context(observer.CODEX,cfg)
root=observer.HOME/"development/cache"/sys.argv[3]
info=root.lstat()
assert root.resolve(strict=True)==root and stat.S_ISDIR(info.st_mode) and info.st_uid==995 and not info.st_mode&0o077
if len(sys.argv)>5:
    from src.tfg_phase0.factorial_observer import private_read, digest
    proof=json.loads(sys.argv[5])
    def checked(key,suffix):
        assert len(key)==64 and all(c in '0123456789abcdef' for c in key)
        path=root/(key+"."+suffix+".json")
        meta=path.lstat()
        assert stat.S_ISREG(meta.st_mode) and meta.st_nlink==1 and meta.st_uid==995 and not meta.st_mode&0o077
        return private_read(path)
    attempt=checked(proof["request"],"attempt")
    result=checked(proof["request"],"result")
    assert result["sha256"]==proof["result"] and result["observer_sha256"]==sys.argv[3]
    assert attempt["request_sha256"]==result["request_sha256"]==digest(result["request"])==proof["request"]
    assert attempt["started_at"]==result["date"] and result["model"]=="gpt-6.1-terra"
    quota=checked(proof["operation"],"quota")
    release=checked(proof["operation"],"released")
    assert quota["operation_sha256"]==release["operation_sha256"]==proof["operation"]
    assert release["sha256"]==proof["release"]
    if "cached_operation" in proof:
        recovered = checked(proof["cached_operation"],"released")
        assert recovered["sha256"] == proof["cached_release"]
        assert recovered["operation_sha256"] == proof["cached_operation"] != proof["operation"]
        assert not os.path.lexists(root/(proof["cached_operation"]+".quota.json"))
reading=observer.check_live_windows(allow_empty=sys.argv[4]=="after")
counts={suffix:len([p for p in root.iterdir() if p.name.endswith("."+suffix+".json")])
        for suffix in ("attempt","quota","released")}
print(json.dumps(dict(**reading,**counts)))
"""


def cached_deliveries(i, prior):
    if prior is None:
        return 0
    if "cached_operation" not in prior and "cached_release" not in prior:
        return 1
    for field in ("operation","release"):
        name = "cached_"+field
        i.require(isinstance(prior.get(name), str) and i.HEX.fullmatch(prior[name]) and prior[name] != prior[field],
                  "Q1 · entrega anterior incompleta o duplicada en "+name)
    return 2


def check_quota(i, value, *, before, prior=None):
    extra = cached_deliveries(i, prior)
    i.require(set(value) == {"at","attempt","quota","released","remaining"}
              and all(type(value[k]) is int and 0 <= value[k] <= 3+(extra if k=="released" else 0) for k in ("attempt","quota","released"))
              and isinstance(value["remaining"], dict)
              and 0 < len(value["remaining"]) <= 2
              and set(value["remaining"]) <= {"codex/primary","codex/secondary"}
              and all(type(v) is int and int(before) <= v <= 100 for v in value["remaining"].values())
              and abs((datetime.now(timezone.utc)-datetime.fromisoformat(value["at"])).total_seconds()) < 90,
              "Cuota incluida sin acreditación reciente")
    if prior is not None:
        i.require(all(i.HEX.fullmatch(prior[k]) for k in ("request","operation","result","release","output")),
                  "Q1 · faltan los compromisos de la primera generación")
        i.require(1 <= value["attempt"] == value["quota"] and extra-1 <= value["released"]-value["attempt"] <= extra,
                  "Q1 · contadores de generación y entrega incoherentes")
        if before:
            i.require(value["attempt"] == 1 and value["released"] == extra, "Q1 · no coinciden el consumo y las entregas previas")
    elif before:
        i.require(value["attempt"] == value["quota"] == value["released"] == 0,
                  "Hay operaciones de observación previas. Preservar el saldo y conciliar")


def account(i, update, base, owner, home, manifest, *, before, prior=None):
    phase = "before" if before else "after"
    parent = manifest["parent_sha256"]
    i.require(i.HEX.fullmatch(parent), "Identidad de archivo ausente")
    i.running(i.OBSERVER,i.OBSERVER_IPC,995,base)
    props = ["NoNewPrivileges=yes","CapabilityBoundingSet=","UMask=0077","ProtectHome=yes",
             "ProtectSystem=strict","PrivateTmp=yes","PrivateDevices=yes","ProtectProc=invisible",
             "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6","RuntimeMaxSec=55","LimitCORE=0",
             *i.observer_mounts(),"ReadWritePaths="+safe(i.OBSERVER_HOME/".codex")]
    raw = update.check_role("quota","/usr/bin/systemd-run","--quiet","--pipe","--wait","--collect",
        "--expand-environment=no","--uid=atlas-observer",*("--property="+opt for opt in props),
        "/usr/bin/env","-i","PATH=/usr/bin:/bin","LANG=C.UTF-8","HOME="+safe(i.OBSERVER_HOME),
        i.PYTHON,"-IB","-c",QUOTA,owner,base/"pgx/photo.json",parent,phase,*([json.dumps(prior)] if prior else []))
    reading = json.loads(raw)
    check_quota(i,reading,before=before,prior=prior)
    i.save(home/("quota-"+phase+".json"),encoded(reading),0o640,gid=1000)
    print("Atlas · Cuota incluida restante",reading["remaining"],"· intentos",reading["attempt"],flush=True)
    return reading


def verify_observer_identity(i, manifest):
    i.require(manifest["sha256"] == i.digest({k:v for k,v in manifest.items() if k != "sha256"})
              and manifest["model"] == "gpt-6.1-terra" and manifest["model_reasoning_effort"] == "low"
              and manifest["forced_login_method"] == "chatgpt" and manifest["custody_only"] is False
              and manifest["documents"] == 1 and manifest["grant_publisher_uid"] == 0,
              "Identidad de observador no autorizada")


def previous_budget(i, update, pgx, manifest):
    old = i.read_root_json(pgx/"inputs/observer.budget.json")
    parent = manifest["parent_sha256"]
    i.require(i.HEX.fullmatch(parent) and old["contract"] == "atlas-observer-included-only/v1"
              and old["observer_sha256"] == parent and old["additional_spend_allowed"] is False
              and type(old["maximum_calls"]) is int and old["maximum_calls"] == 3
              and old["sha256"] == i.digest({k:v for k,v in old.items() if k != "sha256"})
              and old["expires_at"] == update.EXPIRY
              and datetime.fromisoformat(old["confirmed_at"]) < datetime.fromisoformat(update.EXPIRY)
              <= datetime.now(timezone.utc) and i.HEX.fullmatch(old["proof_sha256"])
              and old == i.read_root_json(pgx/"grants"/(parent+".budget.json")),
              "El permiso previo no coincide con la ventana retirada")
    return old


def activate_budget(i, pgx, staged, old, fresh):
    """Conservar ambos originales y el relevo. Llamar con StageLease libre y en exclusiva."""
    from stat import S_IMODE
    now = datetime.now(timezone.utc)
    start, stop = map(datetime.fromisoformat,(fresh["confirmed_at"],fresh["expires_at"]))
    expected = {**old, "confirmed_at":start.isoformat(), "expires_at":stop.isoformat()}
    del expected["sha256"]
    i.require(datetime.fromisoformat(old["expires_at"]) <= start <= now < stop <= start+timedelta(hours=6)
              and fresh == {**expected,"sha256":i.digest(expected)} and old["additional_spend_allowed"] is False
              and fresh["additional_spend_allowed"] is False and fresh["maximum_calls"] == 3
              and type(fresh["maximum_calls"]) is int and i.HEX.fullmatch(old["observer_sha256"]),
              "La nueva autorización debe ser independiente y limitada")
    locations = ("inputs/observer.budget.json","grants/"+old["observer_sha256"]+".budget.json")
    changes = []
    for key in locations:
        target = pgx/key
        info = i.protected(target)
        mode = S_IMODE(info.st_mode)
        i.require(i.read_root_json(target) == old and i.read_root_json(staged/key) == fresh
                  and mode == (0o640 if key.startswith("grants/") else 0o600),
                  "Los registros de custodia no coinciden")
        original = target.read_bytes()
        backup = staged/("prior-"+target.parent.name+".json")
        i.save(backup,original,0o600)
        i.require(backup.read_bytes() == original, "No se pudo conservar el permiso previo")
        changes.append((target,original,(staged/key).read_bytes(),mode,info.st_gid))
    try:
        for target,original,replacement,mode,gid in changes:
            i.require(target.read_bytes() == original, "Cambio de presupuesto concurrente")
            i.save(target,replacement,mode,gid=gid,replace=True)
        i.require(all(i.read_root_json(pgx/key) == fresh for key in locations),"Alta incompleta")
    except BaseException:
        for target,original,replacement,mode,gid in reversed(changes):
            if target.read_bytes() == replacement:
                i.save(target,original,mode,gid=gid,replace=True)
        raise


def verified_projection(i, previous, pins):
    """Volver a usar la proyección de sistema contrastada por la sonda inerte."""
    proof = ROOT/("sonda-"+previous["dispatch"][:16])
    i.protected(proof,directory=True)
    report = i.read_root_json(proof/"probe-session.json")
    i.require(report["passed"] is True and report["psi"] is True and 0 < report["seconds"] < 9.5
              and report["library_submount"] is False and report["cgroup_submount"] is False,
              "No consta el aislamiento del lanzador")
    lib = proof/"lib"
    i.protected(lib,directory=True)
    found = set()
    for path in lib.rglob("*"):
        i.protected(path,directory=path.is_dir())
        if path.is_file():
            name = path.relative_to(lib).as_posix()
            if name in pins:
                found.add(name)
                seal = pins[name]
            else:
                i.require(name.startswith(("python3.12/","python3/dist-packages/PIL/"))
                          and path.suffix in (".py",".so"), "Contenido inesperado en la proyección")
                source = Path("/usr/lib")/name
                i.protected(source)
                seal = i.file_hash(source)
            i.require(i.file_hash(path) == seal, "Cambió la proyección del sistema")
    i.require(found == set(pins) and pins, "Faltan bibliotecas")
    return lib


def mounted_profile(i, base, home, unit, name):
    pid = int(i.systemctl("show",unit,"-p","MainPID","--value"))
    i.require(pid > 1, "Falta el proceso Atlas")
    proc = Path("/proc")/str(pid)
    target = proc/"root"/base.relative_to("/")/"pgx"/(name+".json")
    i.require(os.path.samefile(target,home/(name+".json")), "El canal de sesión no coincide")
    return pid


def live_mounts(i, base, home, lib):
    """Contrastar las vistas de ambos procesos en ejecución antes de admitir al emisor."""
    for unit, name in ((i.LAUNCHER,"launcher"),(i.UNIT.name,"supervisor")):
        pid = mounted_profile(i, base, home, unit, name)
        proc = Path("/proc")/str(pid)
        if unit == i.LAUNCHER:
            mounts = [row.split() for row in (proc/"mountinfo").read_text().splitlines()]
            group = Path("/sys/fs/cgroup")/(proc/"cgroup").read_text().strip().split("::/",1)[1]
            i.require(group.name == unit and os.path.samefile(proc/"root/usr/lib",lib)
                      and any(m[4] == "/usr/lib" and "ro" in m[5].split(",") for m in mounts)
                      and not any(m[4].startswith(("/usr/lib/",str(group)+"/")) for m in mounts)
                      and i.systemctl("show",unit,"-p","MemoryAccounting","--value") == "yes"
                      and all({r.split()[0] for r in path.read_text().splitlines()} == {"some","full"}
                              for path in (group/"memory.pressure",Path("/proc/pressure/memory"))),
                      "Vista efectiva del lanzador o presión de memoria incompatible")
        i.require(int(i.systemctl("show",unit,"-p","MainPID","--value")) == pid,"Cambio de proceso")


def recover_unstarted(i, update, base, tree, data, home, archived, lib):
    """Conciliar exclusivamente la forma conocida de E0 sin intención de arranque."""
    config = i.read_root_json(home/"supervisor.json")
    ops = base/"pgx/operations"
    permission = i.digest(i.read_root_json(home/"permission.json"))
    entries = {p.name:i.file_hash(p) for p in ops.iterdir() if i.protected(p)}
    keys = [k[:-5] for k in entries.keys()-archived.keys() if re.fullmatch("[a-f0-9]{64}\\.json",k)]
    i.require(len(keys) == 1, "No hay una única operación E0 identificable")
    key, = keys
    native = i.read_root_json(ops/(key+".json"))["scope"]["native_operation_sha256"]
    i.require(i.HEX.fullmatch(native) and not os.path.lexists(ops/(permission+".revoked")),
              "Se requiere conciliación del operador")
    item = dict(name=home.name,profile=tree.name[9:],dispatch=key,native=native,
                registry=entries,archived=archived,reason="UNSTARTED_E0",
                reserved=i.file_hash(Path(config["state"])/(key+".reserved.json")),
                pending=i.file_hash(Path(config["packets"])/native/"pending.json"))
    item.update({k:i.file_hash(home/k) for k in ("scope.json","permission.json","mounts.json")})
    verify_initial(i,base,item)
    i.save(home/"unstarted.json",encoded(item))
    retire_initial(i,update,base,data,item,projection=lib)


def development_window(i, update, delta, data):
    """Una autorización personal para una trayectoria V05 sin reintentos."""
    i.require(os.getuid() == os.geteuid() == 0 and data["variant"] == "V05","Intervención administrativa V05")
    os.umask(0o077)
    base, tree = preview(i,update,delta,data)
    previous = data["previous"]
    i.require(tree.name == "exterior-"+previous["profile"] and previous["reason"] == "LAUNCHER_PREFLIGHT",
              "Revisión de partida distinta")
    cutoff = min(datetime.fromisoformat(data["deadline"]),datetime.now(timezone.utc)+timedelta(minutes=120))
    i.require(datetime.now(timezone.utc)+timedelta(minutes=15) < cutoff, "Margen insuficiente para despacho")
    for item in data["inputs"].values():
        input_bytes(item)
    i.protected(ROOT,directory=True)
    owner = active_release(i,update,base,tree,delta)
    lib = verified_projection(i,previous,data["launcher_libraries"])
    pgx = base/"pgx"
    prior = ROOT/previous["name"]
    checks = lambda: verify_initial(i,base,previous,revoked=True)
    settings = checks()
    i.require(all(v is not None for v in i.read_root_json(prior/"progress.json")["actors"].values())
              and all(not os.path.lexists(i.override_path(unit).with_name("zz-atlas-sesion.conf"))
                      for unit in (i.LAUNCHER,i.UNIT.name)), "Hay otra sesión")
    archived = {**previous["registry"], **{p.name:i.file_hash(p) for p in (pgx/"operations").glob("*.revoked")}}
    manifest = i.read_root_json(pgx/"inputs/observer.manifest.json")
    verify_observer_identity(i,manifest)
    old = previous_budget(i,update,pgx,manifest)
    with i.idle_lease(Path(settings["lease_root"])):
        checks()
        home = folder(ROOT/("v05-"+uuid4().hex),mode=0o711)
        print("Atlas · Expediente",home,flush=True)
        for unit in (*i.ROLES,i.INVENTORY,"atlas-tfg-egreso.service"):
            i.require(i.systemctl("is-active",unit) == "active","Falta una unidad Atlas")
    account(i,update,base,owner,home,manifest,before=True)
    staged = folder(home/"budget")
    folder(staged/"grants")
    fresh = i.publish_budget(base,manifest,old["proof_sha256"],staging=staged,deadline=cutoff)
    commands = prepare(i,update,base,tree,data,home,cutoff,staging=staged)

    def verify():
        live_mounts(i,base,home,lib)
        checks()
        i.require(old == previous_budget(i,update,pgx,manifest)
                  and i.read_root_json(home/"scope.json")["fixed_inputs"]["observer_budget"] == fresh["sha256"]
                  and datetime.now(timezone.utc)+timedelta(minutes=9) < cutoff,
                  "Cambió la ventana antes de activar la cuota")
        activate_budget(i,pgx,staged,old,fresh)
    service_window(i,base,tree,data,home,enable=True,retired=checks,projection=lib,verify=verify)
    finish_window(i,update,base,tree,data,home,owner,manifest,commands,cutoff,archived,lib)


def completed_route(i, statuses):
    """Reconstruye las posiciones efectivas del libro sin importar módulos del proyecto como root."""
    admit, reject, memory = "ADMITTED_AND_RELEASED", "REJECTED_AND_RELEASED", "MEMORY_STOP_AND_RELEASED"
    route = []
    def visit(slot, allowed=(admit,)):
        i.require(statuses.get(slot) in allowed, "Falta un cierre válido en " + slot)
        route.append(slot)
        return statuses[slot]

    visit("qwen-e0")
    visit("ct2l-e0")
    for n in (1,2,3):
        visit(f"panel-q{n}")
        stops = 0
        for a in (1,2,3):
            suffix = f"a{a}-q{n}"
            result = visit("dq-"+suffix, (admit,reject,memory))
            if result == memory:
                stops += 1
                i.require(stops == 1, "Se agotó la recuperación de memoria")
            elif result == admit and visit("review-"+suffix, (admit,reject)) == admit:
                break
        else:
            raise ValueError("Se agotaron los intentos sin revisión favorable")
        visit(f"observer-q{n}")
        visit(f"qwen-e{n}")
        visit(f"ct2l-e{n}")
    visit("handoff")
    i.require(set(statuses) == set(route), "Hay actuaciones fuera de la rama elegida")
    return route


def check_dialogue_close(i, home, result, after, *, prior=None):
    """Los 33 lugares del presupuesto incluyen intentos condicionales que no siempre se consumen."""
    slots = result["closed"]
    check_primary_close(i, result)
    m = result["runner_metrics"]
    for field, expected in (("rankings",4),("turns",3),("panels",3)):
        i.require(type(m.get(field)) is int and m[field] == expected, "Recuento del ejecutor distinto en "+field)
    i.require(m.get("stop_code") == "MAX_ROUNDS", "El ejecutor no alcanzó el cierre de tres rondas")
    receipts = m.get("receipts")
    i.require(isinstance(receipts,list) and len(receipts) == 3, "Se necesitan tres recibos de respuesta")
    i.require(len({r["sha256"] for r in receipts}) == 3, "Recibos de respuesta duplicados")
    for n, row in enumerate(receipts,1):
        i.require(row["round"] == n, "Recibo fuera de orden en Q"+str(n))
        i.require(row["generated"] is True, "Falta la generación de Q"+str(n))
        i.require(row["cached"] is (prior is not None and n==1), ("Falta recuperación de Q" if prior is not None and n==1 else "Respuesta de caché en Q")+str(n))
    for field in ("attempt","quota","released"):
        i.require(type(after.get(field)) is int and after[field] == 3+(cached_deliveries(i,prior) if field=="released" else 0), "Contador del observador distinto en "+field)
    doc = i.read_root_json(home/"scope.json")
    approval = i.read_root_json(home/"permission.json")
    issuer = i.read_root_json(home/"issuer.log")
    state = home/"state"
    i.protected(state,directory=True)
    i.require(issuer == {"status":"SETTLED","slots":len(slots)} and doc["development_only"] is True
              and doc["campaign_authorized"] is False and approval["approved"] is True
              and approval["session_id"] == doc["session_id"] and approval["manifest_sha256"] == i.digest(doc)
              and 21 <= len(slots) <= len(doc["stage_order"]) == 33
              and slots == [step["id"] for step in doc["stage_order"] if step["id"] in slots]
              and all(re.fullmatch(r"[a-z0-9-]{1,32}", slot) for slot in slots), "Informe del emisor divergente")
    for suffix in ("issued","reserved","terminal"):
        i.require({f.name for f in state.glob("*."+suffix+".json")} == {s+"."+suffix+".json" for s in slots},
                  "Asientos incompletos o imprevistos de tipo "+suffix)
    statuses = {}
    for slot in slots:
        issued,reserved,closed = (i.read_root_json(state/(slot+"."+suffix+".json"))
                                  for suffix in ("issued","reserved","terminal"))
        op, terminal = issued["operation"], closed["terminal"]
        i.require(all(obj["sha256"] == i.digest({k:v for k,v in obj.items() if k != "sha256"})
                      for obj in (issued,reserved,closed,terminal))
                  and issued["sha256"] == reserved["issued_sha256"] and reserved["sha256"] == closed["reservation_sha256"]
                  and terminal["child_sha256"] == i.digest(op)
                  and op["trajectory_sha256"] == approval["manifest_sha256"]
                  and op["authorization_sha256"] == i.digest(approval) and op["session_id"] == doc["session_id"]
                  and op["slot_id"] == slot, "Asiento sin conciliar en "+slot)
        if slot=="observer-q1" and prior is not None:
            i.require(op["input_sha256"]==prior["request"] and terminal["native_terminal_sha256"]==prior["result"]
                      and terminal["output_sha256"]==prior["output"] and terminal["release_sha256"] not in (prior["release"], prior.get("cached_release"))
                      and terminal["validated_decision_sha256"]==receipts[0]["sha256"],"Q1 · continuidad sin demostrar")
        statuses[slot] = terminal["status"]
    i.require(completed_route(i,statuses) == slots, "Rama del emisor divergente")



def finish_window(i,update,base,tree,data,home,owner,manifest,commands,cutoff,archived,lib,*,prior=None):
    variant = data["variant"]
    i.require(variant in DIALOGUE_VARIANTS, "Ventana de diálogo incompatible")
    print("Atlas · Montajes verificados.",variant,"hasta",cutoff.isoformat(),flush=True)
    result = follow(i,home,commands)
    visual = None
    if not result["reservations"]:
        visual = finish_stages(i,base,tree,data,home,commands,result,projection=lib)
    elif not result["closed"] and result["reservations"] == ["qwen-e0"] and result["actors"]["runner"] == 1:
        recover_unstarted(i,update,base,tree,data,home,archived,lib)
    else:
        raise ValueError("Reserva pendiente. Conservar expediente y conciliar antes de otro despacho")
    after = account(i,update,base,owner,home,manifest,before=False,prior=prior)
    result = verify_delivery(i,home,variant,result,visual)
    check_dialogue_close(i,home,result,after,prior=prior)
    if prior is not None:
        print("Atlas · Q1 recuperada con permiso propio, Q2 y Q3 nuevas. Tres generaciones en total.",flush=True)
    if prior is not None:
        state=home/"state"
        commitment=i.read_root_json(state/"observer.commitment.json")
        i.require(i.HEX.fullmatch(commitment["expected_sha256"]) and
                  commitment["permission_sha256"]==i.digest(i.read_root_json(home/"permission.json"))
                  and commitment["sha256"]==i.digest({k:v for k,v in commitment.items() if k!="sha256"}),
                  "Falta el compromiso privado del emisor")
        transfer=i.read_root_json(state/"top10.json")
        i.require(i.digest(transfer)==i.read_root_json(state/"handoff.terminal.json")["terminal"]["output_sha256"]
                  and transfer["session_id"]==i.read_root_json(home/"scope.json")["session_id"]
                  and len(transfer["top50"])==50 and len(transfer["top10"])==10
                  and [p["candidate_id"] for p in transfer["top10"]]==[p["candidate_id"] for p in transfer["top50"][:10]],
                  "Entrega E3 divergente")
        summary=dict(development_only=True,campaign_authorized=False,closed=len(result["closed"]),
                     handoff_top10_verified=True,observer_commitment_sealed=True,private_review_pending=True,
                     prior_cached_answers=1,new_inferences=2,attempts_total=after["attempt"])
        i.save(home/"closure.json",encoded({**summary,"sha256":i.digest(summary)}),0o640,gid=1000)
    print("Atlas · Canales restituidos.",variant,"cerrada con tres intercambios y Top-10.",flush=True)


def verify_e0(i, record, decision, release, *, release_sha, native, key, slot, admitted):
    """Prueba el estado de cada despacho sin promover salidas vetadas ni repetir reservas."""
    terminal, after = decision["terminal"], decision["postflight"]
    proc = after["process"]
    i.require(record["sha256"] == i.digest({k:v for k,v in record.items() if k != "sha256"})
              and record["operation_sha256"] == key and record["release_sha256"] == release_sha
              and record["terminal_sha256"] == i.digest(terminal) == release["terminal_sha256"]
              and record["status"] == terminal["status"]
              and proc["terminated"] is True and proc["running"] is False
              and proc["execution_id"] == release["execution_id"]
              and release["cgroup_state"] == "removed" and release["postflight_sha256"] == i.digest(after)
              and release["lease"]["operation_sha256"] == native == after["lease_operation_sha256"]
              and native == terminal["operation_sha256"] and release["lease"]["operation_id"] == terminal["operation_id"]
              and after["resource_release_verified"] is True and after["worker_close_verified"] is True
              and after["exclusive_lease_verified"] is True and after["cuda_pids"] == []
              and after["policy_compliant"] is admitted and after["timed_out"] is False,
              "Liberación de E0 sin conciliar")
    if slot in ("qwen-e0","qwen-e1"):
        i.require(terminal["component"] == "qwen" and terminal["stage"] == slot[-2:].upper()
                  and terminal["mode"] == "real" and terminal["ground_truth_used"] is False
                  and terminal["release"]["cuda_released"] is True and terminal["release"]["worker_released"] is True
                  and terminal["process"] == proc, "E0 textual sin cierre")
        if admitted:
            i.require(terminal["status"] == "SUCCEEDED" and terminal["release"]["verified"] is True
                      and proc["exit_code"] == 0 and proc["oom_killed"] is False and after["stop_reason"] is None
                      and terminal["result"] is not None and terminal["output_sha256"] == i.digest(terminal["result"])
                      and i.HEX.fullmatch(record["output_sha256"]), "Falta la admisión textual")
        else:
            i.require(terminal["status"] == "FAILED" and terminal["result"] is None
                      and terminal["output_sha256"] is None and after["stop_reason"] == "foreign_cuda_or_ollama",
                      "Veto textual imprevisto")
    elif slot in ("dq-a1-q1", "dq-a2-q2") and admitted is False:
        i.require(terminal["component"]=="dq_pilot" and terminal["stage"]==("E0" if slot=="dq-a1-q1" else "E1")
                  and terminal["mode"]=="real" and terminal["ground_truth_used"] is False
                  and terminal["status"]=="STOPPED_MEMORY" and terminal["process"]==proc
                  and terminal["evidence"]["postflight_sha256"]==i.digest(after)
                  and all(terminal["release"][k] is True for k in ("verified","worker_released","cuda_released"))
                  and terminal["release"]["policy_compliant"] is False
                  and terminal["result"] is None and terminal["output_sha256"] is None and "output_sha256" not in record
                  and proc["exit_code"]==125 and proc["oom_killed"] is False and after["stop_reason"]=="host_resource_guard",
                  slot+" · veto de memoria o liberación divergente")
    elif slot in ("dq-a1-q1","dq-a2-q1","dq-a3-q1","dq-a1-q2"):
        i.require(admitted is True and terminal["component"]=="dq_pilot" and terminal["stage"]=="E"+str(int(slot[-1])-1)
                  and terminal["mode"]=="real" and terminal["ground_truth_used"] is False
                  and terminal["status"]=="SUCCEEDED" and terminal["process"]==proc
                  and terminal["evidence"]["postflight_sha256"]==i.digest(after)
                  and all(terminal["release"][k] is True for k in ("verified","worker_released","cuda_released","policy_compliant"))
                  and terminal["output_sha256"]==i.digest(terminal["result"]) and i.HEX.fullmatch(record["output_sha256"])
                  and proc["exit_code"]==0 and proc["oom_killed"] is False and after["stop_reason"] is None,
                  "DQ1 · generación sin cierre y liberación")
    elif admitted:
        i.require(slot in ("ct2l-e0","ct2l-e1") and terminal["status"] == "SUCCEEDED"
                  and terminal["postflight_sha256"] == i.digest(after) and terminal["release_verified"] is True
                  and terminal["runtime_profile"] == dict(device="CPU",dtype="float32",threads=4)
                  and i.HEX.fullmatch(terminal["ranking_sha256"]) and i.HEX.fullmatch(record["output_sha256"])
                  and proc["exit_code"] == 0 and proc["oom_killed"] is False
                  and after["stop_reason"] is None, "CT2L · recuperación E0 no admitida")
    else:
        i.require(slot == "ct2l-e0" and admitted is False and terminal["status"] == "STOPPED_MEMORY"
                  and terminal["postflight_sha256"] == i.digest(after) and terminal["release_verified"] is True
                  and terminal["ranking_sha256"] is None and "output_sha256" not in record
                  and proc["exit_code"] == 0 and proc["oom_killed"] is False
                  and after["stop_reason"] == "host_resource_guard", "Veto de recuperación imprevisto")


def verify_receipts(i, config, stage, *, admitted):
    key, native = stage["dispatch"], stage["native"]
    i.require(i.HEX.fullmatch(key) and i.HEX.fullmatch(native), "Identificación de E0 inválida")
    def pinned(path):
        i.require(i.protected(path,uid=1000).st_size <= 65536, "Recibo del supervisor excesivo")
        raw = path.read_bytes()
        i.require(sha256(raw).hexdigest() == stage[path.name], "Lectura de recibo divergente")
        return json.loads(raw)
    record = pinned(Path(config["state"])/(key+".terminal.json"))
    decision = pinned(Path(config["native_state"])/native/"decision.json")
    released = Path(config["lease_root"])/(native+".release.json")
    verify_e0(i,record,decision,pinned(released),release_sha=stage[released.name],native=native,key=key,
              slot=stage["slot"],admitted=admitted)
    return record


def settled_prefix(i, last):
    stages = last["stages"]
    slots = [item["slot"] for item in stages]
    i.require(slots in (["qwen-e0"], ["qwen-e0","ct2l-e0"])
              and all(len({item[field] for item in stages}) == len(slots) for field in ("dispatch","native")),
              "Solo se permite un prefijo de E0 con veto final")
    return slots


def verify_predecessor(i, base, last):
    """Parte legible en la previsualización y repetida por el administrador."""
    i.require(re.fullmatch("v05-[a-f0-9]{32}",last["name"]), "Expediente no admisible")
    home, ops = ROOT/last["name"], base/"pgx/operations"
    i.protected(home,directory=True)
    records = []
    for name in ("scope.json","permission.json","progress.json","supervisor.json","quota-after.json"):
        i.protected(home/name)
        i.require(i.file_hash(home/name) == last[name], "Cambió la huella previa de "+name)
        records.append(i.read_root_json(home/name))
    scope, approval, status, config, reading = records
    fixed = scope["fixed_inputs"]
    permission = i.digest(approval)
    slots = settled_prefix(i,last)
    failures = []
    def check(ok, reason):
        if not ok:
            failures.append(reason)
    check(scope["development_only"] is True, "ámbito ajeno a desarrollo")
    check(scope["campaign_authorized"] is False, "campaña habilitada")
    check(approval["approved"] is True, "permiso anterior sin aprobación")
    check(scope["session_id"] == approval["session_id"], "sesión distinta en el permiso")
    check(approval["manifest_sha256"] == i.digest(scope), "manifiesto distinto en el permiso")
    check(fixed["dialogue_profile"] == last["profile"], "perfil de diálogo distinto")
    check(fixed["observer_budget"] == last["budget"], "presupuesto de observador distinto")
    check(config["derivation_authority_sha256"] == permission, "autoridad distinta en el supervisor")
    check(config["derived_operations"] == str(ops), "directorio de operaciones distinto")
    check(config["outbox"] == str(ROOT/"operational-outbox"), "buzón de salida distinto")
    check(status["closed"] == slots, "etapas cerradas distintas del prefijo de E0")
    check(status["reservations"] == [], "reservas sin terminal")
    check(set(status["actors"]) == {"issuer","runner","operator"}, "elenco de actores incompleto")
    for actor in ("issuer","runner","operator"):
        check(type(status["actors"].get(actor)) is int, "falta salida del proceso "+actor)
    for key in ("attempt","quota","released"):
        check(type(reading[key]) is int and reading[key] == 0, "observador con contador no nulo "+key)
    check(not os.path.lexists(Path(config["lease_root"])/"owner.json"), "StageLease con propietario")
    i.require(not failures, "Cierre anterior incompatible · " + " · ".join(failures))
    i.require({p.name for p in ops.iterdir()} == set(last["registry"]), "Cambió el conjunto de operaciones")
    for p in ops.iterdir():
        i.protected(p)
        i.require(i.file_hash(p) == last["registry"][p.name], "Operación modificada "+p.name[:12])
    outputs = {}
    for stage in last["stages"]:
        key, slot = stage["dispatch"], stage["slot"]
        admitted = slot != slots[-1]
        record = verify_receipts(i,config,stage,admitted=admitted)
        order = i.read_root_json(ops/(key+".json"))
        claim = order["scope"]
        profile = {"qwen-e0":"qwen-text","ct2l-e0":"ct2l-text"}[slot]
        i.require(i.digest(claim) == key, slot+" · sello del despacho")
        i.require(claim["native_operation_sha256"] == stage["native"], slot+" · identidad nativa")
        i.require(claim["profile"] == profile, slot+" · perfil del despacho")
        i.require(claim["session_id"] == scope["session_id"], slot+" · sesión del despacho")
        i.require(order["approval"]["authority_sha256"] == permission, slot+" · autoridad del despacho")
        if admitted:
            i.require(slot == "qwen-e0", "Salida fuera del único prefijo admisible")
            outputs[key+".json"] = record
    return config, scope, approval, outputs


def verify_outbox(i, directory, outputs, session):
    """Cotejar los bytes publicados con el terminal del supervisor, sin exponer texto."""
    i.protected(directory, uid=1000, directory=True)
    i.require({p.name for p in directory.iterdir()} == set(outputs),
              "El buzón no contiene exactamente las salidas admitidas de E0")
    for name, record in outputs.items():
        check_e0_output(i,directory/name,record,session)


def check_e0_output(i, path, record, session):
    info = i.protected(path,uid=1000)
    i.require(0 < info.st_size <= 1024**2, "Tamaño de salida de E0 incorrecto")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
        i.require(os.path.samestat(info,os.fstat(stream.fileno())), "Cambio de fichero de E0")
        raw = stream.read(1024**2+1)
    i.require(sha256(raw).hexdigest() == record["output_sha256"], "Huella de salida de E0 distinta")
    row = json.loads(raw)
    i.require(record["status"] == "SUCCEEDED", "E0 sin admisión")
    i.require(path.name == record["operation_sha256"]+".json", "Nombre de salida de E0 distinto")
    i.require(row["session_id"] == session, "Salida de E0 de otra sesión")
    for field, label in (("operation_sha256","operación"), ("release_sha256","liberación"),
                         ("native_terminal_sha256","terminal nativo")):
        expected = record["terminal_sha256" if field == "native_terminal_sha256" else field]
        i.require(row[field] == expected, "Salida de E0 con otra "+label)
    return info


def archive_e0(i, home, config, outputs, session, *, q2=False):
    """Con StageLease exclusivo y el libro ya conciliado, trasladar el original sin reemplazo."""
    if not outputs:
        return
    i.require(os.getuid() == os.geteuid() == 0, "Se requiere administración para archivar E0")
    i.protected(home,directory=True)
    box = Path(config["outbox"])
    verify_outbox(i,box,outputs,session)
    i.require(len(outputs)==10 if q2 else 1 <= len(outputs) <= 3, "Número de salidas imprevisto")
    before = {name:check_e0_output(i,box/name,record,session) for name,record in outputs.items()}
    target = folder(home/("salida-q2" if q2 else "salida-e0"))
    i.protected(target,directory=True)
    for name, record in outputs.items():
        i.require(not os.path.lexists(target/name), "Ya existe una salida de E0 archivada")
        (box/name).rename(target/name)
        after = check_e0_output(i,target/name,record,session)
        i.require(os.path.samestat(before[name],after), "Cambió el original de E0 durante el traslado")
    for directory in (target,home,box):
        fd = os.open(directory,os.O_DIRECTORY | os.O_RDONLY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    verify_outbox(i,box,{},session)
    print("Atlas · Originales conservados en el expediente anterior. Buzón vacío.",flush=True)


def verify_settled(i, base, last, *, rotation=None, before_archive=False):
    config, scope, approval, outputs = verify_predecessor(i,base,last)
    home, pgx = ROOT/last["name"], base/"pgx"
    ops = pgx/"operations"
    slots = settled_prefix(i,last)
    i.protected(home/"questions",directory=True)
    i.require(not any((home/"questions").iterdir()), "Preguntas pendientes en el expediente anterior")
    verify_outbox(i,Path(config["outbox"]),outputs if before_archive else {},scope["session_id"])
    if outputs and not before_archive:
        target = home/"salida-e0"
        i.protected(target,directory=True)
        i.require({p.name for p in target.iterdir()} == set(outputs), "Archivo de Qwen E0 incompleto")
        for name, record in outputs.items():
            check_e0_output(i,target/name,record,scope["session_id"])
    marks = {name for name in last["registry"] if name.endswith(".revoked")}
    verify_budget(i,pgx,last,approval,marks,rotation)
    state = home/"state"
    i.protected(state,directory=True)
    for suffix in ("issued","reserved","terminal"):
        i.require({p.name for p in state.glob("*."+suffix+".json")} == {slot+"."+suffix+".json" for slot in slots},
                  "Asientos del emisor incompletos o imprevistos en "+suffix)
    for stage in last["stages"]:
        slot = stage["slot"]
        key = stage["dispatch"]
        record = verify_receipts(i,config,stage,admitted=slot != slots[-1])
        issued,reserved,closed = (i.read_root_json(state/(slot+"."+suffix+".json"))
                                  for suffix in ("issued","reserved","terminal"))
        terminal = closed["terminal"]
        for label,obj in (("emisión",issued),("reserva",reserved),("cierre",closed),("terminal",terminal)):
            i.require(obj["sha256"] == i.digest({k:v for k,v in obj.items() if k != "sha256"}),slot+" · sello de "+label)
        i.require(issued["sha256"] == reserved["issued_sha256"], slot+" · vínculo de la reserva")
        i.require(reserved["sha256"] == closed["reservation_sha256"], slot+" · vínculo del cierre")
        i.require(issued["dispatch"]["approval"]["operation_sha256"] == key,slot+" · despacho del emisor")
        i.require(terminal["child_sha256"] == i.digest(issued["operation"]),slot+" · identidad de la operación")
        expected = "ADMITTED_AND_RELEASED" if slot != slots[-1] else "TERMINAL_VETO"
        i.require(terminal["status"] == expected,slot+" · veredicto del emisor")
        i.require(terminal["release_sha256"] == record["release_sha256"],slot+" · liberación del emisor")
        i.require(terminal["native_terminal_sha256"] == record["terminal_sha256"],slot+" · terminal nativo del emisor")
    return config


def verify_budget(i,pgx,last,approval,marks,rotation,*,consumed=frozenset()):
    ops = pgx/"operations"
    budget = i.read_root_json(pgx/"inputs/observer.budget.json")
    grant = budget["observer_sha256"]+".budget.json"
    original = budget
    if rotation is not None:
        staged, original, fresh = rotation
        for key in ("inputs","grants"):
            i.require(i.read_root_json(staged/("prior-"+key+".json")) == original, "Copia previa distinta en "+key)
        i.require(budget == fresh == i.read_root_json(staged/"inputs/observer.budget.json"),
                  "El presupuesto activo difiere del nuevo")
        i.require(budget == i.read_root_json(staged/"grants"/grant), "La concesión nueva no coincide")
        i.require(datetime.fromisoformat(original["expires_at"]) <= datetime.fromisoformat(fresh["confirmed_at"]),
                  "Se solapan las autorizaciones")
        i.require(original["proof_sha256"] == fresh["proof_sha256"], "Cambió la prueba de cuenta")
    i.require(original["sha256"] == last["budget"], "Presupuesto original distinto del expediente")
    i.require(original["expires_at"] == approval["expires_at"], "Caducidad anterior distinta del permiso")
    for key, value in (("previo",original),("activo",budget)):
        i.require(value["sha256"] == i.digest({k:v for k,v in value.items() if k != "sha256"}),
                  "Sello de presupuesto incorrecto "+key)
    i.require(budget["additional_spend_allowed"] is False, "Hay gasto adicional habilitado")
    i.require(type(budget["maximum_calls"]) is int and budget["maximum_calls"] == 3, "Límite distinto de tres llamadas")
    i.require(budget == i.read_root_json(pgx/"grants"/grant), "La concesión difiere del presupuesto")
    i.require({p.name for p in (pgx/"grants").iterdir()} == marks | {grant} | consumed, "Inventario de concesiones distinto")
    for name in marks:
        i.require(i.read_root_json(ops/name) == i.read_root_json(pgx/"grants"/name), "Revocación distinta "+name[:12])


def verify_veto(i, home, scope, permission, *, private=False):
    """El estado global de la ventana no prueba por sí solo el veto del emisor."""
    stop = dict(status="TERMINAL_VETO",slot="dq-a1-q1",session_id=scope["session_id"],
                permission_sha256=i.digest(permission))
    i.require(i.read_root_json(home/"inbox/terminal-veto.json") == {**stop,"sha256":i.digest(stop)},
              "DQ1 · falta el veto vinculado al permiso")
    if private:
        i.require(i.read_root_json(home/"issuer.log") == dict(status="TERMINAL_VETO",slot="dq-a1-q1"),
                  "DQ1 · cierre del emisor divergente")
        i.require(i.read_root_json(home/"operator.log") == dict(status="TERMINAL_VETO",slot="dq-a1-q1",reviews=0),
                  "DQ1 · operador con otra salida o con revisión")
        i.require(not os.path.lexists(home/"inbox/handoff.ready.json"),"DQ1 · traspaso imprevisto")


def verify_gpu_stop(i, stage, source, rows):
    """Cotejar el incidente de Q2 sin inferir un resultado a partir de la salida del trabajador."""
    i.require(len(rows) == 26 and all(r["operation_sha256"] == stage["native"] for r in rows)
              and all(r["memory_guard"] == "OK" for r in rows[:-2]), "Q2 · historia de monitor divergente")
    pending, stop = rows[-2:]
    i.require(pending["memory_guard"] == "WARNING"
              and pending["memory_guard_reason"] == "isolated_host_psi_stall_pending"
              and pending["memory_deltas"]["host_psi_us"] == {"some":1, "full":0}
              and pending["blocking_vmstat_deltas"] == {}, "Q2 · aviso PSI divergente")
    i.require(stop["memory_guard"] == "STOP" and stop["memory_guard_reason"] == "memory_telemetry_unavailable"
              and stop["memory_telemetry_error"] == "ValueError"
              and stop["memory_telemetry_detail"] == "Ocupación de GB10 no acreditada",
              "Q2 · veto de telemetría divergente")
    i.require(not os.path.lexists(source.parent/"close-ack.json"), "Q2 · acuse inesperado del supervisor")
    def pinned(path):
        i.require(i.protected(path, uid=1000).st_size <= 2**20, "Q2 · tamaño fuera del límite")
        data = path.read_bytes()
        i.require(sha256(data).hexdigest() == stage[path.name], "Q2 · cambió "+path.name)
        return data
    i.require([json.loads(line) for line in pinned(source).splitlines()] == rows, "Q2 · monitor distinto")
    execution = source.parent.parent/"execution"
    reset = json.loads(pinned(execution/"cuda-close.json"))
    exited = json.loads(pinned(execution/"worker-exited.json"))
    i.require(reset["device_reset_return_code"] == exited["exit_code"] == 0
              and pending["monotonic_ns"] < reset["before_ns"] <= stop["monotonic_ns"]
              < reset["after_ns"] <= exited["monotonic_ns"], "Q2 · tiempos del cierre de CUDA incompatibles")


def verify_memory_stop(i, config, stage):
    """Expediente cerrado, sin salida nativa. No conceder una repetición de la operación."""
    native = stage["native"]
    terminal = verify_receipts(i,config,stage,admitted=False)
    decision = json.loads((Path(config["native_state"])/native/"decision.json").read_bytes())
    proof = decision["postflight"]["host_snapshot"]["memory_monitor"]
    source = Path(config["packets"])/native/"dq56-control/monitor.jsonl"
    i.require(i.protected(source,uid=1000).st_size == proof["bytes"] <= 2**20,"DQ1 · tamaño del monitor")
    raw = source.read_bytes()
    i.require(sha256(raw).hexdigest()==proof["sha256"],"DQ1 · monitor divergente")
    rows = [json.loads(line) for line in raw.splitlines()]
    if stage.get("slot") == "dq-a2-q2":
        verify_gpu_stop(i, stage, source, rows)
        return terminal
    i.require(len(rows)>1 and all(r["operation_sha256"]==native for r in rows)
              and all(r["memory_guard"]=="OK" for r in rows[:-1]),"DQ1 · muestras de otra operación o veto previo")
    end = rows[-1]
    i.require(end["memory_guard"]=="STOP" and end["memory_guard_reason"]=="host_swap_or_oom"
              and end["blocking_vmstat_deltas"]=={"pswpin":1} and end["process_swap_bytes"]==0
              and end["vmstat"]["pswpin"]-rows[-2]["vmstat"]["pswpin"]==1,
              "DQ1 · el motivo del veto no corresponde al expediente")
    return terminal


def verify_finished_veto(i,home,reference,status):
    """El retorno de systemd-run no acredita éxito científico. Cotejar el cierre completo."""
    memory = reference.get("stop_code")=="STOPPED_MEMORY"
    i.require(status["actors"] == dict(issuer=0,operator=1,runner=int(memory))
              and all(type(code) is int for code in status["actors"].values()),
              "DQ1 · los actores no coinciden con el cierre del veto")
    for item in ("progress.json","quota-after.json"):
        i.require(i.file_hash(home/item)==reference[item],"DQ1 · ha cambiado el cierre "+item)
    expected = dict(rankings=1,panels=1,turns=0,receipts=[])
    if memory:
        expected["stop_code"]="STOPPED_MEMORY"
    else:
        unit,pid = reference["unit"],reference["pid"]
        i.require(re.fullmatch(r"run-u[0-9]+\.service",unit) and type(pid) is int and pid>1,
                  "Identidad de ejecutor no válida")
        i.require(not os.path.lexists(Path("/proc")/str(pid)),"DQ1 · el PID del ejecutor sigue presente")
        i.require(not os.path.lexists(Path("/sys/fs/cgroup/system.slice")/unit),"DQ1 · el grupo del ejecutor sigue presente")
        i.require(i.systemctl("show",unit,"-p","MainPID","--value")=="0"
                  and i.systemctl("show",unit,"-p","ActiveState","--value")=="inactive",
                  "DQ1 · la unidad del ejecutor no está inactiva")
    i.require(status["runner_metrics"]==expected,"DQ1 · el ejecutor produjo otras entregas")
    after = i.read_root_json(home/"quota-after.json")
    for name in ("attempt","quota","released"):
        i.require(type(after[name]) is int and after[name]==0,"DQ1 · contador de cierre "+name)


def verify_waiting_state(i, home, scope, permission, outputs, last):
    """Verificar el último estado persistido del ejecutor que ya salió tras el veto."""
    sid = scope["session_id"]
    path = home/"case/sessions"/(sid+".json")
    i.require(re.fullmatch("[a-f0-9-]{36}",sid) and i.protected(path,uid=994).st_size <= 32*2**20,
              "Estado de sesión no verificable")
    state = json.loads(path.read_bytes())
    i.require(state["id"]==sid and state["status"]=="awaiting_authorization" and state["round"]==0
              and state["pending"]["stage"]=="question" and not state["turns"],
              "El ejecutor no está a la espera de la segunda autorización de Q1")
    retries = state.get("question_recoveries",{})
    i.require(set(retries)=={"0"} and len(retries["0"])==1,"DQ1 · recuperación imprevista")
    attempt = retries["0"][0]
    worker = attempt["attempt"]
    review = worker["question_review"]
    closure = outputs[last["stages"][-1]["dispatch"]+".json"]
    old = worker["terminal"]
    i.require(attempt["code"]=="INVALID_QUESTION" and attempt["category"]=="semantic"
              and worker["question_admission"]==dict(level="C",reasons=["single_question"])
              and review["status"]=="REJECTED" and review["source"]=="question_structure"
              and review["review_issue"]=="single_question" and old["released"] is True
              and old["telemetry"]["supervisor_terminal"]==closure
              and old["telemetry"]["pgx_authority_sha256"]==i.digest(permission),
              "DQ1 · rechazo local o liberación sin acreditar")
    i.require(metrics(i,home,sid)==dict(rankings=1,panels=1,turns=0,receipts=[]),
              "DQ1 · existen otros resultados o recibos del observador")


Q2_PREFIX = ("qwen-e0","ct2l-e0","panel-q1","dq-a1-q1","dq-a2-q1","review-a2-q1",
             "dq-a3-q1","review-a3-q1","observer-q1","qwen-e1","ct2l-e1","panel-q2","dq-a1-q2")


def q2_memory(last):
    return last.get("runner", {}).get("stop_code") == "STOPPED_MEMORY" and "origin_q1" in last


def q2_stop(last):
    return last.get("runner",{}).get("stop_code") == "VETO_Q2" or q2_memory(last)


def q2_prefix(last):
    return Q2_PREFIX + (("dq-a2-q2",) if q2_memory(last) else ())


def prior_q1(i,home,scope,approval,last):
    obj = i.read_root_json(home/"inbox/observer-q1.input.json")
    request = obj["request"]
    i.require(obj["sha256"] == i.digest({k:v for k,v in obj.items() if k!="sha256"})
              and obj["permission_sha256"]==i.digest(approval) and obj["slot"]=="observer-q1"
              and i.digest(request)==obj["material"]["input_sha256"]==last["prior_request_sha256"]
              and request["question"]["round"]==1 and request["prior_turns"]==[]
              and request["question"]["clarifications"]==[],"Q1 · entrada o permiso divergente")
    stage = next(s for s in last["stages"] if s["slot"]=="dq-a3-q1")
    key = stage["dispatch"]
    cfg = i.read_root_json(home/"supervisor.json")
    file = Path(cfg["state"])/(key+".terminal.json")
    i.protected(file,uid=1000)
    i.require(i.file_hash(file)==stage[file.name],"Q1 · terminal de pregunta distinto")
    envelope = dict(session_id=scope["session_id"],authorization_sha256=i.digest(approval),
                    question_terminal_sha256=json.loads(file.read_bytes())["terminal_sha256"],request=request)
    return envelope,i.digest(dict(contract="atlas-pgx-observer-operation/v1",**envelope))


def verify_q2_stop(i,home,scope,permission,last,status):
    i.require(status["closed"]==list(q2_prefix(last)),"Q2 · prefijo de etapas distinto")
    i.require(status["reservations"]==[],"Q2 · reserva pendiente")
    i.require(status["actors"]==dict(issuer=0,operator=1,runner=1)
              and all(type(v) is int for v in status["actors"].values()),"Q2 · actores sin cierre")
    cached = q2_memory(last)
    if cached:
        i.require(status["runner_metrics"].get("stop_code") == "STOPPED_MEMORY", "Q2 · falta el veto de recursos")
    else:
        i.require(status["errors"]["runner"][-1]=="PGX_TERMINAL_VETO","Q2 · salida imprevista del ejecutor")
    for item in ("progress.json","quota-after.json"):
        i.require(i.file_hash(home/item)==last["runner"][item],"Q2 · ha cambiado "+item)
    after = i.read_root_json(home/"quota-after.json")
    for name in ("attempt","quota","released"):
        i.require(type(after[name]) is int and after[name] == 1 + int(cached and name == "released"),"Q1 · discrepancia contable en "+name)
    report = status["runner_metrics"]
    i.require(report["rankings"]==2 and report["panels"]==2 and report["turns"]==1
              and len(report["receipts"])==1,"Q2 · actividad adicional del ejecutor")
    r = report["receipts"][0]
    i.require(r["round"]==1 and r["cached"] is cached and r["generated"] is True
              and r["sha256"]==last["prior_receipt_sha256"],"Q1 · recibo de generación divergente")
    stop = dict(status="TERMINAL_VETO",slot=q2_prefix(last)[-1],session_id=scope["session_id"],
                permission_sha256=i.digest(permission))
    i.require(i.read_root_json(home/"inbox/terminal-veto.json")=={**stop,"sha256":i.digest(stop)},
              "Q2 · veto del emisor sin acreditar")
    i.require(not os.path.lexists(home/"inbox/handoff.ready.json"),"Q2 · entrega final inesperada")
    prior_q1(i,home,scope,permission,last)


def verify_review_stop(i,home,config,scope,authority,stage,outputs):
    slot,key,native = stage["slot"],stage["dispatch"],stage["native"]
    work=home/"work"/slot
    state=work/"state"/native
    def pinned(path):
        i.require(i.protected(path,uid=1000).st_size<=1024**2,slot+" · recibo excesivo")
        raw=path.read_bytes()
        i.require(sha256(raw).hexdigest()==stage[path.name],slot+" · ha cambiado "+path.name)
        return json.loads(raw)
    ready=i.read_root_json(home/"inbox"/(slot+".ready.json"))
    review=i.read_root_json(Path(config["derived_operations"])/(key+".review.json"))
    request=ready["request"]
    prior=outputs[review["generation_sha256"]+".json"]
    i.require(key==i.digest(request) and request==review["request"] and request["session_id"]==scope["session_id"]
              and request["authority_sha256"]==authority and request["question_receipt_sha256"]==prior["sha256"]
              and request["ground_truth_used"] is False and request["campaign_authorized"] is False
              and review["custody_sha256"]==scope["fixed_inputs"]["custody_receipt"]
              and all(ready[k]==review[k] for k in ("issued_sha256","reservation_sha256")),slot+" · revisión ajena")
    grant=pinned(work/"approval.json")
    intent=pinned(state/"intent.json")
    plan=intent["plan"]
    i.require(grant["approved"] is True and grant["maximum_launches"]==1 and grant["mode"]=="real"
              and i.digest(plan)==grant["plan_sha256"]==review["plan_sha256"]
              and plan["component"]=="personal_question_review" and plan["operation_sha256"]==native==grant["operation_sha256"]
              and plan["review_request_sha256"]==request["scope_sha256"] and plan["session_id"]=="dq-iterative-"+scope["session_id"],
              slot+" · plan o autorización divergente")
    decision=pinned(state/"decision.json")
    record=pinned(Path(config["state"])/(key+".terminal.json"))
    release=pinned(Path(config["lease_root"])/(native+".release.json"))
    term,post=decision["terminal"],decision["postflight"]
    proc=post["process"]
    i.require(record["sha256"]==i.digest({k:v for k,v in record.items() if k!="sha256"})
              and record["operation_sha256"]==key and record["reservation_sha256"]==ready["reservation_sha256"]
              and record["status"]==term["status"]=="SUCCEEDED" and record["terminal_sha256"]==release["terminal_sha256"]==i.digest(term)
              and record["release_sha256"]==stage[native+".release.json"] and term["operation_sha256"]==native
              and term["result"]["code"]==("L" if slot=="review-a2-q1" else "B"),slot+" · terminal divergente")
    i.require(release["postflight_sha256"]==term["postflight_sha256"]==i.digest(post)
              and release["lease"]==intent["lease"] and release["lease"]["authorization_sha256"]==stage["approval.json"]
              and release["lease"]["operation_sha256"]==post["lease_operation_sha256"]==native and post["cuda_pids"]==[]
              and proc["exit_code"]==0 and proc["oom_killed"] is False and proc["running"] is False and post["timed_out"] is False
              and proc["execution_id"]==release["execution_id"] and release["cgroup_state"]==post["dq_post_exit"]["cgroup_state"]=="removed"
              and all(post[k] is True for k in ("policy_compliant","worker_close_verified","exclusive_lease_verified","resource_release_verified")),
              slot+" · revisión sin liberación física")
    return record


def q1_commitment(i,home,scope,approval,last):
    envelope,key = prior_q1(i,home,scope,approval,last)
    sid=scope["session_id"]
    row_path=home/"case/observer-receipts"/sid/"Q1.json"
    i.require(i.protected(row_path,uid=994).st_size<=65536,"Q1 · tamaño del recibo de respuesta")
    receipt=json.loads(row_path.read_bytes())
    request=envelope["request"]
    result=receipt["result"]
    i.require(receipt["sha256"]==i.digest({k:v for k,v in receipt.items() if k!="sha256"})==last["prior_receipt_sha256"]
              and receipt["session_id"]==result["session_id"]==sid and receipt["request"]==request
              and receipt["pgx_envelope_sha256"]==i.digest(envelope)
              and receipt["request_sha256"]==result["request_sha256"]==i.digest(request)
              and result["cached"] is q2_memory(last) and result["operation_sha256"]==key and result["model"]=="gpt-6.1-terra"
              and result["observer_sha256"]==scope["fixed_inputs"]["observer_manifest"]
              and i.HEX.fullmatch(result["receipt_sha256"]),"Q1 · recibo de respuesta ajeno a la operación")
    release = dict(operation_sha256=key,observer_sha256=result["observer_sha256"],
                   response_sha256=i.digest({k:v for k,v in result.items() if k!="cached"}))
    return dict(request=i.digest(request),operation=key,result=result["receipt_sha256"],
                release=i.digest(release),output=i.digest({**request["question"],"answer":result["answer"]}))


def origin_q1(i, last, scope, approval):
    """Una entrega de caché debe remontarse al permiso de la generación original."""
    origin = last["origin_q1"]
    i.require(re.fullmatch("v05-[a-f0-9]{32}", origin["name"]) and origin["name"] != last["name"]
              and origin["runner"]["stop_code"] == "VETO_Q2" and "origin_q1" not in origin,
              "Q1 · identificación de la primera generación")
    old = ROOT/origin["name"]
    i.protected(old, directory=True)
    for name in ("scope.json","permission.json","supervisor.json","mounts.json","quota-before.json"):
        i.protected(old/name)
        i.require(i.file_hash(old/name) == origin[name], "Q1 · expediente de origen distinto en "+name)
    doc = i.read_root_json(old/"scope.json")
    grant = i.read_root_json(old/"permission.json")
    i.require(grant["approved"] is True and grant["manifest_sha256"] == i.digest(doc)
              and grant["session_id"] == doc["session_id"] != scope["session_id"]
              and grant["expires_at"] == approval["expires_at"]
              and doc["development_only"] is True and doc["campaign_authorized"] is False,
              "Q1 · autorización original divergente")
    before, after = doc["fixed_inputs"], scope["fixed_inputs"]
    i.require(before.keys() == after.keys()
              and {k for k in before if before[k] != after[k]} == {
                  "dialogue_profile", "namespace", "native_scope", "operator_work"},
              "Q1 · cambió la evidencia o la condición de observación")
    verify_q2_stop(i,old,doc,grant,origin,i.read_root_json(old/"progress.json"))
    previous, key = prior_q1(i,old,doc,grant,origin)
    current, recovery = prior_q1(i,ROOT/last["name"],scope,approval,last)
    i.require(previous["request"] == current["request"] and key != recovery
              and previous["authorization_sha256"] != current["authorization_sha256"]
              and origin["prior_receipt_sha256"] != last["prior_receipt_sha256"],
              "Q1 · recuperación sin permiso propio o solicitud divergente")
    return old, doc, grant, origin


def q1_history(i,home,scope,approval,last):
    current = q1_commitment(i,home,scope,approval,last)
    if not q2_memory(last):
        return current
    old, doc, grant, origin = origin_q1(i,last,scope,approval)
    first = q1_commitment(i,old,doc,grant,origin)
    i.require(all(first[k] == current[k] for k in ("request","result","output"))
              and all(first[k] != current[k] for k in ("operation","release")),
              "Q1 · entrega recuperada distinta del resultado inicial")
    return {**first, "cached_operation":current["operation"], "cached_release":current["release"]}


def verify_consumed_q1(i,pgx,home,scope,approval,last):
    import fcntl
    sid=scope["session_id"]
    folder=pgx/"grants"
    envelope,key=prior_q1(i,home,scope,approval,last)
    slot=sid+"-observer-q1.json"
    i.require({p.name for p in (home/"questions").iterdir()}=={slot},"Q1 · inventario de preguntas divergente")
    i.require(i.read_root_json(home/"questions"/slot)==envelope,"Q1 · sobre distinto del publicado")
    lock=folder/"questions.lock"
    i.protected(lock)
    with lock.open("rb") as stream:
        fcntl.flock(stream,fcntl.LOCK_SH|fcntl.LOCK_NB)
        owner=json.load(stream)
        i.require(owner["checkpoint"]==str(folder/"questions") and owner["released_at_unix"]>=owner["started_at_unix"],
                  "Q1 · escritura de permiso sin cierre")
    grant=i.read_root_json(folder/(key+".json"))
    want=dict(operation_sha256=key,observer_sha256=scope["fixed_inputs"]["observer_manifest"],expires_at=approval["expires_at"])
    i.require(grant=={**want,"sha256":i.digest(want)},"Q1 · permiso de pregunta divergente")
    op=i.read_root_json(home/"state/observer-q1.issued.json")["operation"]
    i.require(i.read_root_json(folder/slot)==dict(child_sha256=i.digest(op),grant_sha256=grant["sha256"])
              and op["input_sha256"]==last["prior_request_sha256"],"Q1 · concesión sin enlace a la emisión")
    evidence=q1_commitment(i,home,scope,approval,last)
    closed=i.read_root_json(home/"state/observer-q1.terminal.json")["terminal"]
    i.require(closed["validated_decision_sha256"]==last["prior_receipt_sha256"]
              and closed["output_sha256"]==evidence["output"] and closed["release_sha256"]==evidence["release"]
              and closed["native_terminal_sha256"]==evidence["result"],"Q1 · respuesta sin cierre del emisor")
    i.require(i.read_root_json(home/"issuer.log")==dict(status="TERMINAL_VETO",slot=q2_prefix(last)[-1]),"Q2 · informe del emisor")
    i.require(i.read_root_json(home/"operator.log")==dict(status="TERMINAL_VETO",slot=q2_prefix(last)[-1],reviews=2),
              "Q2 · informe del operador")
    i.require(metrics(i,home,sid)==i.read_root_json(home/"progress.json")["runner_metrics"],"Q2 · recuento privado divergente")
    return {lock.name,key+".json",slot}


def verify_dq_preflight(i, base, last, *, revoked=False, finished=False, archived=False):
    """Retirada de V05 sin inicio de DQ1 o tras un veto documentado en Q1 o Q2."""
    veto = "runner" in last
    memory = last.get("runner",{}).get("stop_code")=="STOPPED_MEMORY"
    home, pgx = ROOT/last["name"], base/"pgx"
    i.require(re.fullmatch("v05-[a-f0-9]{32}",last["name"]), "Identidad de V05 inválida")
    i.protected(home,directory=True)
    ops = pgx/"operations"
    for filename in ("scope.json","permission.json","supervisor.json","mounts.json","quota-before.json"):
        i.protected(home/filename)
        i.require(i.file_hash(home/filename) == last[filename], "V05 cambió en "+filename)
    scope, permission, config, status, reading = (i.read_root_json(home/name) for name in
        ("scope.json","permission.json","supervisor.json","progress.json","quota-before.json"))
    sid = scope["session_id"]
    authority = i.digest(permission)
    i.require(scope["development_only"] is True and scope["campaign_authorized"] is False
              and permission["approved"] is True and permission["session_id"] == sid
              and permission["manifest_sha256"] == i.digest(scope), "Permiso ajeno a V05")
    i.require(scope["fixed_inputs"]["dialogue_profile"] == last["profile"], "Perfil de V05 divergente")
    i.require(scope["fixed_inputs"]["observer_budget"] == last["budget"], "Presupuesto de V05 divergente")
    i.require(config["derivation_authority_sha256"] == authority and config["derived_operations"] == str(ops),
              "Autoridad del supervisor de V05 divergente")
    i.require(config["outbox"] == str(ROOT/"operational-outbox"), "Buzón de salida ajeno a V05")
    q2=q2_stop(last)
    if q2:
        i.require(not revoked and memory == q2_memory(last),"Q2 · retirada incompatible")
        verify_q2_stop(i,home,scope,permission,last,status)
        if q2_memory(last):
            origin_q1(i,last,scope,permission)
    elif veto:
        i.require(not revoked, "Veto de DQ1 incompatible con la retirada de una reserva sin inicio")
        i.require(status["closed"] == ["qwen-e0","ct2l-e0","panel-q1","dq-a1-q1"], "DQ1 · prefijo tras el veto")
        i.require(status["reservations"] == [], "DQ1 · quedan reservas activas")
        actors = status["actors"]
        i.require(set(actors)=={"issuer","operator","runner"} and actors["issuer"]==0 and actors["operator"]==1,
                  "DQ1 · falta el cierre de emisor u operador")
        verify_veto(i,home,scope,permission)
        verify_finished_veto(i,home,last["runner"],status)
    else:
        i.require(status["closed"] == ["qwen-e0","ct2l-e0","panel-q1"], "Prefijo de V05 divergente")
        i.require(status["reservations"] == ["dq-a1-q1"], "Reservas distintas de DQ1")
        i.require(set(status["actors"]) == {"issuer","operator","runner"} and status["actors"]["runner"] == 1,
                  "El ejecutor no ha terminado con el fallo previsto")
        for actor in ("issuer","operator"):
            code = status["actors"][actor]
            i.require(type(code) is int or (not finished and code is None), "Actor pendiente o desconocido "+actor)
        i.require(status["runner_metrics"] == dict(panels=1,rankings=1,turns=0,receipts=[],stop_code="WORKER_INTERRUPTED"),
                  "El ejecutor tiene otros resultados o entregas")
    for name in ("attempt","quota","released"):
        i.require(type(reading[name]) is int and reading[name] == int(q2_memory(last)), "Contador inicial de observación "+name)
    lease = Path(config["lease_root"])
    i.require(not os.path.lexists(lease/"owner.json"), "StageLease ocupado")
    operations = last["registry"]
    marker = authority+".revoked"
    i.require(marker not in operations and authority+".ledger" in operations, "Autoridad ya retirada o ajena")
    i.require({p.name for p in ops.iterdir()} == set(operations) | ({marker} if revoked else set()),
              "Cambió el inventario de operaciones de V05")
    for name, seal in operations.items():
        i.protected(ops/name)
        i.require(i.file_hash(ops/name) == seal, "Cambió el registro "+name[:12])
    outputs = {}
    stages = last["stages"]
    expected=[s for s in q2_prefix(last) if not s.startswith(("panel-","observer-"))] if q2 else ["qwen-e0","ct2l-e0","dq-a1-q1"]
    i.require([s["slot"] for s in stages] == expected,"Despliegue de V05 inesperado")
    for stage in stages:
        profile={"dq":"dq-question","qwen":"qwen-text","ct2l":"ct2l-text","review":"independent-review"}[stage["slot"].split("-")[0]]
        slot, key, native = stage["slot"],stage["dispatch"],stage["native"]
        i.require(i.HEX.fullmatch(key) and i.HEX.fullmatch(native),slot+" · identificador de despacho")
        if profile=="independent-review":
            outputs[key+".json"] = verify_review_stop(i,home,config,scope,authority,stage,outputs)
            continue
        order = i.read_root_json(ops/(key+".json"))
        claim = order["scope"]
        i.require(i.digest(claim) == key and claim["native_operation_sha256"] == native,slot+" · operación")
        i.require(claim["profile"] == profile and claim["session_id"] == sid,slot+" · perfil o sesión")
        i.require(order["approval"] == dict(approved=True,authority_sha256=authority,expires_at=permission["expires_at"],
                  maximum_launches=1,operation_sha256=key),slot+" · autorización de despacho")
        bundle = i.read_root_json(ops/(key+".launch.json"))
        for part in ("issued","reservation"):
            row = bundle[part]
            i.require(row["sha256"] == i.digest({k:v for k,v in row.items() if k != "sha256"}),slot+" · sello "+part)
        issued = bundle["issued"]
        i.require(issued["dispatch"] == order and issued["operation"]["slot_id"] == slot
                  and bundle["reservation"]["issued_sha256"] == issued["sha256"]
                  and bundle["mount"]["operation_sha256"] == native,slot+" · reserva del registro")
        if profile != "dq-question" or veto:
            stopped = memory and stage == stages[-1] and profile=="dq-question"
            record = verify_memory_stop(i,config,stage) if stopped else verify_receipts(i,config,stage,admitted=True)
            reserve = Path(config["state"])/(key+".reserved.json")
            i.protected(reserve,uid=1000)
            res = json.loads(reserve.read_bytes())
            i.require(res["sha256"] == i.digest({k:v for k,v in res.items() if k!="sha256"})
                      and res["sha256"] == record["reservation_sha256"] and res["operation_sha256"] == key
                      and res["approval_sha256"] == i.digest(order["approval"]),slot+" · reserva del supervisor")
            if not stopped:
                outputs[key+".json"] = record
            continue
        folder = Path(config["packets"])/native
        i.protected(folder,uid=1000,directory=True)
        for name,seal in (("pending.json",stage["pending"]),("mount.json",claim["mount_sha256"]),
                          ("authorization.operator.json",claim["native_approval_sha256"])):
            i.protected(folder/name,uid=1000)
            i.require(i.file_hash(folder/name) == seal,"DQ1 · cambió "+name)
        pending = json.loads((folder/"pending.json").read_bytes())
        i.require(i.digest(pending["expected"]) == native and pending["expected"]["input"]["pgx_session_id"] == sid
                  and i.digest(pending["plan"]) == claim["plan_sha256"],"DQ1 · plan o identidad")
        for suffix in ("reserved","terminal"):
            i.require(not os.path.lexists(Path(config["state"])/(key+"."+suffix+".json")),
                      "DQ1 · apareció un asiento del supervisor "+suffix)
        for name in ("execution","mount-root","dq56-control","inbox"):
            i.require(not os.path.lexists(folder/name),"DQ1 · apareció el destino "+name)
        i.require(not os.path.lexists(Path(config["native_state"])/native), "DQ1 · existe estado nativo")
        i.require(not any(lease.glob(native+".*")),"DQ1 · existe una marca de StageLease")
    box = Path(config["outbox"])
    verify_outbox(i,box,{} if archived else outputs,sid)
    dest = home/("salida-q2" if q2 else "salida-e0")
    if archived:
        i.protected(dest,directory=True)
        i.require({p.name for p in dest.iterdir()} == set(outputs),"Originales de E0 incompletos")
        for name,record in outputs.items():
            check_e0_output(i,dest/name,record,sid)
    else:
        i.require(not os.path.lexists(dest),"Ya se archivó el buzón de E0")
    ranking = json.loads(((dest if archived else box)/(stages[1]["dispatch"]+".json")).read_bytes())
    terminal = json.loads((Path(config["native_state"])/stages[1]["native"]/"decision.json").read_bytes())["terminal"]
    i.require(i.digest(ranking["ranking"]) == terminal["ranking_sha256"]
              and ranking["runtime_profile"] == terminal["runtime_profile"],"CT2L · ranking o perfil distinto")
    if veto and not memory:
        dq = stages[-1]
        answer = json.loads(((dest if archived else box)/(dq["dispatch"]+".json")).read_bytes())
        terminal = json.loads((Path(config["native_state"])/dq["native"]/"decision.json").read_bytes())["terminal"]
        i.require(answer["question"]==terminal["result"]["question"] and answer["clarifications"]==[]
                  and answer["request_sha256"]==terminal["result"]["request_sha256"],
                  "DQ1 · salida ajena a la generación")
    if q2:
        for stage in stages:
            key,slot=stage["dispatch"],stage["slot"]
            if q2_memory(last) and slot == "dq-a2-q2":
                i.require(key+".json" not in outputs, "Q2 · salida imprevista tras veto de recursos")
                continue
            row=json.loads(((dest if archived else box)/(key+".json")).read_bytes())
            if slot.startswith("review-"):
                i.require(row["request"]==i.read_root_json(ops/(key+".review.json"))["request"]
                          and row["ground_truth_used"] is False and row["code"]==("L" if slot=="review-a2-q1" else "B"),slot+" · proyección")
                continue
            t=json.loads((Path(config["native_state"])/stage["native"]/"decision.json").read_bytes())["terminal"]
            if slot=="ct2l-e1":
                i.require(i.digest(row["ranking"])==t["ranking_sha256"] and row["runtime_profile"]==t["runtime_profile"],"CT2L · E1")
            if slot.startswith("dq-"):
                i.require(row["question"]==t["result"]["question"] and row["clarifications"]==[]
                          and row["request_sha256"]==t["result"]["request_sha256"],slot+" · pregunta distinta")
            if slot=="dq-a3-q1":
                prior,_=prior_q1(i,home,scope,permission,last)
                i.require(row["question"]==prior["request"]["question"]["question"],"Q1 · literal divergente")
    return config,scope,permission,outputs


def verify_dq_ledger(i,base,last,*,revoked=False,finished=False,archived=False,rotation=None):
    config, scope, approval, outputs = verify_dq_preflight(
        i,base,last,revoked=revoked,finished=finished,archived=archived)
    home,pgx = ROOT/last["name"],base/"pgx"
    state = home/"state"
    permission = i.digest(approval)
    i.protected(state,directory=True)
    i.protected(home/"questions",directory=True)
    q2=q2_stop(last)
    consumed=set()
    if q2:
        i.require(rotation is None or q2_memory(last), "Q2 · sustitución de presupuesto no prevista")
        consumed = verify_consumed_q1(i,pgx,home,scope,approval,last)
        if q2_memory(last):
            previous = origin_q1(i,last,scope,approval)
            consumed |= verify_consumed_q1(i,pgx,*previous)
            i.require(len(consumed) == 5, "Q1 · faltan concesiones o preguntas")
            q1_history(i,home,scope,approval,last)
    else:
        i.require(not any((home/"questions").iterdir()),"DQ1 · preguntas pendientes")
    i.require(not any((ROOT/"observer-grants").iterdir()),"DQ1 · concesión de observación pendiente")
    i.require(revocation_state(i,pgx,home,permission) == ("complete" if revoked else "absent"),
              "DQ1 · estado de revocación incompatible")
    marks = {name for name in last["registry"] if name.endswith(".revoked")}
    if revoked:
        marks.add(permission+".revoked")
    verify_budget(i,pgx,last,approval,marks,rotation,consumed=consumed)
    slots = list(q2_prefix(last)) if q2 else ["qwen-e0","ct2l-e0","panel-q1","dq-a1-q1"]
    veto = "runner" in last
    if veto and not q2:
        verify_veto(i,home,scope,approval,private=True)
        if last["runner"].get("stop_code")=="STOPPED_MEMORY":
            i.require(metrics(i,home,scope["session_id"])==i.read_root_json(home/"progress.json")["runner_metrics"],
                      "DQ1 · el cierre privado no acredita la parada")
        else:
            verify_waiting_state(i,home,scope,approval,outputs,last)
    for suffix in ("issued","reserved","terminal"):
        want = slots[:-1] if suffix=="terminal" and not veto else slots
        i.require({p.name for p in state.glob("*."+suffix+".json")} == {slot+"."+suffix+".json" for slot in want},
                  "DQ1 · asientos imprevistos de tipo "+suffix)
    def signed(slot,kind):
        row = i.read_root_json(state/(slot+"."+kind+".json"))
        i.require(row["sha256"] == i.digest({k:v for k,v in row.items() if k!="sha256"}),slot+" · sello de "+kind)
        return row
    for slot in slots:
        issued,reserved = signed(slot,"issued"),signed(slot,"reserved")
        operation = issued["operation"]
        i.require(issued["sha256"] == reserved["issued_sha256"],slot+" · emisión y reserva")
        i.require(operation["authorization_sha256"] == permission and operation["session_id"] == scope["session_id"]
                  and operation["slot_id"] == slot,slot+" · operación ajena al expediente")
        if q2:
            i.require(operation["trajectory_sha256"]==approval["manifest_sha256"],slot+" · trayectoria divergente")
        if not slot.startswith(("panel-","observer-")):
            key = next(x["dispatch"] for x in last["stages"] if x["slot"] == slot)
            if slot.startswith("review-"):
                bundle=i.read_root_json(pgx/"operations"/(key+".review.json"))
                i.require(issued["dispatch"] is None and operation["input_sha256"]==key and bundle["issued_sha256"]==issued["sha256"]
                          and bundle["reservation_sha256"]==reserved["sha256"],slot+" · registro de revisión")
            else:
                bundle = i.read_root_json(pgx/"operations"/(key+".launch.json"))
                i.require(bundle["issued"] == issued and bundle["reservation"] == reserved,slot+" · desacuerdo con el registro")
        if slot == "dq-a1-q1" and not veto:
            i.require(signed(slot,"published")["reservation_sha256"] == reserved["sha256"],slot+" · publicación")
            continue
        closed = signed(slot,"terminal")
        terminal = closed["terminal"]
        i.require(closed["reservation_sha256"] == reserved["sha256"],slot+" · reserva del cierre")
        i.require(terminal["sha256"] == i.digest({k:v for k,v in terminal.items() if k!="sha256"})
                  and terminal["child_sha256"] == i.digest(operation),slot+" · integridad del cierre")
        expected = "TERMINAL_VETO" if veto and slot==slots[-1] else "ADMITTED_AND_RELEASED"
        if q2 and (slot in ("dq-a1-q1","review-a2-q1") or (q2_memory(last) and slot=="dq-a1-q2")):
            expected="REJECTED_AND_RELEASED"
        i.require(terminal["status"] == expected,slot+" · cierre distinto de "+expected)
        if slot=="observer-q1":
            i.require(q2 and issued["dispatch"] is None,"Q1 · despacho nativo imprevisto del observador")
        elif slot.startswith("panel-"):
            cpu = i.read_root_json(state/(slot+".cpu.json"))
            i.require(issued["dispatch"] is None and cpu["contract"] == "atlas-cpu-publication/v1"
                      and cpu["slot"] == slot and cpu["reservation_sha256"] == reserved["sha256"]
                      and cpu["source_sha256"] == terminal["native_terminal_sha256"]
                      and i.digest(cpu) == terminal["release_sha256"],slot+" sin cierre CPU")
        else:
            if slot == slots[-1] and last["runner"].get("stop_code")=="STOPPED_MEMORY":
                record = verify_memory_stop(i,config,last["stages"][-1])
            else:
                record = outputs[key+".json"]
            i.require(terminal["native_terminal_sha256"] == record["terminal_sha256"]
                      and terminal["release_sha256"] == record["release_sha256"],slot+" · recibo del emisor")
    return config,scope,approval,outputs


def preview_dq(i, update, delta, data, *, new_until, inspect_only=False):
    base, tree = preview(i,update,delta,data)
    last = data["last"]
    home = ROOT/last["name"]
    previous = base.parent/("exterior-"+last["profile"])
    verify_successor_inputs(i,update,base,tree,delta,data,retiring=True)
    lib = verified_projection(i,data["previous"],data["launcher_libraries"])
    difference = {name for name,raw in update.contents(base,delta).items()
                  if raw != (previous/name).read_bytes()}
    worker = "scripts/run_dq_pilot17_generic_worker.py"
    if q2_memory(last):
        # El relevo de Q2 conserva el supervisor, la política y todos los modelos.
        i.require(last["profile"] == "ebcaf90c6dac12f2c2760ccdba8a065a33b02266428fa89147ebc929e55f9da9"
                  and tree.name == "exterior-da59139fae1f76e9b7b3b9b98f6452798372c55ef55315301f1a84441a7323b8",
                  "Q2 · transición de perfil no acreditada")
        i.require(difference == {PROFILE, "scripts/pgx_native_dq_worker.py", "scripts/pgx_cuda_context_close.py",
                                 "scripts/pgx_publish_reserved_operation.py"}, "Q2 · fuentes no previstas")
    elif last.get("runner",{}).get("stop_code")=="STOPPED_MEMORY":
        i.require(not difference and tree==previous and delta==data["original_delta"],
                  "DQ1 · se exige el perfil instalado sin cambios")
    elif q2_stop(last):
        i.require(difference=={PROFILE,"scripts/pgx_publish_reserved_operation.py"},"Cambios ajenos al filtro de Q2")
        i.require(new_until is None,"Q2 · no se permite ampliar la ventana de presupuesto")
    elif "runner" in last:
        i.require(difference=={PROFILE,"scripts/pgx_development_session.py","scripts/pgx_publish_reserved_operation.py",
                  "src/tfg_phase0/pgx_trajectory_scope.py","src/tfg_phase0/pgx_observer_dispatch.py"},
                  "Cambios ajenos al rechazo de Q1 y al cierre del observador")
    else:
        i.require(difference == {worker,PROFILE}, "Cambios adicionales al ejecutor DQ17")
    i.require(sha256(delta["files"][worker].encode()).hexdigest() ==
              "c7a3f548eeda3a23499396229a4e3c4d1b439d64fa0e1e578112338a56f15aa5",
              "El ejecutor no es el secuencial validado")
    if "runner" in last:
        verify_idle_services(i)
    else:
        for unit, name in ((i.LAUNCHER,"launcher"),(i.UNIT.name,"supervisor")):
            i.require(i.systemctl("is-active",unit) == "active","Servicio de sesión inactivo "+unit)
            dest = str(base/"pgx"/(name+".json"))
            matches = [r.split(":")[0] for r in i.systemctl("show",unit,"-p","BindReadOnlyPaths","--value").split()
                       if r.partition(":")[2].split(":")[0] == dest]
            i.require(matches == [str(home/(name+".json"))],"Montaje ajeno a la sesión pendiente "+unit)
    i.require(not any((ROOT/"observer-grants").iterdir()),"Quedan concesiones de observación")
    conf = i.read_root_json(home/"supervisor.json")
    with i.idle_lease(Path(conf["lease_root"])):
        config,scope,approval,outputs = verify_dq_preflight(i,base,last)
        i.require(approval["expires_at"] == data["deadline"],"Vencimiento de V05 divergente")
    if q2_memory(last):
        i.require(new_until is not None, "Q2 · se requiere una ventana independiente")
        print("Atlas · 14 cierres, 11 liberaciones, 10 salidas, Q1 recuperada y cero reservas.", flush=True)
        if inspect_only:
            print("Atlas · Comprobación local sin despacho. Cuenta y concesiones privadas pendientes.", flush=True)
            return
        i.require(datetime.now(timezone.utc) >= datetime.fromisoformat(data["deadline"]),
                  "Q2 · el presupuesto anterior todavía está vigente")
    cutoff, expired = successor_deadline(i,datetime.fromisoformat(data["deadline"]),new_until=new_until)
    if q2_memory(last):
        i.require(expired and datetime.now(timezone.utc)+timedelta(minutes=45)<cutoff,
                  "Q2 · se requieren al menos 45 minutos de una ventana nueva")
    elif q2_stop(last):
        i.require(datetime.now(timezone.utc)+timedelta(minutes=33)<cutoff,"Q2 · sin margen para las tres rondas")
        print("Atlas · Veto Q2, 13 cierres, 10 liberaciones, una generación y cero reservas.",flush=True)
    elif "runner" in last:
        print("Atlas · Tres liberaciones y veto del emisor en Q1 verificados. Salidas",len(outputs),
              "· Sin reserva activa.",flush=True)
    else:
        print("Atlas · Dos liberaciones y dos salidas verificadas. DQ1 sin reserva de supervisor, sin arranque ni StageLease.",flush=True)
    print("Atlas · Límite UTC",cutoff.isoformat(),"· nueva cuota temporal" if expired else "· sin ampliar cuota ni plazo",flush=True)
    return base,tree,lib,cutoff,expired


def retire_dq(i,update,base,data,lib,owner,manifest):
    """No cerrar artificialmente la reserva. El emisor invalida la autoridad en ambos buzones."""
    import fcntl
    last = data["last"]
    home,pgx = ROOT/last["name"],base/"pgx"
    tree = base.parent/("exterior-"+last["profile"])
    live_mounts(i,base,home,lib)
    config,scope,approval,outputs = verify_dq_ledger(i,base,last)
    authority = i.digest(approval)
    spec = i.read_root_json(home/"supply.json")
    i.require(spec["config"]["approved_permission"] == authority and spec["config"]["operations"] == str(pgx/"operations")
              and spec["config"]["state"] == str(home/"state") and spec["observer"]["grants"] == str(pgx/"grants")
              and spec["observer"]["envelopes"] == str(home/"questions"),"Rutas del emisor ajenas al expediente")
    counters = metrics(i,home,scope["session_id"])
    diagnostic = counters.pop("diagnosis",None)
    i.require(counters == i.read_root_json(home/"progress.json")["runner_metrics"],"Los contadores privados han cambiado")
    i.require(not os.path.lexists(home/"retirement.json"), "Ya hay un acta de retirada de DQ1")
    i.require(not os.path.lexists(home/"quota-after.json"), "Ya existe una lectura de cierre de DQ1")
    print("Atlas · Libro verificado. Diagnóstico del ejecutor",diagnostic or "sin código público",flush=True)
    reading = account(i,update,base,owner,home,manifest,before=False)
    check_quota(i,reading,before=True)
    lock = Path(config["state"])/"dispatch.lock"
    i.protected(lock,uid=1000)
    with os.fdopen(os.open(lock,os.O_RDWR|os.O_NOFOLLOW),"rb") as dispatch:
        fcntl.flock(dispatch,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with i.idle_lease(Path(config["lease_root"])):
            verify_dq_ledger(i,base,last)
            stage = last["stages"][-1]
            act = dict(contract="atlas-development-unstarted-dq1/v1",permission=authority,
                       slot=stage["slot"],dispatch=stage["dispatch"],native=stage["native"],
                       supervisor_reserved=False,worker_started=False,terminal_observed=False,
                       runner_metrics=counters,diagnosis=diagnostic,quota_after_sha256=i.digest(reading),
                       reservation_sha256=i.read_root_json(home/"state/dq-a1-q1.reserved.json")["sha256"],
                       at=datetime.now(timezone.utc).isoformat())
            i.save(home/"retirement.json",encoded(act),0o640,gid=1000)
            cmd=role(base,tree,data,home,"issuer",["pgx_publish_reserved_operation.py",home/"supply.json",
                     "--session-sha256",i.digest(spec),"--revoke-sha256",i.digest(act)],
                     writable=[home/"state",pgx/"operations",pgx/"grants"])
            response = json.loads(update.check_role("revoke",*cmd))
            i.require(response == dict(status="REVOKED",permission_sha256=authority),"Revocación de DQ1 no confirmada")
            verify_dq_ledger(i,base,last,revoked=True)
    for _ in range(45):
        if all(type(code) is int for code in i.read_root_json(home/"progress.json")["actors"].values()):
            break
        sleep(1)
    else:
        raise ValueError("Aún hay procesos de la sesión de DQ1")
    def check():
        verify_dq_ledger(i,base,last,revoked=True,finished=True)
    check()
    restore_retired_channels(i,base,tree,data,home,check,projection=lib)
    verify_idle_services(i)
    print("Atlas · DQ1 retirada por el emisor. Reserva conservada. Actores cerrados y canales restituidos.",flush=True)


def verify_idle_services(i):
    for unit in (*i.ROLES,i.INVENTORY,"atlas-tfg-egreso.service"):
        i.require(i.systemctl("is-active",unit) == "active","Servicio inactivo "+unit)
        paths = i.systemctl("show",unit,"-p","DropInPaths","--value")
        i.require("zz-atlas-sesion.conf" not in paths, "Montaje de sesión presente en "+unit)
    for unit in (i.LAUNCHER,i.UNIT.name):
        # La consulta de systemd no sustituye al cotejo del directorio privado como root.
        if os.geteuid() == 0:
            i.require(not os.path.lexists(i.override_path(unit).with_name("zz-atlas-sesion.conf")),
                      "Hay un ajuste privado de sesión en "+unit)
    i.require(not any((ROOT/"observer-grants").iterdir()), "Concesiones de observación pendientes")


def verify_successor_inputs(i, update, base, tree, delta, data, *, retiring=False):
    last = data["last"]
    before = base.parent/("exterior-"+last["profile"])
    sources = update.contents(base,delta)
    prior = update.contents(base,data["original_delta"])
    update.previous_settings(i,base,PARENT,sources)
    if retiring and not q2_memory(last) and last.get("runner",{}).get("stop_code")=="STOPPED_MEMORY":
        i.require(before==tree and sources==prior and delta==data["original_delta"],"DQ1 · perfil activo distinto")
    else:
        update.previous_settings(i,base,last["profile"],sources)
    i.require({str(p.relative_to(before)):p.read_bytes() for p in before.rglob("*") if p.is_file()} == prior,
              "Revisión instalada distinta de la anterior")
    for entry in data["inputs"].values():
        input_bytes(entry)
    i.require(Path(data["clip"]).is_dir(), "Falta el entorno de CLIP")
    for role, group in data["runtime"].items():
        for path in group:
            i.require(Path(path).exists(), "Falta un montaje de "+role+" · "+Path(path).name)
    for label, spec in data["mounts"]["profiles"].items():
        i.require(os.access(spec["python"],os.X_OK), "Falta el intérprete de "+label)
        for link in spec["bindings"]:
            src = Path(link["source"])
            if src.is_relative_to(tree):
                i.require(src.relative_to(tree).as_posix() in sources, "Falta una fuente proyectada de "+label)
            else:
                i.require((src.is_file() if link["type"]=="file" else link["type"]=="tree" and src.is_dir()),
                          "Falta un montaje nativo de "+label+" · "+src.name)
    dq = data["assets"]["dq_runtime"]
    i.require(i.file_hash(Path(dq["decoder_seal"])) == dq["decoder_seal_sha256"],"Sello del decodificador DQ distinto")
    i.require(Path(dq["artifact_lock"]).is_file(), "No se encuentra el inventario de DQ")
    if not retiring:
        verify_idle_services(i)


def preview_successor(i, update, delta, data, *, new_until):
    base, tree = preview(i,update,delta,data)
    verify_successor_inputs(i,update,base,tree,delta,data)
    verified_projection(i,data["previous"],data["launcher_libraries"])
    cfg, scope, grant, outputs = verify_predecessor(i,base,data["last"])
    i.require(grant["expires_at"] == data["deadline"], "Fecha del permiso previo distinta del paquete")
    with i.idle_lease(Path(cfg["lease_root"])):
        verify_outbox(i,Path(cfg["outbox"]),outputs,scope["session_id"])
        i.require(not os.path.lexists(ROOT/data["last"]["name"]/"salida-e0"),"El archivo previo ya existe")
    end,expired = successor_deadline(i,datetime.fromisoformat(data["deadline"]),new_until=new_until)
    print("Atlas · Perfil, montajes, etapas, actores, permisos, recibos y StageLease comprobados.")
    print("Atlas · Salidas de E0 acreditadas para archivo",len(outputs),"· límite previsto UTC",end.isoformat())
    print("Atlas · Pendientes bajo administración el libro, las preguntas, las concesiones y el saldo en vivo.")
    return end,expired


def successor_deadline(i, current, *, new_until=None, now=None):
    """La vigencia existente no se prorroga. Solo admite alta expresa tras vencer sin intentos."""
    now = now or datetime.now(timezone.utc)
    expired = now >= current
    if expired:
        i.require(new_until is not None, "Permiso agotado. Se necesita otra intervención explícita")
        end = min(new_until,now+timedelta(hours=2))
    else:
        end = current
        i.require(new_until is None or end <= new_until, "Ventana fuera de la intervención")
    i.require(now+timedelta(minutes=15) < end, "Sin margen para la nueva sesión")
    return end,expired


def dq_window(i, update, delta, data, *, new_until=None):
    """Verificar la reserva o el veto antes de sustituir el perfil del ejecutor."""
    return successor_window(i, update, delta, data, new_until=new_until, retiring_dq=True)


def successor_window(i, update, delta, data, *, new_until=None, retiring_dq=False):
    """Nuevo expediente con perfil corregido y verificación de cuota antes de emitir."""
    i.require(os.getuid() == os.geteuid() == 0 and data["variant"] == "V05","Intervención administrativa V05")
    os.umask(0o077)
    last = data["last"]
    current = datetime.fromisoformat(data["deadline"])
    i.protected(ROOT,directory=True)
    if retiring_dq:
        base,tree,lib,cutoff,expired = preview_dq(i,update,delta,data,new_until=new_until)
    else:
        base, tree = preview(i,update,delta,data)
        cutoff, expired = successor_deadline(i,current,new_until=new_until)
        i.require(i.HEX.fullmatch(last["profile"]) and tree.name != "exterior-"+last["profile"],
                  "Se necesita un perfil distinto")
        verify_successor_inputs(i,update,base,tree,delta,data)
        lib = verified_projection(i,data["previous"],data["launcher_libraries"])
    pgx = base/"pgx"
    rotation = None
    def checks(*, before_archive=False):
        if retiring_dq:
            return verify_dq_ledger(i,base,last,revoked="runner" not in last,finished=True,archived=not before_archive,rotation=rotation)[0]
        return verify_settled(i,base,last,rotation=rotation,before_archive=before_archive)
    manifest = i.read_root_json(pgx/"inputs/observer.manifest.json")
    verify_observer_identity(i,manifest)
    before = base.parent/("exterior-"+last["profile"])
    owner = active_release(i,update,base,before,data["original_delta"])
    i.require(re.fullmatch("v05-[a-f0-9]{32}",last["budget_home"]), "Origen de cuota inválido")
    staged = ROOT/last["budget_home"]/"budget"
    i.protected(staged,directory=True)
    old = i.read_root_json(pgx/"inputs/observer.budget.json")
    i.require(i.read_root_json(staged/"inputs/observer.manifest.json") == manifest
              and i.read_root_json(staged/"inputs/observer.budget.json") == old
              and old["contract"] == "atlas-observer-included-only/v1" and old["sha256"] == last["budget"]
              and old["observer_sha256"] == manifest["parent_sha256"] and old["expires_at"] == current.isoformat()
              and datetime.fromisoformat(old["confirmed_at"]) < current and i.HEX.fullmatch(old["proof_sha256"]),
              "Se necesita el presupuesto original de este expediente")
    if retiring_dq:
        if "runner" in last:
            verify_idle_services(i)
        else:
            retire_dq(i,update,base,data,lib,owner,manifest)
    config = checks(before_archive=True)
    with i.idle_lease(Path(config["lease_root"])):
        verify_idle_services(i)
        checks(before_archive=True)
        i.require(not os.path.lexists(ROOT/last["name"]/("salida-q2" if q2_stop(last) else "salida-e0")),"El archivo previo ya existe")
        print("Atlas · Libro del emisor, preguntas y concesiones conciliados.",flush=True)
        home = folder(ROOT/("v05-"+uuid4().hex),mode=0o711)
        print("Atlas · Expediente sucesor",home,flush=True)
    prior = None
    if q2_stop(last):
        i.require(retiring_dq and expired == q2_memory(last), "Q2 · continuidad fuera de plazo o modo")
        previous=ROOT/last["name"]
        prior=q1_history(i,previous,i.read_root_json(previous/"scope.json"),i.read_root_json(previous/"permission.json"),last)
    reading = account(i,update,base,owner,home,manifest,before=True,prior=prior)
    live = old
    if expired:
        staged = folder(home/"budget")
        folder(staged/"grants")
        live = i.publish_budget(base,manifest,old["proof_sha256"],staging=staged,deadline=cutoff)
    with i.idle_lease(Path(config["lease_root"])):
        verify_idle_services(i)
        checks(before_archive=True)
        if retiring_dq:
            _,scope,approval,outputs = verify_dq_ledger(i,base,last,revoked="runner" not in last,finished=True)
        else:
            _,scope,approval,outputs = verify_predecessor(i,base,last)
        check_quota(i,reading,before=True,prior=prior)
        i.require(datetime.now(timezone.utc)+timedelta(minutes=15)<cutoff,"Ventana insuficiente antes del archivo")
        if prior is not None:
            i.require(expired == q2_memory(last) and datetime.now(timezone.utc)+timedelta(minutes=33)<cutoff,
                      "Q2 · ventana insuficiente o ajena al expediente")
        archive_e0(i,ROOT/last["name"],config,outputs,scope["session_id"],q2=q2_stop(last))
        checks()
        if expired:
            activate_budget(i,pgx,staged,old,live)
            rotation = staged,old,live
            checks()
    if not q2_memory(last) and last.get("runner",{}).get("stop_code")=="STOPPED_MEMORY":
        i.require(tree==before and delta==data["original_delta"],"No se permite cambiar el perfil tras el veto")
        checks()
    else:
        update.activate(i,delta,parent=last["profile"],observer_parent=PARENT,retired=checks,budget_pin=live["sha256"])
    active_release(i,update,base,tree,delta)
    commands = prepare(i,update,base,tree,data,home,cutoff,staging=staged)
    def verify():
        live_mounts(i,base,home,lib)
        checks()
        granted = i.read_root_json(home/"permission.json")
        i.require(granted["session_id"] != scope["session_id"] and i.digest(granted) != i.digest(approval),
                  "Se necesita una sesión y un permiso nuevos")
        i.require(datetime.now(timezone.utc)+timedelta(minutes=9) < cutoff
                  and i.read_root_json(home/"scope.json")["fixed_inputs"]["observer_budget"] == live["sha256"],
                  "Presupuesto o vencimiento incompatible")
    service_window(i,base,tree,data,home,enable=True,retired=checks,projection=lib,verify=verify)
    registry = dict(last["registry"])
    if retiring_dq and "runner" not in last:
        mark = i.digest(approval)+".revoked"
        registry[mark] = i.file_hash(pgx/"operations"/mark)
    finish_window(i,update,base,tree,data,home,owner,manifest,commands,cutoff,registry,lib,prior=prior)
