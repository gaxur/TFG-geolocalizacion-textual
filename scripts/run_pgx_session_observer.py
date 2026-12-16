#!/usr/bin/env python3
"""Arranca el socket PGX de desarrollo con los permisos de sesión del operador."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.audit_pgx_custody_mount import audit
from scripts.inspect_codex_observer_quota import (
    CODEX, CODEX_SHA256, HOME, OBSERVER_UID, MODEL, EFFORT, require_included_profile,
)
from scripts.run_development_scene_observer import DevelopmentArchive
from src.tfg_phase0.append_jsonl_checkpoint import checkpoint_writer_lock
from src.tfg_phase0.factorial_observer import (
    ACCOUNT_QUOTA_CHECK_SECONDS, CodexGeneration, ObservationArchive, ObserverFailure, serve,
    OBSERVER_MODEL, OBSERVER_EFFORT, digest, observer_work_timeout, private_write,
)
from src.tfg_phase0.pgx_observer_session import SessionBoundArchive, included_budget_sha256
from src.tfg_phase0.pgx_supervisor_dispatch import bounded_file


# El candidato y la sonda se promueven juntos. Nunca resolver otra versión
# a través del enlace a la entrega anterior de operational-control.
QUOTA_PROBE = Path(__file__).resolve().with_name("inspect_codex_observer_quota.py")
QUOTA_PROBE_SHA256 = "7160b4e15189aa862a29673b96f0700a64a23df2160f30572bfc347b56874f4c"


def check_egress_profile(settings):
    """Cotejar los dos controles con el perfil que usa la cuenta de PGX."""
    if (settings["observer_uid"] != OBSERVER_UID
            or settings["network_namespace"] != "/run/atlas-tfg/observer-netns"
            or settings["allow_https"] != ["auth.openai.com", "chatgpt.com"]
            or {k: v["port"] for k, v in settings["deny_probes"].items()}
            != {"lan": 8080, "outside_allowlist": 443}):
        raise ValueError("Namespace no designado para el observador")


def check_operational_context(binary, config):
    from scripts.pgx_verify_observer_egress import load_config, verify

    if (os.getuid() != OBSERVER_UID or os.geteuid() != OBSERVER_UID or Path.home() != HOME
            or binary != CODEX or binary.resolve(strict=True) != CODEX
            or config["cli_sha256"] != CODEX_SHA256):
        raise ValueError("Cuenta o ejecutable del observador fuera de custodia")
    info = binary.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise ValueError("Binario Codex sin custodia")
    settings = load_config(Path("/opt/atlas-tfg/etc/observer-egress.json"))
    check_egress_profile(settings)
    return verify(settings)


def read_account_windows():
    info = QUOTA_PROBE.lstat()
    if (QUOTA_PROBE.resolve(strict=True) != QUOTA_PROBE or not stat.S_ISREG(info.st_mode)
            or info.st_uid != 0 or info.st_mode & 0o022
            or sha256(QUOTA_PROBE.read_bytes()).hexdigest() != QUOTA_PROBE_SHA256):
        raise ValueError("Sonda de cuota fuera de la base aprobada")
    output = subprocess.check_output(("/usr/bin/python3", "-IB", str(QUOTA_PROBE)),
                                     stderr=subprocess.DEVNULL, timeout=ACCOUNT_QUOTA_CHECK_SECONDS)
    return require_included_profile(json.loads(output))


def check_live_windows(*, allow_empty=False):
    try:
        budgets = read_account_windows()
        remaining = [entry["remaining_percent"] for name, entry in budgets.items()
                     if name in {"codex/primary", "codex/secondary"}]
        if not remaining or any(type(value) is not int or not 0 <= value <= 100 for value in remaining):
            raise ValueError("Sin ventanas generales de ChatGPT acreditadas")
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as error:
        raise ObserverFailure("OBSERVER_BUDGET_UNVERIFIED") from error
    if not allow_empty and 0 in remaining:
        raise ObserverFailure("OBSERVER_BUDGET_EXHAUSTED")
    return {"at": datetime.now(timezone.utc).isoformat(),
            "remaining": {name: entry["remaining_percent"] for name, entry in budgets.items()
                          if name in {"codex/primary", "codex/secondary"}}}


def verify_included_budget(archive):
    try:
        from src.tfg_phase0.factorial_observer import read_observer_json
        path = archive.grants / (archive.manifest["sha256"] + ".budget.json")
        body = read_observer_json(bounded_file(path, archive.publisher_uid))
        return included_budget_sha256(body, parent_sha256=archive.manifest["sha256"],
                                      max_calls=archive.config["max_calls"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise ObserverFailure("OBSERVER_BUDGET_UNVERIFIED") from error


def check_included_quota(archive, *, live=True):
    fingerprint = verify_included_budget(archive)
    if live:
        reading = check_live_windows()
        if verify_included_budget(archive) != fingerprint:
            raise ObserverFailure("OBSERVER_BUDGET_UNVERIFIED")
        return reading


class CustodyProbeArchive(DevelopmentArchive):
    def answer(self, request):
        raise ObserverFailure("OBSERVER_CUSTODY_PROBE_ONLY")

    def check_budget(self):
        # Certifica el transporte exclusivamente. El modo operativo exige
        # el recibo de cuotas original de ObservationArchive.
        return None


class BoundDevelopmentArchive(DevelopmentArchive):
    # La aceptación de desarrollo usa enunciados verificados y ningún adjunto.
    evidence_kind = "field_record"
    quota_check_timeout_seconds = ACCOUNT_QUOTA_CHECK_SECONDS
    require_verified_history = True

    def __init__(self, *args, grants, publisher_uid):
        super().__init__(*args)
        self.grants = grants
        self.publisher_uid = publisher_uid

    def check_budget(self, *, required=None):
        super().check_budget(required=required)
        return check_included_quota(self)

    def answer(self, request, *, recheck_grant=None):
        # La concesión de sesión se comprobó en SessionBoundArchive.
        # El contrato base mantiene el presupuesto y la reserva durable.
        return ObservationArchive.answer(self, request, recheck_grant=recheck_grant)


class BoundPhotoArchive(BoundDevelopmentArchive):
    """Un solo expediente fotográfico admitido, bajo las mismas concesiones de sesión."""

    evidence_kind = "photo"

    def check_budget(self, *, required=None):
        reading = super().check_budget(required=required)
        if required == 1:
            self.before_generation = reading

    def _validate_dossier(self, doc, identifier):
        super()._validate_dossier(doc, identifier)
        from io import BytesIO
        from PIL import Image

        view, = doc["evidence"]
        data = self._asset(view["path"], view["sha256"], self.config["max_image_bytes"])
        with Image.open(BytesIO(data)) as image:
            if image.format != "JPEG" or image.getexif() or image.width * image.height > 60_000_000:
                raise ValueError("Vista sin sanear o de tamaño excesivo")
            image.verify()


class PhotoSession(SessionBoundArchive):
    """Publica solo huellas del intercambio para la conciliación de custodia."""

    def answer(self, envelope):
        from src.tfg_phase0.pgx_observer_session import operation_sha256
        from src.tfg_phase0.factorial_observer_receipts import verify_exchange

        key = operation_sha256(envelope)
        cache = self.archive.cache
        with checkpoint_writer_lock(cache / "exchange"):
            started = monotonic()
            self.archive.before_generation = None
            try:
                result = super().answer(envelope)
            finally:
                before = self.archive.before_generation
                attempt = cache / (digest(envelope["request"]) + ".attempt.json")
                if before is not None and attempt.is_file():
                    # Incluir también los intentos fallidos. Una consulta contable
                    # tardía no debe agotar el tiempo reservado a la respuesta.
                    after = None
                    status = "insufficient_time"
                    if monotonic() - started + ACCOUNT_QUOTA_CHECK_SECONDS < observer_work_timeout(self.manifest):
                        try:
                            after = check_live_windows(allow_empty=True)
                            status = "measured"
                        except ObserverFailure:
                            status = "unverified"
                    private_write(cache / (key + ".quota.json"),
                                  dict(operation_sha256=key, before=before, after=after, status=status))
            verify_exchange(envelope, result, self.manifest)
            release = dict(operation_sha256=key, observer_sha256=self.manifest["sha256"],
                           # Una reapertura puede cambiar únicamente la marca de caché.
                           response_sha256=digest({k:v for k,v in result.items() if k != "cached"}))
            private_write(cache / (key + ".released.json"), release)
            return result


def photo_profile(path, publisher_uid):
    from src.tfg_phase0.factorial_observer import read_observer_json

    config = read_observer_json(bounded_file(path, 0))
    expected = dict(partition="development_fixture", runner_uid=994, cli_sha256=CODEX_SHA256,
                    cli_version="codex-cli 0.172.0", model=MODEL, timeout_seconds=60,
                    max_calls=3, max_images=1, max_image_bytes=4 * 1024**2)
    if publisher_uid != 0 or config != expected or os.getuid() != OBSERVER_UID:
        raise ValueError("Perfil fotográfico sin custodia")
    return config


def forbidden_generation(*args):
    raise ObserverFailure("OBSERVER_CUSTODY_PROBE_ONLY")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--grants", required=True, type=Path)
    parser.add_argument("--publisher-uid", required=True, type=int)
    parser.add_argument("--probe", required=True, type=Path)
    parser.add_argument("--socket", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--custody-only", action="store_true")
    mode.add_argument("--codex", type=Path)
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--manifest-only", action="store_true")
    parser.add_argument("--photo-config", type=Path, help="Perfil de sistema para la vista de desarrollo autorizada")
    args = parser.parse_args()
    if args.manifest_only and (not args.codex or args.manifest_sha256):
        parser.error("--manifest-only requiere --codex y calcula el sello")
    if args.codex and not (args.manifest_sha256 or args.manifest_only):
        parser.error("El modo operativo requiere --manifest-sha256")
    if args.photo_config and not args.codex:
        parser.error("El perfil fotográfico requiere el observador operativo")

    os.umask(0o077)
    evidence = audit(json.loads(args.probe.read_bytes()))
    root = args.archive.resolve(strict=True)
    config = (photo_profile(args.photo_config, args.publisher_uid) if args.photo_config
              else json.loads((root / "config.json").read_bytes()))
    if (config["partition"] != "development_fixture" or root.stat().st_uid != os.geteuid()
            or root.stat().st_mode & 0o077 or config["runner_uid"] in (0, os.geteuid())
            or not 1 <= config["max_calls"] <= 6):
        raise ValueError("Identidades o partición incompatibles")
    if args.custody_only:
        archive = CustodyProbeArchive(root, config, forbidden_generation)
    else:
        if not (config["model"] == MODEL == OBSERVER_MODEL and EFFORT == OBSERVER_EFFORT):
            raise ValueError("Modelo o esfuerzo del observador fuera del perfil")
        archive_class = BoundPhotoArchive if args.photo_config else BoundDevelopmentArchive
        archive = archive_class(root, config, forbidden_generation, grants=args.grants,
                                publisher_uid=args.publisher_uid)
        if args.photo_config and len(archive.documents) != 1:
            raise ValueError("Se requiere una sola vista de desarrollo")
    session_class = PhotoSession if args.photo_config else SessionBoundArchive
    bound = session_class(archive, args.grants, args.publisher_uid, custody_only=args.custody_only)
    if args.manifest_only:
        print(json.dumps(bound.manifest, sort_keys=True))
        return
    if not args.custody_only:
        if bound.manifest["sha256"] != args.manifest_sha256:
            raise ValueError("El manifiesto del observador difiere del autorizado")
        evidence["egress"] = check_operational_context(args.codex, config)
        archive.check_budget()
        archive.generate = CodexGeneration(args.codex, config)
    print(json.dumps({**evidence, "observer_sha256": bound.manifest["sha256"],
                      "archive_budget_sha256": archive.manifest["sha256"],
                      "entrypoint_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
                      "mode": "custody_only" if args.custody_only else "authorized"}, sort_keys=True), flush=True)
    with checkpoint_writer_lock(archive.root / "cache" / "service"):
        serve(args.socket, bound)


if __name__ == "__main__":
    main()
