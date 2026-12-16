"""Ejecuta el auditor CLIP oficial con el mismo cotejo textual sellado que el controlador."""
from pathlib import Path


def run(scope_path, expected_sha):
    import json
    from hashlib import sha256
    import sys

    def verified(path, digest):
        raw = Path(path).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError(f"Huella del auditor textual divergente en {path}")
        return raw

    scope = json.loads(verified(scope_path, expected_sha))
    loader = scope["historical_loader"]
    code = verified(loader["path"], loader["sha256"])
    namespace = {}
    exec(compile(code, loader["path"], "exec"), namespace)
    profile = scope["qwen_profile"]["sources"]
    modules = json.loads(verified(profile["path"], profile["sha256"]))
    sources = {k: v for k, v in scope["historical_sources"].items() if k.startswith("src.tfg_phase0.")}
    if any(sources.get(k) != v for k, v in modules.items() if k.startswith("src.tfg_phase0.")):
        raise ValueError("El perfil CLIP difiere de la admisión del controlador")
    for entry in sources.values():
        verified(entry["path"], entry["sha256"])
    sys.path.insert(0, str(Path.cwd()))
    namespace["install"](sources)
    from src.tfg_phase0.dialogue_text_blocks import audit_clip
    print(json.dumps(audit_clip(json.load(sys.stdin))))


def command(interpreter, scope, helper):
    # La copia privada se verifica antes de ejecutarla, dentro del intérprete CLIP.
    bootstrap = (
        "import hashlib, pathlib, sys\n"
        "path, expected, scope, digest = sys.argv[1:]\n"
        "code = pathlib.Path(path).read_bytes()\n"
        "if hashlib.sha256(code).hexdigest() != expected: raise ValueError('Auditor CLIP divergente')\n"
        "mod = {}\n"
        "exec(compile(code, path, 'exec'), mod)\n"
        "mod['run'](scope, digest)\n"
    )
    return [str(interpreter), "-I", "-B", "-c", bootstrap, helper["path"], helper["sha256"],
            scope["path"], scope["sha256"]]
