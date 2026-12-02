"""Preparación mínima de outputs bind-mounted para workers efímeros."""
from __future__ import annotations

import os
import stat
from pathlib import Path
from typing import Iterable


class AtomicOutputRuntimeError(ValueError):
    pass


def validate_owner_mode(path: Path, *, uid: int, gid: int, mode: int = 0o750) -> dict:
    info = path.stat()
    observed_mode = stat.S_IMODE(info.st_mode)
    if not path.is_dir() or path.is_symlink() or info.st_uid != uid or info.st_gid != gid or observed_mode != mode:
        raise AtomicOutputRuntimeError(f"output inseguro: {path}")
    return {"path": str(path), "uid": info.st_uid, "gid": info.st_gid, "mode": oct(observed_mode)}


def prepare_output_tree(root: Path, relative_directories: Iterable[str], *, uid: int | None = None, gid: int | None = None, mode: int = 0o750) -> list[dict]:
    expected_uid = os.getuid() if uid is None else uid
    expected_gid = os.getgid() if gid is None else gid
    if mode & 0o007:
        raise AtomicOutputRuntimeError("otros usuarios no pueden recibir permisos")
    if root.exists():
        raise AtomicOutputRuntimeError("raíz de output ya existe")
    root.mkdir(parents=True, mode=mode)
    os.chmod(root, mode)
    records = [validate_owner_mode(root, uid=expected_uid, gid=expected_gid, mode=mode)]
    for relative in relative_directories:
        path = root / relative
        try:
            path.relative_to(root)
        except ValueError as error:
            raise AtomicOutputRuntimeError("destino fuera de raíz") from error
        path.mkdir(parents=True, exist_ok=False, mode=mode)
        os.chmod(path, mode)
        records.append(validate_owner_mode(path, uid=expected_uid, gid=expected_gid, mode=mode))
    return records


def cleanup_owned_temporaries(directory: Path, *, uid: int | None = None, prefix: str = ".dq-dev632-") -> list[str]:
    expected_uid = os.getuid() if uid is None else uid
    removed = []
    for path in directory.iterdir():
        if path.is_file() and not path.is_symlink() and path.name.startswith(prefix) and path.stat().st_uid == expected_uid:
            path.unlink()
            removed.append(path.name)
    return sorted(removed)
