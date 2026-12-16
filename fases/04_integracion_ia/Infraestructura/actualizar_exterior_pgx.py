"""Actualización incremental de Atlas de desarrollo. Reutiliza el entorno y los permisos anteriores."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

BASE = "117071e24bc95fa763a6ed90b4b923681e0e4e6b254f19e1c77060fa26ebc08b"
MANIFEST = "8e9d010eca8beed972d9c13cf13ae103de944d8da64019eca5fc6d7be983956b"
EXPIRY = "2026-12-16T14:52:11.687015+00:00"
FOLDERS = ("src", "scripts", "backend", "research", "config")
OSM_FILES = {
    "schemas/f5_geographic_extraction_set.schema.json": "b08a129c845a602ca139e09adabbcefab108f23e92db1ba03ca28d8cbd6c66f5",
}
DQ_FILES = {
    "schemas/dq_pilot_runtime_manifest_v2.schema.json": "a3434d2d313a4d79897ae6ba08aaf233f3a3aa7fbb9ba07512c965f20bf48c9a",
    "config/dq_pilot14_gb10_runtime.json": "bffe0d9b7d5b54db56e45a24feacc3138308346004223affc10242a135eb37c0",
    "schemas/dq_pilot_host_outcome_v1.schema.json": "7dc13469ab297a4a11a873a9168a2c854574983fdf84269c0c02d0ba42abecbc",
}
PROFILE = "config/dialogue-exterior-development.json"
ENTRY = "scripts/run_pgx_session_observer.py"
CHECK = """
import inspect, os, sys
from pathlib import Path
root = Path(sys.argv[1])
sys.path.insert(0, str(root))
from scripts import run_factorial_runtime as runner, pgx_publish_question_review, pgx_publish_reserved_operation
from src.tfg_phase0.development_dialogue_profile import ENVIRONMENT, VERSION, TEXT
from src.tfg_phase0 import dq_recovery_policy, dialogue_text_blocks, pgx_reviewed_trajectory
from backend.atlas_api import main, dialogue_expansion_native, dialogue_sessions, factorial_adapter
from backend.atlas_api import dialogue_refinement, dialogue_refinement_native
from scripts import pgx_review_producer, pgx_native_dq, pgx_native_ct2l, pgx_native_qwen, pgx_native_vlm
from src.tfg_phase0 import development_review_authority
os.environ['ATLAS_DEVELOPMENT_DIALOGUE_SHA256'] = sys.argv[2]
p = runner.development_dialogue(ENVIRONMENT, development=True, protected=True)
if not (p['dialogue_development_profile']['pgx_scope']=='development_only'
        and VERSION in dq_recovery_policy.DIRECTED_OBSERVATION_VERSIONS
        and TEXT == dialogue_text_blocks.OBSERVATION_UNITS_PROMPT_VERSION
        and 'pgx_worker' in inspect.signature(main.create_app).parameters
        and 'pgx_worker' in inspect.signature(dialogue_expansion_native.ExpansionWorkers).parameters
        and 'authority_sha256' in inspect.signature(pgx_publish_question_review.publish).parameters):
    raise SystemExit(3)
