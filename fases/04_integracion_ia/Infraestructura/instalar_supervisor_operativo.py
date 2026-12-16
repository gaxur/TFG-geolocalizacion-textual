#!/usr/bin/env python3
"""Instalación y reversión del supervisor operativo Atlas."""

import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import errno
import fcntl
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path
import re
import shutil
import socket
import stat
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory, TemporaryFile
from time import monotonic, sleep, time_ns
from uuid import uuid4

ATLAS = Path('/opt/atlas-tfg')
RELEASE = ATLAS / 'releases/operational-control'
CONFIG = ATLAS / 'etc/supervisor-operational.json'
OLD_CONFIG = ATLAS / 'etc/supervisor.json'
LAUNCHER_CONFIG = ATLAS / 'etc/launcher-operational.json'
JOURNAL = Path('/var/lib/atlas-tfg-supervisor-operational-install')
UNIT = Path('/etc/systemd/system/atlas-tfg-supervisor.service')
IPC = Path('/srv/atlas-tfg/supervisor-ipc/supervisor-operational.sock')
PYTHON = Path('/usr/bin/python3.12')
RUN_AS = '/usr/sbin/runuser'
HEX = re.compile('[a-f0-9]{64}')
SUPERVISOR = 1000


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def file_hash(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def protected(path, uid=0, directory=False):
    info = path.lstat()
    check_type = stat.S_ISDIR if directory else stat.S_ISREG
    require(path.is_absolute() and path.resolve(strict=True) == path and check_type(info.st_mode)
            and info.st_uid == uid and not info.st_mode & 0o022 and (directory or info.st_nlink == 1),
            f'Objeto sin protección: {path}')
    return info


def read_root_json(path):
    protected(path)
    return json.loads(path.read_bytes())


def command(*args):
    return subprocess.run(map(str, args), check=True, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, timeout=60).stdout.strip()


def systemctl(*args):
    return command('/usr/bin/systemctl', *args)


def save(path, data, mode=0o644, *, gid=0, replace=False):
    temporary = path.with_name(f'.{path.name}.{uuid4().hex}')
    try:
        with temporary.open('xb') as stream:
            stream.write(data)
            os.fchmod(stream.fileno(), mode)
            os.fchown(stream.fileno(), 0, gid)
            stream.flush()
            os.fsync(stream.fileno())
        if replace:
            os.replace(temporary, path)
        else:
            os.link(temporary, path)
        fd = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        temporary.unlink(missing_ok=True)


def unpack(archive, expected, directory):
    require(isinstance(expected, str) and HEX.fullmatch(expected), 'Falta la huella SHA-256 aprobada')
    with archive.open('rb') as source, TemporaryFile() as stream:
        shutil.copyfileobj(source, stream)
        stream.seek(0)
        require(file_digest(stream, 'sha256').hexdigest() == expected, 'Paquete divergente')
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode='r:gz') as package:
            members = package.getmembers()
            names = {member.name for member in members}
            require(len(names) == len(members) and all(member.isfile() and member.size <= 64 * 2**20
                    for member in members), 'Inventario de paquete inválido')
            raw = package.extractfile('manifest.json').read()
            manifest = json.loads(raw)
            inventory = manifest['files']
            require(manifest['contract'] == 'atlas-supervisor-operational-release/v1'
                    and manifest['platform'] == os.uname().machine and manifest['python'] == sys.version.split()[0]
                    and manifest['interpreter_sha256'] == file_hash(PYTHON)
                    and names == inventory.keys() | {'manifest.json'} and UNIT.name in inventory,
                    'Manifiesto incompatible con el host')
            for name, fingerprint in inventory.items():
                path = Path(name)
                require(path.as_posix() == name and not path.is_absolute() and '..' not in path.parts
                        and (name == UNIT.name or path.parts[0] == 'release'), f'Destino inválido: {name}')
                data = package.extractfile(name).read()
                require(sha256(data).hexdigest() == fingerprint, f'Huella divergente: {name}')
                target = directory / name
                target.parent.mkdir(parents=True, mode=0o755, exist_ok=True)
                target.write_bytes(data)
            (directory / 'manifest.json').write_bytes(raw)
    executable = directory / 'release/venv/bin/python'
    executable.parent.mkdir(mode=0o755)
    executable.symlink_to(PYTHON)
    return manifest


@contextmanager
def idle_lease(root):
    lock = root / 'lease.lock'
    protected(root, SUPERVISOR, directory=True)
    protected(lock, SUPERVISOR)
    with os.fdopen(os.open(lock, os.O_RDWR | os.O_NOFOLLOW), 'rb') as stream:
        try:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError('StageLease ocupado') from error
        require(not os.path.lexists(root / 'owner.json'), 'StageLease con operación pendiente')
        info = os.fstat(stream.fileno())
        yield [info.st_dev, info.st_ino]


