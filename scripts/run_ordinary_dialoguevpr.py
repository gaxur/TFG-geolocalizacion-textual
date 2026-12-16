#!/usr/bin/env python3
"""Ejecuta una sesión Flexible sellada con respuestas humanas."""

import argparse
from datetime import datetime, timezone
from hashlib import file_digest
import os
from pathlib import Path
import select
import stat
import sys
from threading import Event


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.tfg_phase0 import dialogue_text_blocks as blocks
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file, decode, expiry


def bound(asset):
    path = ROOT / asset["path"]
    if path.resolve(strict=True) != path:
        raise ValueError(f"Ruta sellada no canónica: {path.name}")
    with path.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != asset["sha256"]:
            raise ValueError(f"Activo sellado divergente: {path.name}")
    return path


def load_scope(path, seal):
    document = decode(bound({"path": str(path), "sha256": seal}).read_bytes())
    if document["status"] != "SEALED_FOR_APPROVAL" or document["project"] != str(ROOT):
        raise ValueError("El alcance no está listo para autorización")
    for asset in [document[key] for key in (
        "e0_packet", "photo_pool", "mount_configuration", "exclusion", "local_custody", "materializer_check",
    )]:
        bound(asset)
    custody = decode(bound(document["local_custody"]).read_bytes())
    lease = Path(custody["lease"])
    lock = (lease / "lease.lock").lstat()
    if (lease.lstat().st_uid != os.geteuid() or custody["operator_uid"] != os.geteuid()
            or stat.S_IMODE(lease.lstat().st_mode) != 0o700 or not stat.S_ISREG(lock.st_mode)
            or (lock.st_dev, lock.st_ino) != (custody["lock_device"], custody["lock_inode"])):
        raise ValueError("Identidad efectiva de StageLease divergente")
    for artifact in custody["profiles"].values():
        bound(artifact)
    for asset in document["code"]:
        bound(asset)
    return document


def approval(path, manifest, scope_sha256):
    body = decode(bounded_file(path, os.geteuid()))
    coordinator = manifest["coordinator"]
    session = coordinator["session_id"]
    if (set(body) != {"approved", "scope_sha256", "session_id", "expires_at"}
            or body["approved"] is not True or body["scope_sha256"] != scope_sha256
            or body["session_id"] != session or datetime.now(timezone.utc) >= expiry(body["expires_at"])):
        raise ValueError("Falta autorización vigente sobre el alcance completo")
    return {"approved": True, "manifest_sha256": blocks.digest(coordinator), "authority_sha256": scope_sha256,
            "session_id": session, "expires_at": body["expires_at"]}


def run(manifest, permission):
    from contextlib import ExitStack
    import src.tfg_phase0 as phase0

    native = Path(manifest["native_root"])
    sys.path.extend((str(native), manifest["operator_site"]))
    phase0.__path__.append(str(native / "src/tfg_phase0"))
    from backend.atlas_api.dialogue_ordinary import OrdinarySessions, OrdinaryWorkers, read

    os.environ["ATLAS_DIALOGUE_CLIP_PYTHON"] = manifest["ct2l_python"]
    workspace = Path(manifest["workspace"])
    released = workspace / "released"
    if not released.exists():
        released.mkdir(mode=0o750)
        released.chmod(0o2750)
    workers = OrdinaryWorkers(workspace, manifest, permission)
    root = workspace / "sessions"
    store = OrdinarySessions(root, workers, workers.profile.area, visual_profile="B_adaptive", visual_minimum=9)
    sid = permission["session_id"]
    resources = ExitStack()
    try:
        if os.getenv("ATLAS_CONTINUOUS_STABILITY") == "true":
            from backend.atlas_api.dialogue_passive_window import watch_host_stability
            from scripts.dq56_host_close import host

            workers.stability_monitor = resources.enter_context(watch_host_stability(host, workers.lease))
        try:
            session = store.load(sid)
        except FileNotFoundError:
            packet = read(Path(manifest["e0_packet"]["path"]))
            state = packet["expected"]["input"]["state"]
            session = store.new_session(sid, state["original"]["literal"], "normal",
                                        {"dialogue": True, "osm": False, "vlm": False})
            if session["text_state"] != state:
                raise ValueError("La sesión no reproduce el estado congelado")
            for index, version in enumerate(manifest["round_prompts"], 1):
                session[f"q{index}_continuation"] = {"question_prompt_version": version}
            store.transition(session, "queued")
        while True:
            if session["status"] == "completed":
                print(workspace / "handoff.json", flush=True)
                return 0
            if session["status"] == "awaiting_answer":
                turn = session["turns"][-1]
                print("\n".join([turn["question"], *turn["clarifications"]]), flush=True)
                if not select.select([sys.stdin], [], [], 120)[0]:
                    print("Respuesta pendiente en el checkpoint.", file=sys.stderr)
                    return 2
                answer = sys.stdin.readline().rstrip("\r\n")
                if not answer.strip() or len(answer) > 4000:
                    print("Respuesta pendiente en el checkpoint.", file=sys.stderr)
                    return 2
                turn["answer"] = answer
                session["round"] = turn["round"]
                store.transition(session, "queued")
            elif session["status"] == "stopped" and session.get("stop_code") != "WORKER_INTERRUPTED":
                print(session["stop_code"], flush=True)
                return 3
            elif session["status"] in {"cancelled", "cancelling"}:
                return 3
            store.run(sid, Event())
            session = store.load(sid)
            if session["status"] == "stopped":
                print(session.get("stop_code"), session.get("stop_detail"), file=sys.stderr)
                return 3
    finally:
        try:
            store.close()
        finally:
            resources.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scope", type=lambda p: Path(p).resolve(strict=True))
    parser.add_argument("sha256")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--authorization", type=lambda p: Path(p).resolve(strict=True))
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    os.umask(0o077)
    scope = load_scope(args.scope, args.sha256)
    if args.check:
        print(args.sha256)
        return 0
    return run(scope, approval(args.authorization, scope, args.sha256))


if __name__ == "__main__":
    raise SystemExit(main())
