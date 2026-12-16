"""Intervención de desarrollo para V05 o el E0 de un control en la entrega Atlas existente.

El administrador verifica el paquete antes de importar este módulo. Solo V05
vincula su permiso al presupuesto original de UID 995. Ninguna clave de cuenta
pasa por este proceso. Los tres procesos terminan con su ventana.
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
    install.require(sha256(encoded(data["mounts"])).hexdigest() == data["mounts_sha256"]
                    and data["mounts"]["packets"] == str(ROOT/"operator/packets")
                    and set(data["mounts"]["profiles"]) == {"ct2l-text", "qwen-text", "dq-question"}
                    and data["mounts"]["profiles"]["ct2l-text"]["cpu"] is True
                    and data["assets"]["ct2l"]["profile"]["path"] == str(base/"fases/03_catalogo/perfil-madrid-20261014.json")
                    and data["template"]["contract"] == "atlas-development-trajectory-scope-candidate/v2",
                    "Catálogo ajeno a esta entrega")
    verify_code_sources(install,base,tree,files,data["mounts"]["profiles"])
    gallery = [row for row in data["mounts"]["profiles"]["ct2l-text"]["bindings"]
               if Path(row["target"]).is_relative_to(base / "data/processed")]
    install.require(len(gallery) == 29 and gallery == data["gallery"] and all(
        row["type"] == "file" and Path(row["source"]).resolve(strict=True) == Path(row["source"])
        and "/data/processed/" in row["source"] and "/.runtime/" not in row["source"] for row in gallery),
        "El montaje de la galería no conserva la promoción")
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


def input_bytes(item, *, limit=2**21):
    path = Path(item["source"])
    if path.resolve(strict=True) != path:
        raise ValueError("Entrada privada divergente")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        import stat
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 1000 or not 1 <= info.st_size <= limit:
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
    if actor != "issuer" or data.get("variant", "V05") != "V05":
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
    settings.extend(("BindPaths=" if path.is_relative_to("/home") else "ReadWritePaths=")+safe(path)
                    for path in writable)
    return list(map(str, ["/usr/bin/systemd-run","--pipe","--quiet","--collect","--wait","--uid="+str(uid),
                          "--gid="+str(gid), "--working-directory="+safe(base),
                          *("--property="+opt for opt in settings), "/usr/bin/env","-i","PATH=/usr/bin:/bin",
                          "LANG=C.UTF-8","HOME=/nonexistent","OMP_NUM_THREADS=1","OPENBLAS_NUM_THREADS=1",
                          "HF_HUB_OFFLINE=1","TRANSFORMERS_OFFLINE=1","PYTHONDONTWRITEBYTECODE=1",
                          "CUDA_VISIBLE_DEVICES=","ATLAS_DIALOGUE_NATIVE_ROOT="+str(base),
                          *environment, base/"venv/bin/python", "-IB", base/"scripts"/args[0], *args[1:]]))


def restart(i, base):
    i.systemctl("daemon-reload")
    i.systemctl("stop", i.UNIT.name)
    i.retire_stale_socket(i.IPC)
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


def service_window(i, base, tree, data, home, *, enable, retired=None):
    """Reversible con StageLease libre. Restituye los canales de la entrega instalada."""
    config = i.read_root_json(base/"pgx/supervisor.json")
    replacements = {}
    for unit, name in ((i.LAUNCHER, "launcher"), (i.UNIT.name, "supervisor")):
        path = i.override_path(unit).with_name("zz-atlas-sesion.conf")
        i.protected(path.parent, directory=True)
        mounts = [safe(home/(name+".json"))+":"+safe(base/"pgx"/(name+".json"))]
        if name == "supervisor":
            mounts.extend(bindings(base, tree, data, name)[6:])
        value = ("[Service]\n"+"".join("BindReadOnlyPaths="+row+"\n" for row in mounts)).encode()
        if name == "launcher" and (home/"lib").is_dir():
            i.protected(home/"lib",directory=True)
            value += ("MemoryAccounting=yes\nMemoryPressureWatch=skip\nBindReadOnlyPaths="+safe(home/"lib")+":/usr/lib\n").encode()
        i.require(os.path.lexists(path) != enable, "Otro relevo Atlas en curso")
        if not enable:
            i.protected(path)
            i.require(path.read_bytes() == value, "Cambio de perfil externo")
        replacements[path] = value
    with i.idle_lease(Path(config["lease_root"])):
        if enable:
            if retired is not None:
                retired()
            else:
                i.require(not any(Path(config["derived_operations"]).iterdir()), "Hay reservas previas")
            i.require(not any(Path(config["outbox"]).iterdir()), "Hay salidas previas")
        changed = []
        try:
            for path, value in replacements.items():
                if enable:
                    i.save(path, value, 0o600)
                else:
                    path.unlink()
                changed.append(path)
            restart(i, base)
        except BaseException:
            for path in reversed(changed):
                if enable:
                    i.require(path.read_bytes() == replacements[path], "Cambio de montaje")
                    path.unlink()
                else:
                    i.save(path, replacements[path], 0o600)
            restart(i, base)
            raise


def prepare(i, update, base, tree, data, home, stop):
    variant = data.get("variant", "V05")
    i.require(variant in ("V01","V02","V03","V04","V05"), "Rama fuera del perfil")
    dialogue = variant == "V05"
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
        manifest = i.read_root_json(pgx/"inputs/observer.manifest.json")
        budget = i.read_root_json(pgx/"inputs/observer.budget.json")
        i.require(manifest["runner_uid"] == 994 and manifest["observer_uid"] == 995 and manifest["max_calls"] == 3
                  and manifest["partition"] == "development_fixture" and budget["maximum_calls"] == 3
                  and budget["additional_spend_allowed"] is False and budget["expires_at"] == update.EXPIRY
                  and budget == i.read_root_json(pgx/"grants"/(manifest["parent_sha256"]+".budget.json"))
                  and stop <= datetime.fromisoformat(update.EXPIRY), "El presupuesto no corresponde")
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
            i.save(inbox/name, (pgx/"inputs"/name).read_bytes(), 0o600)
        write(runner/"observer.json", manifest, 979)
    write(runner/"selection.json", dict(variant=variant), 979)
    for name, item in data["inputs"].items():
        i.save(runner/name, input_bytes(item), 0o640, gid=979)
    # Solo las piezas 0400. No altera los permisos ni duplica los mapas de lectura pública.
    for source, seal in data["private"].items():
        raw = input_bytes(dict(source=source, sha256=seal), limit=4*2**20)
        if not (runner/seal).exists():
            i.save(runner/seal, raw, 0o640, gid=979)
    channels = dict(contract="atlas-factorial-pgx-runtime/v1", supervisor_uid=1000, question_publisher_uid=0,
                    dispatch_publisher_uid=0, supervisor_socket=supervisor["socket"], supervisor_outbox=supervisor["outbox"],
                    dispatch_bindings=str(tickets), question_envelopes=str(envelopes), timeout_seconds=540,
                    retrieval_profile=dict(device="CPU", dtype="float32", threads=4))
    write(runner/"channels.json", channels, 979)
    write(home/"template.json", data["template"])
    write(home/"mounts.json", data["mounts"], 1000)
    write(home/"qwen.json", data["qwen"])
    custody = i.file_hash(Path(supervisor["custody_receipt"]))
    identity = dict(admin_uid=os.getuid(), deployment=tree.name, nonce=home.name, expires_at=stop.isoformat(),
                    purpose="development_"+variant.lower(), mounts=data["mounts_sha256"],
                    budget=budget["sha256"] if dialogue else None,
                    custody=custody, assets=i.digest(assets), inputs=i.digest(data["inputs"]))
    authority = i.digest(identity)
    write(home/"issuer.json", identity)
    params = dict(issuer=authority, custody=custody, mounts=data["mounts_sha256"], work=str(work),
                  assets=assets, budget=identity["budget"])
    write(home/"parameters.json", params)
    output = json.loads(update.check_role("draft", *role(base,tree,data,home,"draft",[SESSION,home,"--draft"])))
    doc = output["candidate"]
    sid, fixed = doc["session_id"], doc["fixed_inputs"]
    i.require(doc["status"] == "DRAFT" and doc["campaign_authorized"] is False and doc["development_only"] is True
              and fixed["dialogue_profile"] == tree.name[9:] and fixed["custody_receipt"] == custody
              and doc["limits"]["retries"] == 0 and doc["limits"]["observer_calls"] == (3 if dialogue else 0)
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
    write(home/"supply.json",spec)
    check = json.loads(update.check_role("runner", *role(base,tree,data,home,"runner",
                        [SESSION, home, "--check-runner", job], writable=[job])))
    i.require(check == dict(session_id=sid, checked=True, model_calls=0), "El runner no reconoce la sesión")
    print("Atlas · Sesión verificada en UID 994.", "V05" if dialogue else "Control E0 "+variant, flush=True)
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


def follow(i, home, commands):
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
        if status["runner"] is not None and not captured:
            try:
                captured["runner_metrics"] = metrics(i,home,descriptor["session_id"])
            except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError):
                captured["runner_metrics"] = {"unverified":True}
        return dict(closed=closed, reservations=pending, actors=status, errors=codes, **captured,
                    recorded_at=datetime.now(timezone.utc).isoformat())
    def publish():
        record = report()
        i.save(home/"progress.json",encoded(record),0o640,gid=1000,replace=(home/"progress.json").exists())
        return record
    for name in ("operator","issuer","runner"):
        with (home/(name+".log")).open("xb") as log:
            processes[name] = subprocess.Popen(commands[name],stdin=subprocess.DEVNULL,stdout=log,stderr=log)
    old = None
    while True:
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
            files = update.contents(base,delta)
            i.protected(tree,directory=True)
            for path in tree.rglob("*"):
                i.protected(path,directory=path.is_dir())
            i.require({str(p.relative_to(tree)):p.read_bytes() for p in tree.rglob("*") if p.is_file()} == files,
                      "Contenido de la revisión activa divergente")
            _, observer = update.previous_settings(i,base,PARENT,files)
            active = update.settings(base,tree,(*update.FOLDERS,"schemas"))
            active[i.OBSERVER] = observer[i.OBSERVER]
            for unit,value in active.items():
                target = i.override_path(unit).with_name("zz-atlas-exterior.conf")
                i.protected(target)
                i.require(target.read_bytes()==value and i.systemctl("is-active",unit)=="active",
                          "Cambió la revisión exterior activa")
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
    if not result["reservations"]:
        service_window(i,base,tree,data,home,enable=False)
        print("Atlas · Canales restituidos. Se conserva la revisión del supervisor.",flush=True)
    else:
        print("Atlas · Reserva que requiere conciliación. Se conserva el estado, sin autorizar otra sesión.",flush=True)
    i.require(result["closed"][-1:] == ["handoff"] and not any(result["actors"].values()),
              "Sesión sin cierre íntegro. Consultar el expediente de PGX")
    if variant in ("V02","V03","V04"):
        print("Atlas · E0 cerrado. Falta el refinamiento de",variant,flush=True)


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
        if previous.get("reason") in {"STALE_NATIVE_SOURCES","LAUNCHER_PREFLIGHT"}:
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
    if previous.get("reason")=="LAUNCHER_PREFLIGHT":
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


def restore_retired_channels(i, base, tree, data, home, checks):
    """Tras una retirada previa, comprobar el estado efectivo sin reiniciar de nuevo."""
    units = (i.LAUNCHER, i.UNIT.name)
    paths = [i.override_path(unit).with_name("zz-atlas-sesion.conf") for unit in units]
    if any(os.path.lexists(p) for p in paths):
        i.require(all(os.path.lexists(p) for p in paths), "Relevo Atlas incompleto")
        service_window(i,base,tree,data,home,enable=False)
    checks()
    for unit, name in zip(units, ("launcher", "supervisor"), strict=True):
        active = i.systemctl("show", unit, "-p", "BindReadOnlyPaths", "--value").split()
        destination = str(base / "pgx" / (name + ".json"))
        i.require(i.systemctl("is-active", unit) == "active"
                  and not any(row.partition(":")[2].split(":")[0] == destination
                              or row.startswith(str(home) + "/") for row in active),
                  "Queda una sesión vinculada a Atlas")


def retire_initial(i,update,base,data,previous):
    home = ROOT/previous["name"]
    tree = base.parent/("exterior-"+previous["profile"])
    pgx = base/"pgx"
    spec = i.read_root_json(home/"supply.json")
    config = spec["config"]
    receipt = home/"retirement.json"
    old = i.read_root_json(home/"progress.json")
    i.require(old["closed"]==[] and old["reservations"]==["qwen-e0"] and old["actors"]["runner"]==1
              and (previous.get("reason") in {"STALE_NATIVE_SOURCES","LAUNCHER_PREFLIGHT"} or i.read_root_json(home/"recovery.json").get("client")==1)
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
            if previous.get("reason")=="LAUNCHER_PREFLIGHT":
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
    restore_retired_channels(i,base,tree,data,home,checks)
    print("Atlas · Reserva de E0 conservada y revocada sin ejecución nativa. Cero preguntas.",flush=True)
    return checks