def probe_material(release, staged, receipt_sha, approved_sha):
    session = str(uuid4())
    native = digest({'session': session, 'purpose': 'atlas-operational-preflight-zero-inference'})
    packet = release / 'probe/packets' / native
    local = staged / packet.relative_to(release)
    for name in ('execution', 'mount-root'):
        (local / name).mkdir(parents=True, exist_ok=False)
    gate = packet / 'gate'
    (local / 'gate').write_bytes(b'Atlas operational preflight\n')
    entry_name = 'scripts/pgx_probe_operational_channels.py'
    isolation_name = 'research/dq_pilot56_isolation.py'
    entry = release / entry_name
    plan = {'contract': 'atlas-pgx-operation-mount/v1', 'operation_sha256': native,
            'root': str(packet / 'mount-root'), 'output': str(packet / 'execution'), 'devices': [], 'arguments': [],
            'gate': str(gate), 'python': '/atlas-operational-probe/python', 'entry': str(entry),
            'entry_sha256': file_hash(staged / entry_name), 'isolation': str(release / isolation_name),
            'isolation_sha256': file_hash(staged / isolation_name),
            'bootstrap_sha256': file_hash(staged / 'scripts/pgx_mount_worker.py'),
            'bindings': [{'source': str(path), 'target': str(target), 'type': 'file'} for path, target in (
                (PYTHON, '/atlas-operational-probe/python'), (entry, entry), (gate, gate))],
            'negative_paths': ['/srv/atlas-tfg/atlas-custody', '/srv/atlas-tfg/atlas-observer',
                               '/srv/atlas-tfg/atlas-runner', '/run/docker.sock', '/run/user/1000/bus']}
    mount_raw = encode(plan)
    (local / 'mount.json').write_bytes(mount_raw)
    scope = {'contract': 'atlas-pgx-dispatch-operation/v1', 'session_id': session, 'profile': 'custody-probe',
             'plan_sha256': digest(plan), 'native_operation_sha256': native, 'native_approval_sha256': None,
             'mount_sha256': sha256(mount_raw).hexdigest(), 'timeout_seconds': 20, 'custody_sha256': receipt_sha}
    key = digest(scope)
    expires = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
    ticket = {'scope': scope, 'approval': {'operation_sha256': key, 'authority_sha256': approved_sha,
              'expires_at': expires, 'maximum_launches': 1, 'approved': True}}
    ticket_raw = encode(ticket)
    registry = staged / 'probe/registry'
    registry.mkdir(parents=True)
    index = encode({'contract': 'atlas-pgx-dispatch-registry/v1', 'operations': {key: sha256(ticket_raw).hexdigest()}})
    (registry / f'{key}.json').write_bytes(ticket_raw)
    (registry / 'registry.json').write_bytes(index)
    return {'session_id': session, 'operation_sha256': key, 'expires_at': expires}, sha256(index).hexdigest()


def release_inventory(path):
    result = {}
    for item in sorted(path.rglob('*')):
        relative = item.relative_to(path)
        if relative.parts[0] == 'state' and len(relative.parts) > 1:
            continue
        name = str(relative)
        info = item.lstat()
        entry = [info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)]
        if stat.S_ISLNK(info.st_mode):
            require(name == 'venv/bin/python' and item.readlink() == PYTHON, f'Enlace inesperado: {item}')
            entry.append(str(item.readlink()))
        elif stat.S_ISREG(info.st_mode):
            require(info.st_nlink == 1, f'Enlace duro inesperado: {item}')
            entry.append(file_hash(item))
        else:
            require(stat.S_ISDIR(info.st_mode), f'Objeto inesperado: {item}')
        result[name] = entry
    return result


def metadata(path):
    info = protected(path)
    return [info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode), file_hash(path)]


def installed_document():
    protected(JOURNAL, directory=True)
    return read_root_json(JOURNAL / 'journal.json')


def verify_release(record):
    protected(RELEASE, directory=True)
    actual = release_inventory(RELEASE)
    lock = actual.pop('state/dispatch.lock', None)
    require(lock in (None, [SUPERVISOR, SUPERVISOR, 0o600, sha256(b'').hexdigest()]), 'Lock de despacho divergente')
    require(actual == record['release'], 'Release instalado divergente')


def verify_files(record):
    verify_release(record)
    for path, key in ((CONFIG, 'config'), (UNIT, 'unit')):
        require(metadata(path) == record[key], f'Destino instalado divergente: {path}')
    require(file_hash(JOURNAL / 'custody.service') == record['old_unit'][3], 'Copia de reversión divergente')
    require(file_hash(PYTHON) == record['interpreter_sha256'], 'Intérprete divergente')


IMPORTS = '''import sys
sys.path.insert(0, sys.argv[1])
from scripts import pgx_supervisor_service, pgx_native_qwen, pgx_native_dq, pgx_native_ct2l, pgx_native_f53, pgx_native_vlm
from scripts import pgx_publish_reserved_operation, pgx_materialize_operation_mount
from backend.atlas_api import dialogue_passive_window, dialogue_refinement_native
from src.tfg_phase0 import pgx_supervisor_broker, visual_quality_gate
import fastapi, jsonschema, numpy, PIL, shapely, uvicorn, yaml
print('ATLAS_CONTROL_IMPORTS_OK')
'''


def verify_install(record):
    verify_files(record)
    command('/usr/bin/systemd-analyze', 'verify', UNIT)
    imports = command(RUN_AS, '-u', 'dataai', '--', RELEASE / 'venv/bin/python', '-IB', '-c', IMPORTS, RELEASE)
    require(imports == 'ATLAS_CONTROL_IMPORTS_OK', 'Clausura de importación divergente')
    checked = command(RUN_AS, '-u', 'dataai', '--', RELEASE / 'venv/bin/python', '-IB',
                      RELEASE / 'scripts/pgx_supervisor_service.py', '--config', CONFIG, '--check-config')
    require(checked == 'ATLAS_CONTROL_CONFIG_OK', 'Configuración de despacho divergente')
    print(json.dumps({'status': 'ATLAS_SUPERVISOR_INSTALL_VERIFIED', 'probe': record['probe'],
                      'release_entries': len(record['release']), 'journal': str(JOURNAL / 'journal.json')}))


