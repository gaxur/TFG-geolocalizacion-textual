"""Compila una copia factorial de simulación desde la receta del frontend.

No materializa permisos ni operaciones. No instala nada en el release de Atlas.
El directorio padre es la copia de desarrollo v11 anterior a los objetivos.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from scripts import personal_8080_case as pc
from scripts.development_target_profile import controller_source, cumulative_rejections
from scripts.personal_ct2l_exact_rounds import render
from scripts.personal_dialogue_functional_fixes import bind_sources
from src.tfg_phase0.development_dialogue_profile import (
    development_selection, ENVIRONMENT, file_sha, read_profile, SELECTED, SIMULATION_SETTINGS, QWEN_SUPPORT, SHARED_FILES,
)

MIRROR = "config/dialogue-exterior-development.json"
SHARED = ("src.tfg_phase0.dq_iterative_context", "scripts.personal_review_worker",
          "scripts.personal_review_runtime", "src.tfg_phase0.witness_spatial",
          "src.tfg_phase0.dq_observation_ledger", "scripts.dq_gb10_sequential_backend")
SUPPORT = ("scripts/run_pgx_session_observer.py", "scripts/run_development_scene_observer.py",
           "scripts/inspect_codex_observer_quota.py", "scripts/pgx_verify_observer_egress.py",
           "scripts/personal_dq_fallback.py", "src/tfg_phase0/development_review_authority.py",
           "src/tfg_phase0/development_trajectory_receipts.py", "src/tfg_phase0/factorial_observer_receipts.py",
           "src/tfg_phase0/development_dialogue_profile.py", "src/tfg_phase0/factorial_observer.py",
           "src/tfg_phase0/factorial_execution.py", "src/tfg_phase0/refinement_pipeline.py",
           "src/tfg_phase0/pgx_observer_session.py", "src/tfg_phase0/pgx_purpose.py",
           "src/tfg_phase0/observer_custody_review.py", "src/tfg_phase0/development_continuity.py")


def _require(condition, label):
    if not condition:
        raise ValueError(f"Perfil de simulación incompatible en {label}")


def personal_sources(workdir, name):
    """Genera solo código de la plantilla conservada, sin expediente ni cliente."""
    template=pc.DIALOGUE_OUTDOOR_RETAINED/name
    subprocess.run(["sha256sum","--quiet","--strict","-c","SHA256SUMS"],cwd=template,check=True)
    scope=pc.read(template/"scope.json")
    decoder=pc.read(template/"decoder-scope.json")

    def write(filename,value):
        target=workdir/filename
        _require(target.resolve().is_relative_to(workdir) and not target.exists(), filename)
        if target.suffix==".py":
            compile(value,filename,"exec")
        target.parent.mkdir(parents=True,exist_ok=True)
        return pc.seal(target,value)

    bind_sources(scope,decoder,write,parallel_verification=True,semantic_targets=True)
    pc.bind_question_reviewer(scope,write)
    _require(scope["development_semantic_targets"]==SELECTED and decoder["maximum_attempts_per_round"]==3,
             "estrategia o número de intentos")
    keys=tuple(pc.read(workdir/"qwen-functional-sources.json"))+SHARED
    modules={}
    for key in keys:
        binding=(scope["dq_thp_candidate"]["candidate"] if key == "scripts.dq_gb10_sequential_backend"
                 else scope["historical_sources"][key])
        path=Path(binding["path"])
        _require(pc.binding(path)==binding and path.is_relative_to(workdir),key)
        modules[key.replace(".","/")+".py"]=path.read_bytes()
    for filename in QWEN_SUPPORT:
        path = workdir / "qwen-functional" / filename
        _require(path.resolve(strict=True) == path and path.is_file(), filename)
        modules[filename] = path.read_bytes()
    _require(set(modules) == SHARED_FILES, "inventario de auxiliares Qwen")
    projection=scope["ct2l_exact_projection"]
    source=Path(projection["path"])
    _require(pc.binding(source)==projection, "proyección de desarrollo")
    generated=render(source.read_text(),pc.substitute_once)
    compile(generated,source.name,"exec")
    # Esta extensión es solo para el consumidor ordinario. La operación
    # protegida sigue requiriendo el terminal de su propia ronda.
    return modules,sha256(generated.encode()).hexdigest()


def build(parent, expected, target):
    parent=Path(parent).resolve(strict=True)
    target=Path(target).absolute()
    _require(target.parent.resolve(strict=True)==target.parent and not target.exists()
             and not target.is_symlink() and not target.is_relative_to(parent),"destino nuevo")
    profile=read_profile(parent,expected=expected,environment=ENVIRONMENT)
    _require(profile["name"]=="punto4-exterior-conservado" and (parent/".copia-desarrollo").is_file(),
             "copia base")
    with TemporaryDirectory(dir=target.parent) as temp:
        staging=Path(temp)/"software"
        staging.mkdir(mode=0o700)
        for directory in ("src","backend","research","scripts","tests"):
            for path in sorted((parent/directory).rglob("*.py")):
                _require(path.resolve(strict=True)==path and path.is_file(),path.name)
                relative = path.relative_to(parent)
                # El espejo de simulación no incluye los datos ni los módulos de estas evaluaciones.
                if relative.as_posix() in {
                    "scripts/evaluate_three_variants_geographic_sidecar_successor.py",
                    "tests/test_topn_reserve.py", "tests/test_three_variants_geographic_evaluation.py",
                    "tests/test_calibrate_osm_archive.py", "tests/test_three_variants_sidecar_evaluator.py",
                }:
                    continue
                if relative == Path("scripts/run_factorial_fixture.py"):
                    # La copia base aún usa la ruta de diciembre. Las pruebas nuevas importan la fase 5.
                    relative = Path("fases/05_experimentos/Evaluacion_factorial/run_factorial_fixture.py")
                    _require(file_sha(path) == file_sha(ROOT / relative), "ejemplo factorial divergente")
                current = staging / relative
                current.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(path,current)
        for path in sorted((parent/"config").glob("*")):
            if path.relative_to(parent).as_posix() in SIMULATION_SETTINGS:
                _require(path.resolve(strict=True)==path,path.name)
                (staging/"config").mkdir(exist_ok=True)
                shutil.copyfile(path,staging/"config"/path.name)
        for name,seal in profile["files"].items():
            _require(file_sha(staging/name)==seal,name)
        software, projection_sha=personal_sources(Path(temp)/pc.CONTROLLERS[0],pc.CONTROLLERS[0])
        alternate, other=personal_sources(Path(temp)/pc.CONTROLLERS[1],pc.CONTROLLERS[1])
        _require(software==alternate and projection_sha==other,"ramas del frontend")
        for path,data in software.items():
            _require(path in profile["files"] or path in QWEN_SUPPORT, path)
            (staging/path).write_bytes(data)
        for path in SUPPORT:
            shutil.copyfile(ROOT/path,staging/path)
        controller=staging/"backend/atlas_api/dialogue_sessions.py"
        code=cumulative_rejections(controller.read_text(),pc.substitute_once)
        controller.write_text(controller_source(code,pc.substitute_once))
        # La CLI de la copia no puede consumir un permiso, ni siquiera si se
        # transmite por error una configuración de otro entorno.
        runner=staging/"scripts/run_factorial_runtime.py"
        code = pc.substitute_once((ROOT / "scripts/run_factorial_runtime.py").read_text(),
            "    args = parser.parse_args()",
            '    args = parser.parse_args()\n    if args.action != "prepare" or not args.development_block:\n'
            '        parser.error("Esta copia admite solo la planificación de desarrollo en simulación")\n'
            '    if args.pgx_runtime_config is not None:\n'
            '        parser.error("La simulación no admite credenciales ni configuración PGX")')
        code = pc.substitute_once(code,
            'SOURCE = ROOT.with_name(f"{ROOT.name}-maplibre-pgx")\nif not SOURCE.is_dir():\n    SOURCE = ROOT',
            'SOURCE = ROOT')
        # El inventario puede inspeccionar dos fuentes distintas sin cargarlas.
        # Solo el plan de esta copia debe quedar ligado al árbol local.
        code = pc.substitute_once(code,
            '    environment = native_environment(config, args.directory, profile)',
            '    environment = native_environment(config, args.directory, profile)\n'
            '    if Path(environment["ATLAS_INTERACTIVE_REFINEMENT_SOURCE"]) != ROOT:\n'
            '        raise ValueError("El perfil de simulación exige sus fuentes propias")')
        writer = ('        with checkpoint_writer_lock(args.directory / "campaign"):\n'
                  '            finalize_json_atomic(output_path=args.directory / "manifest.json", document=manifest)')
        code = pc.substitute_once(code, writer, '        write_development_manifest(args.directory, manifest)')
        runner.write_text(pc.substitute_once(code, 'def main():', """def write_development_manifest(directory, manifest):
    import json
    from stat import S_ISREG

    if directory.is_symlink() or directory.absolute() != directory.resolve():
        raise ValueError("El directorio de resultados no puede ser indirecto")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.stat().st_uid != os.geteuid() or directory.stat().st_mode & 0o077:
        raise ValueError("Se requiere un directorio privado del escritor")
    target = directory / "manifest.json"
    lock = directory / "campaign.lock"
    for entry in (target, lock):
        if entry.is_symlink():
            raise ValueError("Referencia indirecta en el directorio de resultados")
        if entry.exists():
            st = entry.stat()
            if st.st_uid != os.geteuid() or st.st_nlink != 1 or not S_ISREG(st.st_mode):
                raise ValueError("Archivo ajeno al escritor")
    with checkpoint_writer_lock(directory / "campaign"):
        if target.exists():
            if json.loads(target.read_bytes()) != manifest:
                raise ValueError("El directorio pertenece a otro plan")
            return
        if any(child != lock for child in directory.iterdir()):
            raise ValueError("El directorio de resultados no está libre")
        finalize_json_atomic(output_path=target, document=manifest)


