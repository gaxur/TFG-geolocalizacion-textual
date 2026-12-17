"""Compone el código de diálogo v11 para la entrega de desarrollo vigente, sin acceso a las sesiones."""
import argparse
from hashlib import sha256
from inspect import getsource
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import gzip

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]
from scripts.prepare_factorial_development_candidate import personal_sources
from scripts import personal_8080_case as pc
from scripts.development_target_profile import controller_source, cumulative_rejections
from src.tfg_phase0.development_dialogue_profile import ENVIRONMENT, file_sha, read_profile

PARENT = "50c8464f400ba88d8afbc1a7b97acf5570e733191339783bef8dc8c0074d02e5"
BASE = "8e9d010eca8beed972d9c13cf13ae103de944d8da64019eca5fc6d7be983956b"
REFERENCE = "8aa4676abcb20537ac60986faa48787e1e437f29b08d1e113938fc4c45d0b2e6"
APP = "521b2b1337e6c43b58d27676973825eac87b6551d878ad702633d4a77e1c59eb"
PROFILE = "config/dialogue-exterior-development.json"
DQ_WORKER = "scripts/run_dq_pilot17_generic_worker.py"
DQ_SEQUENTIAL = "c7a3f548eeda3a23499396229a4e3c4d1b439d64fa0e1e578112338a56f15aa5"
CURRENT = (
    "backend/atlas_api/dialogue_refinement_native.py", "backend/atlas_api/dialogue_literal_refinement.py",
    "backend/atlas_api/factorial_adapter.py", "scripts/pgx_publish_question_review.py",
    "scripts/pgx_publish_reserved_operation.py", "scripts/run_factorial_runtime.py",
    "scripts/run_pgx_session_observer.py", "src/tfg_phase0/factorial_execution.py",
    "src/tfg_phase0/pgx_observer_dispatch.py", "src/tfg_phase0/pgx_reviewed_trajectory.py",
    "src/tfg_phase0/refinement_pipeline.py",
    "src/tfg_phase0/question_policy.py", "src/tfg_phase0/question_policy_outcome_v2.py",
)
SESSION = ("scripts/pgx_development_session.py", "scripts/pgx_materialize_operation_mount.py", "scripts/pgx_review_producer.py", "scripts/pgx_session_supply.py",
           "scripts/pgx_native_qwen.py", "scripts/pgx_native_ct2l.py", "scripts/qwen_vl_gb10_ats_gate.py",
           "scripts/qwen_vl_gb10_supervised.py",
           "scripts/pgx_native_dq_worker.py", "scripts/pgx_cuda_context_close.py",
           "src/tfg_phase0/observer_custody_review.py",
           "scripts/prepare_pgx_text_scope.py", "backend/atlas_api/dialogue_pgx.py",
           "src/tfg_phase0/pgx_trajectory_scope.py", "src/tfg_phase0/pgx_operational_registry.py",
           "src/tfg_phase0/pgx_derived_ledger.py")