def install(archive, expected):
    for parent in (RELEASE.parent, CONFIG.parent, UNIT.parent, JOURNAL.parent):
        protected(parent, directory=True)
    require(all(not os.path.lexists(path) for path in (RELEASE, CONFIG, JOURNAL, IPC)), 'Algún destino ya existe')
    old_unit = metadata(UNIT)
    old_bytes = UNIT.read_bytes()
    require(b'--custody-only' in old_bytes and not systemctl('show', UNIT.name, '-p', 'DropInPaths', '--value'),
            'La unidad efectiva requiere reconciliación administrativa')
    require(systemctl('is-active', UNIT.name) == 'active', 'Supervisor de custodia inactivo')
    custody = read_root_json(OLD_CONFIG)
    launcher = read_root_json(LAUNCHER_CONFIG)
    receipt_path = Path(custody['custody_receipt'])
    receipt = read_root_json(receipt_path)
    require(receipt['status'] == 'EFFECTIVE_CUSTODY_VERIFIED' and receipt['runner_uid'] == custody['runner_uid']
            and receipt['lease_root'] == custody['lease_root'] == launcher['lease_root']
            and receipt['role_checks'] == ['custody', 'observer', 'runner', 'worker']
            and launcher['supervisor_uid'] == SUPERVISOR and HEX.fullmatch(launcher['derivation_authority_sha256']),
            'Identidad, custodia o autoridad del lanzador divergente')
    lease = Path(receipt['lease_root'])
    with TemporaryDirectory(prefix='.operational-control-', dir=RELEASE.parent) as temp:
        staging = Path(temp)
        manifest = unpack(archive, expected, staging)
        require(manifest['lease_root'] == str(lease), 'StageLease del manifiesto divergente')
        staged_unit = (staging / UNIT.name).read_bytes()
        staged = staging / 'release'
        shutil.copyfile(staging / 'manifest.json', staged / 'manifest.json')
        probe_ticket, registry_hash = probe_material(RELEASE, staged, file_hash(receipt_path), expected)
        gate = 'src/tfg_phase0/visual_quality_gate.py'
        config_bytes = encode({**custody, 'native_root': str(RELEASE), 'socket': str(IPC),
            'state': str(RELEASE / 'state'), 'custody_probe_packets': str(RELEASE / 'probe/packets'),
            'registry': str(RELEASE / 'probe/registry'), 'registry_sha256': registry_hash,
            'derived_operations': launcher['derived_operations'],
            'derivation_authority_sha256': launcher['derivation_authority_sha256'],
            'broker': {'launcher_socket': launcher['socket'], 'launcher_uid': 0, 'inventory_uid': 0,
                       'inventory_socket': '/run/atlas-tfg-container-inventory/veto.sock'},
            'continuous_stability': True, 'reuse_native_preflight': True, 'qwen_text_prefill_mlp_tokens': 256,
            'refinement': {'profiles': ['f53-extraction', 'vlm-batch'], 'quality_gate': str(RELEASE / gate),
                           'quality_gate_sha256': file_hash(staged / gate)}})
        for path in (staged, *staged.rglob('*')):
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() else 0o644)
        state = staged / 'state'
        state.mkdir(mode=0o700)
        os.chown(state, SUPERVISOR, SUPERVISOR)
        with idle_lease(lease) as lease_id:
            JOURNAL.mkdir(mode=0o700)
            record = {'contract': 'atlas-supervisor-operational-install/v1', 'archive_sha256': expected,
                      'release': release_inventory(staged), 'lease': str(lease), 'lease_identity': lease_id,
                      'interpreter_sha256': manifest['interpreter_sha256'], 'probe': probe_ticket,
                      'unit': [0, 0, 0o644, sha256(staged_unit).hexdigest()], 'old_unit': old_unit,
                      'custody_socket': custody['socket'], 'config': [0, SUPERVISOR, 0o640, sha256(config_bytes).hexdigest()]}
            save(JOURNAL / 'custody.service', old_bytes, 0o600)
            save(JOURNAL / 'journal.json', encode(record), 0o600)
            require(metadata(UNIT) == old_unit and not os.path.lexists(RELEASE), 'Destino cambió durante staging')
            staged.rename(RELEASE)
            save(CONFIG, config_bytes, 0o640, gid=SUPERVISOR)
            save(UNIT, staged_unit, replace=True)
            verify_install(record)


PROBE = '''import json, sys
sys.path.insert(0, sys.argv[1])
from src.tfg_phase0.pgx_supervisor_client import SupervisorClient
client = SupervisorClient(sys.argv[2], sys.argv[3], supervisor_uid=1000, timeout_seconds=5)
operation = dict(session_id=sys.argv[4], operation_sha256=sys.argv[5])
before = client.call('status', **operation)
probe = client.call('preflight', **operation)
after = client.call('status', **operation)
if before['status'] != 'PENDING' or after != before or probe['status'] != 'PREFLIGHT_OK':
    raise SystemExit('La sonda alteró el estado de la reserva')
print(json.dumps({'before': before, 'preflight': probe, 'after': after, 'model_calls': 0}))
'''


def probe(record):
    require(systemctl('is-active', UNIT.name) == 'active' and IPC.is_socket(), 'Supervisor operativo no disponible')
    settings = read_root_json(CONFIG)
    request = record['probe']
    receipt = command(RUN_AS, '-u', 'atlas-runner', '--', PYTHON, '-IB', '-c', PROBE, RELEASE, IPC,
                      settings['outbox'], request['session_id'], request['operation_sha256'])
    receipt_path = JOURNAL / 'preflight.json'
    save(receipt_path, encode(json.loads(receipt)), 0o600, replace=receipt_path.exists())
    print(receipt)


def wait_socket(endpoint):
    deadline = monotonic() + 8
    while monotonic() < deadline and not endpoint.is_socket():
        sleep(0.1)
    require(endpoint.is_socket() and systemctl('is-active', UNIT.name) == 'active',
            f'Arranque sin socket. Consultar journalctl -u {UNIT.name}')


def activate(record):
    verify_install(record)
    require(datetime.now(timezone.utc) < datetime.fromisoformat(record['probe']['expires_at']), 'Sonda caducada')
    with idle_lease(Path(record['lease'])) as lease_id:
        require(lease_id == record['lease_identity'], 'Identidad de StageLease divergente')
        marker = JOURNAL / 'activation-requested.json'
        if not marker.exists():
            save(marker, encode({'at': datetime.now(timezone.utc).isoformat()}), 0o600)
        systemctl('daemon-reload')
        systemctl('restart', UNIT.name)
        wait_socket(IPC)
    probe(record)


