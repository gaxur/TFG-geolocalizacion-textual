"""Reproduce el perfil Qwen de desarrollo fuera del controlador publicado."""
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / ".runtime/mvp-general-development/qwen-visibilidad-ct2l-prospectivo-1210/h31-rutacompleta"
PATCH = ROOT / "fases/04_integracion_ia/Qwen/perfil-proposiciones.patch"
ADDITIONS = ("qwen_observation_frames", "qwen_relative_observations", "qwen_spatial_predicates")


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("El preparador padre no contiene una única referencia a la fuente esperada")
    return text.replace(old, new)


def build(parent, dest, *, structural=False, coverage_warnings=False, continuity=False, preservation=False, deixis=False):
    preservation = preservation or deixis
    continuity = continuity or preservation
    coverage_warnings = coverage_warnings or continuity
    structural = structural or coverage_warnings
    parent, dest = parent.resolve(), dest.resolve()
    if dest.exists():
        raise FileExistsError(dest)
    original = parent.parent / "contexto-fisico-dos"
    before = json.loads((parent / "modulos-contextuales.json").read_bytes())
    paths = {}
    for module, ref in before.items():
        path = Path(ref["path"])
        if sha256(path.read_bytes()).hexdigest() != ref["sha256"]:
            raise ValueError(f"El módulo padre ha cambiado: {module}")
        paths[module] = path.relative_to(original)

    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / "perfil"
        stage.mkdir(mode=0o700)
        mirror = stage / "contexto"
        shutil.copytree(original, mirror, ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i", str(PATCH)], cwd=mirror, check=True)
        additions = (*ADDITIONS, "qwen_nominal_groups", "qwen_referent_history", "qwen_event_clauses", "qwen_path_events", "qwen_property_clauses") if structural else ADDITIONS
        if coverage_warnings:
            additions = (*additions, "personal_text_confirmation", "qwen_coverage_policy")
        if continuity:
            additions = (*additions, "qwen_retrieval_continuity")
        if preservation:
            additions = (*additions, "qwen_literal_preservation")
        for name in additions:
            rel = Path("src/tfg_phase0") / (name + ".py")
            shutil.copyfile(ROOT / rel, mirror / rel)
            paths["src.tfg_phase0." + name] = rel
        if structural:
            patch = PATCH.with_name("perfil-sintaxis.patch")
            subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i", str(patch)], cwd=mirror, check=True)
        if coverage_warnings:
            patch = PATCH.with_name("perfil-avisos.patch")
            subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i", str(patch)], cwd=mirror, check=True)
        if continuity:
            patch = PATCH.with_name("perfil-continuidad.patch")
            subprocess.run(["patch", "--batch", "--forward", "--fuzz=0", "-p1", "-i", str(patch)], cwd=mirror, check=True)
        if preservation:
            if __package__:
                from .development_qwen_preservation import bind
            else:
                from development_qwen_preservation import bind
            bind(mirror, replace_once)
            if deixis:
                if __package__:
                    from .development_qwen_deixis import bind as bind_deixis
                else:
                    from development_qwen_deixis import bind as bind_deixis
                bind_deixis(mirror, replace_once)
        refs = {module: {"path": str(dest / "contexto" / rel), "sha256": sha256((mirror/rel).read_bytes()).hexdigest()}
                for module, rel in paths.items()}
        (stage / "modulos.json").write_text(json.dumps(refs, indent=2))
        worker = replace_once((parent/"worker-qwen.py").read_text(), repr(before), repr(refs))
        (stage / "worker-qwen.py").write_text(worker)
        prep = replace_once((parent/"preparador-qwen.py").read_text(), str(parent/"worker-qwen.py"), str(dest/"worker-qwen.py"))
        prep = replace_once(prep, "units_prompt_version=blocks.GROUNDED_UNITS_PROMPT_VERSION)",
                            "units_prompt_version=blocks.OBSERVATION_UNITS_PROMPT_VERSION)")
        header, body = prep.replace(str(original), str(dest/"contexto")).split("\n", 1)
        files = ast.literal_eval(header.removeprefix("EXTRA_SEALED_MODULES="))
        files.extend(refs["src.tfg_phase0."+name]["path"] for name in additions)
        (stage / "preparador-qwen.py").write_text("EXTRA_SEALED_MODULES="+repr(files)+"\n"+body)
        stage.rename(dest)
    return refs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destino", type=Path, help="Directorio nuevo para el perfil privado")
    parser.add_argument("--padre", type=Path, default=PARENT)
    parser.add_argument("--estructural", action="store_true", help="Construir el sucesor de grupos nominales")
    parser.add_argument("--avisos-cobertura", action="store_true", help="Conservar las abstenciones por cobertura como advertencias de desarrollo")
    parser.add_argument("--continuidad", action="store_true", help="Permitir CT2L con una salida utilizable y advertencias semánticas")
    parser.add_argument("--conservar-evidencia", action="store_true", help="Activar el cotejo por fragmento de desarrollo")
    parser.add_argument("--deixis", action="store_true", help="Conservar la orientación relativa al testigo en el perfil de desarrollo")
    args = parser.parse_args()
    build(args.padre, args.destino, structural=args.estructural, coverage_warnings=args.avisos_cobertura,
          continuity=args.continuidad,
          preservation=args.conservar_evidencia, deixis=args.deixis)
