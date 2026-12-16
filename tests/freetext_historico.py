"""Contrato opcional de preguntas usado en los experimentos DQ-DEV 6.28 a 6.53."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
RELATIVE = "src/tfg_phase0/dialogue_freetext_v1.py"
REVISION = "f0666a0aa645c42d744a74d245a60402c4c5ea16"
HASH = "b150faa7b025ff8fcb1fc5a5ed12ed7a7eb78193868fb1c49babe15d495f3433"


def _historical_executor():
    # Una exportación sin .git puede incluir el blob en su carpeta de pruebas.
    source = ROOT / "tests/fixtures/freetext-v9b.py"
    if source.is_file():
        blob = source.read_bytes()
    else:
        blob = subprocess.check_output(["git", "cat-file", "blob", REVISION + ":" + RELATIVE],
                                       cwd=ROOT, timeout=10)
    if sha256(blob).hexdigest() != HASH:
        raise ValueError("La fuente de FreeText no corresponde al experimento histórico")
    name = __name__ + "._v9"
    module = ModuleType(name)
    module.__file__ = RELATIVE
    sys.modules[name] = module
    try:
        exec(compile(blob, REVISION + ":" + RELATIVE, "exec"), module.__dict__)
    except BaseException:
        del sys.modules[name]
        raise
    return module.FreeTextDialogueExecutor


FreeTextDialogueExecutor = _historical_executor()