def retire_stale_socket(path):
    if not os.path.lexists(path):
        return
    before = path.lstat()
    require(stat.S_ISSOCK(before.st_mode) and before.st_uid == SUPERVISOR
            and stat.S_IMODE(before.st_mode) == 0o660, f'Socket fuera del diario: {path}')
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(1)
        try:
            connection.connect(str(path))
        except OSError as error:
            require(error.errno == errno.ECONNREFUSED and path.lstat() == before, f'Socket no verificable: {path}')
        else:
            raise ValueError(f'Socket todavía activo: {path}')
    path.unlink()


def rollback(record):
    with idle_lease(Path(record['lease'])) as lease_id:
        require(lease_id == record['lease_identity'], 'Identidad de StageLease divergente')
        current_unit = metadata(UNIT)
        require(current_unit in (record['unit'], record['old_unit']), 'Unidad modificada fuera del diario')
        prior = (JOURNAL / 'custody.service').read_bytes()
        require(sha256(prior).hexdigest() == record['old_unit'][3], 'Copia de reversión divergente')
        if os.path.lexists(CONFIG):
            require(metadata(CONFIG) == record['config'], 'Configuración modificada fuera del diario')
        if os.path.lexists(RELEASE):
            verify_release(record)
        activated = (JOURNAL / 'activation-requested.json').exists()
        if activated:
            systemctl('stop', UNIT.name)
            retire_stale_socket(IPC)
            retire_stale_socket(Path(record['custody_socket']))
        if current_unit != record['old_unit']:
            save(UNIT, prior, record['old_unit'][2], gid=record['old_unit'][1], replace=True)
        if os.path.lexists(CONFIG):
            CONFIG.unlink()
        if os.path.lexists(RELEASE):
            verify_release(record)
            RELEASE.rename(RELEASE.with_name(f'operational-control-retired-{time_ns()}'))
        if activated:
            systemctl('daemon-reload')
            systemctl('start', UNIT.name)
            wait_socket(Path(record['custody_socket']))
        archive = JOURNAL.with_name(f'{JOURNAL.name}-rolled-back-{time_ns()}')
        JOURNAL.rename(archive)
        print(json.dumps({'status': 'ATLAS_CUSTODY_RESTORED', 'journal': str(archive)}))


# Actualización de desarrollo. Preservar el control anterior y su diario.
OBSERVER = 'atlas-tfg-observer.service'
LAUNCHER = 'atlas-tfg-launcher.service'
INVENTORY = 'atlas-tfg-container-inventory.service'
OBSERVER_HOME = Path('/srv/atlas-tfg/atlas-observer')
OBSERVER_IPC = Path('/srv/atlas-tfg/observer-ipc/observer.sock')
CODEX = ATLAS / 'releases/operational-v2/bin/codex'
CODEX_HASH = '28c24ad7fb3bf29c95cd66a12e72d2219f06170efefae8b02002ceb50e2866b9'
MANAGER = Path('/run/systemd/system')
ROLES = (LAUNCHER, UNIT.name, OBSERVER)
DENY = ('/srv/atlas-tfg/atlas-custody /srv/atlas-tfg/atlas-runner /srv/atlas-tfg/operator '
        '/srv/atlas-tfg/project-view /srv/atlas-tfg/supervisor-ipc /srv/atlas-tfg/operational-outbox')


def release_path(fingerprint):
    require(HEX.fullmatch(fingerprint or ''), 'Se requiere la huella completa de la entrega')
    return RELEASE.parent / ('development-' + fingerprint)


def isolated(role, *argv):
    return command('/usr/bin/env', '-i', 'PATH=/usr/bin:/bin', 'LANG=C.UTF-8', 'OPENBLAS_NUM_THREADS=1',
                   'OMP_NUM_THREADS=1', 'CUDA_VISIBLE_DEVICES=', RUN_AS, '-u', role, '--', *argv)


def development_settings(new, settings, launcher, registry_hash, gate, bootstrap):
    require(settings['runner_uid'] == 994 and launcher['supervisor_uid'] == 1000
            and settings['lease_root'] == launcher['lease_root'] and settings['socket'] == str(IPC)
            and settings['broker']['launcher_socket'] == launcher['socket']
            and settings['derivation_authority_sha256'] == launcher['derivation_authority_sha256']
            and settings['native_root'] == str(RELEASE) and settings['state'] == str(RELEASE / 'state')
            and settings['continuous_stability'] is True, 'Instalación de partida divergente')
    shared = dict(registry=str(new / 'probe/registry'), registry_sha256=registry_hash,
                  derived_operations=str(new / 'pgx/operations'))
    control = {**settings, **shared, 'native_root': str(new),
               'custody_probe_packets': str(new / 'probe/packets'),
               'refinement': {**settings['refinement'], 'quality_gate': str(new / 'src/tfg_phase0/visual_quality_gate.py'),
                              'quality_gate_sha256': gate}}
    launch = {**launcher, **shared, 'bootstrap': str(new / 'scripts/pgx_mount_worker.py'),
              'bootstrap_sha256': bootstrap}
    photo = dict(partition='development_fixture', runner_uid=994, cli_sha256=CODEX_HASH,
                 cli_version='codex-cli 0.172.0', model='gpt-6.1-terra', timeout_seconds=60,
                 max_calls=3, max_images=1, max_image_bytes=4 * 1024**2)
    return control, launch, photo


