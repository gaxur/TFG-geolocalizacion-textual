#!/usr/bin/env python3
"""Prueba acotada con el CLI del observador y una lámina sintética sin datos de campaña."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from tempfile import TemporaryDirectory, TemporaryFile
from time import monotonic

HOME = Path("/srv/atlas-tfg/atlas-observer")
STATE = Path("/var/lib/atlas-tfg-prueba-observador")
NET = "/run/atlas-tfg/observer-netns"
DNS = "/opt/atlas-tfg/etc/observer-resolv.conf"
PROFILE = "/opt/atlas-tfg/etc/observer-egress.json"
RELAY = "/run/atlas-tfg/egreso_aislado.py"
APPROVED = {
    "src/tfg_phase0/append_jsonl_checkpoint.py": "2269e27b0a5984e2a31785bd4b8b6e13cc24659e8b752a4d520855a83945b121",
    "src/tfg_phase0/factorial_observer.py": "9c0d29b1426ad1fa6135c4e25804af45a6c44805d69466a45575d1791a207d3b",
    "scripts/inspect_codex_observer_quota.py": "7160b4e15189aa862a29673b96f0700a64a23df2160f30572bfc347b56874f4c",
}
MODEL = "gpt-6.1-terra" # Se puede usar otro modelo mas potente como gpt-6.2-sol
EFFORT = "low" # low, medium o high
VERSION = "codex-cli 0.172.0"
PREVIOUS_SCOPE = "b3924f2bf7d672d05a4b6e3a0b4de56b8314df94d86b552ac6900a1bffa5f587"


def require(rule):
    if not rule:
        raise ValueError("Perfil de la prueba incompatible")


def stimulus():
    """Dos grupos verificables sin rótulos ni metadatos. Solo la imagen los liga a los símbolos."""
    from io import BytesIO
    from PIL import Image, ImageDraw
    page = Image.new("RGB", (880, 400), "white")
    draw = ImageDraw.Draw(page)
    draw.polygon([(220, 30), (136, 168), (304, 168)], fill="black")
    draw.rectangle((590, 30, 730, 170), fill="black")
    for x in (145, 295):
        draw.ellipse((x - 55, 240, x + 55, 350), fill="blue")
    for x in (530, 660, 790):
        draw.rectangle((x - 50, 245, x + 50, 345), fill="green")
    stream = BytesIO()
    page.save(stream, format="PNG")
    return stream.getvalue()


def reconcile(state):
    """Solo lectura del intento anterior dentro de la cuenta del observador."""
    from src.tfg_phase0.factorial_observer import private_read

    def record(name):
        path = state / name
        info = path.lstat()
        require(stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid()
                and info.st_nlink == 1 and not info.st_mode & 0o077)
        return private_read(path)

    first = record("intento.json")
    require(first["scope"] == PREVIOUS_SCOPE and first["maximum_calls"] == 1
            and first["operator_confirmed_no_extra_spend"] is True)
    closed = os.path.lexists(state / "resultado.json")
    if closed:
        saved = record("resultado.json")
        require(saved["scope"] == first["scope"] and saved["attempt_sha256"] == first["sha256"])
    return dict(previous_attempt=first["sha256"], started_at=first["started_at"],
                previous_before=first["before"], previous_result=closed, previous_retry=False)


def probe(state, generate, quota, *, prior=None):
    """Una solicitud fija. El error tras la intención nunca autoriza otro envío."""
    from src.tfg_phase0.factorial_observer import (
        UNKNOWN, ObservationArchive, _validate_codex_usage, checkpoint_writer_lock, digest, private_read,
        private_write,
    )

    context = {
        "description": "Veo dos grupos de figuras de colores bajo dos símbolos negros.", "orientation_degrees": None,
        "prior_turns": [], "current_questions": [
            "¿Cuántas figuras de color hay bajo el triángulo negro y qué forma y color tienen?",
            "¿De qué material físico están hechas?"],
        "statements": {"s1": "Veo dos círculos azules.", "s2": "Veo tres cuadrados verdes."},
        "evidence_dates_by_statement": {"s1": ["2026-12-16"], "s2": ["2026-12-16"]},
    }
    attempt, result = state / "intento.json", state / "resultado.json"
    if prior is not None:
        context.update(prior_turns=[{"round": 1, "question": "¿Cuántos símbolos negros ves?",
                                     "clarifications": [], "answer": "Veo dos símbolos negros."}],
                       current_questions=[
                           "De esos símbolos, ¿qué figuras de color hay bajo el cuadrado y cuántas son?",
                           "¿De qué material físico están hechas?"])
    expected = "s1" if prior is None else "s2"
    with checkpoint_writer_lock(state / "control"):
        picture = stimulus()
        scope = digest([context, sha256(picture).hexdigest(), MODEL, EFFORT, VERSION, APPROVED, prior])
        cached = os.path.lexists(result)
        if not cached:
            if os.path.lexists(attempt):
                raise RuntimeError("Consumo incierto o fallo previo. No se repite.")
            before = quota()
            require(bool(before) and min(before.values()) > 0)
            stamp = datetime.now(timezone.utc).isoformat()
            private_write(attempt, dict(scope=scope, started_at=stamp, maximum_calls=1, before=before,
                                        operator_confirmed_no_extra_spend=True))
            start = monotonic()
            print("UID 995 · Intención guardada. Una llamada de prueba.", flush=True)
            try:
                selection, usage = generate(context, [("fixture", picture)])
            except Exception:
                try:
                    quota()
                except Exception:
                    print("Cuota posterior sin confirmar.", flush=True)
                raise
            elapsed = monotonic() - start
            statements = {k: {"literal": v} for k, v in context["statements"].items()}
            answer, selected, unknown = ObservationArchive._render(
                selection, statements, context["current_questions"])
            consistent = (selected == [expected] and unknown == context["current_questions"][1:]
                          and answer == context["statements"][expected] + " " + UNKNOWN)
            private_write(result, dict(scope=scope, attempt_sha256=private_read(attempt)["sha256"],
                                       elapsed_seconds=elapsed, usage=_validate_codex_usage(usage),
                                       expected_answer_and_abstention=consistent))
        saved = private_read(result)
        first = private_read(attempt)
        require(first["scope"] == saved["scope"] == scope and saved["attempt_sha256"] == first["sha256"]
                and first["maximum_calls"] == 1 and first["operator_confirmed_no_extra_spend"] is True)
        return dict(model=MODEL, model_reasoning_effort=EFFORT, uid=os.geteuid(), fixture=True,
                    certifies_b11=False, new_calls=int(not cached),
                    receipt_sha256=saved["sha256"], elapsed_seconds=saved["elapsed_seconds"],
                    usage=_validate_codex_usage(saved["usage"]), before=first["before"], current=quota(),
                    expected_answer_and_abstention=saved["expected_answer_and_abstention"])


def worker(mode):
    from scripts import inspect_codex_observer_quota as account
    from src.tfg_phase0.factorial_observer import CodexGeneration, OBSERVER_MODEL, OBSERVER_EFFORT

    require(os.getuid() == os.geteuid() == account.OBSERVER_UID == 995 and Path.home() == HOME)
    require(MODEL == OBSERVER_MODEL == account.MODEL and EFFORT == OBSERVER_EFFORT == account.EFFORT)
    print("UID 995 · Comprobando aislamiento y sesión de ChatGPT.", flush=True)
    for path in (HOME, HOME / ".codex"):
        require(path.is_mount() or subprocess.run(["/usr/bin/mountpoint", "-q", path]).returncode == 0)
        require(path.resolve(strict=True) == path and path.stat().st_uid == 995
                and stat.S_IMODE(path.stat().st_mode) == 0o700)
    require(os.path.samefile(NET, "/proc/self/ns/net"))
    require(not any(os.path.exists(p) for p in ("/run/docker.sock", "/run/systemd/private",
                "/run/dbus/system_bus_socket", "/run/user/1000", HOME / "development",
                "/srv/atlas-tfg/atlas-custody", "/srv/atlas-tfg/operator", "/srv/atlas-tfg/atlas-runner",
                "/srv/atlas-tfg/project-view", "/srv/atlas-tfg/observer-grants")))
    subprocess.run(["/usr/bin/python3", "-IB", RELAY, "--verificar", PROFILE], check=True,
                   timeout=45, capture_output=True)

    def quota():
        raw = subprocess.check_output(["/usr/bin/python3", "-IB", account.__file__],
                                      timeout=46, stderr=subprocess.DEVNULL)
        report = json.loads(raw)
        print(json.dumps(report["profile"], sort_keys=True), flush=True)
        windows = (report["windows"] if mode in {"--cuota", "--conciliar"}
                   else account.require_included_profile(report))
        remaining = {k: v["remaining_percent"] for k, v in windows.items()
                     if k in {"codex/primary", "codex/secondary"}}
        require(remaining and all(type(v) is int and 0 <= v <= 100 for v in remaining.values()))
        print(json.dumps({"cuota_disponible": remaining, "captured_at": report["captured_at"]}), flush=True)
        return remaining

    if mode == "--cuota":
        return {"uid": 995, "current": quota(), "new_calls": 0}
    require(mode in {"--uso-incluido-verificado", "--conciliar", "--validar-perfil"}
            and STATE.resolve(strict=True) == STATE
            and STATE.stat().st_uid == 995 and stat.S_IMODE(STATE.stat().st_mode) == 0o700)
    prior = None
    destination = STATE
    if mode in {"--conciliar", "--validar-perfil"}:
        prior = reconcile(STATE)
        print(json.dumps(prior, sort_keys=True), flush=True)
        if mode == "--conciliar" or prior["previous_result"]:
            return {"uid": 995, "new_calls": 0, "current": quota()}
        destination = STATE / "perfil-visual"
        destination.mkdir(mode=0o700, exist_ok=True)
        require(destination.resolve(strict=True) == destination and destination.stat().st_uid == 995
                and stat.S_IMODE(destination.stat().st_mode) == 0o700)
    model = CodexGeneration(account.CODEX, dict(cli_sha256=account.CODEX_SHA256, cli_version=VERSION,
                                               model=MODEL, timeout_seconds=60))
    return probe(destination, model, quota, prior=prior)


def sources(root):
    files = {}
    for name, fingerprint in APPROVED.items():
        path = root / name
        require(path.resolve(strict=True) == path and path.is_file() and path.stat().st_size < 128 * 1024)
        blob = path.read_bytes()
        require(sha256(blob).hexdigest() == fingerprint)
        files[name] = blob.decode()
    return files


def unpack(files, directory):
    require(set(files) == set(APPROVED))
    for name, fingerprint in APPROVED.items():
        raw = files[name].encode()
        require(sha256(raw).hexdigest() == fingerprint)
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
    sys.path.insert(0, str(directory))


def run_isolated(files, mode):
    # Este código se interpreta solo dentro de la unidad sin privilegios.
    try:
        require(os.getuid() == os.geteuid() == 995)
        with TemporaryDirectory() as work:
            os.chdir(work)
            unpack(files, Path(work))
            outcome = worker(mode)
        print(json.dumps(outcome, sort_keys=True))
        if outcome.get("expected_answer_and_abstention") is False:
            sys.exit(7)
    except Exception as error:
        node = error.__traceback__
        while node.tb_next:
            node = node.tb_next
        location = node.tb_frame.f_code.co_name + "/" + str(node.tb_lineno)
        sys.exit(f"Prueba interrumpida ({type(error).__name__}, {location}). Conservar el estado y conciliar.")


def command(mode):
    require(mode in {"--cuota", "--uso-incluido-verificado", "--conciliar", "--validar-perfil"})
    unit = "atlas-tfg-prueba-observador"
    properties = [
        f"RuntimeDirectory={unit}", "RuntimeDirectoryMode=0700", f"NetworkNamespacePath={NET}",
        "TemporaryFileSystem=/run:ro /srv:ro", f"BindReadOnlyPaths={NET} {RELAY} {DNS}:{Path('/etc/resolv.conf').resolve(strict=True)}",
        f"BindPaths=/run/{unit}:{HOME} {HOME}/.codex", "ProtectProc=invisible",
        "RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6", "NoNewPrivileges=yes", "CapabilityBoundingSet=",
        "UMask=0077", "LimitCORE=0", "ProtectHome=yes", "ProtectSystem=strict", "PrivateTmp=yes",
        "PrivateDevices=yes", "RuntimeMaxSec=260",
    ]
    if mode in {"--uso-incluido-verificado", "--validar-perfil"}:
        properties += [f"StateDirectory={STATE.name}", "StateDirectoryMode=0700"]
    return ["/usr/bin/sudo", "-n", "/usr/bin/systemd-run", "--quiet", "--wait", "--collect", "--pipe",
            "--uid=atlas-observer", "--unit=" + unit, *("--property=" + p for p in properties),
            "/usr/bin/env", "-i", f"HOME={HOME}", f"CODEX_HOME={HOME}/.codex", "PATH=/usr/bin:/bin",
            "LANG=C.UTF-8", "/usr/bin/python3", "-IB", "-"]


def launch(mode, payload):
    """Autenticar en la terminal. Después pasar la entrada ya completa mediante un descriptor anónimo."""
    print("PGX · Validando sudo en esta terminal antes de arrancar la unidad.", flush=True)
    auth = subprocess.run(["/usr/bin/sudo", "-v"], timeout=120)
    if auth.returncode:
        sys.exit("No se pudo validar sudo. Unidad sin lanzar.")
    with TemporaryFile() as stream:
        stream.write(payload)
        stream.seek(0)
        print("PGX · Solicitando la unidad aislada. Límite de 260 segundos.", flush=True)
        return subprocess.run(command(mode), stdin=stream, timeout=280).returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--prever", action="store_true")
    modes.add_argument("--cuota", action="store_true")
    modes.add_argument("--conciliar", action="store_true", help="Leer el intento anterior sin generar")
    parser.add_argument("--validar-perfil", action="store_true",
                        help="Conciliar el primer intento y autorizar una pregunta visual distinta")
    modes.add_argument("--uso-incluido-verificado", action="store_true",
                       help="Declaro que he verificado en la cuenta que el gasto adicional está desactivado")
    args = parser.parse_args()
    if args.validar_perfil and not args.uso_incluido_verificado:
        parser.error("--validar-perfil requiere --uso-incluido-verificado")
    here = Path(__file__).resolve()
    files = sources(here.parents[3])
    subprocess.run(["/usr/bin/bash", here.with_name("comprobar_cuenta.sh"), "--comprobar"], check=True)
    if args.prever:
        with TemporaryDirectory() as work:
            unpack(files, Path(work))
            from src.tfg_phase0 import factorial_observer
            require(Path(factorial_observer.__file__).is_relative_to(Path(work)))
            require(factorial_observer.OBSERVER_MODEL == MODEL and factorial_observer.OBSERVER_EFFORT == EFFORT)
            require(stimulus().startswith(b"\x89PNG"))
        print(json.dumps({"uid": 995, "model": MODEL, "model_reasoning_effort": EFFORT, "maximum_calls": 1, "new_calls": 0,
                          "driver_sha256": sha256(here.read_bytes()).hexdigest()}))
        return
    require(os.getuid() == os.geteuid() == 1000 and sys.stdin.isatty() and sys.stdout.isatty() and sys.stderr.isatty())
    mode = ("--cuota" if args.cuota else "--conciliar" if args.conciliar
            else "--validar-perfil" if args.validar_perfil else "--uso-incluido-verificado")
    code = here.read_bytes().split(b'\nif __name__ == "__main__":')[0]
    payload = code + ("\nrun_isolated(" + repr(files) + ", " + repr(mode) + ")\n").encode()
    try:
        sys.exit(launch(mode, payload))
    except (KeyboardInterrupt, subprocess.TimeoutExpired):
        sys.exit("Interrupción. Conservar el estado y conciliar la unidad antes de otro intento.")


if __name__ == "__main__":
    main()
