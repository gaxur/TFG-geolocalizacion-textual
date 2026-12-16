#!/usr/bin/env python3
"""Prepara una entrega Atlas a partir de las fuentes y dependencias ya cotejadas."""

import argparse
from base64 import urlsafe_b64encode
import ast
from gzip import GzipFile
from hashlib import file_digest, sha256
from importlib.metadata import distributions
from importlib.util import resolve_name
import io
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[3]
UNIT = Path(__file__).with_name('atlas-tfg-supervisor-operational.service')
SEEDS = '''scripts.pgx_supervisor_service scripts.pgx_probe_operational_channels
scripts.pgx_native_ct2l scripts.pgx_native_dq scripts.pgx_native_qwen scripts.pgx_native_f53
scripts.pgx_native_vlm scripts.pgx_publish_reserved_operation scripts.pgx_materialize_operation_mount
scripts.pgx_verify_observer_egress scripts.inspect_codex_observer_quota
scripts.ct2l_independent_cpu_worker scripts.pgx_cuda_context_close scripts.qwen_gb10_ats_text
scripts.qwen_vl_gb10_ats_joint backend.atlas_api.dialogue_passive_window
backend.atlas_api.dialogue_refinement_native src.tfg_phase0.pgx_supervisor_client
src.tfg_phase0.pgx_compute_occupancy src.tfg_phase0.pgx_supervisor_broker
src.tfg_phase0.visual_quality_gate'''.split()
# Versionar juntos los puntos de entrada. La selección de archivos montados
# y los permisos de ejecución siguen siendo propios de cada identidad.
DEVELOPMENT = '''scripts.pgx_launcher_service scripts.pgx_container_inventory_service
scripts.pgx_accept_custody scripts.run_pgx_session_observer scripts.run_factorial_observer scripts.run_factorial_runtime
scripts.pgx_publish_question_review scripts.personal_review_runtime scripts.pgx_review_producer
src.tfg_phase0.observer_custody_review backend.atlas_api.dialogue_checkpoint
scripts.run_osm_extraction_supervised src.tfg_phase0.qwen_visual_feature_cache
scripts.qualify_ordinary_ct2l_cpu'''.split()
PROJECT_PACKAGES = {'scripts', 'research', 'src', 'backend'}
GATE = 'src/tfg_phase0/visual_quality_gate.py'
V14_GATE_SHA256 = 'f2ad559da777698f89787fe927e362423ff191c2f8872726c774696ea63c663d'


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


REVIEWER = 'scripts/personal_review_worker.py'
V14_REVIEWER_SHA256 = '265fee17f2a7eb67e8da9f1a957e71a20aa9dc954ee3d716a8b4c2135adf3a3b'
CT2L = 'scripts/ct2l_independent_worker.py'
V14_CT2L_SHA256 = 'f7a6d4041c736d57a72ffbbf75de6a90d378d6e495e7be6b1db6ab0e8b8a6476'
REVIEW_RUNTIME = 'scripts/personal_review_runtime.py'
REVIEW_RUNTIME_SHA256 = '39c65598d7f0c47f17a29b722cfa9a86ef446abded2f4cfb143b7cab1bb536f5'


def provision_review_runtime(source, lease_root):
    """La entrega sin Git usa la misma raíz que la unidad y el manifiesto."""
    data = source.read_bytes()
    if (sha256(data).hexdigest() != REVIEW_RUNTIME_SHA256 or data.count(b'StageLease.for_host()') != 3
            or not lease_root.is_absolute() or lease_root.resolve() != lease_root):
        raise ValueError('Adaptador de revisión o raíz de StageLease divergente')
    lookup = f'StageLease.for_provisioned_host(Path({str(lease_root)!r}))'.encode()
    result = data.replace(b'StageLease.for_host()', lookup)
    compile(result, REVIEW_RUNTIME, 'exec')
    return result


def v14_components(gate, reviewer):
    """Recupera los dos trabajadores CPU y el validador de vistas ya cotejados."""
    generated = {}
    for name, path, seal in ((GATE, gate, V14_GATE_SHA256), (REVIEWER, reviewer, V14_REVIEWER_SHA256),
                             (CT2L, reviewer.with_name(Path(CT2L).name), V14_CT2L_SHA256)):
        if path.resolve(strict=True) != path.absolute() or not path.is_file():
            raise ValueError(f'Ruta indirecta del componente v14 {name}')
        data = path.read_bytes()
        if sha256(data).hexdigest() != seal:
            raise ValueError(f'Componente de otro perfil {name}')
        generated[f'release/{name}'] = data
    return generated