def prepare_development(archive, fingerprint):
    import pwd
    new = release_path(fingerprint)
    protected(new.parent, directory=True)
    require(not os.path.lexists(new), 'Ya existe la entrega. Comprobarla antes de continuar.')
    settings, launcher = map(read_root_json, (CONFIG, LAUNCHER_CONFIG))
    receipt = Path(settings['custody_receipt'])
    require(read_root_json(receipt)['status'] == 'EFFECTIVE_CUSTODY_VERIFIED', 'Sin custodia efectiva')
    require(pwd.getpwnam('atlas-observer').pw_uid == 995 and pwd.getpwnam('atlas-runner').pw_uid == 994
            and file_hash(CODEX) == CODEX_HASH, 'Identidad o CLI incompatible')
    group = pwd.getpwnam('atlas-observer').pw_gid
    with TemporaryDirectory(prefix='.development-', dir=new.parent) as temp:
        folder = Path(temp)
        manifest = unpack(archive, fingerprint, folder)
        require(manifest['lease_root'] == settings['lease_root'], 'StageLease divergente')
        src = folder / 'release'
        shutil.copyfile(folder / 'manifest.json', src / 'manifest.json')
        ticket, registry_hash = probe_material(new, src, file_hash(receipt), fingerprint)
        config, launch, photo = development_settings(
            new, settings, launcher, registry_hash, file_hash(src / 'src/tfg_phase0/visual_quality_gate.py'),
            file_hash(src / 'scripts/pgx_mount_worker.py'))
        for path in (src, *src.rglob('*')):
            if not path.is_symlink():
                path.chmod(0o755 if path.is_dir() else 0o644)
        pgx = src / 'pgx'
        pgx.mkdir()
        pgx.chmod(0o755)
        for name, gid in [('grants', group), ('operations', SUPERVISOR)]:
            directory = pgx / name
            directory.mkdir()
            os.chown(directory, 0, gid)
            directory.chmod(0o2750)
        save(pgx / 'supervisor.json', encode(config), 0o640, gid=SUPERVISOR)
        save(pgx / 'launcher.json', encode(launch), 0o600)
        save(pgx / 'photo.json', encode(photo), 0o640, gid=group)
        save(pgx / 'probe.json', encode(ticket), 0o600)
        record = dict(package=fingerprint, files=release_inventory(src),
                      previous={str(p): file_hash(p) for p in (CONFIG, LAUNCHER_CONFIG, UNIT)})
        save(pgx / 'inventory.json', encode(record), 0o600)
        src.rename(new)
    return new


def check_development(new, fingerprint):
    protected(new, directory=True)
    pgx = new / 'pgx'
    record = read_root_json(pgx / 'inventory.json')
    expected = record['files']
    actual = release_inventory(new)
    del actual['pgx/inventory.json']
    actual = {k: v for k, v in actual.items() if not k.startswith(('pgx/grants/', 'pgx/operations/', 'pgx/inputs/')) and k != 'pgx/inputs'}
    require(record['package'] == fingerprint and actual == expected
            and all(file_hash(Path(k)) == h for k, h in record['previous'].items()),
            'Archivos de la entrega o recurso anterior divergentes')
    python = new / 'venv/bin/python'
    for name in ('pgx_supervisor_service', 'pgx_review_producer'):
        reply = isolated('dataai', python, '-IB', new / f'scripts/{name}.py', '--config',
                         pgx / 'supervisor.json', '--check-config')
        require(reply == 'ATLAS_CONTROL_CONFIG_OK' if name == 'pgx_supervisor_service' else
                json.loads(reply) == dict(configuration_valid=True, issued_permissions=0, model_calls=0),
                'El control del supervisor o del productor ha fallado')
    require(command(PYTHON, '-IB', new / 'scripts/pgx_launcher_service.py', '--config',
                    pgx / 'launcher.json', '--check-config') == 'PGX_LAUNCHER_CONFIG_OK',
            'La configuración del lanzador no es válida')
    require('usage:' in isolated('atlas-runner', python, '-IB', new / 'scripts/run_factorial_runtime.py', '--help'),
            'El ejecutor no carga la entrega')
    require('usage:' in command(python, '-IB', new / 'scripts/pgx_publish_reserved_operation.py', '--help'),
            'El publicador no carga la entrega')
    print('Atlas · Supervisor, productor, lanzador, ejecutor y publicador comprobados.', flush=True)


def observer_args(new):
    return [str(PYTHON), '-IB', str(new / 'scripts/run_pgx_session_observer.py'),
            '--codex', str(CODEX), '--archive', str(OBSERVER_HOME / 'development'), '--photo-config',
            str(new / 'pgx/photo.json'), '--grants', str(new / 'pgx/grants'), '--publisher-uid', '0',
            '--probe', str(ATLAS / 'etc/observer-probe.json'), '--socket', str(OBSERVER_IPC)]


def observer_mounts():
    dns = Path('/etc/resolv.conf').resolve(strict=True)
    require(not any(c in str(dns) for c in ' \t\r\n%:'), 'Ruta de DNS no admitida')
    return ['NetworkNamespacePath=/run/atlas-tfg/observer-netns', 'TemporaryFileSystem=/run:ro',
            'InaccessiblePaths=' + DENY,
            f'BindReadOnlyPaths=/run/atlas-tfg/observer-netns /opt/atlas-tfg/etc/observer-resolv.conf:{dns}']


def observer_manifest(new):
    properties = ['PrivateNetwork=yes', 'NoNewPrivileges=yes', 'CapabilityBoundingSet=', 'UMask=0077',
                  'ProtectHome=yes', 'ProtectSystem=strict', 'PrivateTmp=yes', 'PrivateDevices=yes',
                  'RestrictAddressFamilies=AF_UNIX', 'ProtectProc=invisible', *observer_mounts(),
                  'ReadWritePaths=' + str(OBSERVER_HOME / 'development/cache')]
    check = '''import os,sys
sys.path.insert(0,sys.argv[1])
from scripts.pgx_verify_observer_egress import MANAGER_SOCKETS
if not os.path.samefile('/proc/self/ns/net','/run/atlas-tfg/observer-netns'): raise SystemExit(4)
for path in MANAGER_SOCKETS:
    try: path.stat()
    except (PermissionError,FileNotFoundError): continue
    raise SystemExit(5)
os.execv(sys.argv[2],sys.argv[2:])
'''
    answer = command('/usr/bin/systemd-run', '--quiet', '--pipe', '--wait', '--collect', '--uid=atlas-observer',
                     *('--property=' + v for v in properties), PYTHON, '-IB', '-c', check, new,
                     *observer_args(new), '--manifest-only')
    manifest = json.loads(answer)
    require(manifest['observer_uid'] == 995 and manifest['runner_uid'] == 994
            and manifest['documents'] == 1 and manifest['max_calls'] == 3 and not manifest['custody_only']
            and manifest['model'] == 'gpt-6.1-terra' and manifest['model_reasoning_effort'] == 'low'
            and manifest['grant_publisher_uid'] == 0 and manifest['forced_login_method'] == 'chatgpt'
            and manifest['sha256'] == digest({k: v for k, v in manifest.items() if k != 'sha256'}),
            'El perfil del observador difiere del solicitado')
    return manifest