print('PGX_V11_OK')
"""


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fingerprint(path):
    return sha256(path.read_bytes()).hexdigest()


def contents(base, data):
    require(fingerprint(base / "manifest.json") == data["base"] == MANIFEST, "Base distinta")
    inventory = json.loads((base/"manifest.json").read_bytes())["files"]
    files = {}
    for key, seal in inventory.items():
        relative = key.removeprefix("release/")
        if relative.partition("/")[0] not in FOLDERS:
            continue
        path = base/relative
        require(path.resolve(strict=True) == path and fingerprint(path) == seal, "Código instalado divergente")
        files[relative] = path.read_bytes()
    for name, value in data["files"].items():
        path = Path(name)
        require(name == PROFILE or name in DQ_FILES or name in OSM_FILES or (path.parts[0] in FOLDERS[:-1] and ".." not in path.parts
                and path.as_posix() == name and path.suffix == ".py"), "Ruta no admitida")
        files[name] = value.encode()
    profile = json.loads(files[PROFILE])
    if "pgx_osm_files" in profile or files.keys() & OSM_FILES.keys():
        require(profile.get("pgx_osm_files") == OSM_FILES and OSM_FILES.keys() <= files.keys()
                and all(sha256(files[k]).hexdigest() == v for k,v in OSM_FILES.items())
                and "pgx_dq_files" in profile, "Perfil de ejecución OSM incompleto")
    if "pgx_dq_files" in profile or files.keys() & DQ_FILES.keys():
        require(profile["pgx_dq_files"] == DQ_FILES and all(sha256(files[k]).hexdigest() == v
                for k,v in DQ_FILES.items()), "Perfil de ejecución DQ incompleto")
    require(profile["campaign_authorized"] is False and profile["development_only"] is True
            and profile["pgx_scope"] == "development_only" and profile["pgx_base_sha256"] == MANIFEST
            and profile["files"] == {p:sha256(raw).hexdigest() for p,raw in files.items() if p.endswith(".py")},
            "Perfil incompleto")
    for name in ("src/tfg_phase0/factorial_observer.py", "src/tfg_phase0/pgx_observer_session.py",
                 "scripts/inspect_codex_observer_quota.py", "scripts/pgx_mount_worker.py",
                 "scripts/pgx_launcher_service.py", "scripts/pgx_supervisor_service.py",
                 "scripts/personal_review_worker.py", "scripts/personal_review_runtime.py"):
        require(profile["files"][name] == inventory["release/" + name], "Cambio ajeno al perfil")
    return files


def materialize(target, files):
    for name, chunk in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as file:
            file.write(chunk)
            file.flush()
            os.fsync(file.fileno())
    for directory in (target, *target.rglob("*")):
        directory.chmod(0o755 if directory.is_dir() else 0o644)


def settings(base, target, folders=FOLDERS):
    def mounts(names):
        return ("[Service]\n" + "".join(f"BindReadOnlyPaths={target/name}:{base/name}\n" for name in names)).encode()
    return {"atlas-tfg-supervisor.service": mounts(folders), "atlas-tfg-observer.service": mounts((ENTRY,))}


def check_role(script, *args):
    run = subprocess.run(list(map(str, args)), stdin=subprocess.DEVNULL, capture_output=True,
                         text=True, timeout=60)
    if run.returncode:
        errors = re.findall(r"PGX_[A-Z_]{3,72}|[A-Za-z]+(?:Error|Exception)|[a-z_]+\.py\W+line [0-9]+",
                            run.stderr)
        raise ValueError(f"{script} ({run.returncode}) " + " ".join(errors[-6:]))
    return run.stdout.strip()


def previous_settings(install, base, parent, files):
    """Un relevo del emisor no necesita renovar el observador ni su presupuesto."""
    require(re.fullmatch(r"[a-f0-9]{64}", parent or "") and parent != sha256(files[PROFILE]).hexdigest(),
            "Perfil de origen no válido")
    old = base.parent / ("exterior-" + parent)
    install.protected(old, directory=True)
    prior = install.read_root_json(old / PROFILE)
    require(fingerprint(old / PROFILE) == parent and prior["pgx_base_sha256"] == MANIFEST
            and prior["pgx_scope"] == "development_only" and prior["campaign_authorized"] is False
            and prior["development_only"] is True, "Identidad anterior divergente")
    observed = {}
    for path in old.rglob("*"):
        install.protected(path, directory=path.is_dir())
        if path.is_file() and path.suffix == ".py":
            observed[str(path.relative_to(old))] = fingerprint(path)
    require(observed == prior["files"] and (old / ENTRY).read_bytes() == files[ENTRY],
            "Cambio de fuentes o de observador fuera del relevo")
    return old, settings(base, old, (*FOLDERS, "schemas") if "pgx_dq_files" in prior else FOLDERS)


def activate(install, data, rollback=False, *, parent=None, observer_parent=None, retired=None, budget_pin=None):
    """El instalador de base y el delta llegan por la misma entrada verificada."""
    require(os.getuid() == os.geteuid() == 0, "Se requiere el administrador de PGX")
    os.umask(0o077)
    base = install.release_path(BASE)
    pgx = base / "pgx"
    install.protected(base, directory=True)
    files = contents(base, data)
    seal = sha256(files[PROFILE]).hexdigest()
    target = base.parent / ("exterior-" + seal)
    config = install.read_root_json(pgx/"supervisor.json")
    manifest = install.read_root_json(pgx/"inputs/observer.manifest.json")
    budget = install.read_root_json(pgx/"inputs/observer.budget.json")
    grant = pgx/"grants"/(manifest["parent_sha256"]+".budget.json")
    expiry = EXPIRY
    if budget_pin is not None:
        require(parent and observer_parent and retired is not None and not rollback
                and budget["sha256"] == budget_pin and budget["contract"] == "atlas-observer-included-only/v1"
                and type(budget["maximum_calls"]) is int
                and datetime.fromisoformat(budget["confirmed_at"]) <= datetime.now(timezone.utc),
                "La actualización requiere el permiso vigente del expediente conciliado")
        expiry = budget["expires_at"]
    require(budget == install.read_root_json(grant) and budget["maximum_calls"] == 3
            and budget["observer_sha256"] == manifest["parent_sha256"]
            and budget["additional_spend_allowed"] is False and budget["expires_at"] == expiry
            and (rollback or datetime.now(timezone.utc) < datetime.fromisoformat(expiry))
            and budget["sha256"] == install.digest({k:v for k,v in budget.items() if k != "sha256"})
            and manifest["sha256"] == install.digest({k:v for k,v in manifest.items() if k != "sha256"}),
            "No se puede renovar ni sustituir el presupuesto")
    expected = install.dropins(base, manifest["sha256"])
    folders = (*FOLDERS, "schemas") if files.keys() & DQ_FILES.keys() else FOLDERS
    changes = settings(base, target, folders)
    previous, original = (base, {}) if parent is None else previous_settings(install, base, parent, files)
    observer_tree = previous
    if observer_parent is not None:
        require(parent is not None, "Falta el perfil previo del supervisor")
        observer_tree, observer_config = previous_settings(install, base, observer_parent, files)
        original[install.OBSERVER] = observer_config[install.OBSERVER]
    paths = {name:install.override_path(name).with_name("zz-atlas-exterior.conf") for name in changes}
    for role, value in expected.items():
        source = install.override_path(role)
        install.protected(source)
        require(source.read_bytes() == value.encode() and install.systemctl("is-active", role) == "active",
                "Cambió la activación original")
    for role,path in paths.items():
        install.protected(path.parent,directory=True)
        if parent and role == install.OBSERVER:
            install.protected(path)
            require(path.read_bytes() == original[role], "El observador no conserva la versión previa")
            continue
        require(os.path.lexists(path) == (rollback or bool(parent)), "La actualización ya existe o no se puede retirar")
        if rollback or parent:
            install.protected(path)
            require(path.read_bytes() == (changes if rollback else original)[role], "Otro perfil instalado")
    if not rollback:
        if not os.path.lexists(target):
            with tempfile.TemporaryDirectory(dir=target.parent) as temp:
                tree = Path(temp)/"code"
                materialize(tree, files)
                tree.rename(target)
        install.protected(target, directory=True)
        for item in target.rglob("*"):
            install.protected(item, directory=item.is_dir())
        require({str(k.relative_to(target)):k.read_bytes() for k in target.rglob("*") if k.is_file()} == files,
                "Contenido instalado divergente")
        require(install.isolated("atlas-runner", base/"venv/bin/python", "-IB", "-c", CHECK, target, seal)
                == "PGX_V11_OK", "El ejecutor no carga v11")
        for script in ("pgx_supervisor_service", "pgx_review_producer"):
            result = check_role(script, "/usr/bin/systemd-run","--pipe","--wait","--collect","--quiet",
                "--uid=dataai", "--gid=dataai", "-p", "PrivateTmp=yes", "--working-directory=" + str(base),
                "-p", "NoNewPrivileges=yes", "-p", "RestrictAddressFamilies=AF_UNIX",
                "-p", "CapabilityBoundingSet=", "-p", "RuntimeMaxSec=40", "-p", "ProtectSystem=strict",
                *(f"--property=BindReadOnlyPaths={target/name}:{base/name}" for name in folders),
                "/usr/bin/env", "-i", "PATH=/usr/bin:/bin", "LANG=C.UTF-8", "OPENBLAS_NUM_THREADS=1",
                "OMP_NUM_THREADS=1", "CUDA_VISIBLE_DEVICES=", base/"venv/bin/python", "-IB",
                base/"scripts"/(script+".py"), "--config", pgx/"supervisor.json", "--check-config")
            require(result == "ATLAS_CONTROL_CONFIG_OK" if script == "pgx_supervisor_service" else
                    json.loads(result) == dict(configuration_valid=True,issued_permissions=0,model_calls=0),
                    "El montaje de la actualización ha fallado")
        print("Atlas · Perfil exterior y nueve fuentes comprobados bajo UID 994.", flush=True)
    def restart(active):
        install.systemctl("daemon-reload")
        install.systemctl("stop", install.UNIT.name)
        install.retire_stale_socket(install.IPC)
        install.systemctl("start", install.UNIT.name)
        install.running(install.UNIT.name, install.IPC, 1000, base)
        if not parent:
            install.systemctl("restart", install.OBSERVER)
        install.running(install.OBSERVER, install.OBSERVER_IPC, 995, base)
        for name,probe in ((install.UNIT.name, "scripts/run_factorial_runtime.py"), (install.OBSERVER, ENTRY)):
            pid = install.systemctl("show", name, "-p","MainPID", "--value")
            actual = Path("/proc")/pid/"root"/base.relative_to("/")/probe
            source = observer_tree if parent and name == install.OBSERVER else (target if active else previous)
            require(os.path.samefile(actual,source/probe),
                    "No coincide el código en servicio de " + name)
        require(install.read_root_json(grant)==budget, "Cambió el presupuesto")
    with install.idle_lease(Path(config["lease_root"])):
        if retired is not None:
            retired()
        else:
            require(not any((pgx/"operations").iterdir()) and set((pgx/"grants").iterdir()) == {grant},
                    "Hay operaciones o reservas que conciliar")
        require(not any(Path(config["outbox"]).iterdir()) and not any(Path("/srv/atlas-tfg/observer-grants").iterdir()),
                "Hay operaciones o reservas que conciliar")
        changed = []
        try:
            for name,path in paths.items():
                if parent:
                    if name == install.OBSERVER:
                        continue
                    install.save(path, (original if rollback else changes)[name], replace=True)
                elif rollback:
                    path.unlink()
                else:
                    install.save(path, changes[name])
                changed.append(name)
            restart(not rollback)
        except BaseException:
            for name in reversed(changed):
                if parent:
                    install.save(paths[name], (changes if rollback else original)[name], replace=True)
                elif rollback:
                    install.save(paths[name], changes[name])
                else:
                    require(paths[name].read_bytes() == changes[name], "Cambio externo")
                    paths[name].unlink()
            restart(rollback)
            print("Atlas · Configuración previa recuperada.", flush=True)
            raise
    print(json.dumps(dict(profile=seal, active=not rollback, model_calls=0, issued_operations=0,
                          budget_expires=expiry, observer_uid=995, runner_uid=994)))