def closure(*, development=False):
    pending, visited, files = set(SEEDS), set(), set()
    if development:
        pending.update(DEVELOPMENT)
    while pending:
        name = pending.pop()
        if name in visited or name.split('.')[0] not in PROJECT_PACKAGES:
            continue
        visited.add(name)
        path = ROOT.joinpath(*name.split('.'))
        module = path.with_suffix('.py')
        initializer = path / '__init__.py'
        if module.is_file():
            package = name.rpartition('.')[0]
        elif initializer.is_file():
            module, package = initializer, name
        else:
            continue
        files.add(module)
        if '.' in name:
            pending.add(name.rpartition('.')[0])
        for statement in ast.walk(ast.parse(module.read_bytes(), filename=str(module))):
            if isinstance(statement, ast.Import):
                pending.update(alias.name for alias in statement.names)
            elif isinstance(statement, ast.ImportFrom):
                base = statement.module or ''
                if statement.level:
                    base = resolve_name('.' * statement.level + base, package)
                pending.add(base)
                pending.update(f'{base}.{alias.name}' for alias in statement.names if alias.name != '*')
    return sorted(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dependencies', type=Path, help='directorio con manifest.json y site-packages auditados')
    parser.add_argument('output', type=Path)
    parser.add_argument('--packaging-site', type=Path, required=True)
    parser.add_argument('--perfil-v14', nargs=2, type=Path, metavar=('VALIDADOR', 'REVISOR'),
                        help='validador visual y revisor v14 con su trabajador CT2L en la misma carpeta')
    args = parser.parse_args()
    packages = json.loads((args.dependencies / 'manifest.json').read_bytes())
    project_files = closure(development=args.perfil_v14 is not None)
    sources = {f'release/{path.relative_to(ROOT)}': path for path in project_files}
    if args.perfil_v14 is not None:
        for module in DEVELOPMENT:
            if ROOT.joinpath(*module.split('.')).with_suffix('.py') not in project_files:
                raise ValueError(f'Punto de entrada ausente: {module}')
        sources['release/config/visual_quality_gate_v1.json'] = ROOT / 'config/visual_quality_gate_v1.json'
        madrid = Path('fases/03_catalogo/perfil-madrid-20261014.json')
        profile = (ROOT / madrid).read_bytes()
        if sha256(profile).hexdigest() != 'e8a4f2cf4cb879883755910bc884b3c4eeadff874921494ea341723aa13602ab':
            raise ValueError('Perfil de Madrid divergente')
        sources[f'release/{madrid}'] = ROOT / madrid
    for name in ('scripts/pgx_supervisor_service.py', 'scripts/pgx_mount_worker.py',
                 'research/dq_pilot56_isolation.py', GATE, REVIEWER):
        if f'release/{name}' not in sources:
            raise ValueError(f'Falta una dependencia operativa: {name}')
    for name, fingerprint in packages['archivos'].items():
        relative = Path(name)
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError(f'Ruta de dependencia inválida: {name}')
        path = args.dependencies / 'site-packages' / relative
        if path.is_symlink() or digest(path) != fingerprint:
            raise ValueError(f'Dependencia divergente: {name}')
        sources[f'release/venv/lib/python3.12/site-packages/{name}'] = path
    packaging, = [dist for dist in distributions(path=[str(args.packaging_site)])
                  if dist.metadata['Name'] == 'packaging']
    packages['distribuciones']['packaging'] = packaging.version
    for entry in packaging.files:
        name = str(entry)
        path = Path(packaging.locate_file(entry))
        if '__pycache__' in entry.parts:
            continue
        if path.is_symlink() or entry.is_absolute() or '..' in entry.parts or not path.is_file():
            raise ValueError(f'Ruta de Packaging inválida: {name}')
        if entry.hash is not None:
            value = urlsafe_b64encode(bytes.fromhex(digest(path))).decode().rstrip('=')
            if entry.hash.mode != 'sha256' or entry.hash.value != value:
                raise ValueError(f'Packaging divergente: {name}')
        sources[f'release/venv/lib/python3.12/site-packages/{name}'] = path
    unit = UNIT.read_text().replace('@STAGELEASE@', str(ROOT / '.runtime/stagelease'))
    interpreter = Path('/usr/bin/python3.12')
    generated = {'atlas-tfg-supervisor.service': unit.encode(), 'release/venv/pyvenv.cfg': (
        'home = /usr/bin\ninclude-system-site-packages = false\nversion = ' + packages['python'] + '\n').encode()}
    if args.perfil_v14 is not None:
        for name, data in v14_components(*args.perfil_v14).items():
            generated[name] = data
            del sources[name]
        generated[f'release/{REVIEW_RUNTIME}'] = provision_review_runtime(
            sources.pop(f'release/{REVIEW_RUNTIME}'), ROOT / '.runtime/stagelease')
    inventory = {name: digest(path) for name, path in sources.items()}
    inventory.update({name: sha256(value).hexdigest() for name, value in generated.items()})
    manifest = {'contract': 'atlas-supervisor-operational-release/v1', 'interpreter_sha256': digest(interpreter),
                'dependencies': packages['distribuciones'], 'python': packages['python'],
                'platform': packages['platform'], 'lease_root': str(ROOT / '.runtime/stagelease'),
                'base_git': '76a29c0f44285443eac47ca37a58c8c9b7d54c79', 'files': inventory}
    manifest_bytes = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    generated['manifest.json'] = manifest_bytes
    # La hora y el nombre del archivo local no forman parte del artefacto.
    with (args.output.open('xb') as raw, GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as compressed,
          tarfile.open(fileobj=compressed, mode='w') as archive):
        for name in sorted(inventory.keys() | {'manifest.json'}):
            data = generated[name] if name in generated else sources[name].read_bytes()
            if name in inventory and sha256(data).hexdigest() != inventory[name]:
                raise ValueError(f'La fuente cambió al empaquetar: {name}')
            info = tarfile.TarInfo(name)
            info.mode, info.size = 0o644, len(data)
            archive.addfile(info, io.BytesIO(data))
    args.output.with_name(args.output.name + '.manifest.json').write_bytes(manifest_bytes)
    print(json.dumps({'archive_sha256': digest(args.output), 'manifest_sha256': sha256(manifest_bytes).hexdigest(),
                      'assets': len(inventory), 'project_sources': len(project_files)}))


if __name__ == '__main__':
    main()