DROP_PRIVILEGES = ('/usr/bin/setpriv', '--ambient-caps=-all', '--inh-caps=-all')


def verify_launcher_identity(new):
    """Comprobar el cambio de identidad en una unidad transitoria sin montar datos ni lanzar modelos."""
    code = '''import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from scripts.pgx_launcher_service import UserManager, check_service_permissions
check_service_permissions(Path('/proc/self/status').read_text())
manager=UserManager(1000,1000)
child=manager.run(('/usr/bin/python3','-IB','-c',sys.argv[2]))
if child.returncode or child.stdout.strip()!='OK': raise SystemExit(2)
probe=manager.run(('/usr/bin/systemctl','--user','show','--property=Version','--value'),manager=True)
if probe.returncode or not probe.stdout.strip(): raise SystemExit(3)
print('OK')
'''
    child = '''import os
from pathlib import Path
fields=dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
if (set(os.getresuid()+os.getresgid())!={1000} or os.getgroups() or fields['NoNewPrivs'].strip()!='1'
    or any(int(fields[k],16) for k in ('CapAmb','CapPrm','CapEff','CapInh'))): raise SystemExit(1)
print('OK')
'''
    properties = ('NoNewPrivileges=yes', 'PrivateNetwork=yes', 'ProtectSystem=strict', 'PrivateTmp=yes',
                  'ProtectHome=read-only', 'ProtectKernelTunables=yes', 'ProtectKernelModules=yes',
                  'ProtectControlGroups=yes', 'RestrictAddressFamilies=AF_UNIX', 'RuntimeMaxSec=25',
                  'CapabilityBoundingSet=CAP_CHOWN CAP_DAC_OVERRIDE CAP_SETGID CAP_SETUID CAP_KILL',
                  'AmbientCapabilities=CAP_SETUID',
                  'InaccessiblePaths=-/run/docker.sock -/run/user/1000/docker.sock -/run/systemd/private -/run/dbus')
    response = command('/usr/bin/systemd-run', '--quiet', '--pipe', '--wait', '--collect',
                       '--uid=root', '--gid=dataai', *('--property=' + v for v in properties),
                       *DROP_PRIVILEGES, PYTHON, '-IB', '-c', code, new, child)
    require(response == 'OK', 'No se confirmó el descenso de UID')
    print('Atlas · Identidad del lanzador y descenso al operador acreditados.', flush=True)


def dropins(new, observer_hash):
    require(HEX.fullmatch(observer_hash), 'Sello del observador ausente')
    python = new / 'venv/bin/python'
    mounts = '\n'.join(observer_mounts())
    return {
        LAUNCHER: f'''[Service]
AmbientCapabilities=CAP_SETUID
ExecStart=
ExecStart={' '.join(DROP_PRIVILEGES)} {PYTHON} -IB {new}/scripts/pgx_launcher_service.py --config {new}/pgx/launcher.json
''',
        UNIT.name: f'''[Service]
WorkingDirectory={new}
ExecStartPre=
ExecStartPre={PYTHON} -IB {new}/scripts/pgx_probe_operational_channels.py --uid 1000
ExecStart=
ExecStart={python} -IB {new}/scripts/pgx_supervisor_service.py --config {new}/pgx/supervisor.json
''',
        OBSERVER: f'''[Service]
WorkingDirectory={new}
ExecStartPre=
ExecStartPre={PYTHON} -IB {new}/scripts/pgx_accept_custody.py observer /opt/atlas-tfg/etc/observer-accept.json
RestrictAddressFamilies=
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
InaccessiblePaths=
{mounts}
ReadWritePaths={OBSERVER_HOME}/.codex
LimitCORE=0
ExecStart=
ExecStart={' '.join(observer_args(new))} --manifest-sha256 {observer_hash}
'''}


def override_path(role):
    require(role in ROLES, 'Unidad ajena al conjunto Atlas')
    return MANAGER / (role + '.d') / 'zz-atlas-desarrollo.conf'