def main():"""))
        publisher = staging / "scripts/pgx_publish_question_review.py"
        code = pc.substitute_once(publisher.read_text(), '    seal = session["dialogue_profile_sha256"]', """
    from src.tfg_phase0.development_dialogue_profile import VERSION, read_profile, verify_session
    seal = session.get("dialogue_profile_sha256")
    if (session["question_policy"] != VERSION or not seal
            or seal != os.environ.get("ATLAS_DEVELOPMENT_DIALOGUE_SHA256")):
        raise ValueError("La revisión exige una sesión vinculada al perfil exterior v11")
    read_profile(Path(__file__).resolve().parents[1], expected=seal, environment=os.environ)
    verify_session(session, seal=seal)""")
        publisher.write_text(code)
        # La matriz histórica conserva sus pruebas originales. Solo la copia
        # nueva exige el contrato completo del revisor y el escritor acotado.
        # Mantener la distribución histórica dentro de la copia de desarrollo.
        # El origen en este repositorio se organiza por componente.
        simulation_tests = ROOT / "fases/05_experimentos/Evaluacion_factorial/tests"
        observer_tests = ROOT / "fases/04_integracion_ia/Observador/tests"
        sources = {
            "test_factorial_evaluation_custody.py": simulation_tests,
            "test_factorial_execution.py": simulation_tests,
            "test_observer_transport_privacy.py": observer_tests,
            "test_pgx_observer_session.py": observer_tests,
            "test_review_dimensions.py": observer_tests,
        }
        for test in ("test_factorial_runtime_adapter.py", "test_personal_question_review.py", "test_review_dimensions.py",
                     "test_observer_private_recovery.py", "test_observer_transport_privacy.py",
                     "test_factorial_observer_receipts.py",
                     "test_factorial_evaluation_custody.py", "test_factorial_execution.py",
                     "test_pgx_observer_session.py", "fixtures/factorial_c3_development.json"):
            destination = staging / "tests" / test
            destination.parent.mkdir(exist_ok=True)
            shutil.copyfile(sources.get(test, ROOT / "tests") / test, destination)
        # El test de la copia padre dependía de un directorio de sesión
        # externo. Mismo recorrido largo, autocontenido en la copia nueva.
        for name in ("factorial_custody_integration.py", "factorial_exterior_simulation.py"):
            shutil.copyfile(simulation_tests/name, staging/"tests"/name)
        shutil.copyfile(simulation_tests/"factorial_long_recovery.py", staging/"tests/test_perfil_integrado.py")
        # Análisis local de los dos recorridos. No se monta en los trabajadores.
        analysis = Path("fases/06_analisis_documentacion/latencia_factorial.py")
        (staging/analysis).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/analysis, staging/analysis)
        names = set(profile["files"]) | set(SUPPORT) | set(software) | {
            "backend/atlas_api/dialogue_handoff.py", "backend/atlas_api/dialogue_workers.py",
            "backend/atlas_api/dialogue_pgx.py",
            "src/tfg_phase0/visual_reranking.py",
        }
        for name in sorted(names):
            compile((staging/name).read_bytes(),name,"exec")
        profile.update(parent_sha256=expected,simulation_only=True,dispatch_allowed=False,
                       selection=development_selection(ROOT),ordinary_ct2l_projection_sha256=projection_sha,
                       shared={k:sha256(v).hexdigest() for k,v in sorted(software.items())},
                       settings={name:file_sha(staging/name) for name in sorted(SIMULATION_SETTINGS)},
                       files={name:file_sha(staging/name) for name in sorted(names)})
        path=staging/MIRROR
        path.write_text(json.dumps(profile,indent=2,sort_keys=True,ensure_ascii=False)+"\n")
        seal=file_sha(path)
        read_profile(staging,expected=seal,environment=ENVIRONMENT)
        _require(not target.exists() and not target.is_symlink(),"destino ocupado")
        staging.rename(target)
    return dict(sha256=seal,shared=len(software),files=len(names),simulation_only=True,
                dispatch_allowed=False,issued_authorizations=0)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base",type=Path)
    parser.add_argument("sha256")
    parser.add_argument("destino",type=Path)
    args=parser.parse_args()
    print(json.dumps(build(args.base,args.sha256,args.destino),indent=2))