OSM_FILES = {
    "schemas/f5_geographic_extraction_set.schema.json": "b08a129c845a602ca139e09adabbcefab108f23e92db1ba03ca28d8cbd6c66f5",
}
DQ_FILES = {
    "schemas/dq_pilot_runtime_manifest_v2.schema.json": "a3434d2d313a4d79897ae6ba08aaf233f3a3aa7fbb9ba07512c965f20bf48c9a",
    "config/dq_pilot14_gb10_runtime.json": "bffe0d9b7d5b54db56e45a24feacc3138308346004223affc10242a135eb37c0",
    "schemas/dq_pilot_host_outcome_v1.schema.json": "7dc13469ab297a4a11a873a9168a2c854574983fdf84269c0c02d0ba42abecbc",
}
# Usar los consumidores del perfil anterior únicamente en el proceso de desarrollo protegido.
EXTERIOR = (
    "backend/atlas_api/dialogue_catalogs.py", "backend/atlas_api/dialogue_expansion_native.py",
    "backend/atlas_api/dialogue_native.py", "backend/atlas_api/dialogue_panel.py",
    "backend/atlas_api/dialogue_sessions.py", "backend/atlas_api/routes/dialogue.py",
    "research/dq_pilot_gb10_runtime_v1.py", "scripts/check_dq_pilot53_processor.py",
    "scripts/dq_exact_question_repetition.py", "src/tfg_phase0/dq_recovery_policy.py",
    "src/tfg_phase0/interactive_mapillary.py",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sequential_worker(base):
    """Reconstruir solo DQ17. El resto de los cambios secuenciales ya está en el perfil."""
    from scripts.pgx_native_dq_worker import projected_source

    raw = (ROOT / "scripts/dialogue_dq_sequential_runtime.patch").read_bytes()
    header = f"--- a/{DQ_WORKER}\n+++ b/{DQ_WORKER}\n".encode()
    require(raw.count(header) == 1, "Falta el parche único del ejecutor DQ17")
    change = header + raw.split(header)[1].split(b"\n--- a/", 1)[0].rstrip(b"\n") + b"\n"
    with TemporaryDirectory() as work:
        candidate = Path(work) / Path(DQ_WORKER).name
        candidate.write_bytes((base / DQ_WORKER).read_bytes())
        subprocess.run(["patch", "--batch", "--silent", "--forward", "--fuzz=0", candidate.name],
                       input=change, cwd=work, check=True)
        require(file_sha(candidate) == DQ_SEQUENTIAL, "La versión secuencial de DQ17 ha cambiado")
        compile(projected_source(candidate, DQ_SEQUENTIAL), DQ_WORKER, "exec")
        return candidate.read_bytes()


def bind_protected_panel(sources):
    """Reutiliza solo la validación del índice. Las actas originales viajan en la vista cerrada."""
    helper = Path(__file__).with_name("suministro_exterior_pgx.py").read_text()
    helper = pc.substitute_once(helper, "    from scripts.personal_8080_case import EXTERIOR_SHA256, verified_exteriors",
                                "    # Índice fijado durante la composición.")
    sources["scripts/pgx_exterior.py"] = (
        helper + "\n\nimport json\nEXTERIOR_SHA256 = " + repr(pc.EXTERIOR_SHA256) + "\n\n" +
        getsource(pc.verified_exteriors)).encode()
    name = "backend/atlas_api/dialogue_expansion_native.py"
    code = sources[name].decode()
    marker = '                    return review_outdoor_panel(panel, directory / "exterior" / f"E{payload[\'round\']}", cancelled, atomic)'
    code = pc.substitute_once(code, marker, '''                    publish = atomic
                    if pgx_worker is not None:
                        from scripts.pgx_exterior import decide_panel

                        def publish(path, request):
                            atomic(path, request)
                            decide_panel(path, media=self.root / "panels", ranking_sha256=payload["ranking_sha256"],
                                         catalogue=(photo_root / "actas-exterior-1412.json").read_bytes(),
                                         runner_uid=os.geteuid())
                    return review_outdoor_panel(panel, directory / "exterior" / f"E{payload['round']}", cancelled, publish)''')
    sources[name] = code.encode()


def build(base, parent, reference):
    require(file_sha(base / "manifest.json") == BASE and file_sha(reference) == REFERENCE,
            "Entrega o referencia diferente")
    profile = read_profile(parent, expected=PARENT, environment=ENVIRONMENT)
    ref = json.loads(reference.read_bytes())
    original = {k.removeprefix("release/"): v for k,v in json.loads((base/"manifest.json").read_bytes())["files"].items()
                if k.startswith("release/") and k.endswith(".py") and not k.startswith("release/venv/")}
    require(all(file_sha(base/k) == v for k,v in original.items()), "El código instalado ha cambiado")
    with TemporaryDirectory() as work:
        sources, projection = personal_sources(Path(work) / pc.CONTROLLERS[0], pc.CONTROLLERS[0])
        require(sources.keys() == ref["shared"].keys() and all(sha256(v).hexdigest() == ref["shared"][k] for k,v in sources.items() if k != "scripts/personal_review_runtime.py")
                and projection == ref["ordinary_ct2l_projection_sha256"], "Las fuentes de v14 no coinciden")
    # El productor de Atlas conserva el consumo de reservas de operador, la revisión
    # comprobada al instalar y el reloj de recuperación, también en esta entrega.
    for name in ("scripts/personal_review_worker.py", "scripts/personal_review_runtime.py",
                 "scripts/f53_independent_runtime.py"):
        del sources[name]
    for name in EXTERIOR:
        require(file_sha(parent/name) == profile["files"][name], name)
        sources[name] = (parent/name).read_bytes()
    for name in ref["files"].keys() - original.keys() - sources.keys():
        source = ROOT/name if (ROOT/name).is_file() and file_sha(ROOT/name) == ref["files"][name] else parent/name
        require(file_sha(source) == ref["files"][name], name)
        sources[name] = source.read_bytes()
    for name in (*CURRENT, *SESSION):
        sources[name] = (ROOT/name).read_bytes()
    sources[DQ_WORKER] = sequential_worker(base)
    bind_protected_panel(sources)
    name = "backend/atlas_api/dialogue_native.py"
    sources[name] = pc.substitute_once(sources[name].decode(),
        '                assets = SequentialVisualPort.extra_assets()',
        '''                assets = SequentialVisualPort.extra_assets()
                if mounted_packets is not None:
                    assets.update(dq_supervised_close=ROOT / "scripts/pgx_native_dq_worker.py",
                                  cuda_context_close=ROOT / "scripts/pgx_cuda_context_close.py")''').encode()
    name = "backend/atlas_api/dialogue_sessions.py"
    source = cumulative_rejections(sources[name].decode(), pc.substitute_once)
    sources[name] = controller_source(source, pc.substitute_once).encode()
    require(sha256(sources[name]).hexdigest() == ref["files"][name], "El controlador diverge del contraste")
    name = "backend/atlas_api/main.py"
    require(file_sha(parent/name) == APP, "Aplicación de desarrollo divergente")
    # El arranque del servidor y el de la campaña usan la misma fábrica.
    sources[name] = (ROOT/name).read_bytes()
    edits = {}
    for name, raw in sorted(sources.items()):
        compile(raw, name, "exec")
        if sha256(raw).hexdigest() != original.get(name):
            edits[name] = raw.decode()
    require(set(CURRENT) <= edits.keys(), "Actualización de las fuentes del perfil incompleta")
    files = {**original, **{name:sha256(text.encode()).hexdigest() for name,text in edits.items()}}
    require(set(ref["files"]) <= files.keys(), "Faltan dependencias")
    for path, seal in {**DQ_FILES, **OSM_FILES}.items():
        require(file_sha(ROOT / path) == seal, "Documento DQ u OSM divergente")
        edits[path] = (ROOT / path).read_text()
    profile.update(files=files, pgx_dq_files=DQ_FILES, pgx_osm_files=OSM_FILES, pgx_base_sha256=BASE, pgx_source_sha256=PARENT,
                   pgx_reference_sha256=REFERENCE, pgx_scope="development_only")
    edits[PROFILE] = json.dumps(profile, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    return dict(base=BASE, files=edits)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("base", "parent", "reference", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    data = build(args.base, args.parent, args.reference)
    blob = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    with args.output.open("xb") as stream:
        stream.write(gzip.compress(blob, mtime=0))
    print(json.dumps(dict(files=len(data["files"]), delta=file_sha(args.output),
                          profile=sha256(data["files"][PROFILE].encode()).hexdigest())))


if __name__ == "__main__":
    main()