def publish_budget(new, manifest, proof, *, staging=None, deadline=None):
    import pwd
    require(HEX.fullmatch(proof or ''), 'Falta el recibo de la prueba bajo UID 995')
    check = '''import sys
sys.path.insert(0,sys.argv[1])
from pathlib import Path
from src.tfg_phase0.factorial_observer import private_read
base=Path('/var/lib/atlas-tfg-prueba-observador/perfil-visual')
attempt=private_read(base/'intento.json')
result=private_read(base/'resultado.json')
if (attempt['operator_confirmed_no_extra_spend'] is not True or attempt['maximum_calls']!=1
    or attempt['scope']!=result['scope'] or result['expected_answer_and_abstention'] is not True
    or attempt['sha256']!=result['attempt_sha256'] or result['sha256']!=sys.argv[2]):
    raise SystemExit(1)
print('OK')
'''
    require(isolated('atlas-observer', PYTHON, '-IB', '-c', check, new, proof) == 'OK',
            'La recepción técnica de la cuenta no coincide')
    pgx = new / 'pgx'
    if staging is not None:
        # Una nueva intervención explícita prepara dos copias independientes.
        # El instalador ordinario sigue rechazando cualquier permiso vencido.
        protected(staging, directory=True)
        protected(staging / 'grants', directory=True)
        require(deadline is not None and not any((staging / 'grants').iterdir())
                and not os.path.lexists(staging / 'inputs'), 'La ventana ya tiene presupuesto')
        pgx = staging
    else:
        require(deadline is None, 'El plazo requiere una ventana independiente')
    parent = manifest['parent_sha256']
    require(HEX.fullmatch(parent), 'Falta el sello del archivo privado')
    grant = pgx / 'grants' / (parent + '.budget.json')
    if not os.path.lexists(grant):
        now = datetime.now(timezone.utc)
        expires = deadline if deadline is not None else now + timedelta(hours=6)
        require(now < expires <= now + timedelta(hours=6), 'Ventana de cuota fuera de límites')
        record = dict(contract='atlas-observer-included-only/v1', observer_sha256=parent,
                      maximum_calls=3, additional_spend_allowed=False, proof_sha256=proof,
                      confirmed_at=now.isoformat(), expires_at=expires.isoformat())
        payload = json.dumps({**record, 'sha256': digest(record)}, sort_keys=True, separators=(',', ':')) + '\n'
        save(grant, payload.encode(), 0o640, gid=pwd.getpwnam('atlas-observer').pw_gid)
    item = read_root_json(grant)
    require(item['proof_sha256'] == proof and item['observer_sha256'] == parent
            and datetime.now(timezone.utc) < datetime.fromisoformat(item['expires_at'])
            and item['additional_spend_allowed'] is False and item['maximum_calls'] == 3,
            'No sustituir automáticamente un presupuesto divergente o caducado')
    # El publicador leerá estos archivos desde una carpeta exclusiva de custodia.
    inputs = pgx / 'inputs'
    if not inputs.exists():
        inputs.mkdir()
        inputs.chmod(0o2750)
    protected(inputs, directory=True)
    for name, value in (('observer.manifest.json', manifest), ('observer.budget.json', item)):
        path = inputs / name
        if not path.exists():
            save(path, encode(value), 0o600)
        require(read_root_json(path) == value, 'Divergencia en el material de custodia')
    return item


def running(role, path, uid, new=None):
    until = monotonic() + (75 if role == OBSERVER else 18)
    while monotonic() < until:
        pid = int(systemctl('show', role, '-p', 'MainPID', '--value'))
        if pid > 1 and path.is_socket():
            with socket.socket(socket.AF_UNIX) as con:
                con.settimeout(2)
                try:
                    con.connect(str(path))
                except OSError:
                    sleep(0.25)
                    continue
                import struct
                actual, owner, _ = struct.unpack('3i', con.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
                require(pid == actual and owner == uid, 'El socket no pertenece al servicio esperado')
            cmd = Path(f'/proc/{pid}/cmdline').read_bytes().split(b'\0')
            if new is not None:
                require(any(s.startswith(os.fsencode(new) + b'/scripts/') for s in cmd),
                        'La unidad no ejecuta la entrega instalada')
                if role == OBSERVER:
                    require(b'--codex' in cmd and os.path.samefile(f'/proc/{pid}/ns/net', '/run/atlas-tfg/observer-netns'),
                            'Contexto del observador divergente')
            return
        if systemctl('show', role, '-p', 'ActiveState', '--value') in ('failed', 'inactive'):
            break
        sleep(0.25)
    raise ValueError(f'No se acreditó el arranque de {role}')


def restart_roles(new, *, restoring):
    # Detener admisiones antes de cambiar el intermediario. El bloqueo StageLease ya está tomado.
    systemctl('stop', UNIT.name)
    retire_stale_socket(IPC)
    systemctl('restart', LAUNCHER)
    expected = None if restoring else new
    running(LAUNCHER, Path('/run/atlas-tfg-launcher/launch.sock'), 0, expected)
    systemctl('start', UNIT.name)
    running(UNIT.name, IPC, SUPERVISOR, expected)
    if restoring:
        systemctl('stop', OBSERVER)
        # El ExecStartPre histórico crea el testigo con O_EXCL. Preservarlo sin sobrescribir.
        code = ('import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);'
                'from scripts.pgx_accept_custody import preserve_observer_marker;'
                'preserve_observer_marker(Path(sys.argv[2]))')
        isolated('atlas-observer', PYTHON, '-IB', '-c', code, new, OBSERVER_HOME / 'development/cache/custody-probe.txt')
    systemctl('restart', OBSERVER)
    running(OBSERVER, OBSERVER_IPC, 995, expected)
    if restoring:
        require('--custody-only' in systemctl('show', OBSERVER, '-p', 'ExecStart', '--value'),
                'Falta la restauración de la custodia')


def check_endpoints(new, manifest):
    ticket = read_root_json(new / 'pgx/probe.json')
    require(datetime.now(timezone.utc) < datetime.fromisoformat(ticket['expires_at']), 'Sonda caducada')
    settings = read_root_json(new / 'pgx/supervisor.json')
    receipt = isolated('atlas-runner', PYTHON, '-IB', '-c', PROBE, new, IPC,
                       settings['outbox'], ticket['session_id'], ticket['operation_sha256'])
    require(json.loads(receipt)['model_calls'] == 0, 'Resultado de preflight no válido')
    code = '''import sys,socket
sys.path.insert(0,sys.argv[1])
from src.tfg_phase0.factorial_observer import peer_uid, read_frame
with socket.socket(socket.AF_UNIX) as con:
    con.settimeout(50)
    con.connect(sys.argv[2])
    if peer_uid(con)!=995: raise SystemExit(2)
    con.sendall(b'{"action":"preflight"}\\n')
    with con.makefile('rb') as stream: result=read_frame(stream)
    if result!={"status":"ready","observer_sha256":sys.argv[3]}: raise SystemExit(3)
print("OK")
'''
    require(isolated('atlas-runner', PYTHON, '-IB', '-c', code, new, OBSERVER_IPC, manifest['sha256']) == 'OK',
            'El ejecutor no pudo comprobar el observador')


def restore_overrides(new, changes):
    for role, expected in changes.items():
        path = override_path(role)
        if os.path.lexists(path):
            protected(path)
            require(path.read_bytes() == expected.encode(), 'No sustituir una configuración ajena')
            path.unlink()
    systemctl('daemon-reload')
    restart_roles(new, restoring=True)
    print('Atlas · Configuración de partida y custodia restauradas.', flush=True)


def promote_development(args):
    fingerprint = args.sha256
    new = release_path(fingerprint)
    pgx = new / 'pgx'
    recovery = args.action == 'restore-development'
    if not recovery:
        require(args.uso_incluido_verificado and HEX.fullmatch(args.proof or ''), 'Se requiere prueba de uso incluido')
        for role in (*ROLES, INVENTORY, 'atlas-tfg-egreso.service'):
            require(systemctl('is-active', role) == 'active', 'Comprobar el servicio de origen ' + role)
        require(all(not os.path.lexists(override_path(role)) for role in ROLES),
                'Una configuración ya existe. No repetir la promoción')
        require('--custody-only' in systemctl('show', OBSERVER, '-p', 'ExecStart', '--value'),
                'El observador ya no está en la configuración de partida')
        if not os.path.lexists(new):
            prepare_development(args.archive, fingerprint)
        check_development(new, fingerprint)
        verify_launcher_identity(new)
        manifest = observer_manifest(new)
        budget = publish_budget(new, manifest, args.proof)
        print('Atlas · Archivo admitido bajo UID 995. Ninguna pregunta autorizada todavía.', flush=True)
    else:
        protected(new, directory=True)
        record = read_root_json(pgx / 'inventory.json')
        require(record['package'] == fingerprint, 'Versión de retorno divergente')
        for name in ('scripts/pgx_accept_custody.py', 'scripts/audit_pgx_custody_mount.py'):
            require(metadata(new / name) == record['files'][name], 'Comprobador de retorno divergente')
        manifest = read_root_json(pgx / 'inputs/observer.manifest.json')
        require(any(override_path(role).exists() for role in ROLES), 'No hay cambio temporal que retirar')
    changes = dropins(new, manifest['sha256'])
    lease = Path(read_root_json(CONFIG)['lease_root'])
    with idle_lease(lease):
        require(not any((pgx / 'operations').iterdir()) and not any(Path(read_root_json(CONFIG)['outbox']).iterdir())
                and not any(Path('/srv/atlas-tfg/observer-grants').iterdir())
                and all(p.name == manifest['parent_sha256'] + '.budget.json' for p in (pgx / 'grants').iterdir()),
                'Conciliar solicitudes, concesiones y operaciones antes del cambio')
        if recovery:
            restore_overrides(new, changes)
            return
        written = {}
        try:
            for role, content in changes.items():
                target = override_path(role)
                target.parent.mkdir(exist_ok=True, mode=0o755)
                protected(target.parent, directory=True)
                save(target, content.encode())
                written[role] = content
            systemctl('daemon-reload')
            for role in ROLES:
                require(str(override_path(role)) in systemctl('show', role, '-p', 'DropInPaths', '--value'),
                        'Configuración de unidad no cargada')
            restart_roles(new, restoring=False)
            check_endpoints(new, manifest)
            require(systemctl('is-active', INVENTORY) == 'active', 'Inventario no disponible')
        except BaseException:
            if written:
                restore_overrides(new, written)
            raise
    print(json.dumps(dict(profile='gpt-6.1-terra', reasoning='low', observer_uid=995, runner_uid=994,
                          supervisor_uid=1000, launcher_uid=0, preflight=True, budget_expires=budget['expires_at'],
                          issued_operations=0, model_calls=0, release=fingerprint)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'install', 'verify', 'activate', 'probe', 'rollback',
                                          'promote-development', 'restore-development'))
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--sha256')
    parser.add_argument('--proof', help='Huella del resultado de la comprobación bajo UID 995')
    parser.add_argument('--uso-incluido-verificado', action='store_true',
                        help='El titular ha verificado el bloqueo de uso y recarga de pago')
    args = parser.parse_args()
    if args.action in {'check', 'install', 'promote-development'} and (args.archive is None or args.sha256 is None):
        parser.error('La acción requiere --archive y --sha256')
    os.umask(0o077)
    try:
        if args.action == 'check':
            with TemporaryDirectory() as temp:
                staging = Path(temp)
                manifest = unpack(args.archive, args.sha256, staging)
                imports = command(staging / 'release/venv/bin/python', '-IB', '-c', IMPORTS, staging / 'release')
                require(imports == 'ATLAS_CONTROL_IMPORTS_OK', 'Clausura de importación divergente')
                print(json.dumps({'status': 'ATLAS_SUPERVISOR_PACKAGE_VERIFIED', 'assets': len(manifest['files'])}))
            return
        require(os.getuid() == os.geteuid() == 0, 'Ejecutar mediante sudo autenticado')
        if args.action in {'promote-development', 'restore-development'}:
            promote_development(args)
            return
        if args.action == 'install':
            install(args.archive, args.sha256)
        else:
            action = {'verify': verify_install, 'activate': activate, 'probe': probe, 'rollback': rollback}
            action[args.action](installed_document())
    except subprocess.CalledProcessError as error:
        if args.action in {'promote-development', 'restore-development'}:
            stack = error.__traceback__
            trace = []
            while stack:
                if stack.tb_frame.f_code.co_filename == __file__:
                    trace.append(str(stack.tb_lineno))
                stack = stack.tb_next
            reason = re.findall(r'\bPGX_[A-Z_]{3,64}\b', error.stderr or '')
            raise SystemExit(f'Comprobación de sistema fallida en {"/".join(trace)}. '
                             f'Estado {error.returncode}. {reason[-1:] or ""}') from None
        raise SystemExit(error.stderr.strip() or error.stdout.strip() or str(error)) from error


if __name__ == '__main__':
    main()
